---
name: research-plan
description: Use when a UX researcher is planning a new study, converting a brief or product requirements document into a research plan, or needs decision-focused objectives, methods, sampling, analysis, timing, and deliverables.
---

# Research Plan

Build a stakeholder-ready research plan collaboratively. Read the product requirements document (PRD) the researcher shares, ground the plan in existing evidence, audit the decision it must inform, recommend the minimum valid method, and let the researcher approve the plan on a short step-by-step review page. Every real run that passes the decision audit ends with a verified Google Doc in the team's research plan template design, in the same Drive folder as the PRD; a run stopped at the decision audit ends with a closed-decision note instead, and a run stopped at the who-is-asking check ends with the hand-off to `diy-triage` (or the pointer to a UX research partner).

## Completion contract

A run is complete only when all of the following are true:

1. Existing context has been searched and sourced.
2. The researcher has approved the plan on the review page, Topic and decision row included (or, where the page can't open, section by section). The corrections the rules require are made after it without asking and listed in the final message.
3. The critique pass has run, and the two-reviewer check has run when it is installed and the researcher didn't skip it; otherwise the run is critique-only. Exactly one Step 5 review status is recorded and repeated word for word: `two-reviewer check complete`, `self-review only — independent reviewers unavailable here`, or the critique-only status for a skip, a missing skill, or a failed check. Confirmed fixes are folded in.
4. The Google Drive destination is the PRD's folder, or another folder the researcher named.
5. The plan has gone through the **copyedit → HTML → publish → verify → render** pipeline: `scripts/team_layout.py` runs `lint`, `html`, `publish` and `verify`, and the render is a PDF export of the Doc (Step 6).
6. The team template layout has passed `verify`, every rendered page has been inspected, and a working Google Doc link has been returned.

Two earlier endings are also complete runs, with no Doc: the who-is-asking stop and the closed-decision note (both in Step 1).

The quality checks run before the Google Doc is drafted. Markdown is an intermediate representation, not the completed deliverable. A test run stays out of Drive unless the tester explicitly asks for a test document; without one, it ends with the approved Markdown, lists the corrections, and says no Doc was created.

## Flow overview

| Step | Work | Completion gate |
|---|---|---|
| **1** | Check who is asking (a non-researcher is routed to `diy-triage` and the run stops) → run `scripts/check_connections.py` and show its Gohan + gws banner at the top of the first message → check the other connections → **read the shared PRD right away** and draft the decision and RACI from it → set the run type → send the **preparing message**; no kickoff questions | Decision is open and actionable; sources used under the standing researcher authorization |
| **2** | Discover existing context: parallel searches, time-boxed to about 2 minutes | Sourced facts and findings, or an explicit “none found” |
| **3** | Draft **every** row at once in the team template's words, turn open method, sample and timeline questions into Recommended choices, run `team_layout.py lint` | Complete draft that passes lint |
| **4** | Build the **review page**, the only stop: the researcher checks what to keep (Topic and decision row included), rewords bullets in place, picks choices, comments, and pastes **Copy my review** → send the **review-received message** → apply it and make the rule-required corrections without asking | Every screen reviewed; corrections made and noted for the final message |
| **4.5** | Critique checklist, starting from the `lint` results | Gaps fixed, or kept as the researcher's picks and listed |
| **5** | Multi-agent check, always run alongside the critique (no question) | Review complete (or critique-only disclosed with its reason); confirmed fixes folded in |
| **6** | Copyedit → `team_layout.py html` → `publish` through `gws` (people chips, file chips, layout) → `verify` → render and inspect every page → return the link with the corrections, review status and anything skipped | Content, chips, clickable Appendix, timeline, and rendered pages pass |

**Target: the review page opens about 5 minutes after the PRD is shared, and the Doc comes back 10–15 minutes after the review is submitted.** When a pre-page question is asked, the 5 minutes count from its answer. The researcher stops once, on the review page; there are no permission questions before or after it. Questions come only as exceptions before the page, all in the first message: a non-researcher (Step 1), a decision that is already closed or an ask to “prove it is right” (Decision audit), a restricted PRD, a signed-out gws with no readable name, Glean sign-in or skip, and a Drive folder only when there is no PRD folder or it is shared too broadly (Step 1). Don't promise the times as a guarantee; they vary with source length and how fast Google responds.

## When to use

Use this skill to:

- plan a new interview, usability, survey, diary, concept, evaluative, mixed-method, or human/model study;
- convert a product requirements document, project brief, kickoff, or Slack thread into a research plan;
- sharpen a fuzzy research request into a decision-grade study;
- prepare an approval-ready plan before recruiting, instrumentation, or fieldwork.

Use another skill for a moderation guide, screener-only request, analysis, or final report.

## Operating stance

Work as a senior UX research partner. Apply both meanings of H.E.A.R.T. used by the team:

- **Human-centered / Experience-focused:** optimize for participants, researchers, and the resulting user experience.
- **Evidence-based / Amplifying:** ground recommendations in data and use AI as a sparring partner, not a substitute for judgment.
- **Aligned:** connect every objective and method to the decision and team goal.
- **Rigorous / Responsible:** use fit-for-purpose methods, protect privacy, avoid personally identifiable information in unapproved tools, and keep human authority.
- **Transparent:** cite sources, disclose uncertainty, surface risks, and attribute AI assistance when appropriate.

The researcher is the final authority. Recommend clearly, but never silently lock a method, claim, or threshold.

Load `references/research-plan-methodology.md` when method choice is disputed, sample-size defense is needed, or stakeholders request citation-level rationale. Load `references/content-rules.md` whenever drafting or editing the plan; it is the content source of truth. Load `references/source-and-delivery-safety.md` before using non-public sources or creating a Google Doc. Before assembling or formatting the final Google Doc, use the team template contract in this file and in `references/content-rules.md` (section 10). Don't load `references/option4-leadership-style.md`: it describes the retired Option 4 layout, which new runs don't use.

## Interaction contract

The review page is the only planned stop. When a pop-up is needed (the Decision audit for a closed decision, or the inline fallback), use native `AskUserQuestion` checklist pop-ups when available, within the tool's limits:

- Ask one decision per pop-up.
- **At most 4 options per pop-up.** “Brainstorm with me” takes one slot, so show up to 3 content options. When a row has more items than fit (e.g., six background facts), list them all, numbered, in chat first; then offer grouped options (e.g., “Keep all 6 (Recommended)”, “Keep 1–4, drop 5–6”) and let the researcher name specific items in the comments field.
- **Use `multiSelect: true` only when the options can be combined** (e.g., which insights to keep, which fixes to apply). Use single-select for either/or choices (e.g., which method direction, which Drive folder).
- Put the **Recommended** option first, with “(Recommended)” in its label. Base it on the PRD and discovered evidence.
- Keep the built-in **Other / comments** field so researchers can add, correct, or rewrite. The tool adds it automatically; don't add your own “Other” option.
- Show the proposed content in chat before the pop-up. Options are short labels, not the content itself.
- **Offer “Brainstorm with me” as the last option in every approval pop-up.** It opens a short chat exchange on that specific item, then re-shows the revised draft for approval before advancing.
- Label every pop-up with where the researcher is in the question text: **“Decision audit”** or, in the inline fallback, **“Section 1 of 3: Background & Context”**. The researcher must always know exactly where they are. (The short header chip holds at most 12 characters, so the full label goes in the question.)
- Row-by-row approval lives on the **review page** (Step 4), not in pop-ups: the researcher checks what to keep, one short screen at a time. Do not build the Doc until the review is applied.

If native pop-ups are unavailable, state **“Inline fallback — native checklist unavailable in this environment”** and reproduce the same numbered options and selection instructions in chat. Do not silently substitute an unlabeled prose question.

## Team research plan template — Google Docs contract

Every real run's final Doc uses the team's standard research plan design, bundled in `scripts/team_layout.py` (no personal template, private reference Doc, or local script is needed). Don't ask which style to use, and don't apply any other template on top, even one the researcher's own settings name as their default.

- **Opening:** gray serif breadcrumb in the team format `Area | Topic Research Project Plan | Quarter Year`, dark-green serif title, the **Decision rule:** line, `Last updated: Month Year`, then the RACI as four bullets in smaller text (9pt): bold role label, every person as a **Google people chip** in the same size and font as the line, and each shared function written once in brackets after the group's last name, e.g. `Alex Kim, Sam Lee (Product)` (`references/content-rules.md` §1). A role with no confirmed person stays `[TBD — fill in]` as plain text, never a chip; so does a name with no verified work email.
- **Decision rule line** under the title, built from the decision row's `Proposed definitions…` bullet, never written by hand; when there is none, the row's first bullet appears labeled **Proposed decision rule:**.
- **Warning banner** (test runs only) right after the RACI.
- **Page footer** (mock and test runs only): the exact “do not cite” footer line, on every printed page and in the Doc's page footer.
- **Project Plan Overview** table: label column in bold; dark-green title-case bands **Key Information** and **Project Details**; inside cells, bold only the sub-heads (**Business context**, **Motivation for research**, **Leading hypotheses**) and the underlined **In scope for now:** line; underline lead-in words (<u>Why now:</u>, <u>The problem:</u>, <u>Evidence gap:</u>); no bold in Existing insights or Objectives; every list is bulleted, never numbered, with a little space before and after each list item.
- **Research Timeline** after the overview: one row per phase (four phases), a Phase column plus one column per week (or day or month), a green bar in each phase's period, and an italic note with the legend.
- **Appendix** as its own table with a dark-green **Appendix** band: **Additional UXR docs** and **Resources from XFN**. Google files are **file chips**; every other link is a blue, underlined link. Every item is clickable, except an item that starts with “TBD”.
- Landscape pages, fixed column widths, and a little space after every section.
- Fonts: DM Serif Display for the breadcrumb, title, headings and bands; DM Sans for everything else.
- `verify` must pass and every rendered page must be inspected. If the environment can't apply or verify this layout, preserve the approved draft and **block completion**; a plain import is not a finished plan. This layout gate is not researcher-, stakeholder-, or leadership-waivable.

## Step 1: Gather study inputs and orient the researcher

### Who is asking — before anything else

This skill writes plans for UX researchers. If the request or the PRD shows that the person running the skill isn't a UX researcher (for example, a designer or PM planning their own study), don't write a plan and don't name them as the plan's researcher. If the `diy-triage` skill is installed, hand the request to it; otherwise tell them to contact their UX research partner. Then stop. When nothing says otherwise, treat the person as the researcher; don't ask. Check again right after reading the PRD and before drafting the RACI: if the PRD shows the person isn't a UX researcher, stop the same way.

### Connection check — first, before any questions

**Run the bundled Gohan + gws check first.** Right after the who-is-asking check, before anything else, run `python3 scripts/check_connections.py` from this skill's folder, outside the Claude Code sandbox (gws reads the system keychain, which the sandbox blocks). Paste the banner it prints, word for word, as the first lines of your first message. It confirms Gohan is connected and gws is signed in, using one tiny Google Drive metadata call; it reads no document content.

- **✅ both lines:** continue.
- **🔴 a line:** keep the banner visible, give the researcher its **Fix** line, and carry on with the steps below that need no connection. The final Doc can't be created until both lines are ✅; re-run the check before Step 6.
- **🟡 sandbox:** the check didn't really run. Re-run it outside the sandbox before you report anything to the researcher.

**The researcher's name comes from this check.** The person running the skill is the researcher. Use the name after “signed in as” in the banner as the Responsible role and anywhere the plan names the researcher. Never use the skill author's name or a name from memory, older projects or these skill files. If the check couldn't read a name, ask in the first message: “What name should I put as the researcher?”

Then check each connection the run depends on, with a quick authentication or metadata call rather than trusting the tool list (a listed tool can still ask for sign-in; Claude Code also reports servers that need authentication when the session starts). This connection check must not open or retrieve source content; content access starts with the PRD read below. If a connector's only tools return content (search or chat, as with most Glean servers), don't run a test query: use the session's sign-in report or its `/mcp` status, and treat the first authorized query in Step 2 as the live check.

| Connection | Needed for |
|---|---|
| Enterprise search (e.g., Glean) | Prior research, supplied internal docs (Steps 1–2) |
| Research-insights agent | Prior findings (Step 2) |
| Google Drive / Docs (connector or `gws`) | Reading supplied docs; creating and verifying the final Doc (Step 6) |
| Slack | Supplied kickoff threads; check only when a Slack link comes up |
| `two-reviewer-agent-check` skill | The two-reviewer check (Step 5); check the live skill list |

**Flag every missing or signed-out connection in your first message**, so the researcher can sign in while you gather inputs instead of finding out halfway through discovery. That covers every row above except Slack. Name the connection, say what it's for, and give the sign-in steps. Glean is the one most often signed out; for any other connection, use the same steps with its name swapped in:

> **Glean isn't signed in.** I use it to find prior research and the internal docs you share. To sign in, type this in Claude Code (the chat box you're using now):
>
> ```
> /mcp
> ```
>
> Pick **glean** (if the list shows more than one Glean entry, such as `glean` and `glean_default`, do this for each one marked as needing sign-in), choose **Authenticate**, finish signing in on the browser tab that opens, then come back and say **done**. On claude.ai, connect it from your connector settings instead. Or say **skip Glean** to continue without it.

Keep working on whatever needs no missing connection while the researcher signs in. When a new source type comes up later (a Slack thread, say), check that connection the moment it's mentioned and flag it the same way. Re-check before the preparing message: if a connection is still missing, wait for sign-in or an explicit skip, then report connected and skipped sources. A skipped connection's sources stay unverified and cannot support a claim. Missing Docs write access means the run will end with a blocked draft, and missing `two-reviewer-agent-check` means a critique-only review, disclosed as `critique-only review — two-reviewer-agent-check not installed`.

### Read the PRD right away

A pasted PRD or brief link means the request has started. Read it immediately under the **researcher-shared PRD** basis (defined once in `references/source-and-delivery-safety.md` §1): the researcher running this study shared it in this run for this study, it opens with their own signed-in account, and it is an internal product document (not participant data, a partner's confidential material, or a restricted-label file). Record that basis, then read it (use `gws` to export it as text, or the connected Docs tool; Glean's document reader often can't open Drive links). Don't ask for a description, a list of materials, or the RACI first.

This basis covers reading the PRD and using it in the plan for the plan's internal audience; permission to read is not permission to quote, redistribute, or send to reviewers. Quoting it to a wider audience, linking it where the audience can't open it, or handing extracts to the multi-agent check follows the source-use rules below and the reviewer rules in the safety reference. If any of these doesn't hold, stop before reading the PRD and ask the researcher: a restricted PRD is the one source case that stops the run. Ask in the first message, word for word: “This PRD looks restricted ([its label]), so I haven't opened it. Are you cleared to use it for this plan? Reply **yes**, or share a version without the restricted content.”

From the PRD, draft the decision, the RACI (Responsible is the signed-in researcher; Accountable is the product owner the PRD names; Consulted are the other named partners; Informed stays `[TBD — fill in]` unless named), and the project's Drive folder (the folder the PRD lives in). Ask nothing the PRD doesn't give: it becomes a visible `[TBD — fill in]`, and the researcher corrects the decision and RACI on the review page.

### Decision audit — before discovery

From the description, draft the one decision the study will inform, then challenge it before reading prior evidence:

- Is there one primary “must answer” decision?
- Is it a real fork—a different finding leads to a different action?
- Is the decision still open, answerable in the available time, and owned by a named person?
- Is it researchable? Split the ask into what a study can answer, what needs analytics or a data partner, and what is already a product decision. Plan only the first; name the other two in Dependencies & guardrails (`references/content-rules.md` §5). If nothing researchable remains, use **Document as closed & stop**.

If the request is only a goal such as “inform strategy” or “understand users,” sharpen the decision yourself. **When the decision is open, ask nothing:** go ahead with the drafted decision, sharpened if needed (the **Reopen or reframe** default); the researcher approves it on the review page. **Only when the PRD, the researcher or the sponsor (in the ask or in chat) shows the decision is already closed, or asks research to “prove it is right,”** show the drafted decision in chat and ask one pop-up labeled **“Decision audit”** before discovery (never run discovery under confirmatory framing). It offers three branches, Recommended first and **“Brainstorm with me”** last; recommend **Reopen or reframe** when the requester is open to changing the direction, otherwise **Measure implementation risk**:

1. **Reopen or reframe** a genuine decision fork that evidence could change.
2. **Measure implementation risk** without pretending the research selects the already-chosen direction.
3. **Document as closed & stop**: Document the decision as closed and stop the research-plan workflow. Write a short closed-decision note in chat: the decision, its owner, the date, and why research won't change it. No Google Doc is created.

If the researcher picks **Brainstorm with me**, settle the decision in chat, then continue. If the requester still insists, after that choice, that research justify a closed answer, refuse that framing and stop. Continue only with an open, actionable decision.

### Source use — authorized by default, no question

Researchers are authorized to use every internal source they can access (PRDs, prior studies, Drive, Glean, Slack, Docs) for research planning, and reviewer agents may receive the minimum necessary extracts. Don't ask. **Connector access is not requester authorization.** The authorization basis is that standing researcher authorization, which also covers **approved AI processing**; record it with each source's **intended audience** and **source ACL**, **quote/link disclosure**, minimization and provenance under `references/source-and-delivery-safety.md` §1. Two narrow exceptions apply without asking:

- **Raw participant-level data** (transcripts, recordings, personal data) is never copied into the plan or sent to reviewers; findings from reports are fine.
- **Restricted-label files** (for example, partner-confidential or legal hold) are skipped.

List anything skipped in the final message. A skipped source remains unverified, cannot support a claim, and stays out of the plan, Appendix included. A restricted PRD (the main input) is the one source case that stops the run (above).

### Run type — set by what the researcher says

Don't ask about the run type. A run is a test only when the person starting it says so (a mock test, test, demo, pressure scenario, or regression run); otherwise it's a real study. Set the warning banner (see Step 3) now, so it's right from the first draft:

- **Test on invented inputs** (a made-up brief, sample scenario, or fixture) → TEST ARTIFACT banner.
- **Any other test**, including one on real, authorized project inputs → TEST RUN banner.
- **Not called a test** → real study, no banner.

### Quick brief mode: a PM ask that needs a one-page brief, not a full plan

Use it only when the researcher explicitly asks for a quick brief instead of the interactive research plan. A short PM ask by itself still uses the full HTML workflow. For an explicitly requested brief, keep the same source authorization and delivery gates and use these steps:
1. **Quick reply first.** If the ask includes a Slack reply to the PM, draft it (ask on line 1, short) and show it in chat before any brief work. Do not send a Slack message without separate approval.
2. **Leadership decks.** Find the decks the researcher names (strategy / leadership / readout) with Glean. Read them with the Google Slides connector, never Glean text.
3. **PM questions.** List the PM's questions from the ask plus the decks, each with its source.
4. **Segments.** For each customer segment, show whether DS data exists today: 🟢 ready / 🟡 partial / 🔴 none.
5. **One-page brief.** Background → current state → scope (questions, segments, method, timeline), as a Google Doc in the researcher-confirmed destination. Run every gws call with a 3-min timeout. Make at most 2 passes to fit it on one page, then deliver and say how far over it is.
Never re-ask a format or folder that the researcher already gave. Offer the full plan flow afterwards in one line.

### Drive destination — the PRD's folder

Don't ask where the Doc goes: it goes in the same Drive folder as the PRD. As soon as the folder is known, before the page, confirm with a fresh permissions read that it is no broader than the plan's audience (`references/source-and-delivery-safety.md` §3). If it's broader, or the PRD lives in someone else's Drive, ask for a folder in the first message. If the brief came as a local file or pasted text (or the ask came as a Slack message), there is no PRD folder: ask once for the Drive folder in the first message, then do the same fresh permissions read; when no Doc will be created (for example, a test run with no test Doc requested), don't ask. Don't fix a broad folder by editing it: never change sharing yourself. At creation, read the permissions again; if sharing changed since and is now broader, block creation and say so in the blocked result, with no question. For a test run, create a Doc only when the tester asks for one.

### The preparing message

Every pre-page question (a restricted PRD, the researcher's name when gws is signed out, Glean sign-in or skip, a closed decision, a Drive folder) goes in the first message, before the preparing message. Once none is open, send this, word for word; its “about 5 minutes” counts from then:

> Thanks! I'm preparing your planning doc: an interactive page where you can approve each part of the plan and brainstorm with me. It will open in about 5 minutes.

Then work without further questions until the page opens.

## Step 2: Discover existing context — time-boxed

Right after the preparing message, search the internal sources **in parallel**, in one round, skipping restricted-label files: the dedicated research-insights agent (when connected), enterprise search across Drive, research repositories, Confluence, and Slack, and the named project folder and supplied documents. Aim for about 2 minutes: at most about four searches, then open only the few results that clearly bear on the decision. Follow a second hop only when one source is plainly central. Behavioral or operational data comes through an approved data tool or data-science partner only when the decision needs it.

If an authorized design link cannot be opened, keep the URL for Resources from XFN (cross-functional partners) and describe the stimulus from the PRD, or as `[TBD — fill in]`, without asking. If the dedicated research-insights agent is unavailable, say that the pass is using the remaining sources. If behavioral data is inaccessible, flag the gap; never fabricate metrics.

Distinguish completed findings from adjacent work still in progress. Completed evidence may become Existing insights. In-flight work belongs in Background or Dependencies & guardrails as coordination context. Every material background claim and insight needs a source. If no prior user research exists, say so directly instead of creating generic insights.

## Step 3: Draft the whole plan at once

Load `references/content-rules.md` (the content source of truth) and draft **every** row in one pass, in the team template's wording. Check each row against its rules while drafting. Follow the working-file rules in `references/source-and-delivery-safety.md`: use a persistent **private, non-repository working directory**, not `/tmp`; create it owner-only (`mkdir -m 700 FOLDER`; the bundled scripts write their files owner-only, mode 0600); keep minimum necessary content. Save the draft there as `DRAFT.md`, in the format of `tests/fixtures/team-plan.md`; its overview header is `| Section / element | Plan content |` (the older `Approved content` is still accepted) and never appears in the Doc.

### Background & Context rows

- **Background:** two sub-heads, **Business context** (what the product or feature is) and **Motivation for research** (Why now, the problem, the evidence gap). 3–6 bullets in all; each starts with an underlined lead-in. The Why now bullet ends with <u>Strategic fit:</u> and the priority a source names, or `[TBD — fill in]`; never invent a reason.
- **Existing insights:** up to five prior findings with source links, no bold; fewer when fewer relevant findings exist; scope and caveats in parentheses. Quote marks mean word for word from the cited source artifact opened in this run; otherwise paraphrase.
- **Hypotheses:** sub-head **Leading hypotheses**, then `**H1 —**`, `**H2 —**` … each with its origin label in italics; or *“No hypotheses confirmed at planning time.”*

### Opening rows

Auto-draft the breadcrumb (`Area | Topic Research Project Plan | Quarter Year`), title, `Last updated: Month Year`, and the one-sentence Topic. Insert the TL;DR placeholder. RACI names come from the PRD and the connection check, grouped by function with the function written once in brackets (`references/content-rules.md` §1). Every named person becomes a people chip, so `publish` needs their work emails in `people.json`: look each one up in the company directory (for example, Glean's employee search). When the directory has no verified email, leave that name as plain text (no chip) and list it in the final message; don't ask, and never invent a mapping.

### Research design — the minimum valid method

Start with the minimum evidence needed to move the approved decision—not the most comprehensive study possible. Draft the recommended design into the rows, and put it plus up to two meaningful alternatives into the page's **Method** choice, with a one-line why for each (for an alternative, why it was passed over). Weigh speed, researcher bandwidth and simplicity: when a lighter method (for example, an unmoderated test) can answer the decision, recommend it.

Choose the method family based on the evidence need:

- **Generative:** interviews, fieldwork, or diary study for motivations, mental models, and context.
- **Descriptive:** survey, analytics, or structured observation for prevalence and distribution.
- **Evaluative:** moderated or unmoderated usability, concept test, or benchmark review for a specific solution.
- **Causal:** randomized experiments or defensible quasi-experiments when the decision requires causal inference. Mixed methods may explain mechanisms but are not inherently causal.
- **Human/model evaluation:** calibration, independent evaluation, adjudication, and separate blind validation when adoption depends on agreement or quality evidence.

Resolve conflicts between the minimum valid design and the deadline; do not merely flag them. Put three paths into a page choice: descope the decision or evidence need, extend the timeline, or pause/escalate because the study cannot validly answer the decision as scoped. Record the approved tradeoff in Dependencies & guardrails. Never compress a method below validity without explicit disclosure.

Every plan drafts **Method & approach**, **What does success look like?**, and **Dependencies & guardrails**. Draft these conditional rows only when relevant:

- **Sample & evaluators** appears only when relevant to participant recruitment, rater/evaluator selection, sample coverage, strata, or independence.
- **Measures & analysis** appears only when relevant to scoring, comparison, statistical precision, coding, adjudication, or a defined analytical decision rule.
- **Stimuli & protocol** appears when concepts, designs, tasks, cases, or scenarios are evaluated.
- **Recruitment & incentives** appears when recruiting operations or compensation affect feasibility or ethics.
- **Data sources & coverage** appears for logs, corpora, benchmarks, or secondary data.
- **Platforms & tools** appears only when the choice changes execution, security, access, or handoff.

Do not force a Sample & evaluators or Measures & analysis row into a study that does not need it. A technical evaluation with raters, sampling strata, or defensible coverage still needs Sample & evaluators even when it has no consumer participants; a pure log analysis with no participants or raters omits that row.

Prevent conditional-row duplication. Give each fact one primary home: case or participant coverage belongs in Sample & evaluators; procedure, sequencing, calibration, and blinding belong in Method & approach; source provenance and corpus boundaries belong in Data sources & coverage; presentation, task order, and stimulus handling belong in Stimuli & protocol. Omit a conditional row when its only content would duplicate another row.

For multi-item rows, draft each method, phase, criterion, measure, or analysis step as a separate bullet.

### Research Methodology and Outputs rows

Use separate Markdown list lines in multi-item cells; the Doc turns them into true Google Docs bullet paragraphs, never typed bullet glyphs, numbered items or run-on sentences.


- **Objectives:** bullets, no bold, at most four, each with what it decides; never pad to a quota.
- **Key research questions:** broad, one per objective.
- **What decisions will be made with this research?** each fork as a bullet; define outcomes once with an underlined `Proposed definitions, to confirm with the decision owner in Week 1:` lead-in, and reuse those exact terms.
- **Method & approach** and **Deliverable format** open with the underlined bold `In scope for now:` line.
- **Dependencies & guardrails**, **Next steps**: bullets with owners or dates when known.
- **Research Timeline:** four phases, each `Week N: Short name | one-sentence milestone`; it becomes the Phase × Week table.
- **Appendix:** **Additional UXR docs** and **Resources from XFN**; every item is a link, or starts with “TBD”.

### Open decisions — Recommended choices

Anything still open that changes the plan becomes a page choice with exactly one Recommended option, or a visible `[TBD — fill in]`. Recommended choices belong to methodology (method, how participants see the variants, platform, sample size) and the timeline. Write them to `choices.json`; `row` names the row the choice is shown with:

```json
[{"id": "method", "question": "Method", "row": "Method & approach", "affects": ["Method & approach", "Sample & evaluators", "Research Timeline"],
  "options": [{"label": "…", "detail": "one-line why", "recommended": true}, {"label": "…", "detail": "…"}]}]
```

### Warning banner

Place the banner for the run type set in Step 1 after the RACI block, copied exactly:

| Run type | Banner |
|---|---|
| Test on invented inputs (made-up brief, sample scenario, or fixture) | `⚠️ TEST ARTIFACT — mock inputs, not a real study. Do not use as a deliverable.` |
| Any other test, including one on real, authorized inputs | `⚠️ TEST RUN — real, authorized inputs, created to test the workflow. Not a stakeholder deliverable.` |
| Not called a test (real study) | No banner |

A mock or test plan also ends with its footer, copied exactly as the Markdown's last line (a `> ` line): `Demo data — do not cite. Mock inputs, not a real study.` for mock inputs, `Test run — do not cite. Made to test the workflow, not a stakeholder deliverable.` for any other test. A real study has none (`references/content-rules.md` §1).

Record `RUN_TYPE` from Step 1, independently of the Markdown: `mock` for invented inputs, `test` for authorized real-input tests, `real` otherwise. Pass `--run-type "$RUN_TYPE"` to every `team_layout.py` command below except `preflight`. A missing, wrong, duplicated or misplaced test banner blocks lint, HTML and publication; the delivered Doc and page 1 must retain it. A Markdown-only test stops before native preflight; it needs neither Poppler nor a PDF.

### Checks before the page

```bash
python3 scripts/team_layout.py lint DRAFT.md --run-type "$RUN_TYPE"
```

Resolve `scripts/…` from the directory containing this `SKILL.md`. Fix every `FAIL:` line before the page, and fix each `FIX OR ACCEPT:` line that drafting can fix; the researcher can accept the rest during the review. `CONFIRM QUOTE:` lines are resolved under Quote provenance in Step 4.5.

## Step 4: Review page — the researcher's only stop

Build the bundled step-by-step page (`assets/section-review.html` via `scripts/review_page.py`; no plugin or web server) inside the private working folder:

```bash
python3 scripts/review_page.py build DRAFT.md review.html --choices choices.json
```

The page shows the title and subtitle at the top. Topic and the decision row are on the page too, so they are approved there with everything else. It has six short screens with a big **Next** button: Background & Context (Business context, Motivation for research, Prior insights, Hypotheses), Objectives & Key research questions, Method & approach, Sample & protocol, Guardrails & deliverables, Timeline & team (RACI). Every bullet is a small checkbox that starts **unchecked** — the researcher checks what to keep (“check whichever you want to approve”). Every group of checkable items (for example, Additional UXR docs) has **Select all** and **Clear all**, so a whole group can be approved at once. Every list is bulleted, and only section headings are bold (Objectives and Key research questions are plain). “(Recommended)” appears only on the methodology and timeline choices; a skipped choice uses the Recommended option. Every checkable bullet also has an **“Edit wording”** link that opens a box with its wording, so the researcher can reword it in place; the new wording is used only if the bullet is checked. Every block has its own **“Comment for Claude to edit”** box. Each Timeline phase also lets the reviewer reword its `Week N: Name` label; `apply` rejects a label that doesn't start with its timing. The page saves picks and edits in this browser for this draft, so a reload keeps them; **Clear saved picks** removes them, and saved reviews expire after 14 days and are cleared automatically once the reviewer copies the finished review. When you hand over the page, tell the researcher to press **Clear saved picks** if they stop partway.

1. **Open it** with `open -g review.html` (outside the sandbox) and also give its full file path, so the researcher can open it from Finder if the page didn't appear (a `file://` link may not be clickable from the chat). Say: *“Check what you want to keep on each screen, pick the method options, and add comments for me. Then press **Copy my review** and paste it here.”*
2. **Wait for the pasted review.** As soon as it arrives, send this, word for word:

   > Thanks, I have everything I need. Give me about 10–15 minutes and I'll come back with your finished research plan as a Google Doc. Here's what I'm doing:
   > - Checking every claim against the existing research and the documents I found
   > - Running a multi-agent review: an Evidence checker and a Stakeholder reader
   > - Folding in their fixes and building your Google Doc in the team template

   In a test run with no test Doc requested, say “your finished research plan as approved Markdown” instead of “your finished research plan as a Google Doc”, and end the last bullet at “Folding in their fixes”. When the multi-agent review won't run (the researcher said to skip it, or `two-reviewer-agent-check` isn't installed), use the same message with the second bullet replaced by “Running a careful critique pass on the plan”, and the final status says so (Step 5).

   Save the review to `review.txt` with a file-writing tool (never on a command line), then apply it with the same choices file as at build:

   ```bash
   python3 scripts/review_page.py apply DRAFT.md review.txt APPROVED.md --choices choices.json
   ```

   Only the exact standard TL;DR findings placeholder skips review. Nonstandard findings appear as unchecked items. The helper keeps checked items, applies choices and RACI fields, and prints `LEFT OUT`, `REWORDED`, `REDRAFT`, `RULE` and `COMMENT` lines. A `REWORDED` line is a kept item in the researcher's new wording, already written to `APPROVED.md`; an edit on an unchecked item never brings it back (its `LEFT OUT` line says it was edited). A review from another draft is rejected.
3. **Make the corrections right away, without asking.** Everything the researcher already approved stays approved, and their picks stay. Do not reinsert rejected objectives or items the researcher left unchecked. Make only what the rules require: a required rule line stays (for example, a removed Why now line stays as `[TBD — fill in]`; a removed consent guardrail stays when sessions are recorded), an objective–question mismatch is fixed, rows are redrafted for a non-Recommended choice, and each comment is applied. Renumbering and dash fixes are silent. Note each meaningful correction for the final message (Step 6.5).

**Fallback when the page can't open** (no local browser or file access): state **“Inline fallback — review page unavailable in this environment”**, show each section in chat with numbered items, and ask one pop-up per section — **“Section 1 of 3: Background & Context”**, **“Section 2 of 3: Research Methodology”**, **“Section 3 of 3: Outputs”** — each with **“Approve section (Recommended)”**, **“Change items (say which in comments)”**, and **“Brainstorm with me”**. The three sections cover everything the six screens hold, including Topic, the decision row, RACI and the method and timeline choices. After the last one, send the review-received message and continue as above.

## Step 4.5: Research-plan critique

Pressure-test the assembled plan before creating the final Doc. Run the checklist as a **self-critique** by default; a separate critique agent may be used, since reviewer access is authorized for minimum necessary de-identified extracts (`references/source-and-delivery-safety.md` §2). Fix clear gaps without asking. A judgment call that would change what the researcher approved stays as approved and is listed in the final message as a suggestion.

Start from the `python3 scripts/team_layout.py lint APPROVED.md --run-type "$RUN_TYPE"` output: every `FIX OR ACCEPT` line is fixed, or stays because the researcher kept that item on the page (it is recorded as an accepted exception and listed in the final message); every `CONFIRM QUOTE` line is resolved under Quote provenance below.

| Dimension | Check |
|---|---|
| **Strategic alignment** | One clear primary decision; each objective and question changes that decision. |
| **Researchability** | Parts of the ask that need analytics or are already-made product decisions are named in Dependencies & guardrails, not planned as research. |
| **Existing evidence** | Claims are sourced; completed findings are separated from in-flight work. |
| **Quote provenance** | Every quoted phrase is confirmed word for word against the cited source artifact opened in this run; otherwise it is paraphrased without quote marks. Never confirm a quote against internal notes, memory, summaries, or trackers. |
| **Content rules** | Background has 3–6 bullets and opens with Why now and Strategic fit; every hypothesis has its origin label; each row follows `references/content-rules.md`. |
| **Objectives and questions** | At most four objectives, each a statement led by an output verb; questions are broad, open, concise, and mapped to objectives. |
| **Hypotheses** | Beliefs are explicit, falsifiable where possible, and grounded rather than invented. |
| **Method fit** | The method is the leanest valid path; alternatives and confidence tradeoffs were considered. |
| **Method limits** | Method & approach ends with a Won't tell us bullet; every method answers at least one key research question, and every question has a method. |
| **Sample / evaluator viability** | Behavioral criteria, independence, exclusions, coverage, and feasibility are appropriate when applicable. |
| **Measures and analysis** | Each measure or analytical step supports the decision; thresholds are evidence-based rather than universal defaults, and signed off in Week 1 before any data is analyzed. |
| **Timeline realism** | Approval, recruiting or setup, fieldwork/evaluation, analysis, and readout fit the dates, and the readout lands before the decision date. |
| **Field readiness** | Participant studies plan a no-show buffer, a pilot session, and analysis time sized to the fieldwork rather than squeezed into the readout week. |
| **Deliverable fit** | Each artifact helps a named decision-maker act. |
| **Ethics and Responsible AI** | Consent, privacy, fairness, accessibility, security, attribution, and human authority are protected. |
| **Misinterpretation risk** | The plan names the most important limitation, assumption, and over-generalization risk. |
| **Conclusiveness risk** | Dependencies & guardrails names the risks to a clear answer, each with a mitigation, and what the team will do if results are mixed. |

Do not append this internal critique to the stakeholder plan unless the researcher asks. Fold clear fixes into the assembled plan, then move to the two-reviewer check before creating the Doc.

## Step 5: Multi-agent check (two-reviewer-agent-check)

Run the two-reviewer check on the fixed plan content before the Google Doc is created. It always runs; ask no question about it. Never substitute another review skill (for example, a personal `multi-agent-check`) for `two-reviewer-agent-check`.

1. **When it doesn't run.** If `two-reviewer-agent-check` isn't installed, proceed critique-only and record the matching status below. If the researcher themselves said to skip the review, honor that and record the skip.
2. **Reviewers and packets.** It runs two reviewers in parallel: an Evidence checker, who checks every claim against its source, and a Stakeholder reader, who checks the plan is clear and actionable for the PM and leadership. Give each only the approved plan and the permitted extracts, following the reviewer-packet rules in `references/source-and-delivery-safety.md` §2 (no raw participant-level data and no complete source file). Don't promise a runtime.
3. **Start it alongside the critique.** The review reads the approved plan, so it doesn't wait for Step 4.5; merge both result lists before applying fixes. Called from here, `two-reviewer-agent-check` asks no confirmation of its own.
4. **No questions.** Called from here, the check asks no questions of its own. Never answer a factual question for the researcher (for example, whether a sample size is final): when a reviewer's finding depends on such a fact, or on a source the reviewers can't reach, keep the approved text and list the open point in the final message.

Then:

- Invoke `/two-reviewer-agent-check` with the extracts from the plan when it is installed and the researcher didn't skip it; **otherwise, proceed critique-only without source files or content** handed to another reviewer. This is a complete run, not a blocked one; disclose the status when you return the Doc.
- If the installed review fails or rate-limits (including HTTP 429), preserve any complete reviewer result and rerun only the failed reviewer, once (reviewers only read, so this can't duplicate a write). If that fails too, stop the review, fall back to the self-critique, and record `critique-only review — two-reviewer check failed`; still fold in the completed reviewers' fixes as below, and name those reviewers when you return the Doc. Never loop, hide the failure, or call a partial review complete.
- **Runtime:** do not promise a duration. It varies with plan/source length, service availability, and rate limits.
- **Live demo:** either run the check without a time promise or walk through the fully synthetic `examples/two-reviewer-check-example.md` and identify it as synthetic.
- Fold any confirmed fixes (the ones the review kept after its own checks) into the assembled plan before creating the Doc. Apply them without asking one by one and list what you changed in the final message; a fix that would change the approved meaning isn't applied but is listed there as a suggestion. **Check each fix's wording against the sources before applying it.** Apply only what the source supports: if a fix adds a fact, count, attribution, study detail, or quote the source doesn't support, apply the supported part and tell the researcher what you left out and why.

Record exactly one review status and repeat it word for word when you return the Doc (Step 6.5):

| Review status | When |
|---|---|
| `two-reviewer check complete` | The installed review ran with independent reviewers and finished. |
| `self-review only — independent reviewers unavailable here` | The installed check ran but reported that it couldn't use independent reviewers in this environment. |
| `critique-only review — two-reviewer check skipped at researcher's request` | The researcher asked to skip it. |
| `critique-only review — two-reviewer-agent-check not installed` | The skill isn't in the live skill list. |
| `critique-only review — two-reviewer check failed` | The review failed or rate-limited, and the one allowed retry didn't recover it. |

The expected sequence is **approved plan → critique → two-reviewer check (or disclosed critique-only) → fixes → copyedit → team template Google Doc → verify/render → share**. Never describe the plan as stakeholder-final before the quality checks and the final visual gate have run.

## Step 6: Copyedit, build, publish, verify, and render the Google Doc

Only enter this step when a native Doc is authorized. Before creation, run `python3 scripts/team_layout.py preflight` (Python 3.10+, Poppler `pdftohtml` and `pdftoppm` on PATH; install with `brew install poppler` or your distribution’s `poppler-utils`). These local tools do not replace the Drive, permission or recovery preflight. Run the installed scripts in place with private working-file paths. A successful API response is not completion. The final link must point to the confirmed folder and pass `verify` plus a look at every rendered page.

1. **Copyedit** `APPROVED.md` for clarity and consistent terms, keeping every approved claim and link. Rerun `python3 scripts/team_layout.py lint APPROVED.md --run-type "$RUN_TYPE"`.
2. **Write route: `gws`, no question.** Every researcher has `gws`, so `publish` uses it by default, starting it directly without a shell so no batch appears in a typed command or the transcript (`references/source-and-delivery-safety.md` §2). A failed or incomplete Doc is kept and retitled “PARTIAL — <title>”, never deleted (Partial document, below).
3. **Build the HTML and publish** from the private working folder (gws uploads only files in the current folder):

   ```bash
   python3 scripts/team_layout.py html APPROVED.md plan.html --run-type "$RUN_TYPE"
   python3 scripts/team_layout.py publish plan.html --name "<title>" --folder <PRD folder ID> --people people.json --run-type "$RUN_TYPE"
   ```

   `publish` imports the Doc, sets landscape pages, column widths and spacing, then turns RACI names into people chips and Google file links into file chips. Last, it checks the layout itself: it exports the PDF, and if a band heading (Key Information, Project Details, Appendix) ends a page alone, it moves that band to the next page with a revision-bound batch, re-checking after each fix (at most three passes). It prints the Doc ID, URL, chip count, the names kept as plain text (`names_plain_text`), and the band result (`band_breaks`).
4. **Verify** against freshly fetched raw JSON **and the native PDF exported from that same Doc/revision** (re-fetch revision after export; discard stale evidence). Inspect **every page** (orphaned band, split row, clipped text, blank page):

   From the private working folder, fetch the Doc's raw JSON (stdout only, so no sign-in notice gets mixed in), export the PDF of that same revision (gws needs a relative `--output` path), then verify both together:

   ```bash
   gws docs documents get --params '{"documentId": "<Doc ID>"}' > final-doc.json
   gws drive files export --params '{"fileId": "<Doc ID>", "mimeType": "application/pdf"}' --output final.pdf
   python3 scripts/team_layout.py verify final-doc.json APPROVED.md --people people.json --run-type "$RUN_TYPE" --pdf final.pdf
   ```

   Use the **same `people.json`** used to publish. `verify` checks approved overview text and links, each milestone sentence and green period, and the people chips in each of the four RACI roles, in the same 9pt size and font as the RACI line. Every chipped name needs a matching email; TBD entries and names with no verified email stay plain text, even in mixed roles (map such a name to `""` in `people.json`; `publish` lists it under `names_plain_text`). It also checks Appendix file chips, ordinary external links and unresolved placeholders. A failed check blocks final delivery. The gate also checks effective semantic fonts and emphasis, whole rows and headings with their content against the actual PDF. Missing/unreadable/mismatched pages are not a pass. Render **all** pages with `pdftoppm -png -r 110 final.pdf page` in a new private directory and inspect each for clipping, unreadable chips and layout; only return the link after both checks pass.
5. **Correct** any issue with a fresh fetch and a revision-bound batch (a row that splits across pages is trimmed, or its detail moves to the Appendix; `references/content-rules.md` §10), then re-verify and re-render, for at most three rounds; then handle the Doc under the partial-document policy and give the blocked result. Read the document back as text and compare it with every approved row and link.

### Write safety — create, update, and recover

- **Full capability preflight** before creation (see `references/source-and-delivery-safety.md`): prove the integration can import into the confirmed folder, return the Doc's raw structure and revision, apply revision-bound updates, read back, export a PDF, and retitle a partial Doc. A tool name or sign-in is not proof; if any is unverified, preserve the Markdown and block.
- **Idempotent create.** Record the folder, title and attempt time first. After an ambiguous result (timeout, lost response), reconcile by the known ID or by searching that folder for that title in that time window. **Never blindly retry a create or update.** After a malformed import, handle it as a partial document, then make at most one more attempt.
- **Revision-bound writes.** Every batch `publish` sends carries the **required revision ID** of the fetch it was built from; on a conflict, re-fetch and rebuild against the new revision, keeping the other editor's change, instead of resending; ask nothing, rerun the critique on that row if the change is material, and list it in the final message.
- **Partial document.** A failed or incomplete Doc is never returned as final: keep it, retitled “PARTIAL — <title>”, never delete it, and record its ID and location.

### 6.5 Return the verified document

Return the working Google Doc link; `content complete, team template checked, chips and links checked, rendered pages checked`, followed by the exact review status recorded in Step 5. Then list, briefly: the meaningful corrections made after the review (rule lines kept, mismatches fixed, redrafts, comment changes, confirmed reviewer fixes); any suggestion left unapplied because it would change approved meaning, and any open point for the researcher; and anything skipped (restricted-label sources, participant-level data, names left as plain text). Open the verified Google Doc in the browser with `open -g`. Do not update project trackers, progress files, or unrelated systems unless the researcher separately asks.

### Blocked result

When any step blocks completion, return no Doc link as final. Say in chat, in this order: **“Blocked — the Google Doc isn't finished.”**; what failed, in one line; where the approved plan is saved (its working-folder path); the Doc's state (not created; kept as PARTIAL, with its ID and location; or unknown after an unreconciled create, with what was searched); the Step 5 review status, or that the review hadn't run yet; and what would unblock it.

## Resource routing

Use authorized enterprise search, Slack, and approved data tools for evidence; RACI names come from the PRD and the researcher, and the company directory is used only to find the work emails for people chips. `references/content-rules.md` owns plan content, `references/source-and-delivery-safety.md` owns sensitive-source and write recovery, `references/research-plan-methodology.md` owns citation-level method rationale, and `scripts/team_layout.py` plus its tests own the final layout. `scripts/option4_layout.py` is kept only for its older tests and the `send` helper; new runs don't use the Option 4 layout. `examples/two-reviewer-check-example.md` is synthetic demo material only.
