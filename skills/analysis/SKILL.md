---
name: analysis
description: Use when analyzing qualitative UX research data (moderated usability sessions, interviews, UserTesting or Maze exports, concept tests, diary check-ins), from one transcript to large corpora. Step 1 is always a coded Google Sheet; a short findings Doc is then written from it. Covers pilot signals, affinity synthesis, thematic analysis and tagging; not for moderation guides or final stakeholder storytelling.
---

# UX Research Analysis

Use this skill to turn authorized, deidentified qualitative data into **a coded Google Sheet first, then a short findings Doc written from that Sheet**. The researcher owns the interpretation and final approval; AI extracts, codes, counts, challenges and documents evidence.

## Non-negotiable contract

1. **Do not open or process a source until the pre-ingestion authorization and privacy gate passes.**
2. **Analyze only the exact approved scope.** A request for "five" items is not enough; identify the five tasks, sections, responses, files or line ranges.
3. **Trace every evidence item to an exact source locator and preserve how it was elicited.**
4. **Keep stated evidence separate from inference.** Never invent or silently repair quotes.
5. **Match claim strength to the sample and method.** One session cannot establish a theme, pattern, prevalence, saturation or transferable product recommendation.
6. **Code before you write.** Every finding in the Doc traces to a code, a count and an evidence row in the coded Sheet. No Sheet row, no finding.
7. **Counts come from the Sheet.** Support cells are computed from Case Coding with `fill-support`, never typed by hand.
8. **Run evidence QA before asking the researcher to approve findings.** Do not use researcher approval to discover preventable evidence errors.
9. **Run mode-aware final QA before delivery.** A limitation must stay visible; approval does not convert weak evidence into strong evidence.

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
| 0 | Run `scripts/check_connections.py`; show its banner first | Both lines ✅, or the researcher has the Fix line |
| 1 | Intake metadata without opening sources | Authorization, reuse and deidentification confirmed |
| 2 | Open the approved source; audit quality and scope | No unexpected identifiers; provenance and scope recorded |
| 3 | Pick the **lens** (study type), then route by sample size | Lens and mode named |
| 4 | Propose framing, scope, method and the **Sheet plan** | Researcher approves |
| 5 | Build the **coded Sheet** packet | `sheet_contract.py validate` passes |
| 6 | Early evidence QA on the Sheet | Failures fixed or removed |
| 7 | Researcher reviews the Sheet and draft findings | Approval, read back |
| 8 | Write the **findings Doc** from the Sheet; final QA | No applicable check fails |
| 9 | Create the Sheet and the Doc in the confirmed folder; read both back | Both verified |

## 0. Connection check, first, before any questions

Before anything else, run `python3 scripts/check_connections.py` from this skill's folder, outside the Claude Code sandbox (gws reads the system keychain, which the sandbox blocks). Paste the banner it prints, word for word, as the first lines of your first message. It confirms Gohan is connected and gws is signed in, using one tiny Google Drive metadata call; it reads no research data.

- **✅ both lines:** continue.
- **🔴 a line:** keep the banner visible, give the researcher its **Fix** line, and carry on with the intake steps below. Re-run the check before using the bundled Google writers. If the researcher already has an approved Sheets/Docs connector instead, confirm its access to the named project folder; do not require a second integration.
- **🟡 sandbox:** the check didn't really run. Re-run it outside the sandbox before you report anything to the researcher.

**The researcher's name comes from this check.** The person running the skill is the researcher. Use the name after "signed in as" wherever the deliverables name the researcher. Never use the skill author's name or a name from memory, older projects or these skill files. If the check couldn't read a name, ask: "What name should I put as the researcher?"

## 1. Pre-ingestion authorization and privacy gate

Before reading a pasted transcript, opening an attachment, following a document link, transcribing media or sending content to another tool, gather only metadata:

- data type and volume;
- source location and access method;
- research question and intended audience;
- exact requested scope;
- whether the researcher is authorized to use the data for AI-assisted analysis;
- whether participant consent, company policy and the original collection purpose permit this use;
- whether the source was deidentified **before** being supplied.

Ask for a direct confirmation when any item is unknown. Record the basis, such as `researcher attestation`, an approved protocol or a consent artifact.

### Gate decision

- **Pass:** authorization and permitted use are confirmed, and the supplied source is already deidentified. Continue.
- **Stop:** authorization, reuse scope or deidentification is absent or uncertain. Do not open the source. Ask for an authorized, deidentified replacement or for processing in an organization-approved secure environment.
- An approved local preprocessing tool may redact the source only if it keeps raw content outside model and conversation context. Verify the redacted derivative before analysis.

Never say that raw PII was "scrubbed after receipt." Once raw content has entered model or conversation context, later redaction cannot remove that exposure. If unexpected PII appears after opening a source, do not repeat it; stop analysis, state that the exposure cannot be undone, and request a properly deidentified replacement.

Platform exports often keep contact or payment columns. When those columns arrive already blanked or redacted, keep the column header in the group tab and fill every cell with `[Restricted; not copied]`. Sensitive but task-relevant details (an allergy, a diet) are not identifiers; keep them only where they answer the research question and never next to anything that could identify the person.

## 2. Source, quality and exact-scope audit

After the gate passes, inspect the approved source and record:

- legibility, completeness, truncation, transcription uncertainty and missing stimuli;
- speaker separation and normalized participant IDs;
- consent and provenance evidence, and whether this is a secondary-use analysis;
- residual direct or contextual identifiers;
- exact included and excluded source units;
- which guide questions or tasks were asked in which session (this becomes the Question map and the `[Not asked]` markers).

Define scope with stable locators: task or section IDs, question IDs, response IDs, timestamps, page or paragraph IDs, row IDs or line ranges. If the source has none, assign stable IDs before analysis. Record exclusions explicitly. Do not draw evidence from material outside the approved scope, even when it is in the same file.

Minor transcription uncertainty may remain if it is flagged at the affected evidence item. Material ambiguity, uncertain speaker attribution or residual identifiers block analysis of that passage.

## 3. Pick the lens, then route by sample size

**Study type first.** Read [lenses.md](references/lenses.md) and pick one lens: `usability`, `interview`, `unmoderated`, `concept_test` or `diary_checkin`. The lens sets what a group tab, a row and a block column mean, which evidence lanes exist, and what the Doc leads with. Ask the researcher only when two lenses fit equally well, in one question with the recommended lens first.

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

## 4. Approve framing, method, scope and the Sheet plan

Before substantive analysis, show one compact proposal containing:

- research question and audience;
- data, sample and exact included and excluded scope;
- lens, recommended mode and methodological variant;
- **Sheet plan:** group tabs and what a row is, whether Cohort why and Evidence are on, and a first list of 4–15 draft codes tied to the research questions;
- unit of analysis and intended claim language;
- known data-quality, consent or secondary-use limitations;
- approval cadence.

Ask the researcher to approve or revise the proposal. For **n=1–4**, consolidate these decisions into one pre-analysis approval by default and plan one approval of the QA-checked Sheet and draft. Offer unit-by-unit review when the researcher wants it or when risk and ambiguity make it useful. For larger studies, grouped or unit-by-unit approval is appropriate; a researcher may request one whole-draft review.

Do not add a separate style-selection gate. Formatting and publication decisions happen only after the analysis is approved.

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

Develop claims upward from the Sheet: `evidence → code → count → finding → bounded interpretation → implication`. Do not skip a rung. Actively seek negative, contradictory and boundary evidence.

## 7. Confidence is multidimensional

Do not attach an unexplained single `High / Medium / Low` label to a finding. For each major claim, rate and justify:

- **source integrity**: clarity and completeness of the underlying passage;
- **attribution certainty**: confidence in who said or did it;
- **evidence directness**: distance between the source and the claim;
- **within-case coherence**: consistency or contradiction within a participant or response;
- **cross-case support**: exact support across independent participants; `N/A` for n=1, never `High` for pilot signals;
- **transferability**: what contexts the evidence may reasonably inform; normally `Not assessable` for n=1.

Use `High`, `Medium`, `Low` or `N/A / Not assessable` per dimension with a short rationale. For pilot signals transferability is low by design: state that once in Limitations, and let the one-line confidence name the weakest of the other five dimensions. Do not average dimensions into false precision. If a summary label is required, it cannot exceed the weakest dimension material to the claim. The full ratings live in the findings packet; the Sheet's Decision audit and the Doc show the weakest dimension in one line.

## 8. Early evidence QA, then researcher approval

Before showing findings for approval, read and run the **Early Evidence QA** in [quality-gates.md](references/quality-gates.md) against the Sheet. Mechanically verify quote-marked text against the source with `python3 scripts/check_quotes.py --sheet sheet.json --doc findings.md SOURCE_FILE ...` (list the approved source files one by one; a quoted selection written `Participant G1-P02, Q4: selected "No"` is allowed only on an unmoderated counts-only Sheet and must match the selected answer, not a missingness marker or a paraphrase; resolve every `unverified` item before approval), then check locators, attribution, scope, evidence origin, stated-versus-inferred status, code fit, counts, contradictions and confidence. Revise or remove failures first, then re-run the sheet check and the quote check.

Then present the QA-checked Sheet and draft findings:

- **n=1–4:** one consolidated approval by default, with an optional unit-by-unit path;
- **n=5+:** grouped or unit-by-unit approval, with a whole-draft option;
- show what is approved, revised, excluded and still uncertain;
- never interpret a partial selection as permission to silently drop the rest; read back the change.

The researcher may edit or reject any code, count or claim. Approval locks the analytic meaning, not hidden evidence defects.

## 9. Write the findings Doc from the Sheet

The Doc answers the research questions in as few pages as the evidence allows; the Sheet holds the detail.

- Pick the variant in [instacart-green-analysis-skeleton.md](references/instacart-green-analysis-skeleton.md) by mode: Variant A (`single_session`), Variant P (`pilot_signals`), Variant B (`multi_session`).
- **Short form:** about 1,200 words of body text (2 pages) for up to 10 participants, not counting tables, the test warning or the Appendix; findings beyond the top 5 go in a one-line-each "Other findings" table. Lead with the at-a-glance table. Each finding is one claim, its support copied from the Codebook (`2 of 3 participants`), one line of analysis, one line of confidence naming the weakest dimension, the mode's next-step line, and one piece of evidence: a quote with its Evidence ID or, on a counts-only Sheet, a sourced selection (see below).
- Lead with what the lens says to lead with (see `lenses.md`): put that **lens lead** (task outcome table, what happened over time, each group's why) directly under the two-line brief, before the at-a-glance table.
- The first link in the Appendix is the coded Sheet.
- One count per claim: a finding's title, analysis and support line describe the same code and the same `n of N`. A clause that rests on a different count becomes its own line with its own support, or goes.
- For a choice code, the finding names its `choice`; its support is that choice's count over the base (`base 2: Easier 1, Same 1` with `choice: "Easier"` gives `1 of 2 participants`), never the tally string itself.
- Every number in the Doc comes from a Codebook support cell, a Cohort why row, or a plain count of group-tab cells stated as such ("entries logged: 6 of 7 days"); never count from memory or from a group the Sheet does not code.
- Each finding shows one piece of evidence: a quote with its Evidence ID or, when the Doc reports selections and counts only (an unmoderated study with no Evidence tab), a sourced selection or observation with its locator (`Participant G1-P02, Q4: selected "No"`). Every quote in the Doc carries its Evidence ID, so the Evidence tab is on whenever the Doc quotes anyone.
- Verification lines (quotes checked, cases coded) copy the numbers the scripts printed.
- Serialize the approved findings into a JSON findings packet, give every finding `codes` (primary code first), a `support` copied from the Codebook and, when the Sheet has more than one group, the `group` that support comes from (write per-group results as separate support lines, e.g. `Group 1: 2 of 4 · Group 2: 3 of 5`), and run `python3 scripts/analysis_contract.py validate PACKET.json --sheet sheet.json` before creating the Doc; `--sheet` checks every finding's codes, support count and Evidence IDs against the coded Sheet. The field values are listed in [delivery-routing.md](references/delivery-routing.md); `tests/fixtures/findings_pilot_mock.json` with `tests/fixtures/coded_sheet_mock.json` is a complete matched pair that passes `validate --sheet`.

## 10. Final QA and delivery

After researcher approval, run the mode-aware final gate in `quality-gates.md`. Use only `Pass`, `Pass with limitation`, `Fail` or `N/A`, with evidence and a reason for every limitation or N/A. Run an independent review when available, without moving deidentified data outside its approved environment: use the repo's `two-reviewer-agent-check` skill where it is installed, giving reviewers the source, the Sheet packet and the draft Doc. Fold confirmed fixes into the Sheet first, then the Doc. If a fix materially changes an approved claim, its evidence, count, confidence or implication, return only that unit for reapproval.

Do not deliver while any applicable check is `Fail`. A final `Pass with limitation` is acceptable only when the limitation is explicit and does not invalidate the claims.

Then follow the [delivery rules](references/delivery-routing.md), the single authoritative source for artifact types, test labels, destination confirmation, creation and verification. Final QA checks the packets before anything is created; reading the created files back is part of delivery, not of final QA. The Sheet is created first (`scripts/build_coded_sheet.py create`, or a Sheets connector), then the Doc, both in the same confirmed folder. A failed read-back is reported to the researcher, never hidden or retried into a second copy.

## Completion contract

A run is complete only when:

1. pre-ingestion authorization, reuse and deidentification were confirmed before the source was opened;
2. source quality, provenance, exact scope and guide coverage were recorded;
3. the lens was named and the researcher approved the framing, method, scope and Sheet plan;
4. the coded Sheet passed `sheet_contract.py validate`, with counts computed by `fill-support`;
5. every retained claim traces to Sheet codes, counts and Evidence rows (or, on a counts-only Sheet, to a case and block holding that case's answer);
6. early evidence QA ran before findings approval, and the researcher approved the QA-checked analysis;
7. final mode-aware QA ran, material fixes were reapproved, and no applicable check failed;
8. the Sheet and the Doc were created and verified according to the delivery route.

If a required step could not run, say so precisely. Never report a blocked or skipped step as complete.

## Boundaries and handoffs

- Use `/research-plan` upstream when the research question or study design is not yet defined.
- Use `/mod-guide` for a discussion or usability-session guide, and `/usertesting-script` for an unmoderated script.
- Use `/report` after the analysis is approved when the task is stakeholder storytelling rather than evidence synthesis.
- Use a structured-data analysis workflow for large quantitative tables; this skill is for qualitative evidence.
