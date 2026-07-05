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
