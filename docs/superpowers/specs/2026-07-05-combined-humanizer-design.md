# Combined Humanizer Design — two-skill suite with merged pattern catalog

Date: 2026-07-05
Status: approved in brainstorming; supersedes nothing — extends PLAN.md under the
"hybrid" decision (import competitor features now, judge eval validates before release).

## Goal

Evolve this fork of `blader/humanizer` (33 patterns, single SKILL.md, v2.8.2) into a
two-skill suite that adopts the best features of the two strongest comparable skills:

- `Aboudjem/humanizer-skill` — 43-pattern catalog, 5 voice profiles, 0–100 AI-tell
  score with detect→rewrite→re-score iteration.
- `harshaneel/humanize` — two-skill split (rewriter + forensic scorer), nine
  humanization levers, research grounding (50+ citations), honest limitations section.

## Explicit non-goals

- **No detector-bypass claims or features.** The product promise is "reads human to
  humans." The README states plainly that prompt-based rewriting cannot guarantee
  passing statistical AI detectors. harshaneel's "detector-scored best-of-N" and
  similar detector-gaming techniques are not imported.
- **No browser demo** (cut in scoping; separate web-app project if ever).
- **No baked-in voice default.** Neutral default preserves today's behavior
  (PLAN.md decision 3 constraint).

## Deliverable shape

```
skills/
  humanizer/SKILL.md    # rewriter: patterns + voices + modes + iterate loop
  ai-check/SKILL.md     # forensic scorer: 0–100 AI-tell score with evidence quotes
eval/                   # LLM-judge eval harness (PLAN.md decision 2)
docs/superpowers/specs/ # this spec
.claude-plugin/plugin.json  # two-skill manifest, forked identity, v3.0.0
README.md               # merged pattern table, research section, limitations, credits
```

Fork identity follows PLAN.md decision 1 (publish under own identity; final package
name and GitHub repo path remain open homework for write-plans). Root `SKILL.md`
moves to `skills/humanizer/SKILL.md`; install instructions update accordingly.

## Component 1: merged pattern catalog (in skills/humanizer/SKILL.md)

Process:

1. Build a mapping table: Aboudjem P1–P43 ↔ this fork's 33 patterns. Both derive
   from the Wikipedia "Signs of AI writing" lineage, so P1–P30 mostly overlap.
2. Overlapping patterns keep this fork's existing text, numbering, and examples —
   numbering of the current 33 never changes (README sync contract).
3. Genuinely new patterns (expected ~10–12, concentrated in Aboudjem P26, P33–P43:
   placeholder/mad-libs text, chatbot citation-markup leaks, AI-tool UTM parameters,
   sudden register shifts, paragraph-reshuffling immunity, "whether" paragraph
   closers, infomercial hooks, erratic inline bolding, treadmill effect / low
   information density, perfect/error alternation) are appended with new numbers.
4. Each adopted pattern is rewritten in this repo's house style with fresh
   before/after examples — no copied prose. Source credited in README (MIT allows
   reuse; we attribute anyway).
5. Final catalog expected ~43–45 patterns. Exact count fixed during implementation
   by the mapping table, not guessed in advance.

## Component 2: voice profiles (in skills/humanizer/SKILL.md)

Five opt-in profiles selected at invoke time: `neutral` (default — identical to
current behavior), `technical`, `casual`, `academic`, `executive`.

Constraint: voices are register modifiers only. They change tone/diction of the
rewrite; they never add, remove, or reweight patterns. A voice section in SKILL.md
defines each profile in a few lines (diction, sentence rhythm, formality bounds).

## Component 3: ai-check skill (skills/ai-check/SKILL.md)

- Outputs a 0–100 AI-tell density score plus a per-flag evidence report (every flag
  quotes the offending text span and names the pattern).
- Rubric derives mechanically from the unified pattern catalog — the humanizer
  catalog remains the single source of truth; ai-check references pattern numbers,
  never redefines them. Signal grouping (perplexity-ish word choice, burstiness,
  hedging, structure, specificity, transitions, punctuation, register, scaffolding)
  adapted from harshaneel's nine-signal taxonomy with attribution.
- Score bands documented (e.g., 0–20 reads human, 21–50 mixed, 51+ heavy AI tells)
  with an explicit disclaimer: this measures stylistic tell density, not any
  external detector's verdict, and is not evidence of authorship.

## Component 4: modes and iterate loop (in skills/humanizer/SKILL.md)

- `detect` mode: run the catalog, output the ai-check-style report, change nothing.
- `rewrite` mode (default): fix detected patterns, apply voice, preserve meaning
  and structure per existing skill rules (paragraph-count preservation etc.).
- Optional iterate: after rewrite, re-score internally; if above threshold, one
  more pass. Hard cap 2 passes to bound cost and prevent over-editing drift
  (over-correction is a known failure mode — see upstream issues #93/#146/#172).

## Component 5: research grounding and limitations (README.md)

- "How it works" section mapping the catalog to the nine levers / signal taxonomy.
- Citation list adapted from harshaneel's bibliography (with attribution), trimmed
  to sources actually relevant to the shipped features.
- "Known limitations" section, stated plainly: prompt-based rewriting has a
  ceiling; statistical detectors may still flag output; false positives on human
  text exist; the skill's goal is reader-perceived naturalness, not evasion.

## Component 6: eval gate (eval/, per PLAN.md)

- LLM-judge eval from PLAN.md decision 2 is built in the same milestone.
- Fixture corpus of AI-sounding before-texts (MIT-redistributable provenance —
  synthetic generation preferred; open question from PLAN.md resolved at
  implementation time).
- Judge rubric derives from the unified catalog and scores both tell-removal and
  meaning/coverage preservation.
- Release gate: merged catalog ships only if judge results show no regression
  versus the v2.8.2 baseline on the same corpus.

## Contract updates (same change set)

- README: pattern table regenerated, "N Patterns Detected" heading updated,
  version history entry explaining the merge and crediting sources.
- Version triple-bump to 3.0.0 (SKILL.md frontmatter, README history,
  plugin.json) — major because packaging splits into two skills and identity forks.
- AGENTS.md and CLAUDE.md: amend "no build step, no tests, no code to run" wording
  to describe the eval harness (PLAN.md doc-patch requirement).
- LICENSE/credits: MIT attributions for blader/humanizer (base),
  Aboudjem/humanizer-skill (adopted patterns, voices, score-loop concept),
  harshaneel/humanize (two-skill split, signal taxonomy, citations, limitations
  framing).

## Testing

- Judge eval run on fixture corpus is the primary regression check (gate above).
- Manual spot checks: each newly adopted pattern gets its before/after example run
  through the skill once to confirm detection and fix.
- ai-check sanity: score a known-human text and a known-AI text; human text must
  score materially lower (guards the #2-style false-positive complaint).

## Open items carried to write-plans

- Fork package name and GitHub repo path (PLAN.md homework).
- Judge model choice and pinning (PLAN.md homework).
- Exact final pattern count (fixed by the mapping table during implementation).
