import json
import re
from pathlib import Path

import pydantic
import pytest

import run_eval


def test_load_skill_body_strips_frontmatter():
    body = run_eval.load_skill_body(run_eval.DEFAULT_SKILL_PATH)
    assert body.startswith("# Humanizer")
    assert "allowed-tools" not in body.split("\n\n")[0]


def test_default_skill_path_is_two_skill_layout():
    assert run_eval.DEFAULT_SKILL_PATH == run_eval.ROOT / "skills" / "humanizer" / "SKILL.md"
    assert run_eval.DEFAULT_SKILL_PATH.exists()


def test_skill_body_contains_pattern_rubric():
    body = run_eval.load_skill_body(run_eval.DEFAULT_SKILL_PATH)
    assert len(re.findall(r"^### \d+\.", body, re.M)) >= 20


def test_verdict_schema_accepts_judge_shape():
    verdict = run_eval.Verdict.model_validate({
        "patterns_found": [
            {"pattern_number": 14, "pattern_name": "Em/en dashes",
             "evidence": "fortifications — they're"},
        ],
        "meaning_preservation": 4,
        "coverage": 5,
        "naturalness": 3,
        "notes": "One em dash survived the rewrite.",
    })
    assert verdict.patterns_found[0].pattern_number == 14


def test_verdict_schema_rejects_missing_notes():
    with pytest.raises(pydantic.ValidationError):
        run_eval.Verdict.model_validate({
            "patterns_found": [],
            "meaning_preservation": 5,
            "coverage": 5,
            "naturalness": 5,
        })


def test_passes_derivation():
    hit = run_eval.PatternHit(
        pattern_number=14, pattern_name="Em/en dashes", evidence="x — y")

    def verdict(patterns, meaning, coverage):
        return run_eval.Verdict(
            patterns_found=patterns,
            meaning_preservation=meaning,
            coverage=coverage,
            naturalness=5,
            notes="test",
        )

    assert run_eval.passes(verdict([hit], 5, 5)) is False
    assert run_eval.passes(verdict([], 3, 5)) is False
    assert run_eval.passes(verdict([], 5, 3)) is False
    assert run_eval.passes(verdict([], 4, 4)) is True


def test_run_records_skill_path_in_results(tmp_path, monkeypatch):
    clean = run_eval.Verdict(
        patterns_found=[], meaning_preservation=5, coverage=5,
        naturalness=5, notes="clean")
    monkeypatch.setattr(run_eval.anthropic, "Anthropic", lambda: object())
    monkeypatch.setattr(run_eval, "humanize", lambda *a, **k: "rewrite text")
    monkeypatch.setattr(run_eval, "judge", lambda *a, **k: clean)
    monkeypatch.setattr(run_eval, "RESULTS_DIR", tmp_path)

    fixture = sorted(run_eval.FIXTURES_DIR.glob("*.md"))[0]
    failures = run_eval.run(fixture.stem, run_eval.DEFAULT_SKILL_PATH)

    assert failures == 0
    result = json.loads((tmp_path / f"{fixture.stem}.json").read_text())
    assert result["skill_path"] == str(run_eval.DEFAULT_SKILL_PATH)


def test_fixtures_exist_and_nonempty():
    fixtures = sorted((Path(__file__).parent / "fixtures").glob("*.md"))
    assert len(fixtures) >= 3
    for f in fixtures:
        assert len(f.read_text().strip()) > 200, f.name
