# Content Rules — Research Plan

This file is the content source of truth for `/research-plan`. Every final Google Doc uses the team's standard research plan template design (bundled in `scripts/team_layout.py`): opening with RACI people chips, the two-column Project Plan Overview, a Phase × Week Research Timeline, and an Appendix with file chips.

**Current contract: 2026-12-03.** It preserves the research rigor added in the June team workshops—decision audit before discovery, sourced existing insights, and minimum evidence to move the decision—in the team's research plan template.

## Canonical order

1. Opening block: breadcrumb (`Area | Topic Research Project Plan | Quarter Year`), title, last-updated date, RACI roles (Responsible, Accountable, Consulted, Informed), and a warning banner when applicable.
2. **Project Plan Overview** heading, then Topic and TL;DR Summary of findings: *“To be filled out at the end of the study.”*
3. **Key Information** band: Background, Existing insights, Objectives, Key research questions, Hypotheses, What decisions will be made with this research?
4. **Project Details** band: Method & approach, conditional rows, What does success look like?, Dependencies & guardrails, Deliverable format, Next steps.
5. **Research Timeline** heading and the Phase × Week table, with an italic note.
6. **Appendix** band: Additional UXR docs, Resources from XFN.

In the draft Markdown (`tests/fixtures/team-plan.md`), the Appendix rows sit at the end of the overview table under an `APPENDIX` band and the timeline follows the table; the builder places the timeline before the Appendix.

### Emphasis

Bold only the left-column labels, the sub-heads inside a cell (**Business context**, **Motivation for research**, **Leading hypotheses**), the underlined `In scope for now:` line, and hypothesis IDs (`**H1 —**`). Underline lead-in words instead of bolding them (`<u>Why now:</u>`, `<u>The problem:</u>`, `<u>Task success:</u>`). No bold in Existing insights or Objectives.

## Source-use, disclosure, and provenance boundary

Audit the primary decision before discovery. If the answer is already chosen, the plan must reframe an open decision, measure implementation risk honestly, or stop and document the decision as closed; it must not disguise confirmatory work as open research.

**Connector access is not requester authorization.** Before discovery, confirm requester authority and **approved AI processing** for every non-public source or bounded source class. Record the **intended audience** and **source ACL**, plus **quote/link disclosure** permission; the finished plan must not expose a quote, link, or fact beyond the permission of its source.

Use only the **minimum necessary** source content. Redact or **de-identify** participant, customer, employee, and confidential business details before local storage or any authorized reviewer handoff. The reviewer receives only permitted, de-identified extracts—not complete source files by default. If processing or reviewer access is not authorized, use the critique-only path without handing off source content.

Keep a provenance record for every source used: canonical URL or file ID, owner/system, **source revision** or version, **retrieval timestamp**, and **content hash** when available. Mark unavailable values as unavailable. Claims, quotes, and links in the plan must trace back to that record.

## 1. Opening block

Auto-draft the title and current date. Ask for one simple confirmation rather than asking the researcher to compose each field.

Draft RACI names from the PRD and the signed-in researcher. Pre-fill a role only with a name supplied in this run (the PRD, brief, kickoff notes, or the researcher's answers); the researcher corrects them at kickoff or on the review page. The company directory is used only to find each named person's work email, so the name becomes a people chip; never to add people.

Order:

1. Short title-case breadcrumb.
2. Wide, stakeholder-facing research-plan title.
3. `Last updated: [Month Year]`.
4. RACI as four true bullet paragraphs.
5. Warning banner, when applicable.
6. Optional short context note, only for a historical or interpretation caveat the reader needs before the timeline.

Always include all four roles. Unknown names use `[TBD — fill in]`.

- **Responsible:** the researcher running the study.
- **Accountable:** the owner of the decision.
- **Consulted:** partners whose expertise shapes the decision.
- **Informed:** people who need the outcome but do not make the decision.

If a person listed as Consulted is actually the decision owner, confirm the role and place that person in Accountable instead of leaving the ownership ambiguous. Never carry names over from an older plan or from memory; RACI names come from the PRD and the researcher in this run.

A plan carries a banner only when the person starting the run calls it a test (a mock test, test, demo, pressure scenario, or regression run); otherwise it's a real study with no banner, and nobody is asked which it is. A test on invented inputs (a made-up brief, sample scenario, or fixture) is simulated and includes this prominent line:

> ⚠️ TEST ARTIFACT — mock inputs, not a real study. Do not use as a deliverable.

Any other test, including one on real, authorized project inputs, uses this line instead:

> ⚠️ TEST RUN — real, authorized inputs, created to test the workflow. Not a stakeholder deliverable.

The builder accepts only these two lines; any other line starting with ⚠️ fails.

## 2. Topic and TL;DR

### Topic

Use one high-level sentence that states the user or evidence gap and the decision the study will support. Lead with why the study matters before naming its mechanics.

### TL;DR summary of findings

At planning time, insert exactly:

> *To be filled out at the end of the study.*

Do not ask the researcher to predict findings before the study.

## 3. Research Timeline

Every plan has a Research Timeline after the Project Plan Overview, built from four phases:

- each phase is `Week N: Short name | one-sentence milestone` (use `Weeks N–M:` for a span, and `Day N:` or `Month N:` only when the study runs in days or months);
- the Doc shows one row per phase (`Phase 1: Short name` …), one column per week, and a green bar in each phase's period, with the milestone in its first green cell;
- an italic note follows the table: the main timing dependency, then the legend “Green = target dates.”;
- milestones are study-specific, never copied from another study; detailed dependencies belong in Dependencies & guardrails.

## 4. Key Information

Use these rows in this order:

1. Background.
2. Existing insights.
3. Objectives.
4. Key research questions.
5. Hypotheses.
6. What decisions will be made with this research?

### Background

Write 3–6 true bullet paragraphs under two sub-heads, **Business context** and **Motivation for research**. Each bullet uses a short underlined lead-in plus one concise explanation. With more than six facts, merge related ones or move in-flight work to Dependencies & guardrails. Check these rules before the Background pop-up; the `lint` check flags a count outside 3–6 or a missing Why now. Cover the problem, current state, evidence gap, and relevant product context. Keep implementation detail only when it changes scope or interpretation.

Open Motivation for research with a **Why now** bullet: the sourced reason this study matters at this moment. When no source gives one, write `<u>Why now:</u> [TBD — fill in]` rather than inventing a reason. (`lint` reports a missing Why now as a `FIX OR ACCEPT` line, so a researcher who removes it on the review page can accept that.) End that bullet with `<u>Strategic fit:</u> [TBD — fill in] (the H2 / OKR priority this supports)` unless a source names the priority, in which case state it and cite it.

Every material claim must cite its source: a link, or the source name and date when no link exists (`Source: kickoff notes, 2026-10-02.`). If a background statement is an interpretation rather than a direct fact, label it as such.

### Existing insights

Include up to five findings that materially shape this study; include fewer when fewer relevant findings exist. Each item must contain:

- one plainly stated insight, not bold, with its scope and caveats in parentheses right after it (for example, “(preliminary, one week)” or “(denominator assumed to be all tagged orders)”);
- a clickable source link, or the source name and date when no link exists; and
- a verbatim supporting quote when the finding rests on a specific line.

Quote marks mean word for word from the cited source artifact (the report, transcript, product requirements document, or doc itself), opened in this run. Never quote internal notes, memory, summaries, trackers, or session notes, and never put quote marks around a paraphrase. Paraphrase and cite instead; if a line can't be checked against its source, paraphrase it. The `lint` check lists every quote of four or more words for confirmation.

A reader who reads only the first sentence of each insight should still know which figures are preliminary and what each figure is a share of.

Do not treat an in-flight adjacent project as a completed insight. Put it in Background or Dependencies & guardrails as coordination context. If no relevant prior research exists, state: *“No prior user research on [topic] — this is net-new territory.”*

### Objectives

Objectives are statements, not questions. Use a numbered list, with no bold; each objective contains:

- a short statement of what the study must establish; and
- at most one sentence explaining what is missing and what decision the objective unlocks.

Do not force exactly three. Use the minimum complete set, usually 2–4. Every objective must pass Anderson’s test: “I need [information] to make [decision] that affects [goal].”

### Key research questions

These are broad project-level questions, not interview probes. Use a true bulleted list; each item contains one bold strategic question and, when needed, one sentence of framing.

Do not put TEDW prompts (“Tell me…”, “Explain…”, “Describe…”, “Walk me through…”) here. Those belong in a moderation or discussion guide. Use the minimum complete set and map each question to an objective.

### Hypotheses

Use the heading **Hypotheses** only. Include concise, falsifiable team beliefs that the study can pressure-test. Prefix them `H1`, `H2`, and so on, but do not force a fixed count. Each hypothesis should be grounded in an existing insight, stakeholder belief, or explicit assumption. Label its origin in italics after the statement (the `lint` check flags a hypothesis without one):

- *(Researcher hypothesis, inferred from [source and the specific evidence].)* when the researcher derived it from a source;
- *(Stakeholder assumption, stated by [role] in [source].)* only when a stakeholder actually stated the belief. Never label a researcher inference as a stakeholder assumption.

Do not combine hypotheses with a second category of stakeholder questions. If no hypothesis is grounded in evidence or an explicit stakeholder assumption, keep the row and state: *“No hypotheses confirmed at planning time.”* Do not invent one to fill the space.

### What decisions will be made with this research?

Use true bullet paragraphs. Each item must be a real fork: a different finding produces a different action. Name the owner or affected decision when useful. If the answer cannot change behavior, sharpen or remove the item.

Define each decision outcome once, in this row, as a bullet with an underlined lead-in: `<u>Proposed definitions, to confirm with the decision owner in Week 1:</u> go = …; narrow = …; no-go = …`. Use the study's own outcome names when they differ. Reuse those exact terms, unchanged, in Topic, Key research questions, What does success look like?, Deliverables, the Timeline, and Next steps; do not introduce synonyms such as “fund” or “drop” elsewhere.

Do not add a research-priorities or themes row.

## 5. Project Details

`Method & approach` is the core row. Add other rows only when the PRD, approved research questions, or study type makes them useful. Do not emit empty or irrelevant methodology fields merely because they exist in another plan.

### Core rows

| Row | Rule |
|---|---|
| **Method & approach** | Always include. Lead with the minimum valid evidence needed to move the decision. Put each method, phase, or procedure in its own true Google Docs bullet paragraph. Offer a faster/lower-confidence or slower/higher-confidence alternative during approval, but include only the chosen approach in the plan. |
| **What does success look like?** | Always include. Define success in the context of the product requirements document (PRD), research question, and decision. A numeric threshold is appropriate only when the evidence supports one; otherwise define the credible evidence or decision-readiness outcome. |
| **Dependencies & guardrails** | Always include. Use true bullet paragraphs for dependencies, sequencing constraints, ethics, privacy, accessibility, decision boundaries, and known interpretation risks. Attach an owner or date when one exists. Add a guardrail that names every preliminary figure the plan cites and states that each is a starting point, not a result. |

### Conditional rows

| Row | Include when |
|---|---|
| **Sample & evaluators** | Include only when relevant: the study recruits participants, uses human evaluators, requires sampling strata, or needs defensible coverage. State behavioral criteria before demographics, sample rationale, exclusions, and evaluator independence where applicable. State precision for the allocation actually planned (proportional, or equal strata re-weighted, which is wider), and say that per-stratum estimates are wider. Mark strata provisional when the source does not define them all, and report very small strata descriptively rather than as rates. |
| **Measures & analysis** | Include only when relevant: the decision depends on metrics, scoring, comparison, statistical precision, coding, adjudication, or a defined analysis approach. Put every measure and analysis step in its own true Google Docs bullet paragraph. When the decision is an investment call, include an absolute-impact measure (the rate gap × volume, in affected units per week or month), not rates alone. |
| **Stimuli & protocol** | The study evaluates concepts, designs, tasks, scenarios, content, or benchmark cases. Name counterbalancing or blinding when needed. |
| **Recruitment & incentives** | Operational recruiting details materially affect feasibility or ethics. |
| **Data sources & coverage** | Behavioral, log, corpus, benchmark, or secondary-data work requires explicit source and coverage definitions. |
| **Platforms & tools** | Tool choice changes study execution, access, security, or handoff. |

Use the study’s language for any additional conditional row. Do not create generic rows that add no decision value.

Prevent conditional-row duplication by keeping each fact in one primary row. Coverage and evaluator criteria belong in Sample & evaluators; procedure, calibration, sequencing, and blinding belong in Method & approach; source provenance and corpus boundaries belong in Data sources & coverage; presentation and task-order rules belong in Stimuli & protocol. If a conditional row would only repeat another row, omit it.

### Adaptive examples

- An interview study usually needs Sample & evaluators, Stimuli & protocol only if stimuli exist, and may not need Measures & analysis.
- A human/model calibration study usually needs Sample & evaluators plus Measures & analysis, but may not need participant recruitment or compensation.
- A log analysis may need Data sources & coverage and Measures & analysis, but no Sample & evaluators row if there are no human participants or raters.
- A quick concept review may need Stimuli & protocol and Sample & evaluators, with a qualitative success definition rather than a universal threshold.

## 6. Deliverables & Next Steps

Use these rows, at the end of Project Details:

1. Deliverable format.
2. Next steps.

The timeline is the separate Research Timeline (section 3), not a row.

### Deliverable format

Open with the underlined bold `In scope for now:` line. Name what stakeholders will receive, not merely a file type. Put each artifact in its own true Google Docs bullet paragraph and connect it to the decision or objective it serves.

Use **Deliverable format** as the label.

### Timeline

Write exactly four phases, each as `Week N: Short name | one-sentence milestone` (a range such as `Weeks 2–3:` works, and `Day N:` or `Month N:` fit shorter or longer studies). `scripts/team_layout.py` turns them into the Phase × Week Research Timeline table, with a green bar in each phase's period. Make each milestone study-specific:

- a short phase plan for exploratory or technical evaluation work;
- recruiting, fieldwork, synthesis, and readout milestones for participant studies;
- a Research Operations (ResOps) recruiting lead-time note, in Dependencies & guardrails, only when the standard recruiting workflow applies.

Don't force generic recruiting milestones into a study that doesn't recruit. If the minimum valid design cannot fit the requested deadline, require a choice: descope the decision or evidence need, extend the timeline, or pause/escalate the study. Record the accepted tradeoff in Dependencies & guardrails; do not silently compress the design below validity.

### Next steps

List immediate actions required to start the study, each as a true bullet paragraph. Include owners or dates when known. Do not repeat the full timeline.

## 7. Appendix

The Appendix contains exactly two rows:

1. **Additional UXR docs** (“UXR” means UX research).
2. **Resources from XFN** (“XFN” means cross-functional partners).

### Additional UXR docs

Include prior studies and research-owned artifacts such as the research brief, moderation guide, screener, survey instrument, analysis workspace, consent language, and final report. Prune the list to the approved method. Do not invent placeholder artifacts the study will never use.

### Resources from XFN

“XFN” means cross-functional partners. Include partner-owned inputs such as the product requirements document, design files, technical framework, scorecard, experiment plan, requirements, and kickoff notes.

Auto-carry every relevant document surfaced in the kickoff inputs into one of these two rows. Every item must be clickable: Google files become file chips, everything else is a blue, underlined link. Plain text is for unresolved items only: use `TBD - …` (or `[TBD — fill in]`). If nothing was selected for a required Appendix row, keep its single `TBD - fill in` item. For a pasted source without a link, or a future artifact, use that TBD convention with the source/date or “to be created”; do not create fake links.

Nothing follows these two Appendix rows.

## 8. Bullet and prose rules

- Use actual list paragraphs in the Google Doc—true Google Docs bullets—not typed bullet glyphs, arrow chains, or dense sentences separated by semicolons.
- In the intermediate markdown, use separate `- ` lines. After import, apply and verify list formatting inside table cells with Google Docs editing tools.
- Methods, phases, sample criteria, measures, analysis steps, dependencies, guardrails, deliverables, timeline phases, and next steps each receive separate bullets when there is more than one item.
- Every bullet must make sense on its own.
- Use bold lead-ins sparingly to support scanning. Bold the decision-driving words, not every label or full paragraph.
- Preserve clickable source links. Never invent one. When a source has no link, cite it by name and date on each bullet (`Source: kickoff notes, 2026-10-02.`) and note that no link exists only once, in Resources from XFN; don't repeat “link unavailable” tags through the plan.
- Write for the stakeholder, not the pipeline. Leave out internal workflow terms (for example, “source gate”). Define an internal tool or system name in plain English on first use; when you don't know what it does, write `[TBD — fill in] plain-English description` instead of guessing.
- State past decisions only when a source records them. Without a source, write “out of scope for this plan” rather than “was descoped” or “was decided.”

## 9. Study-type adaptation

| Study type | Likely adaptations |
|---|---|
| **In-depth interview (IDI) / generative** | Narrative objectives and questions; behavioral Sample & evaluators; no task metrics unless the decision requires them. Typical N=6–12 for a reasonably homogeneous sample. |
| **Moderated usability** | Task-oriented Stimuli & protocol; task-level evidence in Measures & analysis; typical N=5 for one group, 3–4 per group for two groups, 3 per group for three or more (Nielsen, 2000 — see `research-plan-methodology.md` §5). Going above that is a judgment call; state the reason in the plan (e.g., each finding must hold within every group, or a no-show buffer) rather than citing a range. |
| **Unmoderated usability** | Larger sample; task success, time, and post-task ease measures when relevant. |
| **Survey** | Measures & analysis includes population, precision, confidence interval, and weighting assumptions when used. |
| **Diary study** | Timeline reflects setup, longitudinal fieldwork, check-ins, and synthesis; protocol includes entry cadence. |
| **Concept test** | Stimulus handling, order effects, comparison logic, and a contextual success definition. |
| **Mixed method** | Separate sample and analysis logic by strand; state when and how the evidence is integrated. |
| **Human/model evaluation** | Evaluator independence, calibration versus blind validation, adjudication, coverage, and decision-specific success evidence. |

## 10. Team template visual contract

Every final Google Doc is built by `scripts/team_layout.py` (`html` → `publish` → `verify`):

- landscape letter pages, fixed column widths, and a little space after every section;
- gray DM Serif Display breadcrumb, dark-green DM Serif Display title, DM Sans body;
- RACI in smaller text with a bold role label and every person as a Google people chip;
- pale-yellow warning banner (TEST ARTIFACT or TEST RUN) when applicable;
- dark-green title-case bands (Key Information, Project Details, Appendix) and a bold label column;
- the Phase × Week Research Timeline with green bars and a legend note;
- Appendix items as file chips or blue links, every one clickable except “TBD” items.

If the connected Google Docs environment can't apply or verify this layout, **block completion** and preserve the approved draft for retry.

## Source history

- 2026-05-12: objectives, broad research-question distinction, and scannable content patterns established.
- 2026-06-02: discovery-first workflow, verbatim sourcing, decision audit, minimum-evidence methodology, and critique handoff added from the team workshop.
- 2026-09-23: approved Leadership structure adopted after an end-to-end mock test; fields made adaptive; Deliverables & Next Steps separated; Appendix restricted.
- 2026-09-23: the mock exposed visual drift in the portable fallback; the exact Option 4 — Leadership timeline, typography, colors, geometry, formatter, and hard verification gate became mandatory for every final Doc.
- 2026-09-29: source authorization, minimization, provenance, destination ACL, reviewer-handoff, idempotent-write, revision-binding, and partial-document safety gates added.
- 2026-10-02: an end-to-end mock produced the approved standard deliverable. Adopted from it: the `Timing | Leadership milestone` header with `Week N: Short name` labels (enforced by the parser); a Why now bullet and strategic-fit placeholder in Background; scoped and caveated insight headings; origin-labeled hypotheses; decision outcomes defined once and reused; name-and-date citations for unlinked sources; plain stakeholder language; design-specific sample precision; absolute impact for investment decisions; and inspection of every rendered page.
- 2026-10-02 (same-day revision, after review of the approved Doc): the 24-character label cap would have rejected the approved Doc's own 27-character first label, which fit on one line. The parser now measures printed width (134pt maximum) instead of counting characters. The researcher now confirms the key RACI people and can add more, replacing the directory search. The connection check moved to the start of the run so that a signed-out connection, such as Glean, is flagged immediately.
- 2026-10-03 (live test run on real, authorized inputs): a TEST RUN banner joined the TEST ARTIFACT banner, chosen by a run-type question asked only for tests. Timeline milestones are now measured against the 544.4pt cell width, and a `timeline` check runs before the Timeline approval instead of at Doc creation. Background and hypothesis rules are checked before each pop-up and again by a `lint` check at assembly, and a Background with no sourced reason for the timing opens with `**Why now:** [TBD — fill in]`; quote marks now require the source artifact itself, never internal notes. The multi-agent review is offered once, with a skip option and a standard critique-only disclosure. A `send` helper applies Google Docs batches through `gws` without putting them in a shell command, and the manifest now fails if the skill files change mid-run.
- 2026-10-05: the run-type question was removed; a run is a test only when the person starting it says so, and the banner follows from that. The Option 4 — Leadership layout is stated as the automatic default for every final Doc, never replaced by a researcher's personal default template. Recovery rules gained explicit limits: one rerun of a failed reviewer, one re-import after a malformed import, three correction rounds, then a standard blocked result.
- 2026-12-03 (live teammate-view test on a real PRD): a PRD may be read under the researcher-shared PRD basis in the source and delivery safety reference; the kickoff drops the Drive question (the Doc goes in the PRD's folder) and names the multi-agent check's two agents; the review page became six short screens with unchecked checkboxes, Recommended only on methodology and timeline choices, and a comment box per block; after the review, Claude shows only the corrections for approval; the final Doc moved from the Option 4 layout to the team's research plan template, with people chips, file chips, a four-phase timeline, underlined lead-ins, and a clickable-Appendix check.
- 2026-12-09 (simulated teammate run): each checkable bullet on the review page gained an “Edit wording” control; `apply` uses the edited wording for a kept item, lists it as `REWORDED` in the corrections, and never brings back an edited item that was left unchecked. A test run that makes no Doc approves its corrections with “Approve the corrections (Recommended)” instead of “Build the Doc”. Working folders are created owner-only and the bundled scripts write files with mode 0600. A brief shared as a local file or pasted text asks once for the Drive folder when a Doc will be created.
