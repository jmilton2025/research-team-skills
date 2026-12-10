# Content Rules — Research Plan

This file is the content source of truth for `/research-plan`. Every final Google Doc uses the team's standard research plan template design (bundled in `scripts/team_layout.py`): opening with RACI people chips, the two-column Project Plan Overview, a Phase × Week Research Timeline, and an Appendix with file chips.

**Current contract: 2026-12-03.** It preserves the research rigor added in the June team workshops—decision audit before discovery, sourced existing insights, and minimum evidence to move the decision—in the team's research plan template.

## Canonical order

1. Opening block: breadcrumb (`Area | Topic Research Project Plan | Quarter Year`), title, the **Decision rule:** line, last-updated date, RACI roles (Responsible, Accountable, Consulted, Informed), and a warning banner when applicable.
2. **Project Plan Overview** heading, then Topic and TL;DR Summary of findings: *“To be filled out at the end of the study.”*
3. **Key Information** band: Background, Existing insights, Objectives, Key research questions, Hypotheses, What decisions will be made with this research?
4. **Project Details** band: Method & approach, conditional rows, What does success look like?, Dependencies & guardrails, Deliverable format, Next steps.
5. **Research Timeline** heading and the Phase × Week table, with an italic note.
6. **Appendix** band: Additional UXR docs, Resources from XFN.

In the draft Markdown (`tests/fixtures/team-plan.md`), the overview table's header is `| Section / element | Plan content |` (the older `Approved content` header is still accepted); the header never appears in the Doc. The Appendix rows sit at the end of the overview table under an `APPENDIX` band and the timeline follows the table; the builder places the timeline before the Appendix.

### Emphasis

Bold only the left-column labels, the sub-heads inside a cell (**Business context**, **Motivation for research**, **Leading hypotheses**), the underlined `In scope for now:` line, and hypothesis IDs (`**H1 —**`). Underline lead-in words instead of bolding them (`<u>Why now:</u>`, `<u>The problem:</u>`, `<u>Task success:</u>`). No bold in Existing insights or Objectives.

## Source-use, disclosure, and provenance boundary

Audit the primary decision before discovery. If the answer is already chosen, the plan must reframe an open decision, measure implementation risk honestly, or stop and document the decision as closed; it must not disguise confirmatory work as open research.

Then check that the ask is researchable. Split it into three parts: what a study can answer, what needs analytics or a data partner instead, and what is already a product decision that no finding will change. Plan only the first part. Name the other two in Dependencies & guardrails so the requester can route them; if nothing researchable remains, document the decision as closed instead of writing a plan.

**Connector access is not requester authorization.** The authorization is the researcher's standing one: researchers are authorized to use every internal source they can access for research planning, with **approved AI processing** under the same basis (`references/source-and-delivery-safety.md` §1), so the skill doesn't ask. Record the **intended audience** and **source ACL**, plus **quote/link disclosure** for that audience; the finished plan must not expose a quote, link, or fact beyond the permission of its source. Raw participant-level data (transcripts, recordings, personal data) never enters the plan or a reviewer packet (findings from reports are fine), and restricted-label files are skipped and listed in the final message.

Use only the **minimum necessary** source content. Redact or **de-identify** participant, customer, employee, and confidential business details before local storage or any authorized reviewer handoff. The reviewer receives only minimum necessary, de-identified extracts—never complete source files or participant-level data.

Keep a provenance record for every source used: canonical URL or file ID, owner/system, **source revision** or version, **retrieval timestamp**, and **content hash** when available. Mark unavailable values as unavailable. Claims, quotes, and links in the plan must trace back to that record.

## 1. Opening block

Auto-draft the title and current date. The researcher confirms them on the review page; don't ask separately.

Draft RACI names from the PRD and the signed-in researcher. Pre-fill a role only with a name supplied in this run (the PRD, brief, kickoff notes, or the researcher's answers); the researcher corrects them on the review page. The company directory is used only to find each named person's work email, so the name becomes a people chip; never to add people. A name with no verified email stays plain text (no chip) and is listed in the final message.

Order:

1. Short title-case breadcrumb.
2. Wide, stakeholder-facing research-plan title.
3. The **Decision rule:** line. The builder makes it from the decision row's `Proposed definitions…` bullet; when there is none, it shows the row's first bullet labeled **Proposed decision rule:**. Never write it by hand.
4. `Last updated: [Month Year]`.
5. RACI as four true bullet paragraphs.
6. Warning banner, when applicable.
7. Optional short context note, only for a historical or interpretation caveat the reader needs before the timeline.

Always include all four roles. A role with no confirmed person stays `[TBD — fill in]` as plain text, never a chip.

- **Responsible:** the researcher running the study.
- **Accountable:** the owner of the decision.
- **Consulted:** partners whose expertise shapes the decision.
- **Informed:** people who need the outcome but do not make the decision.

**Group by function, as the team template does.** Within a role, group people who share a function and write the function once, in brackets, after the group's last name, function name only: `Alex Kim, Sam Lee (Product)`; `Jordan Park (Engineering), Riley Chen, Morgan Diaz (Design)`. Never put a team or product name inside the brackets (not `(Product, Checkout Team)`), and never repeat the function after each person (not `Riley Chen (Design), Morgan Diaz (Design)`). People chips use the same size and font as the RACI line text (9pt DM Sans).

If a person listed as Consulted is actually the decision owner, confirm the role and place that person in Accountable instead of leaving the ownership ambiguous. Never carry names over from an older plan or from memory; RACI names come from the PRD and the researcher in this run.

A plan carries a banner only when the person starting the run calls it a test (a mock test, test, demo, pressure scenario, or regression run); otherwise it's a real study with no banner, and nobody is asked which it is. A test on invented inputs (a made-up brief, sample scenario, or fixture) is simulated and includes this prominent line:

> ⚠️ TEST ARTIFACT — mock inputs, not a real study. Do not use as a deliverable.

Any other test, including one on real, authorized project inputs, uses this line instead:

> ⚠️ TEST RUN — real, authorized inputs, created to test the workflow. Not a stakeholder deliverable.

The builder accepts only these two lines; any other line starting with ⚠️ fails.

A mock or test plan also ends with one footer line, copied exactly as the Markdown's last line (a `> ` line). A test on invented inputs uses:

> Demo data — do not cite. Mock inputs, not a real study.

Any other test uses:

> Test run — do not cite. Made to test the workflow, not a stakeholder deliverable.

A real study has no footer. The builder repeats the footer at the end of the HTML, on every printed page, and in the Doc's page footer. `lint`, `publish` and `verify` fail without it; if its em dash (U+2014) has turned into a comma or hyphen, `lint` names the expected line and the first character that differs.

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

Write 3–6 true bullet paragraphs under two sub-heads, **Business context** and **Motivation for research**. Each bullet uses a short underlined lead-in plus one concise explanation. With more than six facts, merge related ones or move in-flight work to Dependencies & guardrails. Check these rules before the review page; the `lint` check flags a count outside 3–6 or a missing Why now. Cover the problem, current state, evidence gap, and relevant product context. Keep implementation detail only when it changes scope or interpretation.

Open Motivation for research with a **Why now** bullet: the sourced reason this study matters at this moment. When no source gives one, write `<u>Why now:</u> [TBD — fill in]` rather than inventing a reason. (`lint` reports a missing Why now as a `FIX OR ACCEPT` line. When the researcher removes it on the review page, it is kept automatically as `[TBD — fill in]`, a rule line, and listed in the final message.) End that bullet with `<u>Strategic fit:</u> [TBD — fill in] (the H2 / OKR priority this supports)` unless a source names the priority, in which case state it and cite it.

Every material claim must cite its source: a link, or the source name and date when no link exists (`Source: kickoff notes, 2026-10-02.`). If a background statement is an interpretation rather than a direct fact, label it as such.

### Existing insights

Include up to five findings that materially shape this study; include fewer when fewer relevant findings exist. Each item must contain:

- one plainly stated insight, not bold, with its scope and caveats in parentheses right after it (for example, “(preliminary, one week)” or “(denominator assumed to be all tagged orders)”);
- a clickable source link, or the source name and date when no link exists; and
- a verbatim supporting quote when the finding rests on a specific line.

Quote marks mean word for word from the cited source artifact (the report, transcript, product requirements document, or doc itself), opened in this run. Never quote internal notes, memory, summaries, trackers, or session notes, and never put quote marks around a paraphrase. Paraphrase and cite instead; if a line can't be checked against its source, paraphrase it. The `lint` check lists every quote of four or more words for confirmation.

Participant-facing task or probe wording is the plan's own script, not a source quote. Write it right after a `Task:` or `Probe:` label, for example Probe: “What did you expect to happen next?”; `lint` then skips it for CONFIRM QUOTE. Any other quoted string of four or more words still needs word-for-word confirmation.

A reader who reads only the first sentence of each insight should still know which figures are preliminary and what each figure is a share of.

Do not treat an in-flight adjacent project as a completed insight. Put it in Background or Dependencies & guardrails as coordination context. If no relevant prior research exists, state: *“No prior user research on [topic] — this is net-new territory.”*

### Objectives

Objectives are statements, not questions. Use bullets, never a numbered list, with no bold; each objective contains:

- a short statement of what the study must establish; and
- at most one sentence explaining what is missing and what decision the objective unlocks.

Do not force exactly three. Use the minimum complete set, usually 2–4. Every objective must pass Anderson’s test: “I need [information] to make [decision] that affects [goal].”

- **At most four.** Each objective turns into several guide questions or tasks, so five or more won't fit one study. Draft at most four and list the deferred ones under Dependencies & guardrails, where the researcher can keep or drop them on the page. The skill never drafts more than four; `lint` flags five or more as `FIX OR ACCEPT`, so a fifth stays only when the researcher keeps it as an accepted exception.
- **Lead with an output verb** that says what the study will produce: *identify*, *evaluate*, *compare*, *describe*, *quantify*, or *prioritize*. Avoid *understand* and *explore*; they never tell the team when the objective is met. `lint` flags an objective led by *Understand*, *Explore*, *To understand* or *To explore* as `FIX OR ACCEPT`.
- **Write each objective as the decision it serves.** “Evaluate whether first-time users can finish the new checkout without help, to decide whether it ships next quarter” beats “Understand checkout.”

### Key research questions

These are broad project-level questions, not interview probes. Use a true bulleted list; each item contains one bold strategic question and, when needed, one sentence of framing.

Do not put TEDW prompts (“Tell me…”, “Explain…”, “Describe…”, “Walk me through…”) here. Those belong in a moderation or discussion guide. Use the minimum complete set and map each question to an objective.

Keep each question open, and don't assume the answer. Open words (*what*, *how*, *where*, *when*, *why*) work better than closed ones (*do*, *does*, *did*, *will*, *would*, *can*, *could*, *should*, *is*, *are*), which invite a yes or no; `lint` flags a question that starts with one as `FIX OR ACCEPT`. A question that presumes the feature is the answer belongs in the decisions row, not here. Rewrite weak drafts before the review page:

| Weak | Stronger |
|---|---|
| Do users like the new dashboard? | Where in the dashboard do people hesitate or backtrack, and what are they trying to find at that moment? |
| Why is sign-up conversion low? | What do people expect to happen during sign-up, and where does the experience differ from that expectation? |
| Will people use saved lists? | How do people keep track of things they plan to come back to today, and what makes that work or fail for them? |

### Hypotheses

Use the heading **Hypotheses** only. Include concise, falsifiable team beliefs that the study can pressure-test. Prefix them `H1`, `H2`, and so on, but do not force a fixed count. Each hypothesis should be grounded in an existing insight, stakeholder belief, or explicit assumption. Label its origin in italics after the statement (the `lint` check flags a hypothesis without one):

- *(Researcher hypothesis, inferred from [source and the specific evidence].)* when the researcher derived it from a source;
- *(Stakeholder assumption, stated by [role] in [source].)* only when a stakeholder actually stated the belief. Never label a researcher inference as a stakeholder assumption.

Before drafting, sort what the inputs and stakeholders believe into **facts** (sourced), **opinions** (someone's stated view) and **guesses** (assumptions nobody has checked). Facts go in Background or Existing insights. Opinions and guesses are hypothesis candidates; start with the ones the decision depends on most and the team is least sure of, and give each its origin label. When a hypothesis predicts an outcome, write it in this form so its success measure stays visible: *“We believe [change] for [these people] will achieve [outcome].”* If the team can't yet state a belief about its users, that calls for open research questions, not a weak hypothesis.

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
| **Method & approach** | Always include. Lead with the minimum valid evidence needed to move the decision. Put each method, phase, or procedure in its own true Google Docs bullet paragraph. Say which key research questions each method answers: cut a method that answers none, and fix a question no method answers. Add a second method only when it answers a question the first can't; don't add one just to triangulate. Close with one bullet that starts `<u>Won't tell us:</u>` and names the method's main blind spot (for example, interviews show what people say, not what they do). Offer a faster/lower-confidence or slower/higher-confidence alternative during approval, with why it was passed over, but include only the chosen approach in the plan. |
| **What does success look like?** | Always include. Define success in the context of the product requirements document (PRD), research question, and decision. A numeric threshold is appropriate only when the evidence supports one; otherwise define the credible evidence or decision-readiness outcome. |
| **Dependencies & guardrails** | Always include. Use true bullet paragraphs for dependencies, sequencing constraints, ethics, privacy, accessibility, decision boundaries, and known interpretation risks. Attach an owner or date when one exists. Add a guardrail that names every preliminary figure the plan cites and states that each is a starting point, not a result. Name the main risks to a clear answer, each with its mitigation (for example, no-shows, a hard-to-recruit segment, an unstable prototype, or a segment the decision depends on that the sample won't cover). Say what the team will do if results are mixed (for example, narrow the decision to the covered segment or run a follow-up round) rather than overstating them. Name any part of the ask that needs analytics or is already a product decision, so the requester can route it. |

### Conditional rows

| Row | Include when |
|---|---|
| **Sample & evaluators** | Include only when relevant: the study recruits participants, uses human evaluators, requires sampling strata, or needs defensible coverage. State behavioral criteria before demographics, sample rationale, exclusions, and evaluator independence where applicable. State precision for the allocation actually planned (proportional, or equal strata re-weighted, which is wider), and say that per-stratum estimates are wider. Mark strata provisional when the source does not define them all, and report very small strata descriptively rather than as rates. Size a qualitative sample per segment the decision depends on, not only in total. Plan for no-shows: recruit enough to cover a 20–30% no-show rate (for example, recruit 7 to seat 5); the planned N stays the seated number. When a screener is in scope, it asks behavioral questions before demographic ones and includes distractor answers, so the target answer can't be guessed. For a small qualitative sample, add one sentence saying what counts as a pattern at the planned n and what is only an illustrative observation; the researcher sets the count (for example: “With 8 participants, an issue seen in 3 or more sessions is reported as a pattern to explore; one seen once or twice is an illustrative observation. Findings are reported as counts, such as 5 of 8, never as bare percentages.”). |
| **Measures & analysis** | Include only when relevant: the decision depends on metrics, scoring, comparison, statistical precision, coding, adjudication, or a defined analysis approach. Put every measure and analysis step in its own true Google Docs bullet paragraph. When the decision is an investment call, include an absolute-impact measure (the rate gap × volume, in affected units per week or month), not rates alone. |
| **Stimuli & protocol** | The study evaluates concepts, designs, tasks, scenarios, content, or benchmark cases. Name counterbalancing or blinding when needed. When matched stimulus sets are compared on time-to-choice or preference, say how item familiarity and image appeal are controlled, and pilot any timed task first (`research-plan-methodology.md` §12). |
| **Recruitment & incentives** | Operational recruiting details materially affect feasibility or ethics. |
| **Data sources & coverage** | Behavioral, log, corpus, benchmark, or secondary-data work requires explicit source and coverage definitions. When secondary data is only a supporting input to a lighter study (for example, an interview study that checks one dashboard), fold it into a Method & approach bullet and leave this row out. Keep the row when the main evidence is log, corpus, benchmark, or secondary data, or when there is more than one source or a coverage gap the reader must know. |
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

Anchor the timeline to the date the decision will be made (a planning cycle, launch review, or roadmap lock): the readout phase lands before it, and if it can't, the deadline rule below applies. When no source names the date, add `Decision date: [TBD — fill in]` to Dependencies & guardrails.

The first phase (usually Week 1) includes a sign-off before any data is analyzed: the decision owner, usually the PM, and the analyst, when one works on the data, agree the proposed outcome definitions and, when the study uses them, who or what is eligible to be counted, the materiality threshold, and the minimum cell size. A threshold set after seeing the results is not a decision rule.

For participant studies, run a pilot session before the main fieldwork, inside one of the four phases (for example, `Week 2: Pilot & sessions | Run one pilot session, adjust the guide, then run the remaining sessions.`). Size the analysis phase to the fieldwork rather than squeezing it into the readout week, and state the ratio in that phase's milestone: about twice the session time (18F's conservative default) or one hour of analysis per two hours of sessions (GOV.UK's lighter rule); see `research-plan-methodology.md` §11.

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

**Figma vs Drive links:** a Figma link isn't a Google file, so it shows as a blue external link, not a file chip. Use the Figma URL when readers have Figma access and need the live design. Add a Drive export (a PDF or image) when some readers lack Figma access or the plan must point to the exact version tested.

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
- RACI in smaller 9pt text with a bold role label, every person as a Google people chip in the same size and font, and each shared function written once in brackets (§1);
- bullets for every list, never numbers, with a little space before and after each list item in the overview cells;
- pale-yellow warning banner (TEST ARTIFACT or TEST RUN) when applicable;
- dark-green title-case bands (Key Information, Project Details, Appendix) and a bold label column;
- the Phase × Week Research Timeline with green bars and a legend note;
- Appendix items as file chips or blue links, every one clickable except “TBD” items;
- the **Decision rule:** line under the title (labeled **Proposed decision rule:** when the decision row has no `Proposed definitions…` bullet);
- for a mock or test run only, the exact “do not cite” footer line on every printed page and in the Doc's page footer;
- every overview row fits on one page: `verify` fails a row that splits across pages. As a rule of thumb, keep a row to about 150 words; if it still splits, trim it or move the detail to the Appendix.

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
- 2026-12-09 (pre-launch QA): a non-researcher is routed to `diy-triage` (or their UX research partner) before any plan is written; the decision audit splits the ask into study, analytics and already-made decisions; objectives are capped at four, lead with output verbs and name the decision they serve; key research questions use open wording, with weak-to-stronger rewrites; hypotheses start from a facts, opinions and guesses sort and may use the “We believe … will achieve …” form; Method & approach maps methods to questions, ends with a Won't tell us bullet and adds methods only when they answer a new question; Dependencies & guardrails names risks to a clear answer with mitigations and a plan for mixed results; Sample & evaluators sizes per segment, plans for no-shows, sets screener hygiene and says what counts as a pattern at the planned n; the Timeline anchors to the decision date, signs off thresholds in Week 1 before analysis, includes a pilot and states an analysis-time ratio; guidance added for matched stimulus sets, timed tasks, folding Data sources & coverage into Method, and Figma vs Drive links. The objective, question, method and timeline ideas were ported from an October 2026 comparison with public research handbooks, rewritten for the team template.
- 2026-12-09 (simulated teammate run): each checkable bullet on the review page gained an “Edit wording” control; `apply` uses the edited wording for a kept item, lists it as `REWORDED` in the corrections, and never brings back an edited item that was left unchecked. A test run that makes no Doc approves its corrections with “Approve the corrections (Recommended)” instead of “Build the Doc” (replaced by the 2026-12-10 entry: no corrections pop-up). Working folders are created owner-only and the bundled scripts write files with mode 0600. A brief shared as a local file or pasted text asks once for the Drive folder when a Doc will be created.
- 2026-12-10 (skill owner's flow decision): after the PRD is shared, the review page is the only stop. There is no kickoff pop-up: the decision is drafted and approved on the page (the Decision audit pop-up appears only for a closed decision), sources are authorized by default with participant-level data and restricted-label files kept out, and the multi-agent check always runs. After the review, rule-required corrections are made without asking and listed in the final message; `gws` is the default write route; a failed Doc is kept and retitled PARTIAL; a name with no verified email stays plain text. RACI groups people by function, written once in brackets, and chips match the RACI text; Objectives and every other list use bullets, with space around list items in the overview cells.
