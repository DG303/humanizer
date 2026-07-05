---
name: ai-check
version: 3.0.0
description: |
  Score text 0-100 for AI-writing tell density with quoted evidence for every
  flag. Use when the user asks "does this read as AI?", wants a score or
  forensic report, or wants to check text without rewriting it. Read-only:
  never modifies the text. The rubric is the numbered pattern catalog in the
  companion humanizer skill (in this repo: skills/humanizer/SKILL.md), which
  is the single source of truth for what counts as a tell.
license: MIT
compatibility: any-agent
allowed-tools:
  - Read
  - Grep
  - Glob
---

# AI-Check

Score the provided text for AI-writing tells. Never rewrite, never edit. Output a report only.

## What this is and is not

This measures stylistic tell density against the humanizer pattern catalog. It is NOT an AI detector: it does not predict what GPTZero, Turnitin, or any statistical classifier will say, and a score (high or low) is not evidence of authorship. Human writers trigger these patterns too, especially in corporate and academic registers. Say this plainly in every report.

## Procedure

1. Read the numbered pattern catalog in the humanizer skill (the humanizer skill installed alongside this one — in this repo at `skills/humanizer/SKILL.md` — patterns 1-42). If unavailable in this installation, state so and stop.
2. Scan the text once per pattern group. Record every hit: pattern number, pattern name, verbatim quoted evidence (the shortest span that shows the tell). Honor the humanizer catalog's DETECTION GUIDANCE section, including its "What NOT to flag" list.
3. Weigh hits:
   - Artifact patterns (34, 35, 36): 15 points each. These are near-definitive tool artifacts.
   - Structural patterns (37-40): 5 points each.
   - Word/phrase and rhetorical patterns (1-13, 20-33, 41, 42): 4 points each.
   - Formatting patterns (14-19): 3 points each.
   Count each pattern once per text, regardless of hit count; note the hit count in the evidence line instead.
4. Normalize: for texts under 150 words, halve the weight of any pattern with a single hit (short texts lack room for counter-evidence). Exception: never halve artifact patterns (34-36).
5. Score = min(100, sum of weighted points). Round to the nearest integer. If any artifact pattern (34-36) fired, report at least the "mixed signals" band regardless of numeric score — a tool artifact is near-definitive evidence on its own.

## Report format

    AI-tell score: NN/100 (band)

    Flags (N):
    #7  AI vocabulary        - "delve into the intricacies" (3 hits)
    #14 Em dashes            - "the result — a faster pipeline" (1 hit)
    #34 Placeholder text     - "[Company Name]" (1 hit)

    Band guide: 0-19 reads human · 20-49 mixed signals · 50+ heavy tell density · any artifact hit ⇒ at least mixed signals

    Caveat: this measures style-pattern density, not authorship. It does not
    predict external AI-detector results.

If the user asks "which parts", quote each flagged span with enough surrounding text to locate it. If they then ask to fix it, hand off to the humanizer skill; do not edit here.

## Signal grouping (for the narrative summary)

When summarizing, group findings by signal family (taxonomy credit: harshaneel/humanize, MIT): word choice (7, 8, 22-25), rhetorical scaffolding (1-6, 9-13, 20, 21, 26-33, 41, 42), formatting fingerprints (14-19, 34-36), and structure/rhythm (37-40). One sentence per family that has hits.
