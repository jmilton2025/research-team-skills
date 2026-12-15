# Instacart Slide Deck, Final Report Deliverable

The default final deliverable for every `/report` run: a slide deck on the Instacart template, built with **Claude Slides** (the Slides artifact type in Claude) and themed by the organization's default design system. It applies automatically after install. The slide files ship inside this skill at `../assets/instacart-deck/project/`, so every teammate gets the same deck.

The content rules in `SKILL.md` do not change: BLUF first, Finding → Insight → Recommendation, P-coded verbatim quotes, denominators for small n, owned recommendations. This file only says how approved content lands on slides. **Step 8 copies approved content faithfully; it never adds, strengthens or drops a claim.** Overreach is caught earlier, in Steps 6–7.

## What ships in the skill

| File | What it is |
|---|---|
| `project/deck.json` | Deck index for the Product/PM variant: slide order, sections, DM Sans face, empty `designSystems` (filled at install) |
| `project/deck.css` | Shared look: Kale `#003D29`, Cashew `#FAF1E5`, Lime-tint pills, Turmeric decision box, Pomegranate P0, Kale “what worked” pill, pale-yellow test pill, DM Sans, footer band |
| `project/slides/*.html` | One file per slide with `[bracketed placeholders]`; each slide's speaker notes hold builder guidance that gets replaced by presenter talking points |

## Slides per variant (exact order)

| Variant | Slide order | Size |
|---|---|---|
| **Product / PM** (default) | `cover`, `exec-summary` (+ `exec-summary-2` when split, build step 5), `questions` (only when a research plan exists), `context`, `method`, `findings-divider`, `finding-1` … `finding-N`, `insights`, `recommendations` (+ `recommendations-2` past four rows, build step 5), `business-case`, `next-steps`, `appendix`, `closing` | ~13–16 |
| **Executive** | `cover`, `exec-summary`, `finding-1` (the hero finding), `exec-ask`, `closing`. Optional: one more finding slide | 5–6 |
| **Engineering** | `cover`, `exec-summary`, `method`, `failure-summary`, `finding-1` … `finding-N` (pills read “FAILURE MODE N”), `edge-cases`, `insights`, `recommendations` (with a Repro steps column; split into two slides if it overflows), `next-steps`, `appendix`, `closing` | ~9–12 |
| **Research team** | Product / PM order, plus a `method-learnings` slide (copy `context`, three cards: what worked, what didn’t, what to change) before `next-steps` | ~14–17 |

Slide counts are guides: splitting a slide to fit (see build step 5) can push a deck past its range, which is fine.

**Deck title and cover pill follow the variant** (`[Study title]` means the answer-led report title, not the study's internal name; the pill text is exactly as quoted): `[Study title] · Research Report` and “UX RESEARCH · RESEARCH REPORT” (Product/PM, Research team); `· Exec Brief` and “EXEC BRIEF” (Executive); `· Eng Report` and “ENG REPORT” (Engineering).

## What goes where (Product / PM)

| Slide | Holds | From the approved content |
|---|---|---|
| `cover` | Clean: answer-led title (about 100 characters at most), the meta row (Responsible researcher, month, research plan link) and the footer with Proprietary & Confidential. Nothing else: the research question goes in the notes, the RACI on the appendix | Header |
| `exec-summary` | BLUF sentence 1 as the title; sentences 2–3 as the lead; **up to 3 top findings, each with its count** (4 only if all are one line); Decision box pointing at a rec row (“Approve Rec 1”); sample line (n, who, observed vs self-reported, dates). Over its length budget (build step 5), split onto `exec-summary-2` | Executive Summary + Methodology |
| `questions` | What We Set Out to Answer: `questions.html`, up to 3 cards (with two, add class `two` to the cards block), one per research question (the question verbatim, its status, the one-line answer, the findings it cites); each hypothesis, verbatim, with its verdict in the `.hypotheses` line under the cards; the decision readout as the title. Leave it out when there is no plan | What We Set Out to Answer |
| `context` | Business context · Research objectives · What we already knew. Delete any card with no input; drop the slide if two are empty | Step 1, Batch 3 |
| `method` | Method, participants, tasks, analysis, limitations | Methodology |
| `finding-N` | Priority pill (P0 / P1 / P2, or WHAT WORKED · KEEP for a finding that confirms something works), past-tense headline, big `n of N` stat with the source’s hedge, a “Disagreed: …” line naming who contradicted it and how (or “No one contradicted this”), optional meta line (segment / surface / device), **2 verbatim P-coded quotes** (a third goes to the appendix) | Each approved finding |
| `insights` | Up to 3 numbered insight cards, each citing its findings (more than 3: a second slide) | Insights |
| `recommendations` | `#` · Priority · Recommendation · Owner · Insight · Effort · Impact; key says Impact is a researcher estimate, and gives priority timing only from the researcher’s own definitions | Recommendations |
| `business-case` | Unlock (in words; a figure only if sized) · Cost of delay · OKR alignment per P0/P1 rec. When no row is sized, “estimated impact TBD” appears once, in the line under the table. No OKR or PRD: delete that column and keep the one line under the table | Business Framing |
| `next-steps` | Decisions needed · Open questions · Proposed follow-ons | Next Steps & Open Questions |
| `appendix` | People (the RACI: Responsible, Accountable, Consulted, Informed), participants, research plan, discussion guide, coded data, extra quotes (with their evidence IDs) | RACI + Appendix |
| `closing` | Thank you + contact; footer keeps the AI-assist attribution and “Review pending: [Researcher name]” until sign-off | Nothing (fixed slide) |

Executive extras: `exec-summary`’s sample line is the visible method; `exec-ask` holds P0 rows only (its column is **Finding**, not Insight), the one-line “Why now” (name the main known risk only if the approved content names one; otherwise put that question under Still open), the decision owner, the decision deadline, the effort key, and the open questions. Put “THE ASK” in the pill and the decision itself in the title. The Executive deck has no appendix, so the RACI goes in the cover's speaker notes; the cover itself stays clean. Add the optional second finding slide when a P0 or P1 recommendation cites that finding. Findings beyond the exec summary’s three rows go in its speaker notes, and the coverage check counts them there (Executive only).

Engineering extras: `failure-summary` replaces the divider (Priority · Failure · Repro rate · Surface · Owner); each failure slide’s stat is the repro rate and its meta line holds surface and device; `edge-cases` comes right after the last failure slide, cards numbered so insights can cite them, each marked “a lead for QA, not a pattern” (a single sighting never supports an insight or rec on its own); more than three edge cases: the extras go in the appendix with the same “lead for QA” label; insight cards cite sources as “Supported by Failure modes 1, 2 · Edge case 2”; recommendations get a Repro steps column (widths in that slide’s notes; columns `#` · Priority · Recommendation · Repro steps · Owner · Insight · Effort · Impact). No `context` or `business-case` slide.

## Build steps (Step 8)

1. **Start from the Slides type.** Call the artifacts `guide` with intent `slides`; it names the Slides type. `create_from_type` with the variant’s title (above). Mock runs and demos put `TEST · ` at the start of the title (not “[TEST]”, which trips the placeholder check). The deck starts private to the researcher.
2. **Install the default design system.** `list_artifacts` with type “Design System” and use the entry **marked default**. Never pick by title: names repeat (an org default and a personal copy can share a name). Read its `project/README.md` and `project/tokens.json` with one `read_file` (`paths`); that result’s `version` is the version for the record (`list_artifacts` does not report one). Install in folder `instacart`:
   - If `tokens.json` was served, `copy_file` it alone to `project/ds/instacart/tokens.json` (a `copy_file` call that names a missing file fails as a whole).
   - Then `copy_file` its carrot mark `project/assets/instacart-carrot.svg` to `project/ds/instacart/assets/instacart-carrot.svg`.
   - Add the record to `designSystems`: `{"title": <its title>, "namespace": "instacart", "artifact": <its claude.ai URL from list_artifacts, not the slug>, "version": <from read_file>, "copiedAt": <now>}`.
   - No default, or the carrot copy refused: remove each footer `<img class="mark">` and say so. Never draw a substitute logo.
3. **Copy only the slides the variant uses**, plus `deck.json` and `deck.css`, into a scratch folder (Python `shutil.copy`, never into the researcher’s project folders), keeping the `project/` layout.
4. **Update `deck.json`:** `title`; `order` (exact variant order); `sections` (every section’s `start` must be a slide still in `order`; when a start slide is removed, move the start to the slide that replaces it, e.g. Engineering’s findings section starts at `failure-summary`; drop a section only when nothing replaces it); `createdOnFiles.at` = now; the `designSystems` record.
5. **Fill with approved content only.**
   - Replace every placeholder. Anything the researcher did not provide that the slide needs becomes a visible flag in one format: `[FLAG: owner not provided]`. Never invent a value (no made-up channel names, links, owners or numbers).
   - Optional fields with no input are **deleted**, not flagged, even if the source says “flag for researcher”: research plan link, unknown RACI roles on the appendix's People row, Slack channel, empty context cards, unused meta lines.
   - Square brackets that are part of approved text (UI copy such as “Code removed: [reason]”) are written with parentheses, “(reason)”, so the placeholder check stays clean; say so in the hand-over.
   - Keep fixed phrases exactly as approved, e.g. “estimated impact TBD” (add a sizing partner only when the researcher named one).
   - When shortening to fit, **keep every denominator and every hedge** (“said”, “recalled”, “in our test”), and keep people vs events straight (“9 of 12 people missed at least one request”, never “most requests were missed”). If it still doesn’t fit, split the slide; never drop evidence and never shrink text below 24px.
   - Bottom line: the title holds sentence 1, the lead holds sentences 2–3, and the full approved wording stays in the speaker notes.
   - **Executive summary: one slide or two, decided by length before you fill it, not by eye.** One slide holds at most: title 90 characters, lead (sentences 2–3) 220, three top findings of 80 each with their counts (four only if each is under 40), Decision ask 150, sample line 150. Count them (for example with `len()`). If any one runs over, split: add `exec-summary-2.html` right after `exec-summary` (in `order` too), move the top findings and the Decision box onto it, and delete them from `exec-summary`, which keeps the title, lead and sample line (the lead then spans the slide). The fit check (step 9) is the backstop, not the trigger.
   - Approved wording that breaks a content rule (a dropped hedge, people written as events) stays as approved: don’t re-word locked content, but list each conflict in the hand-over message so the researcher can fix it.
   - Duplicate `finding-2.html` for each further finding (new id = file name; pill class `p0`/`p1`/`p2`, labeled “P0”, “P1”, “P2”), and add one numbered row per recommendation.
   - **Priority labels say P0 / P1 / P2 and nothing more by default.** Timing (“ship this quarter”, “before the retest”) goes on a pill or into the recommendations key only when the researcher defined their priorities that way, in their words; otherwise delete the key’s optional priority part. A timeline nobody set is an added claim.
   - **A finding that confirms something works** is never a P0 (rule 8). Unless the researcher gave it a P1 or P2, its pill is class `prio keep`: “WHAT WORKED · KEEP” on its finding slide, “KEEP” in an executive-summary row. The divider’s count line then adds “· n what worked”.
   - Frame partner teams as partners (“pairs with ML on…”), never as gates.
   - **Sizes that fit at 1920 × 1080:** a cover title of about 100 characters (3 lines at 80px); at most four recommendation rows per slide (rows 5 on go to `recommendations-2`, numbering continued); a questions slide of three research questions plus one hypothesis line. Past these, split or shorten before you fill, not after an overflow.
   - **Links are copied, never retyped:** take each URL from the source file (the `/analysis` packet, the doc) by script or file copy. Chat can show Drive file IDs redacted, and a retyped ID breaks the link.
   - **Evidence IDs and question numbers stay off the slides:** a quote is attributed as P-code plus segment tag (“— P03, cooks lower-salt for two”); its evidence ID (E07) and the guide's question number (Q4) go in the speaker notes and the appendix. Name an open question by its topic (“Cart question”), not “Open Q1”, which clashes with guide question numbers.
6. **Speaker notes are presenter talking points only:** what to say, the evidence counts, the caveats. No builder guidance, no comments grading the deck, no notes about checks or rules. Notes ship with every PowerPoint download.
7. **Test labels (mock runs and demos only):** a `.test-pill` directly under the cover title holding the TEST ARTIFACT line copied character for character from `../../../references/output-status-and-labeling-conventions.md` (copy it from that file; don’t retype it, since retyping tends to change its dash). Copy only the text inside the backticks, from the ⚠️ to the final period, without the surrounding `**` and backtick markup. And every slide’s footer breadcrumb starts with `TEST · simulated · ` so a single screenshotted slide can’t pass as real research. Real studies get neither.
8. **Publish** with `publish_files` in patch mode: `deck.json`, `deck.css` and `cover.html` first, then the remaining slides (three per call, or all in one call; both work). Each call uses the version the last result returned.
9. **Verify before handing over.**
   - **Placeholder check:** no `[` left in the published slides except `[FLAG: …]`.
   - **Source-to-slide fidelity check:** every number, quote and claim on a slide maps to a line in the approved content; no denominator or hedge was dropped; no outcome, cause or rate appears that the study didn’t measure; people-vs-events wording matches the source.
   - **Coverage:** every approved finding, insight and recommendation has its slide or row (Executive: findings beyond three may sit in the exec summary’s notes); the Decision box points at a real rec number.
   - **Fit:** preview the deck as the Slides type’s `viewer.md` describes (a headless Playwright render, no browser approval needed). Fix overflow by splitting slides, not by shrinking text. If that render can't run in this environment (its Playwright path may not exist on every machine), say so in the hand-over as a verification limitation instead of reporting the fit check as passed. Without the render, keep each slide within its template's slots and split any slide that holds more than the template shows. The executive summary's split follows its length budget (step 5) either way.
10. **Hand over** the deck link. Tell the researcher they can present it in Claude, download it as PowerPoint or PDF, or open the PowerPoint in Google Slides (File › Import slides) to keep editing alongside the team’s 2026 Instacart Deck Template.

## Fallbacks

| Situation | What to do |
|---|---|
| No Claude Slides / artifacts tools in the session | Make a copy of the brand team’s **2026 Instacart Deck Template** in Google Slides (search Drive for “MAKE A COPY_2026 Instacart Deck Template”) in a folder the researcher confirms, and fill it with the connected Google Slides tools using the same slide order. The copy starts private: read back its sharing and never share it without the researcher's approval. |
| No slide tools at all | Hand back the polished markdown (Step 5 draft) and say the deck could not be built in this environment. |
| Researcher asks for a Google Doc instead | Use the Reference Guide format (format-conversion note in `output-templates.md`) and native Docs styles in DM Sans, Kale headings, Cashew table headers. Create it private and read back its sharing. |

## Look rules (already in `deck.css`)

- Kale, Cashew and White backgrounds; Lime-tint eyebrow pills with Kale text; Turmeric only for the Decision box and P1; Pomegranate only for P0; a Kale pill with Cashew text only for a finding that confirms something works; pale yellow only for the test pill.
- DM Sans throughout; type scale 96 / 64 / 40 / 30 / 24 px; nothing under 24 px.
- Footer band on every slide: carrot mark bottom-left, `[Pillar] | [Study name]`, Proprietary & Confidential, page number (a CSS counter, which Slides numbers by the slide’s place in the deck).
- Rounded corners on cards, pills and the decision box. No decorative lines under titles.
- Priority is never color alone: every pill and table cell also says P0 / P1 / P2 (or WHAT WORKED · KEEP / KEEP).
- Effort key: S under 1 sprint · M 1–2 sprints · L more than 2. Impact is always labeled a researcher estimate.
- `deck.css` hardcodes the Instacart palette, which matches the org default design system. If the default ever changes to a different system, read that system’s color files and update `deck.css` to match.
- Preview note: a headless preview usually can’t load DM Sans or the carrot (both come from the server), so it renders in a fallback font. The fallback is wider than DM Sans, so a slide that fits there fits in the deck.
