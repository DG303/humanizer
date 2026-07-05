# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A portable agent skill implemented entirely as Markdown. There is no build step for the skills themselves. The only code is the LLM-judge eval harness under `eval/` (pytest for its unit tests; `run_eval.py` costs API tokens — check before running). The runtime artifact is `SKILL.md`: YAML frontmatter (metadata + allowed tools) followed by the editor prompt that removes AI-writing patterns from text. `AGENTS.md` contains the same maintenance rules for other agent harnesses — keep the two consistent if the rules change.

## Key files

- `skills/humanizer/SKILL.md` — the skill itself and the **source of truth**. Frontmatter (`name`, `version`, `description`, `compatibility`, `allowed-tools`) followed by the canonical numbered pattern list (currently 42) with before/after examples.
- `skills/ai-check/SKILL.md` — companion scorer that scores AI-tell density without editing; its rubric derives from the humanizer catalog, which remains the single source of truth.
- `README.md` — for humans: installation, usage, a summary table of the same patterns, and the version history.
- `.claude-plugin/plugin.json` — Claude Code plugin manifest (carries the package `version`).
- `.claude-plugin/marketplace.json` — single-repo marketplace entry; intentionally has no version field so `plugin.json` stays the version source of truth.

## The maintenance contract

`SKILL.md` and `README.md` must stay in sync. Any behavior or content change must respect these rules:

- **Patterns:** the skill defines 42 numbered patterns. Adding, removing, or renumbering any requires updating, in the same change: the README pattern table, its "N Patterns Detected" heading, and every cross-reference. Keep numbering stable unless deliberately renumbering.
- **Version:** bump together — `version:` in `SKILL.md` frontmatter, the "Version History" section in `README.md`, and `version` in `.claude-plugin/plugin.json`.
- **Harness neutrality:** keep install and usage language harness-neutral. Claude Code, OpenCode, Codex, etc. are examples, not limits. Don't add wording that scopes the skill to one harness.
- **Non-obvious fixes:** if a prompt change handles a tricky failure mode (repeated mis-edit, tone shift), note what was fixed and why in the README version history.

## Editing SKILL.md

- Preserve valid YAML frontmatter formatting and indentation.
- The prompt below the frontmatter is the product. Edit it like a careful instruction document, not code. The numbered pattern list with before/after examples is the canonical definition of the skill's behavior.
