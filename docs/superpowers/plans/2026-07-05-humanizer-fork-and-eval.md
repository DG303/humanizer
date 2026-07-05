# Humanizer Fork + LLM-Judge Eval Implementation Plan

> **STATUS (2026-07-05): PARTIALLY EXECUTED, THEN SUPERSEDED.** Tasks 1–5 are complete
> (fork live at DG303/humanizer, metadata rebranded, fixture corpus, judge runner with
> review fixes — through commit `cb4bd49`). Tasks 6–9 are superseded by
> `2026-07-05-combined-humanizer-suite.md`, which owns the version bump (its Task 12),
> the eval run (its Task 13, user-confirmed), and the PR. The 33-pattern baseline eval
> was intentionally skipped; to capture it later, check out `cb4bd49` and run
> `eval/run_eval.py --skill-path SKILL.md` from that tree. Do not execute Tasks 6–9 below.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hard-fork blader/humanizer as DG303/humanizer, add an LLM-judge-only eval harness, and run one eval-driven tightening pass on SKILL.md.

**Architecture:** The repo stays a Markdown-first skill; SKILL.md remains the single source of truth. A new `eval/` directory holds a Python judge runner: for each fixture (AI-sloppy before-text), one API call generates a rewrite using SKILL.md's body as the system prompt, and a second call has a judge model score the rewrite against SKILL.md's own numbered pattern list plus meaning/coverage criteria. No deterministic lint layer — the judge reads SKILL.md directly, so pattern changes never require syncing a detector list.

**Tech Stack:** Python 3.11+, `anthropic` SDK (`messages.parse` with Pydantic structured output), `pytest`. Model pinned to `claude-sonnet-5` (env-overridable via `HUMANIZER_EVAL_MODEL`). GitHub via `gh` CLI (already authed as DG303).

**Cost note:** Each full eval run makes 2 API calls per fixture (3 fixtures = 6 calls, roughly 10–20K tokens total on claude-sonnet-5). Per user convention, do not re-run the eval without checking first.

---

### Task 1: Re-point the repo at DG303/humanizer

**Files:** none (git/GitHub state only)

- [ ] **Step 1: Rename the upstream remote**

Run: `git remote rename origin upstream`
Expected: no output. Verify with `git remote -v` → both lines say `upstream  https://github.com/blader/humanizer.git`.

- [ ] **Step 2: Create the fork repo and push the current main as the baseline**

Run:
```bash
gh repo create DG303/humanizer --public --description "Remove signs of AI-generated writing from text. Fork of blader/humanizer with an LLM-judge eval harness." 
git remote add origin git@github.com:DG303/humanizer.git
git push -u origin main
```
Expected: `gh repo create` prints the new repo URL; push succeeds. This baseline push of the unmodified upstream state is the fork snapshot — all changes below go through a feature branch and PR per the user's git workflow.

- [ ] **Step 3: Create the feature branch**

Run: `git checkout -b feat/fork-and-eval`
Expected: `Switched to a new branch 'feat/fork-and-eval'`.

---

### Task 2: Rebrand package metadata and install docs

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `README.md` (install section, provenance note)
- Modify: `LICENSE`

- [ ] **Step 1: Update plugin.json author/homepage/repository**

In `.claude-plugin/plugin.json`, replace:
```json
  "author": {
    "name": "blader",
    "url": "https://github.com/blader"
  },
  "homepage": "https://github.com/blader/humanizer",
  "repository": "https://github.com/blader/humanizer",
```
with:
```json
  "author": {
    "name": "DG303",
    "url": "https://github.com/DG303"
  },
  "homepage": "https://github.com/DG303/humanizer",
  "repository": "https://github.com/DG303/humanizer",
```
Leave `"version": "2.8.2"` alone — the version bump happens once, in Task 7.

- [ ] **Step 2: Update marketplace.json owner**

In `.claude-plugin/marketplace.json`, replace:
```json
  "owner": {
    "name": "blader",
    "url": "https://github.com/blader"
  },
```
with:
```json
  "owner": {
    "name": "DG303",
    "url": "https://github.com/DG303"
  },
```

- [ ] **Step 3: Update README install commands and add provenance**

In `README.md`:
1. Replace every `blader/humanizer` with `DG303/humanizer` (occurs in the `npx skills add` commands, the `--agent '*'` example, the plugin marketplace command, and the `git clone` URL).
2. `npx skills update humanizer` stays — after installing from `DG303/humanizer` it tracks this fork, not upstream.
3. After the first paragraph (ends "...supports skill-style instructions."), add:

```markdown
This is a fork of [blader/humanizer](https://github.com/blader/humanizer) that adds an LLM-judge eval harness and eval-driven prompt improvements.
```

- [ ] **Step 4: Add fork copyright to LICENSE**

Read `LICENSE` first. MIT requires retaining the original copyright notice. Directly below the existing `Copyright (c) ...` line, add:
```
Copyright (c) 2026 DG303
```
Change nothing else in the file.

- [ ] **Step 5: Commit**

```bash
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json README.md LICENSE
git commit -m "Rebrand fork as DG303/humanizer"
```

---

### Task 3: Eval fixtures

**Files:**
- Create: `eval/fixtures/travel-blog.md`
- Create: `eval/fixtures/product-launch.md`
- Create: `eval/fixtures/linkedin-post.md`

Each fixture is a deliberately AI-sloppy before-text seeded with known patterns from SKILL.md, so the judge has real material to catch if the skill's rewrite leaks them.

- [ ] **Step 1: Write `eval/fixtures/travel-blog.md`**

Seeds: promotional language (#4), significance inflation (#1), em dashes (#14), negative parallelism (#9), rule of three (#10), emoji (#18), generic conclusion (#25).

```markdown
Nestled along the sun-drenched coast of the Adriatic, Dubrovnik stands as a living testament to centuries of maritime history. From the moment you step through the Pile Gate, you know you're somewhere truly special.

The city walls aren't just fortifications — they're a journey through time itself. Walking the full circuit offers breathtaking, panoramic views that showcase the city's stunning terracotta rooftops, its glittering harbor, and its timeless charm.

No visit would be complete without exploring the Stradun, the marble-paved main street that serves as the beating heart of the old town. And the food? Simply divine. Fresh seafood, local wines, and unforgettable sunsets combine to create memories that will last a lifetime.

Whether you're a history buff, a foodie, or simply a curious traveler, Dubrovnik promises something for everyone. The future of this remarkable destination looks brighter than ever. ✨
```

- [ ] **Step 2: Write `eval/fixtures/product-launch.md`**

Seeds: signposting (#28), boldface overuse (#15), inline-header lists (#16), AI vocabulary (#7), copula avoidance (#8), hyphenated word pairs (#26), chatbot closer (#20).

```markdown
Let's dive into what makes SyncFlow 2.0 a game-changer for modern teams.

**Seamless Integration:** SyncFlow boasts native connections to over 40 best-in-class tools, ensuring your cross-functional, data-driven workflows remain frictionless.

**Real-Time Collaboration:** The platform features a cutting-edge sync engine that serves as the backbone of your team's productivity, delivering robust performance at scale.

**Enterprise-Grade Security:** Additionally, SyncFlow leverages industry-leading encryption to safeguard your mission-critical data across the entire landscape of your organization.

SyncFlow 2.0 isn't just an upgrade — it's a fundamental reimagining of how teams work together. We hope this overview helps! Let us know if you'd like a deeper dive into any of these capabilities.
```

- [ ] **Step 3: Write `eval/fixtures/linkedin-post.md`**

Seeds: conversational rhetorical opener (#33), manufactured punchlines / staccato drama (#31), aphorism formula (#32), tailing negation (#9), vague attribution (#5), rule of three (#10).

```markdown
Honestly? The best career advice I ever got wasn't about skills at all.

Three years ago, a mentor told me something that changed everything. Not my resume. Not my network. My mindset.

Experts agree that consistency beats intensity every single time. Showing up daily — even imperfectly — compounds into results that sporadic brilliance never can. No shortcuts. No hacks. No overnight success.

Discipline is the language of achievement. It speaks louder than talent, louder than luck, louder than connections.

So start small, stay consistent, and trust the process. Your future self will thank you.
```

- [ ] **Step 4: Commit**

```bash
git add eval/fixtures/
git commit -m "Add eval fixture corpus of AI-sloppy before-texts"
```

---

### Task 4: Eval runner — failing tests first

**Files:**
- Create: `eval/requirements.txt`
- Create: `eval/test_run_eval.py`
- Test: `eval/test_run_eval.py`

- [ ] **Step 1: Write `eval/requirements.txt`**

```
anthropic>=0.92.0
pytest>=8.0
```

- [ ] **Step 2: Set up the venv and install deps**

```bash
python3 -m venv eval/.venv
eval/.venv/bin/pip install -r eval/requirements.txt
```
Expected: install succeeds. Add `eval/.venv/` and `eval/results/latest/` to a new `.gitignore` at repo root:

```
eval/.venv/
eval/results/latest/
__pycache__/
PLAN.md
```

- [ ] **Step 3: Write the failing tests**

`eval/test_run_eval.py`:

```python
from pathlib import Path

import run_eval


def test_load_skill_body_strips_frontmatter():
    body = run_eval.load_skill_body()
    assert body.startswith("# Humanizer")
    assert "allowed-tools" not in body.split("\n\n")[0]


def test_skill_body_contains_pattern_rubric():
    body = run_eval.load_skill_body()
    assert "Em" in body or "em dash" in body.lower()


def test_verdict_schema_accepts_judge_shape():
    verdict = run_eval.Verdict.model_validate({
        "patterns_found": [
            {"pattern_number": 14, "pattern_name": "Em/en dashes",
             "evidence": "fortifications — they're"},
        ],
        "meaning_preservation": 4,
        "coverage": 5,
        "naturalness": 3,
        "overall_pass": False,
        "notes": "One em dash survived the rewrite.",
    })
    assert verdict.patterns_found[0].pattern_number == 14
    assert verdict.overall_pass is False


def test_fixtures_exist_and_nonempty():
    fixtures = sorted((Path(__file__).parent / "fixtures").glob("*.md"))
    assert len(fixtures) >= 3
    for f in fixtures:
        assert len(f.read_text().strip()) > 200, f.name
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `cd eval && .venv/bin/python -m pytest test_run_eval.py -v`
Expected: FAIL/ERROR with `ModuleNotFoundError: No module named 'run_eval'`.

---

### Task 5: Eval runner — implementation

**Files:**
- Create: `eval/run_eval.py`
- Test: `eval/test_run_eval.py`

- [ ] **Step 1: Write `eval/run_eval.py`**

```python
#!/usr/bin/env python3
"""LLM-judge eval for the humanizer skill.

For each fixture in eval/fixtures/, generate a humanized rewrite using
SKILL.md's body as the system prompt, then have a judge model score the
rewrite against the skill's own numbered pattern list.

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


class PatternHit(BaseModel):
    pattern_number: int
    pattern_name: str
    evidence: str


class Verdict(BaseModel):
    patterns_found: list[PatternHit]
    meaning_preservation: int  # 1-5: core message intact
    coverage: int              # 1-5: rewrite covers everything the original covers
    naturalness: int           # 1-5: reads like a human wrote it
    overall_pass: bool
    notes: str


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
- overall_pass: true only if patterns_found is empty AND
  meaning_preservation >= 4 AND coverage >= 4.
- notes: one short paragraph on the dominant failure mode, or "clean" if none.

Be strict. A borderline pattern counts as found.
"""


def load_skill_body() -> str:
    """Return SKILL.md content with the YAML frontmatter stripped."""
    text = (ROOT / "SKILL.md").read_text()
    if text.startswith("---"):
        end = text.index("\n---", 3)
        return text[end + 4:].lstrip("\n")
    return text


def humanize(client: anthropic.Anthropic, skill_body: str, fixture_text: str) -> str:
    resp = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=skill_body,
        messages=[{
            "role": "user",
            "content": f"Humanize this text:\n\n{fixture_text}",
        }],
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def judge(client: anthropic.Anthropic, skill_body: str,
          original: str, rewrite: str) -> Verdict:
    resp = client.messages.parse(
        model=MODEL,
        max_tokens=8000,
        system=(JUDGE_INSTRUCTIONS
                + "\n<skill_document>\n" + skill_body + "\n</skill_document>"),
        messages=[{
            "role": "user",
            "content": (f"<original>\n{original}\n</original>\n\n"
                        f"<rewrite>\n{rewrite}\n</rewrite>"),
        }],
        output_format=Verdict,
    )
    return resp.parsed_output


def run(fixture_filter: str | None) -> int:
    client = anthropic.Anthropic()
    skill_body = load_skill_body()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    fixtures = sorted(FIXTURES_DIR.glob("*.md"))
    if fixture_filter:
        fixtures = [f for f in fixtures if fixture_filter in f.name]
    if not fixtures:
        raise SystemExit(f"no fixtures match {fixture_filter!r}")

    failures = 0
    for fixture in fixtures:
        original = fixture.read_text()
        print(f"== {fixture.name}: generating rewrite...")
        rewrite = humanize(client, skill_body, original)
        print(f"== {fixture.name}: judging...")
        verdict = judge(client, skill_body, original, rewrite)

        result = {
            "fixture": fixture.name,
            "model": MODEL,
            "rewrite": rewrite,
            "verdict": verdict.model_dump(),
        }
        out = RESULTS_DIR / f"{fixture.stem}.json"
        out.write_text(json.dumps(result, indent=2))

        status = "PASS" if verdict.overall_pass else "FAIL"
        leaked = ", ".join(
            f"#{p.pattern_number}" for p in verdict.patterns_found) or "none"
        print(f"   {status}  leaked patterns: {leaked}  "
              f"meaning={verdict.meaning_preservation} "
              f"coverage={verdict.coverage} "
              f"naturalness={verdict.naturalness}")
        if not verdict.overall_pass:
            failures += 1

    print(f"\n{len(fixtures) - failures}/{len(fixtures)} fixtures passed. "
          f"Results in {RESULTS_DIR}")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", help="substring filter on fixture filename")
    args = parser.parse_args()
    raise SystemExit(1 if run(args.fixture) else 0)
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `cd eval && .venv/bin/python -m pytest test_run_eval.py -v`
Expected: 4 passed. (Tests import the module but make no API calls.)

- [ ] **Step 3: Commit**

```bash
git add .gitignore eval/requirements.txt eval/test_run_eval.py eval/run_eval.py
git commit -m "Add LLM-judge eval runner for the humanizer skill"
```

---

### Task 6: Baseline eval run

**Files:**
- Create: `eval/results/baseline/*.json` (copied from the run)

- [ ] **Step 1: Verify credentials**

Run: `ant auth status 2>/dev/null || echo "ANTHROPIC_API_KEY set: ${ANTHROPIC_API_KEY:+yes}"`
Expected: an active credential source. If neither, stop and ask the user to authenticate (`! ant auth login` or export the key).

- [ ] **Step 2: Run the baseline eval (costs API tokens — this is the sanctioned first run)**

Run: `cd eval && .venv/bin/python run_eval.py`
Expected: per-fixture PASS/FAIL lines and a summary. Any outcome is a valid baseline — failures here are the signal Task 8 consumes.

- [ ] **Step 3: Freeze the baseline**

```bash
mkdir -p eval/results/baseline
cp eval/results/latest/*.json eval/results/baseline/
git add eval/results/baseline/
git commit -m "Record baseline eval results"
```

---

### Task 7: Docs patch + single version bump to 3.0.0

**Files:**
- Modify: `AGENTS.md`
- Modify: `CLAUDE.md`
- Modify: `README.md`
- Modify: `SKILL.md` (frontmatter version only)
- Modify: `.claude-plugin/plugin.json` (version only)

- [ ] **Step 1: Fix the "no code" claims**

In `AGENTS.md`, replace:
```
A portable agent skill implemented entirely as Markdown. The runtime artifact is `SKILL.md`: the agent reads its YAML frontmatter (metadata + allowed tools) followed by the editor prompt. There is no build step and no code to run, and the repo should avoid wording that limits support to one or two harnesses.
```
with:
```
A portable agent skill implemented as Markdown. The runtime artifact is `SKILL.md`: the agent reads its YAML frontmatter (metadata + allowed tools) followed by the editor prompt. There is no build step; the only code is the optional LLM-judge eval harness under `eval/` (`python eval/run_eval.py`, costs API tokens per run). The repo should avoid wording that limits support to one or two harnesses.
```

In `CLAUDE.md`, replace:
```
A portable agent skill implemented entirely as Markdown. There is no build step, no tests, no linting, and no code to run.
```
with:
```
A portable agent skill implemented as Markdown. There is no build step or linting. The only code is the LLM-judge eval harness under `eval/`: `pytest eval/` runs its unit tests (no API calls); `python eval/run_eval.py` runs the full judge eval and costs API tokens per run — check with the user before re-running it.
```
(Keep the rest of both sentences/paragraphs intact.)

- [ ] **Step 2: Document the eval in both agent docs**

Add to the "Key files" list in both `AGENTS.md` and `CLAUDE.md`:
```markdown
- `eval/` — LLM-judge eval harness. `eval/fixtures/*.md` are AI-sloppy before-texts; `eval/run_eval.py` generates rewrites using SKILL.md as the system prompt and judges them against SKILL.md's own pattern list. The judge reads SKILL.md directly, so pattern changes never require updating a separate detector list. Baselines live in `eval/results/baseline/`.
```

- [ ] **Step 3: Add eval section to README**

In `README.md`, after the "Overview" section, add:

````markdown
## Eval

The fork ships an LLM-judge eval harness under `eval/`. Each fixture in
`eval/fixtures/` is a deliberately AI-sounding text; the runner has the skill
rewrite it, then a judge model scores the rewrite against SKILL.md's own
pattern list plus meaning-preservation and coverage criteria.

```bash
pip install -r eval/requirements.txt
python eval/run_eval.py            # full run (costs API tokens)
python eval/run_eval.py --fixture travel   # one fixture
pytest eval/                        # unit tests, no API calls
```

Set `HUMANIZER_EVAL_MODEL` to override the pinned judge model
(`claude-sonnet-5`).
````

- [ ] **Step 4: Bump the version everywhere at once**

1. `SKILL.md` frontmatter: `version: 2.8.2` → `version: 3.0.0`
2. `.claude-plugin/plugin.json`: `"version": "2.8.2"` → `"version": "3.0.0"`
3. `README.md` Version History, add at the top:
```markdown
- **3.0.0** - Hard fork as DG303/humanizer. Added an LLM-judge eval harness (`eval/`): fixture corpus, judge runner scoring rewrites against SKILL.md's pattern list plus meaning/coverage criteria, and committed baselines. No change to the 33 patterns in this release.
```

- [ ] **Step 5: Commit**

```bash
git add AGENTS.md CLAUDE.md README.md SKILL.md .claude-plugin/plugin.json
git commit -m "Document eval harness and bump fork to 3.0.0"
```

---

### Task 8: Eval-driven tightening pass (one iteration)

**Files:**
- Modify: `SKILL.md` (prompt body — exact edit depends on baseline results)
- Modify: `README.md` (version history note if a fix lands)

This task is data-dependent: the edit is chosen from the baseline, not prescribed here. The procedure is fixed:

- [ ] **Step 1: Identify the dominant leak**

Read every `eval/results/baseline/*.json`. Rank leaked patterns by how many fixtures they appear in (`verdict.patterns_found[].pattern_number`), and note any fixture with `meaning_preservation < 4` or `coverage < 4`. The dominant leak is the pattern (or meaning/coverage failure) hitting the most fixtures. If the baseline is fully clean (all `overall_pass: true`), skip to Step 5 and record that in the version history instead.

- [ ] **Step 2: Patch SKILL.md for that leak**

Edit the relevant pattern's section in `SKILL.md` (below the frontmatter — it's an instruction document, edit it like careful prose, not code). Typical shapes: strengthen the pattern's instruction with a "hard cut" phrasing, add a before/after example matching the observed leak, or reinforce the coverage rule in "Your Task". Keep the numbered list stable — do not renumber.

- [ ] **Step 3: Re-run the eval and compare (costs API tokens)**

Run: `cd eval && .venv/bin/python run_eval.py`
Compare `eval/results/latest/*.json` against `eval/results/baseline/`: the targeted pattern should disappear from `patterns_found` on the affected fixtures without lowering meaning/coverage/naturalness elsewhere. If it regressed, revert the SKILL.md edit (`git checkout SKILL.md`) and try a different phrasing (one retry; if still regressing, keep the baseline prompt and record the negative result).

- [ ] **Step 4: Record the fix per the maintenance contract**

If the edit landed, append to the `3.0.0` version history entry in `README.md`:
```markdown
 Includes one eval-driven prompt fix: [one sentence naming the pattern and what was strengthened, citing that the baseline eval flagged it].
```

- [ ] **Step 5: Commit**

```bash
git add SKILL.md README.md eval/results/baseline/
git commit -m "Tighten SKILL.md prompt based on baseline eval results"
```
(If the baseline was clean and no edit was made, commit only the README note: `git commit -m "Record clean baseline eval result" README.md`.)

---

### Task 9: Cleanup and PR

**Files:**
- Delete: `PLAN.md`

- [ ] **Step 1: Remove the grill working doc**

Run: `git rm --cached PLAN.md 2>/dev/null; rm PLAN.md`
(It was never committed and is gitignored since Task 4, so plain `rm PLAN.md` is expected to suffice.)

- [ ] **Step 2: Run the full local check one last time**

Run: `cd eval && .venv/bin/python -m pytest test_run_eval.py -v`
Expected: 4 passed.

- [ ] **Step 3: Push and open the PR**

Use the `pr-description` skill to write the body, then:
```bash
git push -u origin feat/fork-and-eval
gh pr create --repo DG303/humanizer --base main --title "Fork rebrand, LLM-judge eval harness, and first tightening pass"
```
Expected: PR URL printed. Do not merge without the user's go-ahead.
