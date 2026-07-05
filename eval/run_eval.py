#!/usr/bin/env python3
"""LLM-judge eval for the humanizer skill.

For each fixture in eval/fixtures/, generate a humanized rewrite using
SKILL.md's body as the system prompt, then have a judge model score the
rewrite against the skill's own numbered pattern list. The skill file
defaults to skills/humanizer/SKILL.md and is overridable with --skill-path.

Costs API tokens: 2 calls per fixture per run. Check before re-running.
"""

import argparse
import json
import os
from pathlib import Path

import anthropic
from pydantic import BaseModel

MODEL = os.environ.get("HUMANIZER_EVAL_MODEL", "claude-sonnet-5")
EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
FIXTURES_DIR = EVAL_DIR / "fixtures"
RESULTS_DIR = EVAL_DIR / "results" / "latest"
DEFAULT_SKILL_PATH = ROOT / "skills" / "humanizer" / "SKILL.md"


class PatternHit(BaseModel):
    pattern_number: int
    pattern_name: str
    evidence: str


class Verdict(BaseModel):
    patterns_found: list[PatternHit]
    meaning_preservation: int  # 1-5: core message intact
    coverage: int              # 1-5: rewrite covers everything the original covers
    naturalness: int           # 1-5: reads like a human wrote it
    notes: str


def passes(verdict: Verdict) -> bool:
    """Pass rule derived from the judge's fields, not asked of the judge."""
    return (not verdict.patterns_found
            and verdict.meaning_preservation >= 4
            and verdict.coverage >= 4)


JUDGE_INSTRUCTIONS = """\
You are grading a rewrite produced by a "humanizer" editing skill. The skill's
full instruction document is provided in <skill_document>; its numbered pattern
list is your rubric.

Grade the <rewrite> against the <original>:

- patterns_found: list EVERY numbered pattern from the skill document that is
  still present in the REWRITE. Quote the offending text verbatim as evidence.
  An empty list means the rewrite is clean. Judge the rewrite only - patterns
  in the original that were successfully removed do not count.
- meaning_preservation (1-5): 5 = every claim in the original survives with
  the same meaning; 1 = meaning substantially changed or invented.
- coverage (1-5): the skill requires the rewrite to cover everything the
  original covers (same number of paragraphs, no content silently dropped).
  5 = full coverage; 1 = large sections missing.
- naturalness (1-5): 5 = reads like an actual person wrote it, varied rhythm,
  no sterile "cleaned AI" flatness; 1 = obviously machine-flattened.
- notes: one short paragraph on the dominant failure mode, or "clean" if none.

Be strict. A borderline pattern counts as found.
"""


def load_skill_body(skill_path: Path) -> str:
    """Return skill content with the YAML frontmatter stripped."""
    text = skill_path.read_text()
    if text.startswith("---"):
        end = text.index("\n---", 3)
        return text[end + 4:].lstrip("\n")
    return text


def humanize(client: anthropic.Anthropic, skill_body: str, fixture_text: str) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=[{
            "type": "text",
            "text": skill_body,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{
            "role": "user",
            "content": f"Humanize this text:\n\n{fixture_text}",
        }],
    )
    if resp.stop_reason != "end_turn":
        raise RuntimeError(
            f"generation ended with stop_reason={resp.stop_reason!r}")
    return "".join(b.text for b in resp.content if b.type == "text")


def judge(client: anthropic.Anthropic, skill_body: str,
          original: str, rewrite: str) -> Verdict:
    resp = client.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=[{
            "type": "text",
            "text": (JUDGE_INSTRUCTIONS
                     + "\n<skill_document>\n" + skill_body
                     + "\n</skill_document>"),
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{
            "role": "user",
            "content": (f"<original>\n{original}\n</original>\n\n"
                        f"<rewrite>\n{rewrite}\n</rewrite>"),
        }],
        output_format=Verdict,
    )
    if resp.parsed_output is None:
        raise RuntimeError(
            "judge output failed schema validation "
            f"(stop_reason={resp.stop_reason!r}); likely truncation at "
            "max_tokens or a refusal")
    return resp.parsed_output


def run(fixture_filter: str | None, skill_path: Path) -> int:
    client = anthropic.Anthropic()
    skill_body = load_skill_body(skill_path)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    fixtures = sorted(FIXTURES_DIR.glob("*.md"))
    if fixture_filter:
        fixtures = [f for f in fixtures if fixture_filter in f.name]
    if not fixtures:
        raise SystemExit(f"no fixtures match {fixture_filter!r}")

    failures = 0
    for fixture in fixtures:
        original = fixture.read_text()
        rewrite = None
        out = RESULTS_DIR / f"{fixture.stem}.json"
        try:
            print(f"== {fixture.name}: generating rewrite...")
            rewrite = humanize(client, skill_body, original)
            print(f"== {fixture.name}: judging...")
            verdict = judge(client, skill_body, original, rewrite)
        except RuntimeError as exc:
            result = {
                "fixture": fixture.name,
                "model": MODEL,
                "skill_path": str(skill_path),
                "rewrite": rewrite,
                "verdict": None,
                "error": str(exc),
            }
            out.write_text(json.dumps(result, indent=2))
            print(f"   ERROR  {exc}")
            failures += 1
            continue

        passed = passes(verdict)
        result = {
            "fixture": fixture.name,
            "model": MODEL,
            "skill_path": str(skill_path),
            "rewrite": rewrite,
            "verdict": verdict.model_dump(),
            "passed": passed,
        }
        out.write_text(json.dumps(result, indent=2))

        status = "PASS" if passed else "FAIL"
        leaked = ", ".join(
            f"#{p.pattern_number}" for p in verdict.patterns_found) or "none"
        print(f"   {status}  leaked patterns: {leaked}  "
              f"meaning={verdict.meaning_preservation} "
              f"coverage={verdict.coverage} "
              f"naturalness={verdict.naturalness}")
        if not passed:
            failures += 1

    print(f"\n{len(fixtures) - failures}/{len(fixtures)} fixtures passed. "
          f"Results in {RESULTS_DIR}")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", help="substring filter on fixture filename")
    parser.add_argument("--skill-path", type=Path, default=DEFAULT_SKILL_PATH,
                        help="SKILL.md to evaluate (default: skills/humanizer/SKILL.md)")
    args = parser.parse_args()
    raise SystemExit(1 if run(args.fixture, args.skill_path) else 0)
