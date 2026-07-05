# Combined Humanizer Suite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn this fork into a two-skill suite — `humanizer` (rewriter with 42-pattern catalog, voice profiles, modes/iterate loop) and `ai-check` (0–100 evidence-quoting scorer) — gated by the existing LLM-judge eval.

**Architecture:** Markdown-only skills under `skills/`; the humanizer pattern catalog stays the single source of truth and `ai-check` references its pattern numbers. The Python eval harness (`eval/run_eval.py`) is the only code; it gains a `--skill-path` flag so old and new skill versions can be compared on the same fixtures.

**Tech Stack:** Markdown skills, Python 3.14 + anthropic + pydantic (eval only), pytest for eval unit tests.

**Spec:** `docs/superpowers/specs/2026-07-05-combined-humanizer-design.md`

**House rules that bind every task:**
- Pattern sections in SKILL.md use exactly this shape: `### N. Title`, `**Words/Phrases to watch:**`, `**Problem:**`, `**Before:**` blockquote, `**After:**` blockquote.
- Existing patterns 1–33 keep their numbers and text (except the four trigger extensions in Task 6).
- README pattern table, its "N Patterns Detected" heading, and SKILL.md must change in the same commit whenever the catalog changes.
- Version stays 2.8.2 until Task 12 bumps everything to 3.0.0 at once.
- Never commit on `main`; work stays on `feat/combined-humanizer-skill`.
- The eval costs API tokens (2 calls per fixture per run). Task 13 requires explicit user confirmation before running.

---

## Pattern disposition table (reference for Tasks 3–6)

Mapping of Aboudjem/humanizer-skill P1–P43 against this fork's catalog. "Skip" = already covered, no change. "Extend" = add triggers to an existing pattern (Task 6). "Adopt" = new numbered pattern (Tasks 3–5), rewritten in house style with fresh examples.

| Aboudjem | Disposition | Fork pattern |
|---|---|---|
| P1 significance inflation | Skip | #1 |
| P2 notability name-dropping | Skip | #2 |
| P3 -ing phrases | Skip | #3 |
| P4 promotional language | Skip | #4 |
| P5 vague attributions | Skip | #5 |
| P6 challenges sections | Skip | #6 |
| P7 AI vocabulary | Skip | #7 |
| P8 copula avoidance | Skip | #8 |
| P9 negative parallelisms | Skip | #9 |
| P10 rule of three | Skip | #10 |
| P11 synonym cycling | Skip | #11 |
| P12 false ranges | Skip | #12 |
| P13 em dash ban | Skip | #14 |
| P14 boldface overuse | Skip | #15 |
| P15 structured list syndrome | Skip | #16 |
| P16 title case headings | Skip | #17 |
| P17 curly quotes | Skip | #19 |
| P18 formal register overuse | Extend | #23 |
| P19 chatbot artifacts | Skip | #20 |
| P20 knowledge-cutoff disclaimers | Skip | #21 |
| P21 sycophancy | Skip | #22 |
| P22 filler phrases | Skip | #23 |
| P23 excessive hedging | Skip | #24 |
| P24 generic positive conclusions | Skip | #25 |
| P25 hallucination markers | Skip (fact-checking is out of scope for a style skill; ai-check notes it as a caveat only) | — |
| P26 perfect/error alternation | Adopt (folded into #37) | #37 |
| P27 question-format headings | Adopt | #38 |
| P28 markdown bleeding | Extend | #15 |
| P29 comprehensive-overview opening | Skip | #28 |
| P30 uniform sentence length | Adopt | #39 |
| P31 noun-phrase cycling | Extend | #11 |
| P32 collaborative leaking | Skip | #20 |
| P33 placeholder text | Adopt | #34 |
| P34 citation markup leaking | Adopt | #35 |
| P35 UTM parameters | Adopt | #36 |
| P36 sudden register shift | Adopt | #37 |
| P37 overattribution | Skip | #2 |
| P38 paragraph-reshuffling immunity | Adopt | #40 |
| P39 "whether" closers | Adopt | #41 |
| P40 symbolic gloss | Extend | #1 |
| P41 infomercial hooks | Skip | #31 |
| P42 erratic inline bolding | Extend | #15 |
| P43 treadmill effect | Adopt | #42 |

Final catalog: **42 patterns** (33 existing + 9 adopted). From harshaneel/humanize we adopt the two-skill split, the signal taxonomy for ai-check's report grouping, and the limitations framing — no pattern text.

---

### Task 1: Restructure to skills/ layout

**Files:**
- Move: `SKILL.md` → `skills/humanizer/SKILL.md`
- Modify: `eval/run_eval.py` (skill path constant + `--skill-path` flag)
- Modify: `eval/test_run_eval.py`
- Modify: `README.md` (install commands referencing SKILL.md path)

- [ ] **Step 1: Update eval tests to expect the new path and flag**

In `eval/test_run_eval.py`, replace `test_load_skill_body_strips_frontmatter` and add a path test:

```python
def test_load_skill_body_strips_frontmatter():
    body = run_eval.load_skill_body(run_eval.DEFAULT_SKILL_PATH)
    assert body.startswith("# Humanizer")
    assert "allowed-tools" not in body.split("\n\n")[0]


def test_default_skill_path_is_two_skill_layout():
    assert run_eval.DEFAULT_SKILL_PATH == run_eval.ROOT / "skills" / "humanizer" / "SKILL.md"
    assert run_eval.DEFAULT_SKILL_PATH.exists()
```

Also update `test_skill_body_contains_pattern_rubric` to call `run_eval.load_skill_body(run_eval.DEFAULT_SKILL_PATH)`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd eval && python -m pytest test_run_eval.py -v`
Expected: FAIL — `AttributeError: module 'run_eval' has no attribute 'DEFAULT_SKILL_PATH'` (and `load_skill_body() takes 0 positional arguments`).

- [ ] **Step 3: Move the skill and update run_eval.py**

```bash
mkdir -p skills/humanizer
git mv SKILL.md skills/humanizer/SKILL.md
```

In `eval/run_eval.py`:

```python
DEFAULT_SKILL_PATH = ROOT / "skills" / "humanizer" / "SKILL.md"


def load_skill_body(skill_path: Path) -> str:
    """Return skill content with the YAML frontmatter stripped."""
    text = skill_path.read_text()
    if text.startswith("---"):
        end = text.index("\n---", 3)
        return text[end + 4:].lstrip("\n")
    return text
```

In `run()`, change the signature to `run(fixture_filter: str | None, skill_path: Path) -> int` and the body to `skill_body = load_skill_body(skill_path)`. In `__main__`:

```python
    parser.add_argument("--fixture", help="substring filter on fixture filename")
    parser.add_argument("--skill-path", type=Path, default=DEFAULT_SKILL_PATH,
                        help="SKILL.md to evaluate (default: skills/humanizer/SKILL.md)")
    args = parser.parse_args()
    raise SystemExit(1 if run(args.fixture, args.skill_path) else 0)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd eval && python -m pytest test_run_eval.py -v`
Expected: all PASS.

- [ ] **Step 5: Update README install paths**

In `README.md`, update every install command that fetches or copies `SKILL.md` from the repo root to use `skills/humanizer/SKILL.md` (curl URLs, cp commands, and any path shown in usage examples). Do not change wording otherwise.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "refactor: move SKILL.md to skills/humanizer/ for two-skill layout"
```

### Task 2: Commit the pattern disposition table

**Files:**
- Create: `docs/pattern-mapping.md`

- [ ] **Step 1: Write the mapping doc**

Copy the "Pattern disposition table" section from this plan (intro paragraph + full table + final-catalog line) into `docs/pattern-mapping.md` under the heading `# Pattern mapping: Aboudjem/humanizer-skill P1–P43 → this catalog`. Add one closing line: `Adopted patterns are rewritten in house style; no text is copied. Credit: Aboudjem/humanizer-skill (MIT).`

- [ ] **Step 2: Commit**

```bash
git add docs/pattern-mapping.md
git commit -m "docs: add Aboudjem pattern disposition table"
```

### Task 3: Adopt patterns 34–36 (tool-artifact trio)

**Files:**
- Modify: `skills/humanizer/SKILL.md` (append after pattern 33, inside FILLER AND HEDGING → move to a new `## ARTIFACT PATTERNS` section header placed after pattern 33)
- Modify: `README.md` (pattern table + count heading)

- [ ] **Step 1: Append the new section and patterns to skills/humanizer/SKILL.md**

Insert after the pattern 33 block, before `## DETECTION GUIDANCE`:

```markdown
## ARTIFACT PATTERNS

### 34. Placeholder Text and Template Leftovers

**Words to watch:** [Your Name], [Company], [insert X here], [describe the specific section], 20XX, YYYY-MM-DD, <!-- add if available -->, Lorem ipsum

**Problem:** LLMs generate fill-in-the-blank scaffolding, and drafts ship with the blanks still in them. A surviving placeholder is a near-certain tell and an embarrassing one.

**Before:**
> Thank you for your interest in [Company Name]. Our team of [number] experts has been serving the [industry] sector since [year].

**After:**
> Thank you for your interest in Acme Robotics. Our team of twelve engineers has built warehouse automation since 2014.

If the real value is unknown, delete the sentence rather than leaving the bracket.

### 35. Chatbot Citation and Markup Artifacts

**Words to watch:** citeturn0search0, contentReference[oaicite:...], oai_citation, [attached_file:1], grok_card, dangling footnote characters that link to nothing

**Problem:** Copy-pasting from chat interfaces preserves internal citation tokens and reference markup that render as gibberish outside the chat window.

**Before:**
> The framework was released in 2019 and adopted by several Fortune 500 companies citeturn0search2.

**After:**
> The framework was released in 2019; Walmart and Target both described production deployments at KubeCon 2021.

Delete the token. If the citation mattered, replace it with a real reference.

### 36. AI-Tool URL Tracking Parameters

**Words to watch:** utm_source=chatgpt.com, utm_source=openai, utm_source=copilot.com, referrer=grok.com

**Problem:** Some chat tools append tracking parameters to URLs they generate. Leaving them in links a document directly to the tool that wrote it.

**Before:**
> See the announcement (https://example.com/blog/launch?utm_source=chatgpt.com) for details.

**After:**
> See the announcement (https://example.com/blog/launch) for details.
```

- [ ] **Step 2: Update the README pattern table and heading**

In `README.md`: change the "33 Patterns Detected" heading to "36 Patterns Detected" and append three table rows matching the existing table's column format, one per new pattern (number, name, one-line description). Use the `**Problem:**` line from each pattern, compressed to one sentence.

- [ ] **Step 3: Verify sync**

Run: `grep -c '^### [0-9]' skills/humanizer/SKILL.md`
Expected: `36`
Run: `grep -n 'Patterns Detected' README.md`
Expected: heading says 36.

- [ ] **Step 4: Commit**

```bash
git add skills/humanizer/SKILL.md README.md
git commit -m "feat: add artifact patterns 34-36 (placeholders, chat markup, UTM params)"
```

### Task 4: Adopt patterns 37–39 (register and rhythm)

**Files:**
- Modify: `skills/humanizer/SKILL.md` (insert a new `## RHYTHM AND REGISTER PATTERNS` section after pattern 36)
- Modify: `README.md` (table + count → 39)

- [ ] **Step 1: Append the new section and patterns**

Insert after the pattern 36 block:

```markdown
## RHYTHM AND REGISTER PATTERNS

### 37. Sudden Register Shift

**Words to watch:** no fixed trigger words — watch for a paragraph of polished formal prose adjacent to casual text with typos, or American spellings appearing mid-document in British-English text

**Problem:** Mixed human-and-AI documents alternate between two voices: the model's flawless formal register and the author's natural one. The seam is the tell, not either voice alone.

**Before:**
> gonna push the fix tonight, tests are green on my box. It is imperative to note, however, that the deployment pipeline necessitates comprehensive validation prior to production release.

**After:**
> gonna push the fix tonight, tests are green on my box. still want a staging run before we ship it though.

Rewrite the out-of-register portion to match the document's dominant voice, not the other way around.

### 38. Question-Format Headings

**Words to watch:** What makes X unique?, Why is Y important?, How does Z work?

**Problem:** Models trained on FAQ and SEO content default to question headings. Human editors of long-form prose rarely do.

**Before:**
> ## Why is connection pooling important?

**After:**
> ## Connection pooling

### 39. Uniform Sentence Length

**Words to watch:** no trigger words — count words per sentence; three or more consecutive sentences within a few words of the same length is the signal

**Problem:** LLM output converges on statistically average sentences, usually 15–25 words each. Human writing swings between three-word punches and forty-word runs.

**Before:**
> The migration finished ahead of schedule last quarter. The team documented every step of the process. The new system handles twice the previous load. The stakeholders expressed satisfaction with the results.

**After:**
> The migration finished early. The team documented every step, and the new system now handles twice the load we saw before the cutover, which is what finally satisfied the stakeholders.
```

- [ ] **Step 2: Update README table and heading to 39**

Same procedure as Task 3 Step 2, three new rows, heading → "39 Patterns Detected".

- [ ] **Step 3: Verify sync**

Run: `grep -c '^### [0-9]' skills/humanizer/SKILL.md` → `39`; README heading says 39.

- [ ] **Step 4: Commit**

```bash
git add skills/humanizer/SKILL.md README.md
git commit -m "feat: add rhythm/register patterns 37-39"
```

### Task 5: Adopt patterns 40–42 (structural tells)

**Files:**
- Modify: `skills/humanizer/SKILL.md` (append to the `## RHYTHM AND REGISTER PATTERNS` section)
- Modify: `README.md` (table + count → 42)

- [ ] **Step 1: Append patterns 40–42**

Insert after the pattern 39 block:

```markdown
### 40. Interchangeable Paragraphs

**Words to watch:** no trigger words — the test: swap two body paragraphs; if nothing breaks, they're parallel blocks, not an argument

**Problem:** LLMs emit self-contained mini-essays stacked in sequence. Human arguments accumulate: paragraph N+1 leans on something concrete established in paragraph N.

**Before:**
> Caching improves response times by storing frequent results. It reduces database load significantly.
>
> Monitoring provides visibility into system behavior. It helps teams detect issues early.

**After:**
> Caching improves response times by storing frequent results, but it also hides problems: a stale cache can serve errors for hours.
>
> That is why the caching layer needs its own monitoring, hit rates and staleness alarms, not just the generic uptime checks.

Fix by making each paragraph reference, extend, or complicate the one before it. If two paragraphs are truly interchangeable, merge or cut.

### 41. "Whether" Paragraph Closers

**Phrases to watch:** Whether you're..., Whether they..., Whether it's... (as the final sentence of a paragraph)

**Problem:** Paragraphs that end by restating their own scope as a hedged summary, mimicking SEO section structure. The paragraph should end on its strongest specific point.

**Before:**
> The library supports batching, retries, and connection pooling. Whether you're building a small script or a large distributed system, it has the tools you need.

**After:**
> The library supports batching, retries, and connection pooling. The retry logic alone saved us a page of hand-rolled backoff code.

### 42. Low Information Density (Treadmill Writing)

**Phrases to watch:** In other words, Put simply, To put it another way, Essentially, That is to say (mid-paragraph, restating rather than advancing)

**Problem:** A paragraph makes its point in sentence one, then paraphrases itself for three more sentences. Humans advance; models circle. Apply the test sentence by sentence: what is actually new here?

**Before:**
> Code review catches defects before they reach production. In other words, reviewing code helps find bugs early. This early detection means problems are identified before deployment. Essentially, review is a pre-production quality gate.

**After:**
> Code review catches defects before they reach production. In our last quarter it caught two auth bypasses that the test suite missed.
```

- [ ] **Step 2: Update README table and heading to 42**

Three new rows; heading → "42 Patterns Detected".

- [ ] **Step 3: Verify sync**

Run: `grep -c '^### [0-9]' skills/humanizer/SKILL.md` → `42`; README heading says 42.

- [ ] **Step 4: Commit**

```bash
git add skills/humanizer/SKILL.md README.md
git commit -m "feat: add structural patterns 40-42"
```

### Task 6: Trigger extensions to existing patterns

**Files:**
- Modify: `skills/humanizer/SKILL.md` patterns 1, 11, 15, 23 only

- [ ] **Step 1: Extend the four watch lists**

Each edit appends to the existing `**Words/Phrases to watch:**` line; no other text in those patterns changes.

- Pattern 1: append `, speaks to, embodies, is a symbol of`
- Pattern 11: append `, cycling entire noun phrases for one referent (the artist → the visionary creator → the non-conformist painter)`
- Pattern 15: append `, patternless mid-sentence bolding of 1-4 word spans, **markdown bold** in contexts that don't render markdown (emails, plain-text posts)`
- Pattern 23: append `, it should be noted that, it is essential to, in the context of, the implementation of`

- [ ] **Step 2: Verify count unchanged**

Run: `grep -c '^### [0-9]' skills/humanizer/SKILL.md`
Expected: still `42`.

- [ ] **Step 3: Commit**

```bash
git add skills/humanizer/SKILL.md
git commit -m "feat: extend trigger lists for patterns 1, 11, 15, 23"
```

### Task 7: Named voice profiles

**Files:**
- Modify: `skills/humanizer/SKILL.md` — extend the existing `## Voice Calibration (Optional)` section; sample-based calibration stays and takes precedence over named profiles when both are given

- [ ] **Step 1: Append the profiles subsection**

Add at the end of the Voice Calibration section:

```markdown
### Named voice profiles

If the user names a profile (e.g. "humanize this, technical voice"), apply it
during the rewrite. If they provide a writing sample AND a profile, the sample
wins. If neither is given, use neutral. Profiles adjust register only — they
never add, remove, or reorder the numbered patterns above.

- **neutral** (default): today's behavior. Fix patterns, preserve the
  original's register.
- **technical**: precise nouns, domain jargon allowed, short declaratives,
  numbers kept exact, zero metaphor.
- **casual**: contractions, fragments allowed, second person fine, loosely
  conversational; still no slang the author didn't use.
- **academic**: no contractions, claims scoped carefully (real hedges tied to
  evidence, not filler hedges), citations and qualifiers preserved.
- **executive**: conclusion first, quantified impact, short paragraphs,
  action verbs, minimal hedging.
```

- [ ] **Step 2: Commit**

```bash
git add skills/humanizer/SKILL.md
git commit -m "feat: add five named voice profiles (neutral default)"
```

### Task 8: Modes and the iterate loop

**Files:**
- Modify: `skills/humanizer/SKILL.md` — extend the `## Process and Output` section

- [ ] **Step 1: Append the modes subsection**

```markdown
### Modes

- **rewrite** (default): fix every detected pattern and output the rewritten
  text, following the output rules above.
- **detect**: when the user asks for a report, a score, or "don't change it" —
  output only a findings list: each hit as `#N pattern name: "quoted evidence"`,
  grouped in catalog order. Change nothing. For a numeric score, use the
  ai-check skill.

### Iterate (bounded self-check)

After a rewrite, re-scan your own output against the full pattern list.
If any pattern survives, do ONE repair pass targeting only the surviving
hits. Hard limits:

- Maximum two passes total. Never loop further.
- If the repair pass would change more than roughly 30% of the words, stop
  and report the surviving patterns instead — over-editing destroys voice,
  and a flagged leftover beats a mangled paragraph.
```

- [ ] **Step 2: Commit**

```bash
git add skills/humanizer/SKILL.md
git commit -m "feat: add detect mode and bounded iterate loop"
```

### Task 9: The ai-check skill

**Files:**
- Create: `skills/ai-check/SKILL.md`

- [ ] **Step 1: Write skills/ai-check/SKILL.md with exactly this content**

```markdown
---
name: ai-check
version: 3.0.0
description: |
  Score text 0-100 for AI-writing tell density with quoted evidence for every
  flag. Use when the user asks "does this read as AI?", wants a score or
  forensic report, or wants to check text without rewriting it. Read-only:
  never modifies the text. The rubric is the numbered pattern catalog in the
  humanizer skill (skills/humanizer/SKILL.md), which is the single source of
  truth for what counts as a tell.
license: MIT
compatibility: any-agent
allowed-tools:
  - Read
  - Grep
  - Glob
---

# AI-Check

Score the provided text for AI-writing tells. Never rewrite, never edit.
Output a report only.

## What this is and is not

This measures stylistic tell density against the humanizer pattern catalog.
It is NOT an AI detector: it does not predict what GPTZero, Turnitin, or any
statistical classifier will say, and a score (high or low) is not evidence of
authorship. Human writers trigger these patterns too, especially in corporate
and academic registers. Say this plainly in every report.

## Procedure

1. Read the numbered pattern catalog in the humanizer skill
   (`skills/humanizer/SKILL.md`, patterns 1-42). If unavailable in this
   installation, state so and stop.
2. Scan the text once per pattern group. Record every hit: pattern number,
   pattern name, verbatim quoted evidence (the shortest span that shows the
   tell).
3. Weigh hits:
   - Artifact patterns (34, 35, 36): 15 points each. These are
     near-definitive tool artifacts.
   - Word/phrase patterns (1-12, 20-33, 41, 42): 4 points each.
   - Formatting patterns (13-19): 3 points each.
   - Structural patterns (37-40): 5 points each.
   Count each pattern once per text, regardless of hit count; note the hit
   count in the evidence line instead.
4. Normalize: for texts under 150 words, cap the score contribution of
   single-hit patterns at half weight (short texts lack room for
   counter-evidence).
5. Score = min(100, sum of weighted points).

## Report format

    AI-tell score: NN/100 (band)

    Flags (N):
    #7  AI vocabulary        - "delve into the intricacies" (3 hits)
    #14 Em dashes            - "the result — a faster pipeline" (1 hit)
    #34 Placeholder text     - "[Company Name]" (1 hit)

    Band guide: 0-19 reads human · 20-49 mixed signals · 50+ heavy tell density

    Caveat: this measures style-pattern density, not authorship. It does not
    predict external AI-detector results.

If the user asks "which parts", quote each flagged span with enough
surrounding text to locate it. If they then ask to fix it, hand off to the
humanizer skill; do not edit here.

## Signal grouping (for the narrative summary)

When summarizing, group findings by signal family (taxonomy credit:
harshaneel/humanize, MIT): word choice (7, 22-25), rhetorical scaffolding
(1-6, 9, 10, 26-33, 41, 42), formatting fingerprints (13-19, 34-36), and
structure/rhythm (37-40). One sentence per family that has hits.
```

- [ ] **Step 2: Sanity-check frontmatter**

Run: `python3 -c "import yaml,sys; yaml.safe_load(open('skills/ai-check/SKILL.md').read().split('---')[1])" && echo OK`
Expected: `OK`.

- [ ] **Step 3: Commit**

```bash
git add skills/ai-check/SKILL.md
git commit -m "feat: add ai-check forensic scoring skill"
```

### Task 10: Eval fixtures for the new patterns + fixture test

**Files:**
- Create: `eval/fixtures/placeholder-artifacts.md`
- Create: `eval/fixtures/uniform-rhythm.md`
- Modify: `eval/test_run_eval.py`

- [ ] **Step 1: Update the fixture-count test to expect 5**

In `eval/test_run_eval.py`, change `assert len(fixtures) >= 3` to `assert len(fixtures) >= 5`.

- [ ] **Step 2: Run tests to verify failure**

Run: `cd eval && python -m pytest test_run_eval.py::test_fixtures_exist_and_nonempty -v`
Expected: FAIL (only 3 fixtures).

- [ ] **Step 3: Write eval/fixtures/placeholder-artifacts.md**

```markdown
Thank you for your interest in [Company Name]! Our team of [number] dedicated
professionals has been proudly serving the [industry] landscape since [year],
delivering cutting-edge solutions that underscore our commitment to excellence.

Our platform has been featured in leading publications citeturn0search1 and
boasts a vibrant ecosystem of integrations. Learn more at our announcement
(https://example.com/launch?utm_source=chatgpt.com), which marked a pivotal
moment in our journey.

## Why choose us?

Whether you're a startup or an enterprise, we have the tools you need. It's
not just about software — it's about partnership. In other words, we succeed
when you succeed. Essentially, your growth is our mission.
```

- [ ] **Step 4: Write eval/fixtures/uniform-rhythm.md**

```markdown
The quarterly migration project finished ahead of the planned schedule. The
engineering team documented every single step of the entire process. The new
platform handles roughly twice the load of the previous system. The various
stakeholders expressed considerable satisfaction with the overall results.

The deployment pipeline provides comprehensive validation at multiple stages.
The monitoring dashboard delivers actionable insights into system behavior.
The alerting framework enables rapid detection of potential production issues.
The documentation portal ensures seamless onboarding for incoming engineers.

It is imperative to note that the implementation of these enhancements
necessitates thorough validation. gonna circle back on the staging stuff
later, tests looked fine on my box tbh.
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd eval && python -m pytest test_run_eval.py -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add eval/fixtures/placeholder-artifacts.md eval/fixtures/uniform-rhythm.md eval/test_run_eval.py
git commit -m "test: add eval fixtures exercising patterns 34-42"
```

### Task 11: README research, limitations, and credits sections

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add the three sections before the Version History section**

```markdown
## How it works

The skill applies a catalog of 42 named patterns, each with trigger phrases
and a rewrite rule. The patterns map onto the signals detection research
measures: word-choice fingerprints (overrepresented vocabulary), sentence
rhythm (uniform length, low burstiness), rhetorical scaffolding (rule of
three, negative parallelism, signposting), formatting fingerprints (em
dashes, bolding, curly quotes, tool artifacts), and discourse structure
(interchangeable paragraphs, treadmill restatement). The companion ai-check
skill scores the same catalog without editing.

## Known limitations

- This skill makes text read more naturally to human readers. It does not,
  and cannot, guarantee any outcome against statistical AI detectors
  (GPTZero, Turnitin, Originality, etc.). Prompt-based rewriting has a
  documented ceiling: the rewriting model shares the statistical profile
  detectors measure.
- Detectors also produce false positives on fully human text, particularly
  from non-native English speakers and formal registers. A low ai-check
  score is not proof of human authorship, and a high one is not proof of AI
  authorship.
- Aggressive de-telling can flatten a writer's real voice. The iterate loop
  is capped at two passes for exactly this reason.

## Credits

- Base skill and original 33-pattern catalog: [blader/humanizer](https://github.com/blader/humanizer) (MIT), itself grounded in Wikipedia's "Signs of AI writing".
- Patterns 34-42 adapted (rewritten, not copied) from concepts in [Aboudjem/humanizer-skill](https://github.com/Aboudjem/humanizer-skill) (MIT); see docs/pattern-mapping.md for the full disposition table.
- Two-skill split, signal taxonomy, and limitations framing inspired by [harshaneel/humanize](https://github.com/harshaneel/humanize) (MIT).
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add how-it-works, limitations, and credits sections"
```

### Task 12: Version 3.0.0 and contract updates

**Files:**
- Modify: `skills/humanizer/SKILL.md` (frontmatter `version:` → `3.0.0`; extend `description:` with one line: `Companion skill ai-check scores text without editing.`)
- Modify: `.claude-plugin/plugin.json` (`version` → `3.0.0`; description → `Two skills: humanizer removes signs of AI-generated writing from text; ai-check scores AI-tell density with quoted evidence. Based on Wikipedia's "Signs of AI writing" guide.`)
- Modify: `.claude-plugin/marketplace.json` (plugin description → same new description; no version field, per contract)
- Modify: `README.md` (Version History)
- Modify: `AGENTS.md`, `CLAUDE.md`

- [ ] **Step 1: Apply the frontmatter and manifest changes above**

- [ ] **Step 2: Add the version history entry to README.md**

```markdown
### 3.0.0

Two-skill suite. Catalog grows 33 → 42: artifact patterns (placeholders,
chat citation markup, AI-tool UTM parameters), rhythm/register patterns
(register shifts, question headings, uniform sentence length), structural
patterns (interchangeable paragraphs, "whether" closers, treadmill writing);
trigger extensions to patterns 1, 11, 15, 23. New: named voice profiles
(neutral default), detect mode, bounded iterate loop (max 2 passes, guards
against over-editing per upstream issues #93/#146), ai-check scoring skill,
limitations section replacing any detector-outcome implication. Pattern
concepts adapted with credit from Aboudjem/humanizer-skill and framing from
harshaneel/humanize (both MIT). Release gated on the LLM-judge eval showing
no regression vs 2.8.2 on the same fixtures.
```

- [ ] **Step 3: Amend AGENTS.md and CLAUDE.md**

In both files, replace the "no build step, no tests, no linting, and no code to run" claim with: "There is no build step for the skills themselves. The only code is the LLM-judge eval harness under `eval/` (pytest for its unit tests; `run_eval.py` costs API tokens — check before running)." Also update the "Key files" list: `SKILL.md` → `skills/humanizer/SKILL.md`, add `skills/ai-check/SKILL.md`, and change "33 numbered patterns" to "42 numbered patterns" everywhere it appears. Keep the two files mirrored.

- [ ] **Step 4: Verify version sync**

Run: `grep -n '3.0.0' skills/humanizer/SKILL.md skills/ai-check/SKILL.md .claude-plugin/plugin.json README.md | head`
Expected: one hit in each file.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "chore: bump to 3.0.0 and update maintenance contract docs"
```

### Task 13: Eval gate (requires user confirmation — API cost)

**Files:**
- No source changes; produces `eval/results/`

- [ ] **Step 1: STOP — confirm with the user**

This runs 2 API calls per fixture per skill version = 5 fixtures × 2 versions × 2 calls = 20 calls. Ask the user before running. Do not proceed without a yes.

- [ ] **Step 2: Extract the 2.8.2 baseline skill**

```bash
git show main:SKILL.md > /tmp/skill-2.8.2.md
```

(`main` still has the root-level 2.8.2 file; this branch moved it in Task 1.)

- [ ] **Step 3: Run baseline then candidate**

```bash
cd eval
python run_eval.py --skill-path /tmp/skill-2.8.2.md | tee /tmp/eval-baseline.txt
python run_eval.py | tee /tmp/eval-candidate.txt
```

Expected: both print per-fixture PASS/FAIL lines and a summary.

- [ ] **Step 4: Apply the gate**

Compare summaries. Gate passes iff: candidate pass-count ≥ baseline pass-count, AND no fixture where candidate leaks a pattern the baseline caught, AND candidate naturalness scores are not lower on average. If the gate fails, the failing pattern text gets tightened (edit the pattern's Problem/fix wording in `skills/humanizer/SKILL.md`) and this task re-runs — with user confirmation again, since it costs tokens.

- [ ] **Step 5: Record the result**

Append one line to the 3.0.0 version-history entry in README.md: `Eval gate: N/5 baseline vs M/5 candidate on 2026-MM-DD.` Commit:

```bash
git add README.md
git commit -m "docs: record 3.0.0 eval gate result"
```

### Task 14: Final review and PR

- [ ] **Step 1: Full-diff self-review**

Run: `git log --oneline main..HEAD` and `git diff main --stat`
Check: every commit scoped to one task; no stray files (`__pycache__`, `/tmp` paths, `.original.md` backups).

- [ ] **Step 2: Push and open PR**

```bash
git push -u origin feat/combined-humanizer-skill
gh pr create --title "Two-skill humanizer suite: 42-pattern catalog, voices, ai-check, eval-gated" --body "$(cat <<'EOF'
Implements docs/superpowers/specs/2026-07-05-combined-humanizer-design.md.

- Catalog 33 → 42 (artifact, rhythm/register, structural patterns) + 4 trigger extensions
- Named voice profiles (neutral default), detect mode, bounded iterate loop
- New ai-check skill: 0-100 tell-density score with quoted evidence
- README: how-it-works, known limitations (no detector-outcome claims), credits
- Eval: --skill-path flag, 2 new fixtures, gate result recorded vs 2.8.2 baseline
- Version 3.0.0 across SKILL.md, plugin.json, README history

🤖 Generated with [Claude Code](https://claude.com/claude-code)
EOF
)"
```

---

## Self-review notes

- Spec coverage: shape (T1), catalog merge (T2–T6), voices (T7), modes/iterate (T8), ai-check (T9), eval gate (T10, T13), research/limitations/credits (T11), contract updates (T12). Fork name/repo-path homework stays open per spec; plugin.json already carries DG303 identity.
- Pattern counts verified at each step via `grep -c '^### [0-9]'`.
- Type consistency: `load_skill_body(skill_path)` signature matches between T1 code and T13 usage via `--skill-path`.
