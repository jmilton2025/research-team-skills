---
name: analysis
description: Use when analyzing qualitative UX research data (moderated usability sessions, interviews, UserTesting or Maze exports, concept tests, diary check-ins), from one transcript to large corpora. Step 1 is always a coded Google Sheet; a short findings Doc is then written from it. Covers pilot signals, affinity synthesis, thematic analysis and tagging; not for moderation guides or final stakeholder storytelling.
---

# UX Research Analysis

Use this skill to turn study data, with participants shown as P01, P02, P03 ..., into **a coded Google Sheet first, then a short findings Doc written from that Sheet**. The researcher owns the interpretation and says when the delivered Sheet and Doc are final; AI extracts, codes, counts, challenges and documents evidence.

## Non-negotiable contract

1. **Deidentify before you read, wherever the tool can.** For a Google Sheet tab, a CSV/TSV export or a copy the researcher already cleaned, participants become P01, P02, P03 ... before any source content enters the conversation (section 1). The one exception is a transcript, recording or pasted text the script cannot strip: it reaches the conversation as written, so say so once, in the opening line, and never copy an identifier into a Sheet, Doc or message (section 1). Do not ask whether the data is approved for AI-assisted analysis or where the files should go; running the skill is the researcher's go-ahead, and the files stay private in their own Drive until they share them.
2. **Analyze only the exact requested scope.** Name the units: "the first five users" means the first five distinct participants in source order, with all of their rows (`--first 5`). List them by case key and row type before coding, and flag a pilot, empty or reply-only row instead of silently swapping it.
3. **Trace every evidence item to an exact source locator and preserve how it was elicited.**
4. **Keep stated evidence separate from inference.** Never invent or silently repair quotes, and never invent, estimate or fill in a number to complete a table or finding. Where a claim needs a quote the source does not give, write `[QUOTE NEEDED]` in your working draft and drop or downgrade the claim before delivery; the marker never reaches the Sheet or the Doc.
5. **Match claim strength to the sample and method.** One session cannot establish a theme, pattern, prevalence, saturation or transferable product recommendation.
6. **Code before you write.** Every finding in the Doc traces to a code, a count and an evidence row in the coded Sheet. No Sheet row, no finding.
7. **Counts come from the Sheet.** Support cells are computed from Case Coding with `fill-support`, never typed by hand.
8. **Run evidence QA before writing the Doc.** The researcher reviews finished files; do not leave them to find preventable evidence errors.
9. **Run mode-aware final QA before delivery.** For a native findings Doc, complete the actual Google print-export heading check in [the visual QA instructions](references/instacart-green-analysis-style.md) before calling pagination verified; a successful API write alone is not a layout pass. A limitation must stay visible; nothing converts weak evidence into strong evidence.

## H.E.A.R.T. operating principles

| Principle | Required behavior |
|---|---|
| **Human-centered** | Preserve participant meaning, context, contradictions and potential harm. |
| **Experience-focused** | Keep the Sheet and the Doc clear enough for the intended audience to use. |
| **Amplifying** | The researcher chooses the question, scope, method and final interpretation. |
| **Responsible** | Enforce authorization, privacy, purpose limitation and evidence boundaries. |
| **Transparent** | Attribute AI assistance, document the method, expose uncertainty and limitations. |

## Workflow at a glance

| Stage | Work | Gate |
|---|---|---|
| 0 | Run `scripts/check_connections.py`; show its banner, then the "Got your … starting now" line | Both lines ✅, or the researcher has the Fix line |
| 1 | Intake metadata; deidentify the source (P01, P02 ...) | Stripped copy written and checked, or (transcripts only) the one-time notice given |
| 2 | Open the stripped copy; audit quality and scope | No leftover identifiers; provenance and scope recorded |
| 3 | Pick the **lens** (study type), then route by sample size | Lens and mode named |
| 4 | Decide framing, scope, method and the **Sheet plan** (no approval stop) | Recorded on Start here and Decision audit |
| 5 | Build the **coded Sheet** packet | `sheet_contract.py validate` passes |
| 6 | Early evidence QA on the Sheet | Failures fixed or removed |
| 7 | Go straight on to the Doc (no approval stop) | Evidence QA passed |
| 8 | Write the **findings Doc** from the Sheet; final QA | No applicable check fails |
| 9 | Create the Sheet and the Doc in the researcher's own Drive (private); read both back; give the links | Both verified |

## 0. Connection check, first, before any questions

Before anything else, run `python3 scripts/check_connections.py` from this skill's folder, outside the Claude Code sandbox (gws reads the system keychain, which the sandbox blocks). Paste the banner it prints, word for word, as the first lines of your first message. It confirms Gohan is connected and gws is signed in, using one tiny Google Drive metadata call; it reads no research data.

- **✅ both lines:** continue.
- **🔴 a line:** keep the banner visible, give the researcher its **Fix** line, and carry on with the intake steps below. Re-run the check before using the bundled Google writers. If the researcher already has a Sheets/Docs connector instead, use it; do not require a second integration.
- **🟡 sandbox:** the check didn't really run. Re-run it outside the sandbox before you report anything to the researcher.

**Then tell the researcher you've started**, in one line right under the banner, before any other work, so they know the source arrived and the analysis is running: `📥 Got your <file or Sheet name> (<tab or file>, <scope, e.g. first 5 users>). Starting the analysis now: I'll deidentify it as P01, P02 ... first, then give you the coded Sheet and the report.` Name the source the way the researcher would recognize it; never print an ID or link. For a transcript the script cannot strip, replace "I'll deidentify it as P01, P02 ... first" with the notice in section 1.

**The researcher's name comes from this check.** The person running the skill is the researcher. Use the name after "signed in as" wherever the deliverables name the researcher. Never use the skill author's name or a name from memory, older projects or these skill files. If the check couldn't read a name, ask: "What name should I put as the researcher?"

## 1. Intake, then deidentify before reading (P01, P02, P03 ...)

**Do not ask for approvals the researcher has already given by running the skill.** Researchers run this skill on their own study data, collected for research; do not ask whether it is approved for AI-assisted analysis, and do not ask where the files should go. Record the basis as `researcher-run study analysis`. Stop only if the researcher says the data is not approved, or the source plainly is not study data (an HR, payroll or customer-account export).

Before reading anything, gather only metadata: data type and volume, source location (a Google Sheet's title, tab names and sizes are fine; cell contents are not), research question and audience, and the exact requested scope.

**Deidentify before reading, wherever the tool can.** Participants become `P01`, `P02`, `P03` ... in the order they first appear in the source, and every Sheet, Doc and message uses those case keys, never names.

- **A Google Sheet tab or a CSV/TSV export:** run `scripts/deidentify_source.py` first, always with `--out` in a private folder outside this repo: `--out "/tmp/claude-$(id -u)/analysis/<study>-stripped.csv"` (the same path works inside and outside the Claude Code sandbox; the script creates the folder owner-only and refuses a path inside the skills repo). Read a Google Sheet outside the sandbox with `--sheet ID --tab "Tab name"`, or a file with `--csv FILE`, and add `--first N` when the researcher asked for the first N people. It reads the source itself, drops the identifier columns it recognizes by header (names, emails, phone numbers, handles, usernames, person IDs, addresses, form questions that ask for one, links), swaps the participants' names in the text for case keys (`[another participant]` for people outside the scope) and removes emails, phone numbers, handles and links. It prints only counts, column headers and the row and column of anything to check by hand, and writes the stripped copy plus a private key file. **Read only the stripped copy. Never open the key file** (`*.key.json`); it is the researcher's way back to the people.
- **Confirm the columns before opening the stripped copy.** The summary prints the `person_column` it grouped by, plus `kept_columns` and `dropped_columns` (headers only). If the person column is not the one that names the participant, or a kept header looks like a name, email, phone, handle, ID or address column, re-run with `--person-column "<header>"` and `--drop-column "<header>"` before reading anything. If it stops because more than one column could name the person, it lists their headers: re-run with `--person-column` set to the column that is unique to each participant (an email or ID beats a first name).
- **Review the contextual columns.** The summary's `review_columns` lists kept headers that may carry context the research question does not need (store, city, children's ages, employer ...). Drop each one the study does not need with `--drop-column` before reading. If a code does need one, keep it only as far as that code requires and mask the rest as `[Restricted; not copied]` in the group tabs.
- **Check the stripped copy before analysis.** Look at every `check_by_hand` location (it also lists, by location only, a capitalized word after an introduction, greeting or title such as "my name is" or "thanks", which may be a name no person column listed) and skim the text for names it missed. If one appears, do not repeat it: re-run the tool with `--also-redact` for that word, and use the new copy.
- **A transcript file, recording or pasted text** that the tool cannot strip: this is the one case where source content reaches the conversation before it is deidentified. Say so once, in the opening "Got your ..." line: `Transcripts can't be stripped by the script, so this one reaches the chat as written. Everything I produce uses P01, P02 ...; stop me now if you'd rather send a copy with the names swapped.` Then carry on: assign case keys yourself, and never copy a name, email or other identifier into the Sheet, the Doc or a message.

Never say that raw PII was "scrubbed after receipt." Once raw content has entered model or conversation context, later redaction cannot remove that exposure.

Platform exports often keep contact or payment columns. When those columns arrive already blanked or redacted, keep the column header in the group tab and fill every cell with `[Restricted; not copied]`. Sensitive but task-relevant details (an allergy, a diet) are not identifiers; keep them only where they answer the research question and never next to anything that could identify the person.

## 2. Source, quality and exact-scope audit

After deidentification, inspect the stripped copy and record:

- legibility, completeness, truncation, transcription uncertainty and missing stimuli;
- speaker separation and normalized participant IDs: tag every moderator, facilitator or observer turn as elicitation context, which explains a response but is never participant evidence;
- provenance: which file or tab, export date, and the source row of every record;
- residual direct or contextual identifiers;
- exact included and excluded source units;
- which guide questions or tasks were asked in which session (this becomes the Question map and the `[Not asked]` markers).

Define scope with stable locators: task or section IDs, question IDs, response IDs, timestamps, page or paragraph IDs, row IDs or line ranges. If the source has none, assign stable IDs before analysis. Record exclusions explicitly. Do not draw evidence from material outside the approved scope, even when it is in the same file.

Minor transcription uncertainty may remain if it is flagged at the affected evidence item. Material ambiguity, uncertain speaker attribution or residual identifiers block analysis of that passage.

**Pin the source before coding.** Follow [Source-bound preflight](references/source-integrity.md): retain the privacy-checked deidentified input and its intake digest, freeze the authorized case/block map, and keep the independent pin in the writer environment. Validate against these bytes, including empty cells and evidence locators, not a reconstruction from the Sheet. Without the pinned source, work is a draft: no readiness, connector write or delivery.

## 3. Pick the lens, then route by sample size

**Study type first.** Read [lenses.md](references/lenses.md) and pick one lens: `usability`, `interview`, `unmoderated`, `concept_test` or `diary_checkin`. The lens sets what a group tab, a row and a block column mean, which evidence lanes exist, and what the Doc leads with. Ask the researcher only when two lenses fit equally well, in one question with the recommended lens first. For `usability` sessions also read [usability-analysis.md](references/usability-analysis.md): assisted and unassisted success reported separately, a root-cause issue inventory and severity ratings.

**Sample size second.** Count independent participants or response units that will be coded and are usable (completed, non-pilot, QA flag not EXCLUDE), not pages or excerpts. When findings are reported per group, each group's claims follow that group's own n: a group with 2 to 4 usable cases gets pilot-signal language (exact counts, no percentages or priorities) even inside a multi-session Doc. The Sheet's usable Case Coding rows set each group's n (the packet may restate it as `method.group_usable_n`, which must then match); a priority code may rest only on groups with 5 or more usable cases (`rests_on`), and an action that needs a smaller group is written as a validation question instead. Pooled counts across groups are secondary context, never the headline. The count sets the analysis method, the claim language in the Doc and the findings packet mode.

| Sample | Default route | Packet mode | What it can support |
|---|---|---|---|
| **n=1** | **Single-Session Evidence Memo** | `single_session` | Participant-specific evidence, bounded interpretation, hypotheses and validation priorities |
| **n=2–4** | **Pilot Signals** | `pilot_signals` | Directional convergence, divergence, contradictions and questions to validate; not cross-population themes |
| **n=5–10** | **General Affinity Synthesis** | `multi_session` | Cross-session clusters and patterns with exact participant support |
| **n=10–30** | **Thematic Analysis, when the objective is patterns of shared meaning** | `multi_session` | Developed themes with a coherent methodological variant |
| **n=30+** | **Tagging** | `multi_session` | Systematic coding, filtering and frequency reporting; survey opens may need a larger threshold |

At **n=10**, choose by objective: affinity for a rapid "what did we hear?" briefing, thematic analysis for interpretive patterns of shared meaning. A pre-existing schema or counting objective may justify tagging at a smaller n; document the exception rather than pretending volume alone chose the method.

The coded Sheet is built at every n, including n=1. Its Codebook support cells show raw counts (`1 of 1` is fine in the Sheet); the Doc's language rules for each mode still apply.

**Large corpora.** Above about 15 transcripts, code in batches of 10 to 12: develop and verify the codes per batch, then merge across batches in a separate pass. Only verified output from one batch may seed the next, and a merge that silently drops a batch or a participant fails QA.

When n=1, read [single-session-analysis.md](references/single-session-analysis.md) in full. For affinity, thematic analysis, tagging, method variants, codebook design, the ladder of inference and IRR, read only the relevant section of [analysis-methodology.md](references/analysis-methodology.md). Preserve these coherence rules:

- Reflexive thematic analysis constructs themes through researcher interpretation and does **not** use IRR.
- Coding-reliability or codebook approaches may use agreement checks when the objective requires coder convergence.
- Tagging requires explicit definitions, inclusion criteria, exclusion criteria and examples (the Codebook columns hold them).
- Safety- or harm-relevant evidence is surfaced regardless of frequency and labelled low-n/high-severity.

### Pilot Signals, n=2–4

Report each signal with exact support (`2 of 3 participants`; the base is the participants who could be coded for that signal, so it may be smaller than n when someone was not asked, never larger), divergent or contradictory cases, source-backed evidence, multidimensional confidence and a validation question. Call it a **signal**, not a theme or general user pattern. Do not convert small-n support into percentages, saturation claims or population prevalence, and do not attach priority codes or recommendations. A pre-set success criterion is reported as `x of n so far` when only part of the sample is in.

### Behavioral cohort studies (groups recruited by past behavior)

When participants were recruited into groups by a behavior (for example browsed 3+ times and never ordered; ordered 2+ times), the study exists to explain **why each group did its defining behavior**.

1. **Build the Cohort why tab** (`groups_by_past_behavior: true`). Each group's first row is the top reason behind its defining behavior, with its count and base.
2. **Check cohort fit.** The group tab's Cohort check column records whether each person's own answers fit the group they were recruited into (`Self-report fits: ...` or `MISMATCH: ...`). Do not silently move people between groups: a `MISMATCH` case stays in its recruited group's counts, but any count it is part of says so, and the group's result is also given for the cases that fit (`0 of 3 who fit the group`).
3. **Say when the why is not established.** If no reason reaches a majority, or answers are about the study task rather than the real past behavior, write `Not established` with the top named reason and its count. Never stretch to "most".
4. **Organize the Doc by group, lead with the why.** Journeys and task results go underneath as support, never as the headline.
5. **Two outputs, one source.** The same coded Sheet feeds the detailed findings Doc and any leadership share-out. New exports go into the Sheet first; the share-out changes only when the answer or confidence changes. Share-out format: page 1 overview, then one page per group; for groups with 5 or more usable cases, percentages first with n= and counts; for groups of 2 to 4, counts only (`2 of 4`); actions as ideas with no team assignments.

## 4. Decide framing, method, scope and the Sheet plan (no approval stop)

Do not stop to ask the researcher to approve a plan: running the skill is the go-ahead, and the "📥 Got your ... Starting the analysis now" line has already told them the analysis is running. Decide these yourself and record them on the Sheet (Start here and Decision audit) and in the Doc's Method line:

- research question and audience (from the guide, the source's question columns or the request);
- data, sample and exact included and excluded scope;
- lens, mode and methodological variant;
- **Sheet plan:** group tabs and what a row is, whether Cohort why and Evidence are on, and 4–15 codes tied to the research questions;
- unit of analysis and intended claim language;
- known data-quality limitations.

Ask only what the source cannot answer: two lenses that fit equally well, or a research question you cannot infer. Do not add a style-selection gate.

**When a research plan exists** (for example from `/research-plan`), copy its key research questions, hypotheses and decision outcomes verbatim into the Decision audit, one row each, and say in "What evidence says" where each stands: `Answered`, `Partially answered` or `Not answered (why)`; hypotheses `Supported`, `Challenged`, `Mixed` or `Not testable with this data`; the decision outcome in the plan's own terms, or `Not decision-ready`. A theme that answers no plan question goes in an "Also observed" line, not the main findings. Without a plan, work from the research question the researcher gave.

## 5. Build the coded Sheet

Follow [coded-sheet-blueprint.md](references/coded-sheet-blueprint.md) exactly; header text is checked character for character. Build the Sheet as a JSON **sheet packet** first (one entry per tab: `name`, `role`, `header`, `rows`, plus top-level `schema_version: 1`, `title`, `lens`, `test_artifact`, `status_labels`, `groups_by_past_behavior`); see `tests/fixtures/coded_sheet_mock.json` for a complete simulated example. Work in this order:

1. **Group tabs.** One row per source record, pilots and unfinished sessions included and labelled. One column per question, task or diary block, in guide order. Every cell holds the answer or one of the five missingness markers; a skipped guide question is `[Not asked]`, never a no.
2. **Question map.** One row per block column with its evidence lane from the lens.
3. **Codebook draft.** Codes in ALL_CAPS, each with an operational definition, include / exclude rule, evidence and prompting note (which names the blocks that elicit it, `Blocks: Q4`, required when the Sheet has no Evidence tab), and the decision objective it serves. A code whose question offers fixed choices declares them as `Values: a | b | c`.
4. **Case Coding.** One row per completed non-pilot case. Fill the lens's summary columns and the Evidence locator, then every code cell: `Yes` only when the usable answer supports it; otherwise `Not supported by usable answer`, `Not coded for this group` or `Out of scope / no usable branch`. A code whose eliciting block was not asked, not answered or not reached for that case is `Out of scope / no usable branch`, so the case leaves the base. Record contradictions and competing explanations instead of resolving them silently.
5. **Evidence tab.** The evidence ledger (section 6). Every `Yes` needs an Evidence row for that case and code. Exception, counts-only Sheets: an unmoderated study whose Doc reports selections and counts alone has no Evidence tab; there every `Yes` names, in its Evidence locator, a block of that code (declared `Blocks:` in the Codebook) whose cell holds the case's answer.
6. **Counts.** Run `python3 scripts/sheet_contract.py fill-support sheet.json --out sheet.json` so every Codebook support cell is computed from Case Coding.
7. **Decision audit** (one row per research objective), **Cohort why** when it applies, then **Start here** last (sources, counts, coding note, last updated; Status row on test runs).
8. **Check.** Run `python3 scripts/sheet_contract.py validate sheet.json` (or `python3 scripts/analysis_contract.py sheet sheet.json`) and fix every error before moving on.

## 6. The Evidence tab is the evidence ledger

Every quote, observed behavior or analytic note used in a claim gets an Evidence row:

| Ledger field | Evidence column | Required value |
|---|---|---|
| Evidence ID | Evidence ID | Stable unique ID (`E01`); reused, never duplicated, when one item backs several codes |
| Participant / unit | Case key | Deidentified case key from the group tab |
| Source | Source | File, session or response set |
| Source locator | Locator | Exact timestamp, task or section, response ID, row or line |
| Evidence text | Evidence text | Verbatim text in quotation marks, or a precise behavioral description; mark transcription uncertainty |
| Evidence origin | Origin | `observed`, `spontaneous`, `prompted` or `annotation` |
| Attribution certainty | Attribution | `certain`, `probable` or `uncertain`, with the reason in Source check when not certain |
| Claim status | Claim status | `stated` or `inferred`; explain the inference in Code or theme |
| Text form | Representation | `verbatim`, `normalized_verbatim`, `paraphrase` or `observed_description` |
| Scope status | Where it is used | The Doc finding it supports, or `n/a` |

Quotation marks mean verbatim participant speech; moderator and observer notes are copied without quotation marks. Mark paraphrases as paraphrases. Keep three levels apart: **volunteered** (no question pointed at it; Origin `spontaneous`), **open-question** (an answer to an open question such as "what worries you?" before the moderator named the topic; Origin `prompted`) and **topic-prompted** (raised only after the moderator named the topic; Origin `prompted`). Only volunteered evidence is called "unprompted" in the Doc; when a count mixes levels, show the split. In the Doc, write `Participant` plus the case key (`Participant P01`, `Participant G1-P01`); otherwise "they". Never assign a gender the source does not state. A platform label, moderator annotation or analyst note is not participant speech; when an annotation disagrees with what happened, record both and code the outcome from the observed behavior. Prompted evidence remains valid but must not be presented as spontaneous. Observed behavior and self-report remain distinct, and so do recall, in-task report and future intention.

Develop claims upward from the Sheet: `evidence → code → count → finding → bounded interpretation → implication`. Do not skip a rung. Actively seek negative, contradictory and boundary evidence. Every pattern, cluster or theme gets a "But consider" note in the Decision audit's Counterexample or missing data column: the contradicting cases, where it does not hold, and who it does not cover. A pattern with none was probably not looked for hard enough.

## 7. Confidence is multidimensional

Do not attach an unexplained single `High / Medium / Low` label to a finding. For each major claim, rate and justify:

- **source integrity**: clarity and completeness of the underlying passage;
- **attribution certainty**: confidence in who said or did it;
- **evidence directness**: distance between the source and the claim;
- **within-case coherence**: consistency or contradiction within a participant or response;
- **cross-case support**: exact support across independent participants; `N/A` for n=1, never `High` for pilot signals;
- **transferability**: what contexts the evidence may reasonably inform; normally `Not assessable` for n=1.

Use `High`, `Medium`, `Low` or `N/A / Not assessable` per dimension with a short rationale. For pilot signals transferability is low by design: state that once in Limitations, and let the one-line confidence name the weakest of the other five dimensions. Do not average dimensions into false precision. If a summary label is required, it cannot exceed the weakest dimension material to the claim. The full ratings live in the findings packet; the Sheet's Decision audit and the Doc show the weakest dimension in one line.

## 8. Early evidence QA

Before writing the Doc, read and run the **Early Evidence QA** in [quality-gates.md](references/quality-gates.md) against the Sheet. Mechanically verify quote-marked text against the source with `python3 scripts/check_quotes.py --sheet sheet.json --doc findings.md SOURCE_FILE ...` (list the approved source files one by one; a quoted selection written `Participant G1-P02, Q4: selected "No"` is allowed only on an unmoderated counts-only Sheet and must match the selected answer, not a missingness marker or a paraphrase; resolve every `unverified` item before the Doc), then check locators, attribution, scope, evidence origin, stated-versus-inferred status, code fit, counts, contradictions and confidence. Revise or remove failures first, then re-run the sheet check and the quote check.

Then go straight on to the Doc. The researcher reviews the finished Sheet and Doc, not a draft in chat: both carry `DRAFT REAL STUDY` until the researcher says they are final. When they edit or reject a code, count or claim, change the Sheet first, re-run the checks, then the Doc.

## 9. Write the findings Doc from the Sheet

The Doc answers the research questions in as few pages as the evidence allows; the Sheet holds the detail.

- Pick the layout by mode. `pilot_signals` and `multi_session` use the **Needs layout** in [needs-layout.md](references/needs-layout.md), the default since 2026-12-11. It opens with the title, the RACI and a study snapshot (background, objective, key research questions and the test in one sentence, all taken from the research plan), then: summary, the lens lead, one panel per shopper need (Shoppers want to / So it needs to / What's working / Where participants hit friction), what to do first, other findings, How Might We, method. Add `layout` and `needs_report` to the findings packet and render it with `scripts/render_needs_doc.py`. `single_session` keeps Variant A in [instacart-green-analysis-skeleton.md](references/instacart-green-analysis-skeleton.md); Variants P and B there remain the classic layout when the researcher asks for it.
- **Short form:** about 1,200 words of body text (2 pages) for up to 10 participants, not counting tables, the test warning or the Appendix; findings beyond the top 5 go in a one-line-each "Other findings" table. Lead with the at-a-glance table. Each finding is one claim, its support copied from the Codebook (`2 of 3 participants`), one line of analysis, one line of confidence naming the weakest dimension, the mode's next-step line, and one piece of evidence: a quote with its Evidence ID or, on a counts-only Sheet, a sourced selection (see below).
- Lead with what the lens says to lead with (see `lenses.md`): put that **lens lead** (task outcome table, what happened over time, each group's why) directly under the two-line brief, before the at-a-glance table; in the Needs layout it is section 02, right after the goal and summary.
- The first link in the Appendix is the coded Sheet.
- One count per claim: a finding's title, analysis and support line describe the same code and the same `n of N`. A clause that rests on a different count becomes its own line with its own support, or goes.
- For a choice code, the finding names its `choice`; its support is that choice's count over the base (`base 2: Easier 1, Same 1` with `choice: "Easier"` gives `1 of 2 participants`), never the tally string itself.
- Every number in the Doc comes from a Codebook support cell, a Cohort why row, or a plain count of group-tab cells stated as such ("entries logged: 6 of 7 days"); never count from memory or from a group the Sheet does not code.
- Each finding shows one piece of evidence: a quote with its Evidence ID or, when the Doc reports selections and counts only (an unmoderated study with no Evidence tab), a sourced selection or observation with its locator (`Participant G1-P02, Q4: selected "No"`). Every quote in the Doc carries its Evidence ID, so the Evidence tab is on whenever the Doc quotes anyone.
- Verification lines (quotes checked, cases coded) copy the numbers the scripts printed.
- An implication may be to leave something alone ("no action yet, keep watching") when that is what the evidence supports; not every finding needs an action.
- Serialize the findings into a JSON findings packet, give every finding `codes` (primary code first), a `support` copied from the Codebook and, when the Sheet has more than one group, the `group` that support comes from (write per-group results as separate support lines, e.g. `Group 1: 2 of 4 · Group 2: 3 of 5`), and run `python3 scripts/analysis_contract.py validate PACKET.json --sheet sheet.json` before creating the Doc; `--sheet` checks every finding's codes, support count and Evidence IDs against the coded Sheet. The field values are listed in [delivery-routing.md](references/delivery-routing.md); `tests/fixtures/findings_pilot_mock.json` with `tests/fixtures/coded_sheet_mock.json` is a simulated pair for `validate --structure-only --sheet` draft lint; it does not supply an authorized source.

## 10. Final QA and delivery

After early evidence QA and the Doc draft, run the mode-aware final gate in `quality-gates.md`. Use only `Pass`, `Pass with limitation`, `Fail` or `N/A`, with evidence and a reason for every limitation or N/A. Run an independent review when available, without moving deidentified data outside its approved environment: use the repo's `two-reviewer-agent-check` skill where it is installed, giving reviewers the source, the Sheet packet and the draft Doc. Fold confirmed fixes into the Sheet first, then the Doc. If a fix materially changes a claim, its evidence, count, confidence or implication, re-run the checks on that unit and say so in the hand-off.

Do not deliver while any applicable check is `Fail`. A final `Pass with limitation` is acceptable only when the limitation is explicit and does not invalidate the claims.

Then follow the [delivery rules](references/delivery-routing.md), the single authoritative source for artifact types, test labels, placement, creation and verification. Final QA checks the packets before anything is created; reading the created files back is part of delivery, not of final QA. The Sheet is created first (`scripts/build_coded_sheet.py create`, or a Sheets connector), then the Doc (`scripts/render_needs_doc.py create` for the Needs layout, `scripts/render_findings_doc.py create` for the n=1 memo or the classic layout), both private in the researcher's own My Drive (the writers' default) unless the researcher named a folder; do not ask where they should go. End by giving the researcher both links so they can move or share the files. A failed read-back is reported to the researcher, never hidden or retried into a second copy.

## Completion contract

A run is complete only when:

1. the source was deidentified (P01, P02, P03 ...) before it was read, or (transcripts the script cannot strip) the researcher was told once that it reached the chat as written; and the key file was never opened;
2. source quality, provenance, exact scope and guide coverage were recorded;
3. the lens, framing, method, scope and Sheet plan were decided and recorded on the Sheet;
4. the coded Sheet passed source-bound `sheet_contract.py validate` against the immutable intake, with counts computed by `fill-support`;
5. every retained claim traces to Sheet codes, counts and Evidence rows (or, on a counts-only Sheet, to a case and block holding that case's answer);
6. early evidence QA ran before the Doc was written;
7. final mode-aware QA ran, material fixes were re-checked, and no applicable check failed;
8. the Sheet and the Doc were created and verified according to the delivery route.

If a required step could not run, say so precisely. Never report a blocked or skipped step as complete.

## Boundaries and handoffs

- Use `/research-plan` upstream when the research question or study design is not yet defined.
- Use `/mod-guide` for a discussion or usability-session guide, and `/usertesting-script` for an unmoderated script.
- Use `/report` after the researcher has reviewed the analysis when the task is stakeholder storytelling rather than evidence synthesis.
- Use a structured-data analysis workflow for large quantitative tables; this skill is for qualitative evidence.
