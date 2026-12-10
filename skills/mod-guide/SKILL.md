---
name: mod-guide
description: Use when a UX researcher needs a moderation guide for a moderated user interview, usability test, concept test, diary-study check-in, or focus group. Triggers on "write a moderation guide", "interview guide", "discussion guide", "facilitation script", "/mod-guide", or natural asks like "help me write interview questions", "I need a script for my usability test", "prep questions for these sessions", or "build a discussion guide for this study".
---

# Moderation Guide Builder

Generate a ready-to-facilitate moderation guide for an Instacart UX research session. The skill builds **two structurally distinct guide formats** (chosen first, in Step 2a / Section 1):

- **Prototype / Usability** — bold-label reaction or read/do lists tied to approved stimuli, think-aloud, observation cues, optional ratings, experimental design, and optional vendor back-matter. Covers usability tests and concept tests without forcing a concept-reaction construct into a behavioral task. Template: `references/template-prototype-usability.md`.
- **Interview (IDI-style)** — open questions as nested prose probes in timed thematic blocks, no artifact. Covers in-depth interviews, diary check-ins, and focus groups. Template: `references/template-interview.md`.

Both share one spine (stakeholder header, parameter table, pre-session checklist, post-session debrief) and one delivery pipeline. Consent is format-specific and appears once: a Consent table for interviews, or a read-aloud Introduction list for prototype studies. The methodology is grounded in Steve Portigal, Indi Young, Nielsen Norman Group, Erika Hall, Nikki Anderson, and de-identified lessons from completed team studies.

### Guiding Philosophy — H.E.A.R.T. (from Instacart's AIxUXR Playbook)

Every guide this skill produces — and every session it supports — must uphold the **H.E.A.R.T.** framework. The moderator is the final authority; this skill is a co-pilot, not the driver.

| Principle | What It Means for a Moderation Guide |
|-----------|--------------------------------------|
| **H — Human-centered** | Prioritize the participant's context, comfort, and dignity. Questions serve their lived experience, not our curiosity. |
| **E — Experience-focused** | Every interaction in the session (consent, warm-up, probes, close) must feel intuitive, respectful, and positive. A clunky moderator moment is bad research. |
| **A — Amplifying** | AI drafts the protocol; the human researcher drives strategy, synthesis, and empathy. The guide is a starting point, not a script cage. |
| **R — Responsible** | Proactive about ethics, PII, consent, and bias mitigation — not a box-check. Scrub PRDs/RPPs of PII before pasting. |
| **T — Transparent** | Disclose AI-assisted drafting to stakeholders. Disclose the approved study purpose and any planned recording/observation to participants. Trust is the currency. |

**Source note:** H.E.A.R.T. is the team's responsible AI-assisted research framework. Internal source identifiers are intentionally omitted from this public package.

The researcher is the final authority, and the skill is quick: it asks only the **type of study**, the **format** (moderated only), and the **timing**, one question at a time and all up front (an unmoderated study is handed off at the end), makes the best informed choice for everything else from the PRD, plan, or brief, and lists every choice it made at the end so the researcher can change any of them. Never lock in a safety-critical item (consent, recording, privacy, incentive wording; source authorization; destination and sharing) without the source or the researcher: use `[TBD — confirm ResOps standard language]` or ask. Ground every parameter and question in the supplied inputs; if a fact is not in the inputs, mark it `[TBD — fill in]` rather than inventing it ("grounded in data, never assumed").

---

## Completion contract

For a real-study run, completion requires all gates 0–6:

0. **The type of study, then the format (moderated only) and the timing, have been confirmed, all up front** (the only study questions, asked one at a time, plus the "Interview vs. your plan" follow-up when it applies), and the matching template reference has been loaded: Moderated (remote or in person) usability/prototype test → `references/template-prototype-usability.md`; Moderated (remote or in person) interview → `references/template-interview.md`; Unmoderated remote (UserTesting or Maze) → after the timing answer, show the hand-off message and hand off to `/usertesting-script`, which writes the unmoderated usability test script straight away (no moderation guide). The type forks every downstream step. See Step 2a and Step 3.
1. Non-public sources are authorized for AI processing before access, participant-level data is excluded, and the minimum necessary de-identified inputs have been read. Follow `references/source-and-delivery-safety.md`.
2. Every study parameter other than type and timing was decided from the source and is listed in the closing **Decisions I made** table, and the whole guide was built in one pass from the matching template, source-grounded and included in the final audit — the sequence depends on the chosen format (interview: Objectives → Introduction & Rapport → thematic deep-dives → Wrap-Up → optional Parking Lot; prototype: Objectives → Intro → Background → construct-matched stimulus/task phases → optional Comparisons/Recap → Wrap-Up → optional vendor back-matter).
3. The mandatory baseline safety/method audit has passed. The enhanced two-reviewer check has also run when the researcher opted in, with confirmed fixes folded in.
4. When a Doc will be created: the Drive destination is set (the plan's or PRD's folder, or the one folder the researcher gave when there is none), a fresh permissions read shows it is no broader than the intended audience, and one partial-Doc policy (trash it, or keep it marked PARTIAL) is recorded before creation.
5. The guide has been built into the **team template** Google Doc (`references/guide-doc-design.md`) with `scripts/script_doc_layout.py`: validate the spec → build (6 revision-bound phases, the last turns RACI names into people chips) → read back → verify PASS → render. Plain native Google Docs is only a disclosed fallback when the builder cannot run.
6. A working Google Doc link has been returned with a one-line pilot reminder and verification status (a test run with no requested test Doc returns the labeled approved Markdown instead and says no Doc was created).

**A real study always ends with a verified Google Doc**, never a Markdown or .md file; Markdown is only the working draft the Doc is built from. **A test run stays out of Drive unless the tester explicitly asks for a test Doc** (the same rule as `/research-plan`, set 2026-12-10): without one, it ends with the approved Markdown, labeled as a test, and says no Doc was created. A requested test Doc is titled `[TEST] …`, carries the `⚠️ TEST ARTIFACT` warning at the top, goes to a private, owner-only folder, and is never written to a tracker or progress file. For a demo, mock, sample, fixture, or pressure test, gates 0–3 apply in full and gates 4–6 apply only when a test Doc was requested. For the Unmoderated hand-off, gates 0 and 1 apply, and no moderation guide or audit is built: the delivery gates are settled right after timing (still up front, Step 3) and passed to `/usertesting-script`, which builds the script Doc in the team script design, then ends with the **Decisions I made** table for the choices the script made from the plan.

The mandatory baseline audit and any selected enhanced review run before the final Google Doc is drafted. Drive destination confirmation must happen before document creation.

Markdown is an intermediate representation for every run, never the completed deliverable.

## Flow overview

| Step | Work | Completion gate |
|---|---|---|
| **1** | Run `scripts/check_connections.py` and show its Gohan + gws banner at the top of the first message → check the other connections and flag any that need sign-in → establish source authorization/minimization, then gather the de-identified plan, brief, approved notes, or free-form description → announce the 3-section structure | Missing connections flagged in the first message; inputs authorized and received; researcher understands the workflow |
| **2** | Analyze inputs; prepare source-grounded Recommended options for Section 1; run the Say-Do Gap risk check | Recommendations and risk flag prepared for approval |
| **3** | **Section 1 — Type of Study, Format & Timing:** one question at a time: **type of study** (Moderated remote, Moderated in person, or Unmoderated remote (UserTesting or Maze), which ends with the hand-off to `/usertesting-script`), then, only if moderated, **format** (usability/prototype test or interview), then **timing** (minutes only) for every type. All questions come first; the hand-off and the build happen at the end without waiting on the researcher. The skill decides every other parameter from the PRD/plan/brief (participants, profile, tasks, team, protocol, links, backup, rating) and never asks the study title. When a Doc will be created, the delivery gates follow: the partial-Doc policy, the write route (only with `gws`), and the Drive folder only when the plan has none of the researcher's own. | Type, format (moderated) and timing confirmed; delivery gates settled when a Doc will be created |
| **4** | **Section 2 — Guide Content:** the skill builds the whole guide in one pass from the matching template, with no approval pop-ups | Every required template block present in the assembled draft |
| **4.5** | **Section 3 —** always run the baseline safety/method audit; apply fixes automatically and list them, except safety-critical changes, which need the researcher | Audit passes; fixes applied and listed; affected audit rows rerun |
| **5** | Run the two-reviewer check only when the researcher asks for it and independent reviewers are available | Review complete or disclosed as skipped/unavailable |
| **6** | For a real study or a requested test Doc, preflight capabilities and Drive ACL; create once; build the team template Doc with `scripts/script_doc_layout.py`; read back content, parent, and permissions; verify the PDF of the same revision with `scripts/guide_delivery.py` and look at every page. Always show the **Decisions I made** table. | The Google Doc passes its completion contract (a test run with no test Doc returns the labeled approved Markdown) |

## Portable Google Docs contract

The skill must work for any researcher with a write-capable Google Docs integration.

- **The team template is the only deliverable look** (set 2026-12-07 by the research lead: "this is my template... this is how i want the final google docs to look like"): the same design as the unmoderated script Doc, described in `references/guide-doc-design.md`, with exact values in `references/script-doc-style.json`, built and verified by the bundled `scripts/script_doc_layout.py`. Plain native Google Docs is only a disclosed fallback when the builder cannot run.
- Do not depend on a personal template, custom font beyond the bundled template contract, private reference document, hardcoded folder ID, personal styling script, command-line utility (gws/gohan), or researcher-specific authentication setup for a real run to succeed. The template builder is bundled with the skill and portable; it is not a personal dependency. When `gws` is the researcher's only Docs write route, its `build` command can use it after the Section 1 write-route approval; it is never required: with any other connector use its `plan` phases.
- Before creating any Doc, set the Drive destination (Step 3, Delivery gates), fresh-read its effective permissions against the intended audience, and record the partial-Doc policy. Never write to a hardcoded personal folder or broaden sharing silently. Follow `references/source-and-delivery-safety.md`.
- If no write-capable Docs integration is available, preserve the approved markdown draft and report that the required deliverable is blocked. Do not call the markdown output final.

## Interaction contract

The skill asks as little as possible. Use native `AskUserQuestion` checklist pop-ups when available, and only for these:

- **Section 1, one question at a time:** type of study (moderated or unmoderated); then, only if moderated, format (usability/prototype test or interview); then timing for every type. When the researcher picks Interview for a prototype-shaped plan, one follow-up: **"Section 1: Interview vs. your plan"** (Step 2a). This is the only allowed extra Section 1 question.
- **Delivery gates, only when a Doc will be created (a real study, a test run whose tester asked for a test Doc, or an Unmoderated hand-off), right after timing:** the partial-Doc policy and the Google Docs write route (only when `gws` is the only route) in one call, plus one chat question for the Drive folder only when the plan or PRD has no folder of the researcher's own.
- **A safety-critical blocker** that cannot be resolved from the source or defaulted safely. Pasted participant-level data is one: use the personal-data message in `references/source-and-delivery-safety.md`. The source check itself is one inline line, not a pop-up (Step 1).

Everything else is decided, built, and reported. **Never ask:** the study title, participants, profile, tasks, team, recording wording, backup, rating, first-impression placement, approvals of individual blocks, or "accept the plan's values."

- Number the options. Mark one **Recommended**, based on the source.
- Keep the built-in **Other / comments** field so the researcher can type a custom value (for example "75 min" or "in-person").
- Each question has one Recommended option, at most two alternatives, and **"Brainstorm with me" last**. Three exceptions: the yes/no **Google Docs write route** approval, the **Partial-Doc policy** question, and the timing question (**"Section 1: How long is each session?"**), which shows minute values only (for example "60 min (Recommended)", "45 min", "90 min") with no description text and no Brainstorm option; the native Other field takes a custom length. After a Brainstorm exchange, re-show the same question with the revised options and wait for a pick. Native `AskUserQuestion` allows at most 4 questions per call and 4 options per question.
- Label each pop-up with its section and what it asks, with no step numbers, for example **"Section 1: What type of study is this?"** (never repeat the topic before the question). Put it at the start of the question text; the header chip (max 12 characters) holds a short form such as `Study type`, `Format`, or `Timing`.
- After the last Section 1 answer, do not stop again: build, audit, and deliver, then show the **Decisions I made** table so any choice can be changed afterward. An Unmoderated pick ends with the hand-off message, then `/usertesting-script` builds the script in the same turn, with no further questions. The researcher isn't waiting around: every question the run needs is asked in Section 1, up front.

If native pop-ups are unavailable, state **"Inline fallback — native checklist unavailable in this environment"** and reproduce the same numbered options, labels, and selection instructions in chat. Do not silently substitute an unlabeled prose question.

---

## Step 1 — Gather Study Inputs & Orient the Researcher

### Connection check — first, before any questions

**Run the bundled Gohan + gws check first.** Before anything else, run `python3 scripts/check_connections.py` from this skill's folder, outside the Claude Code sandbox (gws reads the system keychain, which the sandbox blocks). Paste the banner it prints, word for word, as the first lines of your first message. It confirms Gohan is connected and gws is signed in, using one tiny Google Drive metadata call; it reads no document content.

- **✅ both lines:** continue.
- **🔴 a line:** keep the banner visible, give the researcher its **Fix** line, and carry on with the steps below that need no connection. The guide Doc can't be created until both lines are ✅; re-run the check before Step 6.
- **🟡 sandbox:** the check didn't really run. Re-run it outside the sandbox before you report anything to the researcher.
- **Test run or Unmoderated hand-off, and the check can't run** (it exits with an error, or still shows 🟡 sandbox after one re-run outside the sandbox): this bullet takes precedence over the re-run instruction above. Record "not run" and carry on drafting; ask "What name should I put as the researcher?" when the guide needs one. The check must pass before Step 6 creates the Doc.

**The researcher's name comes from this check.** The person running the skill is the researcher. Use the name after “signed in as” in the banner wherever the guide names the researcher, and as the Responsible role (Row 9) only when the source names no Responsible person; when the source names one (for example the plan's RACI), keep the source's name. Name the moderator only when the source or the researcher says who moderates; otherwise leave `[moderator name]`. Never use the skill author's name or a name from memory, older projects or these skill files. If the check couldn't read a name, ask: “What name should I put as the researcher?”

Then check each connection the run depends on, with a quick authentication or metadata call rather than trusting the tool list (a listed tool can still ask for sign-in; Claude Code also reports servers that need authentication when the session starts). This connection check must not open or retrieve source content; content access starts only under the source-authorization gate below. If a connector's only tools return content (search or chat, as with most Glean servers), don't run a test query: use the session's sign-in report or its `/mcp` status, and treat the first authorized read as the live check.

| Connection | Needed for |
|---|---|
| Enterprise search (e.g., Glean) | Reading a shared internal plan or brief (Step 1) |
| Google Drive / Docs | Reading shared docs (Step 1); creating and verifying the guide Doc for every run (Step 6) |
| `two-reviewer-agent-check` skill | The optional enhanced reviewer panel (Step 5); check the live skill list |
| Slack | Shared threads; check only when a Slack link comes up |

**Flag every missing or signed-out connection in your first message**, so the researcher can sign in while you gather inputs instead of finding out halfway through Section 1. That covers every row above except Slack. Name the connection, say what it's for, and give the sign-in steps. Glean is the one most often signed out; for any other connection, use the same steps with its name swapped in:

> **Glean isn't signed in.** I use it to read the internal plan or brief you share. To sign in, type this in Claude Code (the chat box you're using now):
>
> ```
> /mcp
> ```
>
> Pick **glean** (if the list shows more than one Glean entry, such as `glean` and `glean_default`, do this for each one marked as needing sign-in), choose **Authenticate**, finish signing in on the browser tab that opens, then come back and say **done**. On claude.ai, connect it from your connector settings instead. Or say **skip Glean** to continue without it.

Continue with the source-authorization gate and the request for inputs while the researcher signs in; neither needs a connection. When a new source type comes up later (a Slack thread, say), check that connection the moment it's mentioned and flag it the same way. Re-check right before reading a shared source: if its connection is still missing, wait for sign-in or an explicit skip; after a skip, ask for the minimum necessary content to be pasted instead. Missing Docs write access matters only for a real study or requested test Doc, which then ends with a blocked draft; missing `two-reviewer-agent-check` means the enhanced panel is unavailable, and the baseline audit still runs.

### Source authorization and inputs

Before opening or using non-public material, apply `references/source-and-delivery-safety.md`: confirm the researcher's authority and approved AI processing, source audience, minimum necessary content, and redaction. In quick mode this is **one inline line, not a pop-up**: when a plan or PRD is pasted or linked, the first reply opens (after the connection banner) with *"I'll use this as a de-identified internal plan you're cleared to use with AI tools. If that's not right, say stop."* Going on counts as confirmation. If the source holds participant-level data (names, emails, phone numbers, addresses, session times), stop instead with the personal-data message in the safety reference. Do not request participant-level data. Pasting or attaching content does not establish the requester's authority or approved AI-processing status; apply the same gate before using pasted non-public material.

Ask the researcher to paste or share the de-identified study inputs. Say:

> "To build your moderation guide, share the de-identified study plan, brief, approved notes, or a plain-English description. Please leave out participant names, contact details, schedules, and recording links. **For a usability/prototype test, include the approved prototype link or a description of the flows.** I'll extract the parameters, recommend the type of study, and build from there (or, for an unmoderated study, hand it to `/usertesting-script` for an unmoderated usability test script)."

**Accept any de-identified format:** plan, brief, approved notes, or verbal description. For a shared Google Doc URL, complete the source-authorization gate before reading it. If no authorized reader is connected, ask for the minimum necessary content to be pasted instead.

### Orientation announcement

Once the inputs are in hand, before asking any parameter questions, say in chat:

> Now that you've shared your inputs, I'll read them, make my best recommendation, and ask you one question at a time, all up front: **what type of study this is**, then, for a moderated study, **the format**, then **the timing**. Then I'll build the whole guide without stopping. (An unmoderated study goes to `/usertesting-script` at the end instead.)
>
> **What happens next**
> **Section 1:** you pick the type of study (Moderated remote, Moderated in person, or Unmoderated remote (UserTesting or Maze)); for a moderated study, the format (usability/prototype test or interview); then the session timing.
> **Section 2:** I write the full guide from your plan, with every other choice made from the plan.
> **Section 3:** I run the safety and method audit, fix what it finds, and return the guide with a short **Decisions I made** table so you can change any choice.
>
> Reading your inputs now…

Section 1 is the only planned questioning phase (plus the delivery gates when a Doc will be created).

---

## Step 2 — Analyze and Propose Structure

Analyze the inputs and prepare the Recommended options for the Section 1 questions, and the decision for every other parameter. Extract directly from the source material; do not invent details or show a redundant recommendation table. Read the plan's header and title row too (for example a quarter such as "Q4 2026" for the study period, or the owner).

### 2a. Guide Format Selector (THE top-level fork — determines the whole template)

**The skill produces two kinds of moderation guide, and they are structurally different documents.** Every downstream step (Section 1 parameters, Section 2 blocks, OUTPUT TEMPLATE, verification) branches on this choice. Pick the format **first**, load its template reference, and build from it:

| Format | Load this reference | Body shape | Anchored to | Use when |
|--------|--------------------|-----------|-------------|----------|
| **Prototype / Usability** | `references/template-prototype-usability.md` | Bold-label reaction or read/do lists tied to approved stimuli; observation cues remain prose outside the lists | An artifact — Figma/live product/screens | The participant **reacts to, interprets, compares, or uses** a design under test |
| **Interview (IDI-style)** | `references/template-interview.md` | Open questions as **nested prose bullets** in timed thematic blocks — no body tables | Nothing — the conversation *is* the session | The participant **talks** — recounts experience, opinion, mental model |

**How the choice is made:** the researcher picks **Moderated remote** in the first Section 1 question and then the **format** in the second (see Step 3): usability/prototype test → Prototype/Usability; interview → Interview. Recommend the type and the format from the PRD or plan and the input signals below.

**Decision signals (to set the Recommended option):**
- → **Prototype/Usability** when inputs include a prototype/Figma link, mockups, screens, or an on-device/on-cart stimulus; words like *usability, concept test, first impression, reaction, comprehension, task, flow, walkthrough, click, can they complete X, where do they get stuck*; a design under evaluation (especially multiple variants); or counterbalancing is a concern.
- → **Interview** when there is **no artifact** — just topics/themes to discuss; or goals phrased as *understand why / how they feel / their experience / their mental model / their vision*; or participants recruited to talk about a domain; or future/landscape/opinion studies.
- **Tie-breaker:** a testable artifact plus an approved reaction, comprehension, comparison, or "can they do X" construct → Prototype. Purely "learn what they think and why," no artifact → Interview. A short warm-up interview *inside* an artifact-based session does **not** make it an interview guide.

> **⚠️ Interview requested for a prototype-shaped plan (live-test finding, 2026-10-02):** if the researcher asks for an interview guide but the source plan's *Method & approach / Stimuli & protocol* define artifact-based tasks (prototype sessions, order comparisons, think-aloud tasks), the plan's hypotheses **cannot be answered by a talk-only guide**. Name the mismatch explicitly and ask one follow-up pop-up, labeled **"Section 1: Interview vs. your plan"** (question text "Section 1: Interview, or your plan's prototype test?") (the one allowed extra Section 1 question, asked before timing), with exactly two paths plus "Brainstorm with me": **(a)** keep the prototype test the plan specifies, in the plan's own mode (per the tie-breaker above; for an unmoderated plan that is the Unmoderated hand-off, never a silent switch to moderated), or **(b)** reframe the guide as a **separate pre-prototype discovery round** — its own goal ("ground the premises behind the plan's hypotheses"), its own timeline/dates in the parameter table (not the plan's session dates), an interpretation limit stating that testing the module itself needs the plan's prototype sessions, and a note that the plan's method/timeline rows need amending to match. Never silently ship a talk-only guide carrying the plan's session dates and hypotheses as if it could test them. On path (b), keep the plan's period, sample, order quotas, and device as source context only; mark the round's dates, sample, recruitment, and any unapproved protocol terms `[TBD — fill in]` (or the exact safety placeholder), and list the affected plan rows as proposed amendments. The plan's recording and privacy commitments were written for its own sessions: for the new round, keep them as `[TBD — confirm ResOps standard language]`, flagged safety-critical, unless the researcher confirms they apply. Audit two mappings and report them separately: the round's own objectives → open questions (the coverage target), and the plan's objectives, research questions, and hypotheses → **deferred**, each naming the evidence the prototype sessions still need. Never pass the original study on premise evidence. The deferred list sits in the interpretation limit, which goes in its own short **Interpretation limit** section after Research Objectives, and the round's dates go in a **Dates** row of the parameter table.

> **⚠️ Unmoderated plan, moderation guide requested (live-test finding, 2026-12-04):** if the source plan's *Method & approach* says the sessions are **unmoderated** (UserTesting, Maze, or any run without a live moderator), a moderation guide does not fit the plan as written. Make the hand-off the Recommended answer in the type question and say why in one line. If the researcher still picks a moderated type, build it and record it in **Decisions I made** as a **plan change** (unmoderated to moderated), with a note that the plan's Method & approach and any launch or timeline rows must be updated. Never silently build a moderated guide that carries an unmoderated plan's dates, sample, or tooling. **Exception, path (b):** the plan's own test keeps its mode, so record the discovery round as a **proposed plan addition** (a separate moderated round), not as a mode change.

**Where the old 5 study types land:** *Usability Test* and *Concept Test* (artifact-driven; task-led or reaction-led by construct) → **Prototype/Usability**. *In-Depth Interview (IDI)*, *Diary Study Check-in*, and *Focus Group* (conversation-driven) → **Interview**. Automatically load `references/mod-guide-methodology.md` §3 for concept tests, diary check-ins, and focus groups; those subtypes need their specific reveal, entry-review, or turn-taking rules.

**Time split (applied to the confirmed duration):**

| Format / study type | Time Split |
|---------------------|-----------|
| Prototype — Usability Test | 5% intro / 5% background / tasks no more than 80% (Comparisons count as tasks) / Wrap-Up never more than 5 min for 45 to 60 min sessions, about 10% for longer ones, because a 15% wrap gave 4 short questions 9 min in a live test. Round to whole minutes, then move any spare minute into intro or background so tasks stay at or under 80%. Worked splits (intro / background / tasks / wrap): **45 min = 2 / 3 / 35 / 5; 60 min = 4 / 3 / 48 / 5; 75 min = 4 / 4 / 60 / 7; 90 min = 5 / 5 / 72 / 8**. Four buckets: the prototype parameter table wants intro/background/tasks/wrap separately |
| Prototype — Concept Test | 5% intro / 10% background / stimulus/reaction phases (a comparison block counts toward them) no more than 75 to 80% / Wrap-Up 3 min at 30 min, never more than 5 min for 45 to 60 min sessions, about 10% for longer ones; spare minutes go to intro or background. Worked splits (intro / background / concepts incl. comparison / wrap): **30 min = 2 / 3 / 22 / 3; 45 min = 2 / 5 / 34 / 4; 60 min = 3 / 6 / 46 / 5**. Keep each concept to at most 4 to 5 prompts at 6 min per concept |
| Prototype — In-person observation (home, kitchen, store) | intro 5% / setup and tour about 5% / observed activity no more than 80% / wrap about 10%. Worked splits (intro / setup / activity / wrap): **60 min = 4 / 4 / 47 / 5; 90 min = 5 / 5 / 72 / 8** |
| Interview — IDI | Consent 1 + Introduction 2 + Background about 5 to 8% / core (themes) 70 to 80% / Wrap-Up 4 to 5 min up to 60 min, about 10% beyond. Worked splits (consent / intro / background / core / wrap): **30 min = 1 / 2 / 2 / 21 / 4; 45 min = 1 / 2 / 3 / 35 / 4; 60 min = 1 / 2 / 5 / 47 / 5; 75 min = 1 / 2 / 6 / 58 / 8; 90 min = 1 / 2 / 7 / 72 / 8** |
| Interview — Diary check-in | Use the IDI worked splits, with Background replaced by a brief reconnect (1 to 2 questions): **30 min = 1 / 2 / 2 / 21 / 4; 45 min = 1 / 2 / 3 / 35 / 4; 60 min = 1 / 2 / 5 / 47 / 5**. Inside the core, at least two-thirds goes to the participant's own entries, and the logging-problem check takes at most 3 min (30 min: entries 14, fit 4, logging 3) |
| Interview — Focus Group | 15% / 70% / 15% |

Rationale: time splits follow NN/g's qualitative usability testing study guide and Rosala's interview-guide conventions.

### 2b. Skip the recommendation table — go straight to Section 1 pop-ups

**Do NOT show a "Based on your inputs, here's what I recommend" summary table.** After analyzing the inputs internally, go straight into the Section 1 `AskUserQuestion` pop-ups (Step 3). The extracted parameters inform the Recommended options in each pop-up — they do not need to be shown as a standalone table first.

**Hand-off to Section 1 (Step 3):** immediately after Step 2a/2c analysis, ask the first Section 1 question (Row 0) in the same turn. No intermediate table, no interim summary in chat.

### 2c. Say-Do Gap Risk Check

Flag **High** if the study asks *only or mostly* about stated behavior, preferences, or intent rather than observable action — e.g., "how often do you cook at home?", "would you pay for this?", "do you read ingredient labels?" (see references/mod-guide-methodology.md §2a for the full signal list). Flag **Low** if the study is a usability test or otherwise observes actual behavior with a planned follow-up (§2a). Flag **Medium** for everything in between — e.g. a study that's mostly observational (usability, contextual inquiry) but includes a handful of stated-preference or frequency questions alongside the core task-based content.

**Effect on the generated guide:** both **Medium and High** automatically include the **conversational** Say-Do Gap techniques (neutral incident gates, non-accusatory gap probes, and §2c social-desirability counter-moves) — Medium studies apply them only to the relevant stated-preference questions. Only **Low** skips the module entirely. This also sets the Row 8 decision in Step 3: Medium/High → Recommended = Include; Low → Recommended = Skip. **Diary/photo pre-work and participant artifact collection are off unless the approved plan and protocol explicitly define** the collection, participant permission/consent, transfer channel, audience/access, and retention/deletion.

Source: NN/g "Why User Interviews Fail" — *"Interviews do not produce reliable data about user behavior."* Indi Young's listening sessions also warn: people reconstruct rather than report.

### 2d. Build the internal source crosswalk

Before drafting, map every approved plan objective, research question, and supplied hypothesis to at least one guide block. For prototype studies, every supplied objective, RQ, or hypothesis maps to a required, **construct-matched evidence-collection element**: completion, discoverability, navigation, and use → executable task plus observation cue; comprehension, reaction, recall, relevance, desirability, trust, preference, and comparison → required neutral prompt, plus a P8 first-impression prompt only at approved first exposures. Split mixed constructs. **Never convert a reaction, recall, comprehension, or desirability hypothesis into an invented behavioral task.** If no valid guide item can test the construct, flag a method mismatch and block coverage approval. When the plan itself assigns part of a hypothesis to a later study or experiment (for example "go on to cook it"), map the testable part and disclose the rest in the delivery summary, not only in a working log. When a comprehension construct is under test (for example whether participants read a control as a recipe change or as a filter), word the Scenario, Expectation, and Task neutrally so they don't name the answer, and list any priming you can't avoid in **Decisions I made**. Record when each comprehension response was collected (spontaneous first notice, after the moderator pointed, after the participant acted, or on the second design) and never credit an unaided reading after a cue. A result that covers only part of a hypothesis (for example fit, without later cooking) never passes the whole hypothesis. For interviews, every objective maps to an open question. Preserve the plan's sample, timeline, cohorts, stimuli, recording/privacy commitments, and ownership exactly. Mark any requested deviation as a proposed plan amendment and obtain approval in the relevant Section 1 decision. The crosswalk is a working audit artifact, not a section in the delivered guide.

---

## Step 3 — Section 1: Type of Study, Format & Timing (the only study questions)

Section 1 asks **one question at a time**. Unmoderated: study type → session length → delivery gates → hand-off and build, with no format question. Moderated: study type → format → session length → delivery gates (when a Doc will be created). A protocol mismatch or a real Drive write has its own safety gates; neither is a routine demo question.

### Quick-mode rule (live-test findings, 2026-12-04)

Two live runs asked 17, then 13, setup and approval pop-ups, almost all of which only re-confirmed values the plan already stated. The researcher's instruction: ask only **what type of study** and **the timing**; read the PRD or plan and make the best recommendation; then write the script. So:

1. **Ask the Section 1 questions one at a time, in order:** Row 0 (type of study: moderated or unmoderated), then, only if moderated, Row 0B (format: usability/prototype test or interview), then Row 4 (timing) for every type. Each answer sets the next question's options, so never batch them in one call. **Every question comes up front:** for an Unmoderated pick, the hand-off happens only after the timing answer and the delivery gates, and nothing after it asks the researcher anything.
2. **Decide every other row yourself** from the PRD, plan, or brief, using the **Recommended** column of the table below as the decision. **Path (b) exception** (a separate discovery round, Step 2a): the plan's sample, profile, quotas, device, timeline, and session length belong to the prototype study, so they are context only. Rows 5 and 6 and the round's dates become `[TBD — fill in]` proposals, and the timing answer applies to the discovery round only. Use the source's wording verbatim when it states a value. When it does not, choose the best method-appropriate default and list it in **Decisions I made** as a skill default. Leave links, names, and wording you cannot ground as `[TBD — fill in]`.
3. **Never ask** the study title (Row 0A is derived), "accept the plan's values," delivery model, rating, first-impression placement, backup, RACI, recording wording, or approval of an individual block.
4. **Safety-critical items are never defaulted:** recording, observation, privacy, retention, incentive, and consent wording stay `[TBD — confirm ResOps standard language]` unless the source states them; stakeholder names come only from the source (Responsible = the source's named Responsible, else the signed-in name from the connection check); source authorization and Drive destination/sharing follow `references/source-and-delivery-safety.md`.
5. **Record every decision** for the closing **Decisions I made** table: the row, what you chose, where it came from, and how to change it. Label the source with one of five tags: **plan wording** (only when the guide uses the plan's own words), **inference from the plan**, **skill default**, **researcher choice**, or **proposed plan change**. Split a decision that mixes a fact with a choice (for example "smartphone" is plan wording; "their own phone" is an inference). Quote hedges such as "(interpretation, ...)" and hypothesis provenance tags verbatim. Flag every difference from the plan (for example moderated instead of unmoderated) as a **plan change** and name the plan rows that must be updated.
6. After the last Section 1 answer, do not stop again: build the guide, audit it, deliver it. The only exceptions are the Unmoderated hand-off, the "Section 1: Interview vs. your plan" follow-up (Step 2a), and the delivery gates when a Doc will be created.

### The Section 1 questions

**Row 0, Type of study** (single). Question text: **"Section 1: What type of study is this?"** (never repeat the topic, as in "Section 1: Type of study. What type of study is this?"); header chip `Study type`. Options: **Moderated remote**, **Moderated in person**, **Unmoderated remote (UserTesting or Maze)**, and **Brainstorm with me**. Recommend from the PRD or plan: a moderator-led session points to Moderated remote; a source that says in person, in a lab, at home, in their kitchen, or in store points to Moderated in person (Row 3 = in person); a plan that says unmoderated points to Unmoderated remote, with this description: "Your plan says unmoderated prototype test, so I'll hand it to `/usertesting-script` for an unmoderated usability test script." Describe the plan by method only; never name a single platform (the researcher may run it on UserTesting or Maze). Moderated in person then asks Row 0B like Moderated remote; "in person" typed in Other is read the same way. **If the researcher picks Unmoderated remote, stop and hand off to `/usertesting-script` after the timing question:** ask Row 4 (timing) next, then the delivery gates below (the script Doc needs a folder too), build no moderation guide, then show the hand-off message below and run the script build.

**Row 0B, Format** (single, only after a moderated pick). Question text: **"Section 1: Usability test or interview?"**; header chip `Format`. Options: **Usability / prototype test** (a prototype, screens, tasks, variants, or concepts and storyboards to react to), **Interview** (in-depth interview, diary check-in, or focus group; talk only), and **Brainstorm with me**. Recommend from the PRD or plan. On the pick, load the matching template reference (Step 2a) and decide its format-specific rows (Row 11). If the researcher picks Interview for a prototype-shaped plan, ask the **"Section 1: Interview vs. your plan"** follow-up (Step 2a) before timing.

**Row 4, Timing** (single, asked for every type, after the type and, for moderated, the format). Question text: **"Section 1: How long is each session?"**; header chip `Timing`. Show **minutes only**, never the time split. The options come from the answer before: **usability / prototype test: 60 min (Recommended), 45 min, 90 min**; **interview: 45 min (Recommended), 30 min, 60 min**; **unmoderated: 20 min (Recommended), 15 min, 30 min** (pass it to `/usertesting-script` as the session-length target). A concept test on storyboards or static concepts uses **45 min (Recommended), 30 min, 60 min**. When the source states a length, that length is Recommended instead and the other two options are the two nearest lengths to it from 30, 45, 60, 75 and 90 min (unmoderated: 10, 15, 20, 30 min). Use Other for a custom length. The time split (Step 2a) goes only into the guide (prototype: Session Flow; interview: the Duration row and timed headings) and the **Decisions I made** table.

Never number the pop-ups (no "Step 1 of 2"): label each by what it asks.

**Hand-off message (Unmoderated remote).** Say this, filling the brackets: *"Your plan says unmoderated [prototype] test, so I'll hand it to `/usertesting-script` for an **unmoderated usability test script** (runs on UserTesting or Maze). It carries over [the plan's objectives, tasks, sample, and stimuli] and your [N]-minute session length. No moderation guide was built."* Then, on its own line: *"Now I'll build out your unmoderated usability test script (about [N] minutes)."* Never name only one platform. Then run `/usertesting-script` with the plan and the timing answer in the same turn, with no further questions to the researcher. The hand-off skips the moderation-guide build and audit: the unmoderated script owns its own checks. It still ends with a **Decisions I made** table for the choices the script made from the plan (tasks kept, question types, anything left `[TBD — fill in]`). When the script goes into a Google Doc, `/usertesting-script` builds it in the team script design (its Rule 27, `scripts/script_doc_layout.py`), not in Option 4. Pass `/usertesting-script` the folder, intended audience, partial-Doc policy and write-route answer settled in the delivery gates, so it asks nothing. On a test run, pass the run type too: `/usertesting-script` still builds a `[TEST]` script Doc (its own rule), so the delivery gates run and the folder must be private and owner-only.

**Delivery gates (only when a Doc will be created: a real study, a test run whose tester asked for a test Doc, or an Unmoderated hand-off, whose script Doc `/usertesting-script` always builds).** The delivery style is always the team template, never asked. **The folder is not asked by default:** the Doc goes in the same Drive folder as the plan or PRD (the same rule as `/research-plan`). Ask for a folder once, in chat, only when the plan's folder isn't the researcher's own (for example, it lives in someone else's Drive), when the researcher names another place, when there is no plan folder (the plan was pasted or shared as a local file), or when a test Doc needs a private, owner-only folder and the plan's folder is shared. Then ask one pop-up call: **Partial-Doc policy**, which must preauthorize exactly one partial-artifact recovery path ("Trash it" moves a failed or half-built Doc to Drive trash by its verified ID; "Keep it, marked PARTIAL" retitles it `[PARTIAL] …` and restricts it to the owner in the same folder; if neither is supported, block before creation), plus **Google Docs write route** only when `gws` is the only way to write to Google Docs. A test run with no requested test Doc skips all of this.

### Parameter decisions (ask ONLY Row 0, then Row 0B for a moderated study, then Row 4 for every type; decide every other row from the source)

Only **Row 0**, **Row 0B**, and **Row 4** are asked (Row 0B only after a moderated pick; Row 4 for every type, last). For every other row, the **Recommended** column is the decision, and the **Alternatives** column lists what the researcher can ask for afterward. Rows 0A and 1 to 3 and 5 to 11 are decided silently and recorded in **Decisions I made**. The delivery rows apply only when a Doc will be created (Delivery gates, above): FINAL-1 and ROUTE are asked, FINAL-2 only under its condition, and LAST never.

| # | Question | Select | Recommended (Claude's pick) | Alternatives |
|---|----------|--------|------------------------------|--------------|
| **0** | **Type of study** — Moderated remote, Moderated in person, or Unmoderated remote (UserTesting or Maze) (**ALWAYS ASKED, first, on its own**) | single | The type the PRD or plan points to (moderator-led: Moderated remote; in person, lab, home or store: Moderated in person; plan says unmoderated: Unmoderated remote) | The other types · "Brainstorm with me". **Unmoderated remote: ask timing, then show the hand-off message and hand off to `/usertesting-script`** |
| **0B** | **Study format** — Usability / prototype test or Interview (**ASKED only after a moderated pick**) | single | The format the PRD or plan points to (prototype, tasks, variants: usability/prototype; talk only: interview) | The other format · "Brainstorm with me". On the pick, **load the matching template reference** and decide its format-specific rows in Row 11 |
| **0A** | **Study title** — derived, NOT asked (no pop-up) | none | Exact source title, or a concise source-grounded draft when none exists; shown in the first Section 2 draft, where the researcher can change it | n/a |
| 1 | **Phase/scope** — which phase or sub-study to build (only if multi-phase plan) | single | The earliest unbuilt phase | Other phases · Both phases |
| 2 | **Study sub-type** (within the chosen format) | single | Interview → IDI / Diary / Focus; Prototype → Usability / Concept — best fit from inputs | The next-best sub-types (skip when only one plausibly fits) |
| 3 | **Moderation style** | single | Set by Row 0: Moderated remote (the team default, most sessions); Moderated in-person only when the researcher or the source says so | The other moderated mode; use Other for a specific platform/location |
| 4 | **Duration** (session length — exclusive; **ASKED for every type, last, minutes only**) | single | Extracted minutes, else the default for the answer before (usability/prototype 60, interview 45, unmoderated 20) | The two method-appropriate alternatives (usability 45 or 90; interview 30 or 60; unmoderated 15 or 30); use Other for a custom duration |
| 5 | **Number of participants** | single | The source's N for this study (on path (b): `[TBD — fill in]`, proposed, never the prototype study's N), else the method default (IDI N≈12, usability N≈5–8, concept/focus N≈8–12) | Smaller / larger options |
| 6 | **Participant profile** | single | Extracted screen criterion for this study (on path (b): a proposal marked `[TBD — fill in]` until approved) | Looser / tighter alternatives |
| 7 | **Key topics / tasks / flows** | multi only for 2–3 items; otherwise single confirm/revise | The complete extracted set | Remove/reorder · Add/reframe |
| 8 | **Say-Do Gap module** | single | Include / Skip / Let Claude decide — Recommended depends on Step 2c risk flag (usually **Include** for interviews on stated behavior; usually **Skip** for prototype tests, which observe behavior) | The other two |
| 9 | **Stakeholders (RACI)** | single confirm/revise | Decided from the source: names the plan, brief, or notes give; Responsible = the source's named Responsible, else the signed-in name from the connection check; when the source names people by function but gives no RACI roles, use the team convention (the same as `/research-plan`): Accountable = the product owner or PM it names, Consulted = the other named partners (design, engineering, data science, ML); `[TBD — fill in]` for a role the source leaves blank; mark the main owner `(DRI)` after their name (usually the Responsible researcher, unless the source names someone else) | The researcher can add or move people afterward |
| 10 | **Recording, observation, privacy, and incentive language** | single confirm/revise | Exact approved plan/ResOps protocol; `[TBD — confirm ResOps standard language]` for unknowns | No recording/observers · Revise approved protocol |
| 11 | **Format-specific rows** — pull from the loaded template reference (Rows 7–10 are shared; don't re-ask them) | varies | **Prototype:** delivery model · prototype link(s) · backup · device · experimental design · rating style · feedback-then-task. **Interview:** recruit source · blinded? · conditional blocks · horizon framing | Each row's own alternatives, per the reference |
| **FINAL-2** | **Drive destination + intended audience** | decided; one chat question only when the Delivery gates say so | The plan's or PRD's folder, after a fresh permissions read | Another folder the researcher names (a test Doc: a private, owner-only folder) |
| **FINAL-1** | **Partial-Doc policy** | single, no Brainstorm | Trash it by its verified ID | Keep it, marked PARTIAL and owner-only, in the same folder · Block creation when neither is supported |
| **LAST** | **Delivery style** (decided, never asked) | — | Team template (`references/guide-doc-design.md`) | Plain native Docs only as a disclosed fallback when the builder cannot run |
| **ROUTE** | **Google Docs write route** — only when `gws` is the only way to write to Google Docs | single, no Brainstorm | Use the helper | Don't create the Doc |

**Row 9 (Stakeholders) is decided from the source.** Fill a role only with a name given in the plan, brief, or notes the researcher shared. Responsible defaults to the signed-in name from the connection check. When the source lists a team by function without RACI roles, apply the team convention in Row 9 and list it in **Decisions I made** as inferred from the team list. Do not run a people or directory search, and don't carry names over from memory or older project files. Leave any other role as `[TBD — fill in]`. **Never fabricate a stakeholder name.**

**Rows that may be skipped, and only under these exact conditions** (every other row is decided and recorded):
- **Row 1 (Phase/scope)** — skip only when the inputs describe a single-phase study with no sub-studies.
- **Terminology note (Row 1):** "Phase" here means a study *sub-phase* — e.g. a diagnostic wave followed by a validation wave within this one study — not the RPP's "Phase 1–5" process-stage grid (Plan/Recruit/Fieldwork/Synthesis/Readout) in the Research Timeline header.
- **Row 2 (Study sub-type)** — skip only when exactly one sub-type plausibly fits the chosen format; otherwise choose the best fit and record it.
- **Row 8 (Say-Do module)** — for a prototype/usability guide this is usually Skip (the session observes behavior); decide Include only when the study also collects meaningful stated-preference data.
- **Row 11 (Format-specific rows)** — governed by the loaded template reference; decide every applicable row it defines.

(The delivery rows are skipped on a test run unless the tester asks for a test Doc; the delivery style is never asked.)

**Never skip a decision silently:** every row is decided and listed in **Decisions I made**, even when the plan states it exactly.

### Multi-cohort studies (comparison-cohort branching)

When the research plan specifies more than one cohort (e.g. an "abandoner" cohort vs. a "non-abandoner" comparison cohort — the same contrastive-design pattern the upstream `/research-plan` skill supports), don't leave per-cohort differences to be improvised inline. Label any Section 1 question or Section 2 theme/phase that diverges per cohort with an explicit `(Cohort A) / (Cohort B)` suffix (or however many cohorts exist) — e.g. "Theme 2 (Cohort A)" / "Theme 2 (Cohort B)".

**For a prototype/usability guide the cohorts often see *different stimuli or task flows*, not just differently-worded questions** — a between-subjects design (Section 1 Row P6). In that case the `(Cohort A)/(Cohort B)` label goes on the **flow/stimulus assignment** itself (which prototype variant or flow each cohort runs), and the cohort labels must be the same structure as the P6 experimental design and its counterbalance grid — one coherent scheme, not two unrelated mechanisms. State the per-cohort stimulus/flow assignment once, up top, alongside the experimental-design note.

### Question order rules

Section 1 asks **one question per call**, in order: Row 0, then Row 0B only after a moderated pick, then Row 4 for every type. Each answer sets the next question's options. After that, when a Doc will be created, the delivery gates follow.

When a Doc will be created, the final sequence is the **Drive folder** (only when it must be asked, in chat), then one pop-up call with **Partial-Doc policy** plus **Google Docs write route** when it applies. All of them are locked before Section 2 drafting begins.

For a test run with a requested test Doc, the folder must be private and owner-only (the tester's own project folder or My Drive), and the Doc is titled `[TEST] …`; never a shared team folder.

### How to phrase each question

For every question, structure the popup like this:

- **Question text** — short, plain English, ends with a "?". Example: "How long should the session be?"
- **Header chip** — ≤ 12 chars (`Duration`, `Participants`, `Study type`).
- **Option 1** — `(Recommended)` label suffix, with the Claude-picked value plus a brief description of *why* it was picked (Timing: minutes only, no description).
- **Options 2–3** — at most two alternatives with brief tradeoffs.
- **Final option** — "Brainstorm with me" (not on Timing or the write route).
- "Other" is auto-added — never include it manually. The researcher uses it to type custom values.

### 🎬 Test-run rule (no Doc unless asked)

**A test run stays out of Drive unless the tester explicitly asks for a test Doc.** Without one, build and audit the guide as usual, return the approved Markdown with the `⚠️ TEST ARTIFACT` line at the top, and say *"No Google Doc was created (test run)."* With one, build the same team template Doc in a private, owner-only folder, titled `[TEST] …`, with `test_artifact: true`, and never track it.

**A run counts as a test only when** the person starting it says so: "demo", "sample run", "test this skill", "show me how this works", "just demoing", "dry run", "mock", or an equivalent phrase. Otherwise it is a real study, with no question asked. A test run's output is never saved to project folders, trackers or progress files.

**Effect on Section 1:** the study questions still run so the test exercises the skill; the delivery gates run only when a test Doc was requested (or on an Unmoderated hand-off).

**Real runs:** the delivery gates always run (Delivery gates, above).

### Final destination, recovery, and delivery questions

**Destination (FINAL-2), not asked by default:** the plan's or PRD's folder. When the Delivery gates require a question, state the proposed folder and intended audience in chat; the researcher confirms or pastes another folder URL. Step 6 still does a fresh effective-permissions read before creation and never changes sharing; if the folder is broader than the audience, ask for another folder.

**Partial-Doc policy (FINAL-1):** labeled **"Section 1: Partial-Doc policy"**, with no "Brainstorm with me" option: **"Trash it (Recommended)"** moves a failed or half-built Doc to Drive trash by its verified ID (Drive keeps trashed files for 30 days) / **"Keep it, marked PARTIAL"** retitles it `[PARTIAL] …` and restricts it to the owner in the same folder. Offer only what the integration supports; if neither is, block creation.

**Delivery style (decided, not asked):** every guide uses the team template. If the builder cannot run (no write route that takes native batch requests), build plain native Google Docs and disclose the fallback.

**Google Docs write route (only when it applies):** before this row, check which Docs write route the run will use, with a capability or sign-in check that reads no content (`references/source-and-delivery-safety.md` §2). If a connected Docs tool takes the native Google Docs batch requests unchanged, bound to `writeControl.requiredRevisionId`, as a request-body parameter, use it and skip this row. A connector edit tool with its own simplified operation format or no revision binding does not count, even when its create, read, and trash tools work. If `gws` is the only way to write, ask once, in the same pop-up call as the partial-Doc policy, labeled **"Section 1: Google Docs write route"**, with no "Brainstorm with me" option. Say: *"Your Google Docs tool (`gws`) can't read edits from a file, so a bundled helper passes each batch of edits to it directly. While each batch is sent, other programs on this computer could briefly see it."* Offer **"Use the helper (Recommended)"** and **"Don't create the Doc"**. If they decline and no other route exists, Step 6 blocks before creation and the approved guide is returned as a blocked draft.

---

## Step 4 — Section 2: Guide Content (BUILD THE WHOLE GUIDE IN ONE PASS)

With Section 1 answered, build the entire guide from the matching template in one pass. **Do not ask for approval of any block.** Say one line in chat, then build:

**Always say this one line right after the last question, so the researcher knows no more questions are coming:** *"Now I'll build out your moderation guide (about [N] minutes)."* Use a rough, honest estimate (usually about 5 to 10 minutes for the build and audit, plus about 2 to 3 minutes for a Google Doc). For the Unmoderated hand-off, say *"Now I'll build out your unmoderated usability test script (about [N] minutes)."* right after the hand-off message.

- **When a Doc will be created:** add *"Then I'll audit it and create it in your Drive folder."*
- **Test run:** say *"It's a test run, so I'll return the approved Markdown and create no Doc."*, or, when the tester asked for a test Doc, *"It's a [TEST] Doc, private to you."*

Use the researcher's Section 1 answers and the decisions from the Parameter decisions table. Keep every `[TBD — fill in]` you cannot ground in the source. The sequence below is a content specification, not a list of approval steps.

**The blocks, in order — use the sequence from the loaded template reference (M = the number of blocks this study actually has):**

**If the format is Interview** (`references/template-interview.md`):
1. **Objectives** — plain goal bullets (no hypotheses / priority labels). Source-grounded.
2. **Introduction & Rapport** — welcome, session overview, participant control, and transition from the already-completed consent table. **No duplicate recording/privacy promise.**
3. **Background Questions** — topic-adjacent icebreaker questions. Auto-generated from template (use grocery/in-store standard block for store-based studies). Built automatically.
4. **Thematic deep-dive blocks** — **one block per theme** from the approved Row-7 list; open questions as nested prose probes; conditional themes flagged "if applicable." **When the Say-Do Gap module is Included (Row 8), each affected block's draft carries the visible `**Say-Do Gap Probe:**` prose line** — this is what makes Include vs. Skip visibly different.
5. **Wrap-Up** + optional **Parking Lot** — standard three-question close plus a thank-you: neutral theme playback, open catch-all, and participant questions. Built automatically.

**If the format is Prototype/Usability** (`references/template-prototype-usability.md`):
1. **Session Flow** — a Phase/Time table whose minutes sum to the approved duration; no counterbalance grid here. Built automatically.
2. **Objectives & Research Questions** — preserve supplied hypotheses and priority labels; never invent them. Keep them separate from the script. Source-grounded.
3. **Introduction & Think-Aloud Setup (read aloud)** — the one consent pass for a prototype guide, from the approved protocol only.
3b. **Background & Warm-Up** — simple numbered questions (Q1, Q2, Q3), no table format, no "Probes to use:" header. Observation cues at the end. Auto-generated from template.
4. **Phases (the core)** — **one block per phase / stimulus** from the approved Row-7 list, using the shape that matches the approved construct. A **usability phase** uses Scenario → P8-gated First impression → Expectation → executable Task → Alignment → approved rating. A **reaction-led concept phase** uses Stimulus reveal → P8-gated 5-second First impression → required neutral recall/comprehension prompt → reaction/relevance/desirability prompts → comparison/fit when applicable. Add a task to a concept phase only when an approved objective, RQ, or hypothesis measures observable behavior with the concept. Observation cues and probes stay in prose outside the bold-label list. Concept P8 = Task-only is invalid when an approved objective or hypothesis measures initial recall, comprehension, reaction, or desirability. Usability P8 = Task-only is invalid only when an approved objective or hypothesis measures unaided initial comprehension or reaction. When it is valid, P8 = Task-only means omit every First impression item and leave no placeholder. Never convert a reaction, recall, comprehension, or desirability hypothesis into an invented behavioral task.
4b. **Comparisons** — only when the plan names a comparison question; ask exactly as many as the plan names (required follow-ups count).
5. **Wrap-Up** — standard three-question close plus a thank-you: one reflection, one open catch-all, and participant questions. Auto-generated.
6. **Communication & Deliverables (+ Timeline)** — vendor-run only.

The **shared scaffolding** — `# Moderation Guide`, study title, ownership/RACI, parameter table, Pre-Session Checklist, and Post-Session Debrief — is standardized on both formats. Consent appears once in the loaded template: interview Consent table or prototype Introduction list. Show the scaffolding alongside the first core block.

### After the build

Run the mandatory baseline audit (Step 4.5) and, only when the researcher asks and independent reviewers are available, the two-reviewer check (Step 5). Apply the fixes as the Post-audit change control says, then deliver (Step 6) with the **Decisions I made** table.

### Assembly

Apply the approved parameters and blocks using the selected OUTPUT TEMPLATE. Interview core questions are nested prose bullets; prototype phases are bold-label read/do lists. Tables are limited to the shapes each template explicitly allows. Assemble the approved Markdown intermediate. A real study, or a test run with a requested test Doc, continues to the verified Google Doc in Step 6; any other test run ends with the labeled approved Markdown.

**Test/demo/mock-run output:** add the shared `⚠️ TEST ARTIFACT` header line — see `../../references/output-status-and-labeling-conventions.md`. Treat any invocation described as a test, sample, demo, mock, fixture, or pressure scenario as simulated even when the brief sounds realistic; omit the label only when the researcher confirms it is a real study. Keep it prominent; never save a test run's output to a tracker or project folder, and keep it out of Drive unless the tester asked for a test Doc.

**Verbatim-sourcing discipline:** every question, name, and detail in the guide traces to the inputs or the researcher's Section 1/Section 2 answers. Quote source material verbatim where the guide reproduces it (e.g. the participant's own phrasing in a `[recall their phrasing]` placeholder, or a capture-verbatim flag). Do not invent stakeholder names, quotes, or details — mark unknowns `[TBD — fill in]`.

**Study-period discipline:** Never substitute the current date or month for an unknown study period. Check the plan's header and title row first (for example a quarter such as "Q4 2026"); use only a source-approved study period; otherwise retain `[TBD — fill in]`.

### Shared scaffolding (both formats)

Both guide types wrap the **same spine** — header, ownership, parameter table, Pre-Session Checklist, and Post-Session Debrief. Insert exactly one approved consent pass from the selected template.

**The Markdown review draft's header is always "Moderation Guide."** Both formats use `# Moderation Guide` as the draft's title, followed by `## [Study Title]` and `*[Source-approved study period or TBD — fill in]*`. Do not use "UX Research | Research Plan | Q3/Q4 2026" or any breadcrumb format. The native Google Doc's title follows `references/guide-doc-design.md` (the study topic, then a title such as "Interview Guide" or "Moderated Usability Test Guide"). The ownership block is standardized as full RACI on both.

Populate each RACI field only from the approved Row 9 assignment. For Responsible and Accountable, the first placeholder is the person's name and the parenthetical placeholder is that person's role; fill each one separately from what the researcher gave. Apart from the Row 9 team convention for a team listed by function, never infer a role from a supplied name, and leave either unknown as the exact `[TBD — fill in]` placeholder.

> **Core principle:** the moderator's eye should land on **only the words to read, ask, or do aloud**. Probes, watch-fors, observation cues, "don'ts," and methodology rationale live in prose around those lines. Interview target **~4–5 pages**; prototype target **~6–8 pages**.
>
> **Markdown review draft only (not the native Doc):** In a **prototype/usability** guide the Introduction and every phase/task, comparison, and recap block are **bold-label lists** (`- **Label:** "line"`), not Cue tables. The only two prototype tables are the Parameter dashboard and Session Flow agenda. Interview guides use prose bullets, with tables only for parameters and consent.

```
# Moderation Guide

## [Study Title — derived from research goal]

*[Source-approved study period or TBD — fill in]*

- **Responsible:** [TBD — fill in] ([TBD — fill in])
- **Accountable:** [TBD — fill in] ([TBD — fill in])
- **Consulted:** [TBD — fill in]
- **Informed:** [TBD — fill in]

[Prototype only — a Links row containing only audience-approved study/prototype links; never participant grids, schedules, biographies, or recording links]

| Parameter | Detail |
|-----------|--------|
| **Study Type & Format** | [Combined — e.g. "Moderated usability test — in-person" or "Moderated cognitive interview — remote via Zoom"] |
| **Duration** | [X] minutes |
| **Participants** | N=[N] — [screening criterion] |
| [Prototype only] **Stimulus** | [Link to stimulus — Phase A: [link] · Phase B: [link]] |
| **Goal** | [1-sentence research goal] |

---

[Prototype only: Session Flow, then Objectives & Research Questions, go here, before the Pre-Session Checklist. Interview: Research Objectives (and the path (b) Interpretation limit) go here.]

## Pre-Session Checklist

[Bullet list with ☐ checkboxes — NOT a table:]
- ☐ Participant validated — [screening criterion confirmed]
- ☐ [Prototype loaded & tested; backup ready — prototype only]
- ☐ Device — [participant on their own device / remote-control handoff; in person: own phone or a provided test device, as the source says, else [TBD — fill in]]
- ☐ [Approved recording/observation setup confirmed; omit when not applicable]

---

[FORMAT-SPECIFIC CONSENT + BODY — build from the matching reference]

---

## Post-Session Debrief

[Numbered list, NOT a table. Within 5 min of session end:]
1. **[Primary field — interview: top themes / prototype usability: per-flow task outcomes / concept test: per-concept reaction and preferred concept / in-person observation: where the activity broke down]:** ☐ [A] · ☐ [B] · ☐ [C] · ☐ Mixed
2. **[Secondary field — interview: most surprising / prototype: top friction point]:** ☐ … — plus a one-line rationale
3. **Most diagnostic verbatim quote:** one sentence, exact words from the participant
```

### OUTPUT TEMPLATE — the format-specific body

Build the consent and body from the matching reference:

- **Interview** → Research Objectives (plain goals; plus Interpretation limit on path (b)) → Pre-Session Checklist → Consent table → Introduction & Rapport → Background → thematic deep-dive blocks → Wrap-Up → optional Parking Lot. Keep participant operations in a separate restricted artifact.
- **Prototype/Usability** → Session Flow → Objectives/RQs (supplied hypotheses/priorities only) → Pre-Session Checklist → Introduction with consent/think-aloud → Background → construct-matched stimulus/task phases → optional Comparisons/Recap → Wrap-Up → optional vendor back-matter. Only Parameter and Session Flow are tables.

The shared scaffolding above wraps this body identically for both formats.

**IMPORTANT:**
- The Markdown review draft ends at optional Parking Lot (or Post-Session Debrief) for interview; Post-Session Debrief for internal prototype; or vendor Communication & Deliverables for vendor prototype. Do not add participant logs, Master Probe Bank, Bias Checklist, audit output, or pilot reminder inside the guide.
- **Read-aloud tables contain only participant-facing lines.** Parameter and Session Flow tables contain only their approved metadata. Probes, watch-fors, observation cues, tagging guidance, "don'ts," and methodology rationale always live in prose outside participant-facing tables and read/do lists.

---

### FORMATTING RULES (visual + structural)

#### Structural (Markdown review draft only; the native Doc uses the single three-band table in Step 6)
- **Interview tables:** only the Parameter dashboard and Consent script. Core questions are nested prose bullets.
- **Prototype tables:** only the Parameter dashboard and Session Flow. Every phase/task is a bold-label read/do list.
- **Probes, watch-fors, "don'ts," tagging guidance, and rationale stay outside read/do lines.**
- **Use `>` blockquotes** for one-line moderator reminders that follow a table (e.g. "Wait for the protocol's required explicit consent before recording.").
- **No `<br><br>` line breaks inside table cells.** Each cell holds one short scannable line. If a question has multiple parts, split into separate rows (`Q12`, `Q12 follow-up`) or sub-questions (`Q6a`, `Q6b`, …).
- **Pre-Session Checklist and Post-Session Debrief are bullets/numbered lists, NOT tables** (they aren't questions).
- **Total target length is format-dependent: interview ~4–5 pages (max 7); prototype/usability ~6–8 pages** (task lists + screens push it longer). If a guide exceeds its ceiling, cut moderator-note paragraphs and redundant explanation — never the task/observation content.
- **Comparison-cohort studies:** label each cohort's theme or flow/stimulus assignment consistently with the approved experimental design.

#### Visual

**Default — team template:** convert the approved guide into the spec in `references/guide-doc-design.md` (every moderator line word for word, Q1…QN straight through the Script band), then `scripts/script_doc_layout.py validate` and `build`. Its PASS covers native structure only; `scripts/guide_delivery.py verify` and inspection of every rendered page gate delivery in Step 6.

**Plain-native fallback:** native Title/Heading/body styles and native tables only. Disclose that the team template was not applied.

#### Styling pipeline

Run the bundled `scripts/script_doc_layout.py` and `scripts/guide_delivery.py` in place; they read their style contract package-relatively. They don't check paths or permissions themselves, so first create an owner-only private working directory outside every repository (`mkdir -m 700`, for example in a fresh `mktemp -d` directory) and keep the spec, snapshots, `plan` output, PDFs and page renders there, with a new file name for every stage. (Only the legacy `option4_guide_layout.py` formatter rejects repository paths and group/world-accessible folders on its own.)

---

### CONTENT GENERATION RULES

1. **No leading questions.** Every generative research question is open-ended and non-directional. Closed forms are limited to exact approved consent confirmation, eligibility screening, a one-fact clarifier after an open response, an approved rating scale, or a §2b.5 recent-window count about a behavior the participant has already described, when the Say-Do module is Included; they never elicit the participant's opinion or reasons. (NN/g Rosala — 6 Mistakes)
2. **No interface terminology in tasks.** Describe goals, not UI ("find a way to…" not "click the button to…").
3. **Funnel technique.** Within each topic: broad → specific → optional factual clarifier. Broad first avoids priming; a clarifier confirms one fact and never replaces the open generative question (NN/g).
4. **Specific incidents over typical behavior.** Start with "What is the most recent time, if any, that you…?" After the participant confirms an event, "Tell me about the last time…" beats "How often do you…" and closes the say-do gap (NN/g Critical Incident Technique).
5. **No predicted personal future behavior.** Expert scenario/projective questions may be used late when the construct is future-landscape judgment; "Would you use this?" is not allowed.
6. **No compound or presuppositional questions.** Split independent constructs, and never imply that an event, realization, problem, or opinion occurred.
   - **Neutral incident recipe:** ask `What is the most recent time, if any, that you [behavior]?` If none, ask for the closest relevant experience. Use `Tell me about the last time...` only after the participant or an approved screener confirms that event occurred.
7. **Probes and moderator notes stay outside read/do lines.** Interview probes are nested prose; prototype probes and observation cues are prose outside the bold-label list.
8. **Time-aware.** Allocate per study type (Step 2a). Core gets 70-80% of total. For interviews, every timed heading, including Consent, must sum to the approved duration. Render Consent as its own 1-minute row/heading and Introduction as the remaining post-consent minutes only: a 3-minute opening is `Consent 1 + Introduction 2`, never `Consent 1 + Introduction 3`.
9. **Participant-appropriate language.** Match vocabulary to the participant profile.
10. **Watch-fors and "don'ts" go in prose**, never inside a prototype read/do list or consent table.
11. **Capture-verbatim flags** go in prose above the relevant block.
12. **Traceability.** Every objective/RQ/supplied hypothesis maps to a guide block and, for prototype studies, to the required construct-matched evidence-collection element defined in Step 2d. Never invent a task solely to make the crosswalk look complete.
13. **Protocol fidelity.** Never invent recording, observation, privacy, retention, deletion, clip-sharing, anonymity, or incentive commitments.
14. **Never invent logistics.** Do not number or assign participants (for example "P1 to P6"), choose the recipe or stimulus content, or assume a stimulus is the same across phases unless the source says so. Write the source's own split (for example "6 per variant order") and leave how participants are assigned as `[TBD — fill in]` unless the source says it. Never assume who provides the device for an in-person session, or that one task succeeded before the next. Mark unknowns `[TBD — fill in]` or a labeled moderator assumption.
15. **Tier for time.** Mark each core question or task as must-have or nice-to-have. Must-haves carry no marker; each nice-to-have gets a prose moderator note above it (`*Nice-to-have: skip if behind time.*`). Put must-haves early in each block, and the most important task or theme early in the session, so a long-running participant doesn't push them off the end. When time runs short, cut probes first, then nice-to-haves, never a must-have. As a guide, Great Question suggests four to six core questions for a 20 to 30 minute core stage; scale that to the approved core minutes and treat the rest as nice-to-haves (Great Question; Lyssna's discussion-guide template uses the same must-have and nice-to-have split).
16. **Write core lines word for word, and probes as conditions.** Several moderators may share a guide, so every read-aloud line, question and task is written exactly as it is said. Each probe names its trigger: `If they haven't mentioned [priority topic], ask: "…"` or `If they say "[vague word]", ask: "What do you mean by [word]?"`, never "probe for detail."
17. **Keep recall recent.** Anchor past-behavior questions to roughly the last two months unless the approved construct needs a longer window (a skill default; list it in **Decisions I made**).
18. **Don't spend session time on what the screener, plan or analytics already answered.** Warm-up builds rapport and calibrates vocabulary; it is not data collection in disguise ("How long have you used the app?" is screener data). Remove any question whose answer the approved screener or plan already holds.
19. **Each prototype task gets a moderator-only expected path, success line and stuck fallback.** Under each task, add three moderator-only lines (never read aloud): **Expected path** (the route to success), **Success** (a specific check, for example "completes it unaided", plus the study-level target when the plan gives one, for example "5 of 6 unaided"), and **If stuck** (when to give a neutral nudge, when to give a hint, and how to record an assisted task; the standard moves are in `references/mod-guide-methodology.md` §7). The skill drafts all three from the plan and tags each one `[Researcher to confirm]` (decided 2026-12-10); the guide isn't field-ready until the researcher confirms or rewrites them, so the audit reports **passed with listed limitations** while any tag remains. In the native Doc they are **Watch for / cues** bullets that start with "Expected path:", "Success:" and "If stuck:".
20. **Check every task against NN/g's task-writing mistakes.** No interface words and no revealed steps; no out-of-date dates; no elaborate scenario the participant can't inhabit; no ad-like wording, emotional triggers or jokes; nothing that could offend; and "show me" rather than "How would you…". Specific is not leading: give the details the participant needs to act (NN/g Schade, *Write Better Qualitative Usability Tasks*; McCloskey, *Task Scenarios*). The skill adds one rule of its own: one action per task ("sign up, create a list, and share it" is three tasks).

---

### PROBING TAXONOMY — QUICK REFERENCE

Reference `references/mod-guide-methodology.md` for the full taxonomy (definitions, examples, sources). In-line names to use in the guide:

| Probe | One-line rule |
|-------|---------------|
| **Echo** (NN/g Pernice) | Repeat their last phrase with slight interrogatory tone. |
| **Silence** (Portigal, Hall) | Count 5-10. Let them fill the gap — don't rescue. |
| **Tell-Me-More** (Anderson, NN/g) | "Tell me more about that." Evergreen. |
| **Laddering / Why** (Portigal) | "Why was that important to you?" Climb from behavior to value. |
| **Critical Incident** (Flanagan via NN/g) | Start with "What is the most recent time, if any, that you…?" After an event is confirmed, follow with "Tell me about the last time…" |
| **Contrast** (Portigal) | "How did that compare to [prior experience]?" |
| **Hypothetical / Projective** (Portigal — late only) | "If we came back in 5 years, what would be different?" |
| **Boomerang** (NN/g Pernice) | Return their question: "What would you normally do?" |
| **Columbo** (NN/g Pernice) | Trail off mid-sentence; let them complete. |
| **Specificity** (NN/g) | When vague words appear (frustrated, confusing): "What do you mean by [word]?" |

---

### BIAS MITIGATION CHECKLIST

Embed these reminders in `[Moderator Note]` callouts through the guide. Full discussion in references/.

- [ ] **Leading questions** — No "Do you like…?", "Was it because…?", or "Would you prefer…?" (NN/g, Hall)
- [ ] **Social desirability** — Participants lean helpful/positive. Normalize negative answers explicitly: "I didn't design this." (Portigal, Indi Young)
- [ ] **Acquiescence bias** — Avoid yes/no framing. Use open questions. (Hall — *Just Enough Research*)
- [ ] **Confirmation bias (moderator)** — Brain-dump hypotheses before the session so you aren't hunting for them. (Portigal)
- [ ] **Recall bias** — Pin to recent, specific incidents ("last time") not general patterns. (NN/g CIT)
- [ ] **Stated-vs-actual (say-do gap)** — Don't trust self-reported frequency or intent. Combine with observation. (NN/g, Indi Young)
- [ ] **Observer effect** — At most two observers, muted and off camera, with questions routed through the moderator; in person, out of the participant's line of sight. (Lyssna, *How to Observe User Interviews*)
- [ ] **Moderator talk-ratio** — Aim for the participant to talk about 80% of the time. (NN/g Fessenden, for interviews)

---

## Step 4.5 — Section 3: Mandatory Baseline Safety & Method Audit

This audit always runs before any optional panel and before document creation. It cannot be skipped. Say in chat: *"Running the required safety and methodology audit now — checking protocol fidelity, coverage, phrasing, and moderator usability."*

Run the assembled guide through this self-contained audit. It combines protocol fidelity, source grounding, methodological review, question safety, and moderator usability.

**How to use:** walk every applicable row, revise, and re-run up to two times. Unresolved authorization, consent/privacy, plan-traceability, or objective/task-coverage failures block creation. Disclose other unresolved limitations in the delivery summary; do not place audit notes inside the guide.

### Post-audit change control

Classify every baseline-audit or reviewer-panel fix before applying it:

- **Non-material:** spelling, grammar, punctuation, or formatting only, with meaning, links, source trace, and approved research behavior unchanged. Apply without asking.
- **Material:** any change to meaning or research behavior, including question/task intent or ordering, timing, scope, objective/hypothesis coverage, or source interpretation. **Apply it automatically** when it makes the guide more faithful to the source or fixes a method defect, and list each one in the closing **What I changed after the audit** table with a concise before/after diff. Then re-run every affected audit row.
- **Safety-critical:** any change to consent, recording, observation, privacy, retention, incentive, or sharing wording, source authorization, or the destination. These need explicit researcher approval and are never applied automatically. Keep the last source-grounded wording or `[TBD]`, report the issue, and ask only if delivery is blocked.

If a required safety, protocol, traceability, or coverage fix cannot be applied, block delivery until the issue is resolved.

**🔀 FORMAT-AWARE — apply only the rows that fit the chosen format.** Each row is tagged **[Interview]**, **[Prototype]**, or **[Both]**. Skip a row tagged for the other format — do NOT flag a correctly-built prototype guide for "missing warm-up questions" or a correctly-built interview guide for "missing task success criteria." Read the **expected phase names and time split from the chosen format's Step 2a row**, not from a hardcoded interview shape: interview-IDI Core ≈ 80%, usability Core (tasks) ≈ 80%, concept ≈ 75%. A prototype guide's "Core" is the Task Flows block; its warm-up is the Background block.

### Part 0 — Safety, protocol fidelity, and traceability

| Check | What to verify |
|-------|----------------|
| **Source authorization/minimization** | Every non-public source was authorized before access; participant-level data is absent; reviewer packets are minimum necessary and de-identified. |
| **Consent/privacy fidelity** | Exactly one format-correct consent pass; no invented recording modality, observer disclosure, anonymity, access scope, clips, retention/deletion, or incentive promise. Unknown language remains `[TBD — confirm ResOps standard language]`. |
| **Plan fidelity** | Sample, timeline, cohorts, stimuli, RACI, and protocol match the approved plan. Any deviation is explicitly approved as a plan amendment. |
| **Coverage crosswalk** | On path (b) (discovery round), the round's own objectives are audited here and the plan's objectives, RQs, and hypotheses pass only as **deferred, not tested**, each with the evidence it still needs; never mark them measured. Otherwise, every objective/RQ/supplied hypothesis maps to a guide block and a required construct-matched evidence-collection element. Behavioral constructs map to executable tasks; reaction/comprehension/desirability and other attitudinal constructs map to required neutral prompts. No optional wording makes required evidence skippable, and no invented task changes the construct. |
| **Restricted operations data** | No participant schedule, biography, contact detail, recording link, or session-summary link appears in the guide. |
| **Required section inventory** | The selected template's required sections are all physically present before phrasing review. Interview includes Research Objectives; prototype includes Objectives & Research Questions and Session Flow. Missing a required section blocks delivery; do not claim a source goal maps to a section that is absent. |

### Part 1 — Methodological Audit (Structure & Flow)

| Dimension | Tag | What "Good" Looks Like |
|-----------|-----|------------------------|
| **Opening rapport & consent** | [Both] | Warm opening; explicit consent before any approved recording/observation begins; purpose, duration, and right to skip/stop. Privacy language is only what the plan/ResOps approves. Prototype adds think-aloud + prototype-limitations caveat. |
| **Phase structure** | [Both] | Phases and times match the **chosen format's Step 2a row**, displayed per section. Interview: Intro → Warm-up → Core (themes) → Wrap-up. Prototype: Intro → Background → Task Flows → Wrap-up (+ vendor back-matter). Don't force interview phase names onto a prototype guide. (AIxUXR §Prompt A "Calculate and Allocate Time") |
| **Funnel within Core** | [Interview] | Broad "Grand Tour" question first, then specific-incident probes, then optional factual clarifiers. (Prototype analog: usability tasks ordered simple → complex; a reaction-led concept phase starts with the approved unaided exposure before deeper prompts. P8 = Task-only remains valid only when no approved construct depends on that unaided response.) (AIxUXR §Prompt A.3; NN/g Rosala) |
| **Time budgeting** | [Both] | Per-phase minutes allocated and summing to the session length; Core/Task-Flows gets the format's share (IDI ≈ 80%, usability ≈ 80%, concept ≈ 75%). For interviews, count the separately timed 1-minute Consent heading and allocate only the post-consent remainder to Introduction (`Consent 1 + Introduction 2`, never `Consent 1 + Introduction 3`, for a 3-minute opening). Warm-up/Background not eating Core. Wrap-up protected. (AIxUXR §Prompt A.1) |
| **Question / task sequencing** | [Both] | Each question or task builds on the last; no abrupt jumps without a bridge; transitions signposted. (AIxUXR §V2 Prompt B Part 2) |
| **Wrap-up dual function** | [Both] | (a) Reflection — interview: "play back the themes"; prototype: most-important / most-confusing. (b) an open catch-all ("What else, if anything, would you like to share that we didn't get to?"). (AIxUXR §Prompt B SRQ1.2) |

### Part 2 — Question Quality Audit (Phrasing & Bias)

Before declaring this part passed, build an audit-only inventory of every participant-facing research question and probe, including conditional and fallback lines, spoken transitions, and any moderator-note text read aloud. Mark every item for closed yes/no and compound framing; classify any closed item as exact approved consent confirmation, eligibility screening, a one-fact clarifier after an open response, an approved rating scale, or a §2b.5 recent-window count about a behavior the participant has already described, when the Say-Do module is Included, and rewrite every other failure. Report the checked-item count in the audit summary. Keep the inventory outside the guide.

| Check | Tag | Fail Pattern → Fix |
|-------|-----|--------------------|
| **Leading questions** | [Both] | ❌ "Don't you find the new checkout faster?" → ✅ "Describe your experience using the new checkout." (AIxUXR §Prompt B example row; NN/g 6 Mistakes) |
| **Hypothetical / speculative** | [Both] | ❌ "Would you use this?" / predicted personal behavior → ✅ "What is the most recent time, if any, that you…?" then probe after confirmation. Future expert-landscape questions are allowed only when future judgment is the construct. |
| **Closed yes/no framing** | [Both] | ❌ "Did you like it?" → ✅ "How would you describe that experience?" Allowed closed forms are exact approved consent confirmation, eligibility screening, one-fact clarification after an open response, an approved post-task scale, and a §2b.5 recent-window count about a behavior the participant has already described, when the Say-Do module is Included; none may replace an open generative question. (AIxUXR §V2 Prompt B; Hall) |
| **Compound / double-barrelled** | [Both] | ❌ "How easy and enjoyable was it?" → ✅ Split into two questions. (NN/g) |
| **Presupposition** | [Both] | ❌ "When did you realize this was a problem?" → ✅ "What, if anything, made this feel like a problem?" Never imply an event or opinion occurred. |
| **Jargon / insider terminology** | [Both] | ❌ UI labels, internal product names, acronyms the participant hasn't used → ✅ Plain language matched to participant vocabulary. (AIxUXR §Responsible AI — "Inclusivity of language") |
| **Past-behavior anchoring** | [Interview] | Interview Core questions tied to a concrete, recent incident — not "typically"/"in general." *Do NOT apply to prototype task rows* (they are present-tense observed actions by design — check instead that the task's **scenario** grounds a realistic situation). (AIxUXR §Prompt A.4; NN/g CIT) |
| **Construct-matched phase framing** | [Prototype] | Usability tasks describe the goal, not the interface ("find a way to add these items", never "click the green Add button") and carry a scenario. Concept prompts measure the approved reaction/comprehension/relevance construct without inventing a task. P8 follows the subtype-aware gate. (AIxUXR §Use Cases 2–3) |
| **Inclusivity & cultural assumptions** | [Both] | Questions don't assume a household structure, income level, cooking frequency, dietary pattern, or tech proficiency. (AIxUXR §RAI "Equity and Fairness") |
| **Opposite-answer test** | [Both] | Read each question aloud: could a reasonable participant give the opposite answer without feeling corrected? If not, it's leading. Balanced wording ("What was easy or difficult…") and "if at all" fix most failures. Questions that blame the participant ("Why couldn't you find…?") also fail. (Great Question; NN/g Schade, *Avoid Leading Questions*) |
| **Closed frequency framing** | [Interview] | "How often…" and "How many…" are closed questions too. Replace them with the neutral incident gate, or leave frequency to the screener or analytics. (Torres, *Story-Based Customer Interviews*) |
| **Task wording lint** | [Prototype] | Each task passes Content Generation Rule 20: one action, no interface words or revealed steps, no elaborate scenario, no emotional triggers or jokes, current dates, enough specifics to act. |

### Part 3 — Probing & Moderator Guidance Audit

| Check | Tag | What to Verify |
|-------|-----|----------------|
| **Probe quality per question** | [Interview] | Each interview Core question has 1-2 named probes attached (Echo, Tell-Me-More, Laddering, Silence, Critical Incident). No "naked" questions. (Prototype: think-aloud + observation cues play this role.) (See Probing Taxonomy.) |
| **Moderator Notes / cues embedded** | [Both] | Interview: `[Moderator Note: ...]` at every transition + Core topic. Prototype: per-phase **observation cues** (yes/no + "if not, what instead?") in a prose line below each phase list, plus behavior forks / WoZ triggers. (AIxUXR §Prompt A.5) |
| **Silence as a tool** | [Both] | Reminds moderator to count 5-10 seconds before filling gaps. (Portigal; Hall) |
| **Observation cues present** | [Prototype] | Every task flow carries a success/observation cue (yes/no + "if not, what do they do instead?"). When Row P7 selected a rating, reuse that exact scale per flow. No task flow without a cue. |
| **Task framing: goal not UI** | [Prototype] | Tasks describe the goal, not the UI ("find a way to…" not "click the red button"). (AIxUXR §Use Case 2 Critical Rule) |
| **Priming → Expectation → Action → Alignment** | [Prototype] | Each task flow includes the four-part sequence; a chained flow (for example adapt, then add to cart, then return) may share one Expectation and one Alignment, and each later step carries a behavior fork for when the earlier step failed (`[If they did not reach X: ...]`), so no task presupposes success (set context → what do you expect → do it → did it match?). (AIxUXR §Use Case 4; NN/g) |
| **Problem validation before reveal** | [Prototype — concept only] | Blind-need questions precede the concept reveal to avoid biasing desirability. (AIxUXR §Use Case 3 "The Reveal technique") |
| **Expected path, success and stuck fallback** | [Prototype] | Every task has its moderator-only **Expected path**, **Success** and **If stuck** lines (Rule 19), never inside the read-aloud list. While any `[Researcher to confirm]` tag remains, the audit result is **passed with listed limitations** (not field-ready). |

### Part 4 — Strategic & Efficiency Audit

| Check | What to Verify |
|-------|----------------|
| **Coverage of research objectives** | (On path (b), audit the round's own objectives; the plan's items are deferred, per Part 0.) Every objective/RQ/hypothesis maps to at least one required Core question, prompt, comparison, or executable task appropriate to its construct. No orphan objective, no orphan evidence-producing guide item, and no task invented to satisfy traceability. |
| **Source-grounding check** | Walk every claim against the source plan: preserve denominators, hedges (for example "(interpretation, ...)"), hypothesis provenance tags, surfaces, dates, sample, and method. A talk-only guide cannot inherit a prototype plan's hypotheses or session dates as though it tested the artifact. |
| **Redundancy check** | Scan for questions that probe the same underlying construct twice. Consolidate to save session time. (AIxUXR §V2 Prompt B Part 4 "Redundancy & Efficiency Report") |
| **Gaps / additional questions** | Are there adjacent insights the guide misses? Suggest 1-3 generative additions tied to objectives. (AIxUXR §V2 Prompt B Part 3) |
| **Scope discipline** | Critique stays methodological/strategic. Do NOT suggest UI copy changes, design decisions, or product strategy. (AIxUXR §V2 Prompt B role: "NOT a UI/UX copywriter") |
| **Pilot reminder** | The Step 6 chat summary (not the guide document itself) includes a one-line reminder to pilot the guide with a teammate or friendly participant before formal data collection. (AIxUXR §6 "Always, pilot your guide") |
| **Priority tiering** | Must-haves are unmarked and placed early; nice-to-haves carry the skip note (Rule 15); the cut order is probes, then nice-to-haves, never a must-have. |
| **Two-way coverage** | Every question maps to an objective, research question or hypothesis; an orphan question is cut, and an objective with no question gets one. (Great Question; NN/g Rosala, *Writing an Effective Guide for a UX Interview*) |
| **Session load** | Must-have content fits the approved duration within the format's Core share. A guide with more must-haves than its core minutes allow (Rule 15) is re-tiered, not rushed. |

### Part 5 — Responsible-AI & Construct-Validity Checks (from Questionnaire Critique)

Applies especially when the guide includes structured rating questions or quant-style intercepts within a qual session.

| Check | What to Verify |
|-------|----------------|
| **Construct validity** | For any rating/scale question, ensure the revised wording still measures the intended construct — not just a clearer-sounding variant. (AIxUXR §Questionnaire Critique "VALIDATE THE CONSTRUCT") |
| **Automation-bias guardrail** | Researcher must sanity-check every AI-suggested revision against the original research intent, not blindly accept. (AIxUXR §Questionnaire Critique "Primary Risk: Automation Bias") |
| **PII recheck** | Confirm the pre-access minimization gate held: no participant names, contacts, schedules, biographies, recording links, or other unnecessary participant-level data entered the draft or reviewer packet. |
| **Attribution & disclosure** | When sharing the final guide with stakeholders, note that AI was used for the first-pass draft/critique. Transparency builds trust. (AIxUXR §6 "Attribute the Assist"; H.E.A.R.T. "Transparent") |
| **Guide is a protocol, not a cage** | Remind researcher: in live session, deviate from the script when valuable emergent narratives appear. (AIxUXR §6 "The Guide is a Protocol, Not a Cage") |

---

## Step 5 — Section 3: Two-Reviewer Check (optional, only when asked)

Run the two-reviewer check only when the researcher asks for it **and** independent reviewer access is authorized. It is never a pop-up: end the delivery summary with one line, *"Say 'run the reviewer panel' if you want an independent two-reviewer check."* State the baseline audit's actual result: **passed**, **passed with listed limitations** (use this when required safety, sample, or date fields are still TBD: the draft is safe but not field-ready until they are filled), **blocked (not field-ready)**, or **not applicable (hand-off)**. A blocked result is never reported as passed, and a real delivery still stops at the block.

- When asked, state in one line the two lenses, the minimum necessary sources, and the audience, then run it. Never promise how long it takes.
- Say in chat: *"Running the two-reviewer check now — researcher reviewers read the guide in parallel: an Evidence checker for rigor and consistency, and a Stakeholder reader reading it as [audience]."*
- Check the live skill list, then invoke `/two-reviewer-agent-check` when installed. Pass the fixed guide and only approved de-identified excerpts—not complete source files by default.
- If `two-reviewer-agent-check` is unavailable or reviewer access is not authorized, disclose that the panel did not run and keep the baseline audit result.
- Route panel fixes through Post-audit change control; never silently fold meaning-changing fixes into the guide: apply them as that control says and list them.

The sequence is **build → mandatory baseline audit/fixes → optional panel/fixes → affected-audit rerun → selected delivery branch.** Never claim the panel ran when it was skipped or unavailable.

---

## Step 6 — Upload, Style, Verify + Share (NO researcher QUESTIONS — execute the delivery silently)

🚫 **Step 6 normally runs with zero `AskUserQuestion` calls.** Destination, audience, recovery path, style, and protocol were already decided. Any safety-critical audit/panel change must already have completed the planned Section 3 approval, and every material change must already be applied with its affected-audit rerun, before Step 6 begins. If a required authorization, ACL, or capability is missing, stop before writing and report the blocker; never invent a safety-critical default.

Status updates are welcome (a one-line "Creating the doc… Applying [style]…" message). What's not fine: any question, any "want me to…?" Treat Step 6 like a deterministic script.

### 6.1 Preflight destination, capabilities, and create once

1. Follow `references/source-and-delivery-safety.md`. Fresh-read the confirmed folder's effective permissions and verify the intended audience, inherited/group access when visible, link-sharing scope, and the preauthorized partial-artifact recovery path. Do not create if permissions are unreadable or broader than authorized; never change sharing silently. If recovery is not authorized and supported, block before creation.
2. Before creation, run `python3 scripts/guide_delivery.py preflight` (Python 3.10+, Poppler `pdftohtml` and `pdftoppm` on PATH: `brew install poppler` or your distribution’s `poppler-utils`). A missing tool blocks **native delivery**, not Markdown drafting. Preflight create/import, raw tab structure, revision-bound batch updates, readback, parent/permission readback, render/export, and the exact preauthorized partial-artifact recovery action. A connected tool name is not proof of capability.
3. Record the exact folder, approved title, and attempt time. Create/import once. On timeout or ambiguous response, reconcile by returned ID or exact title + folder + attempt window; reuse one verified match and never blindly retry.
4. **Default path — team template:** build with the bundled `scripts/script_doc_layout.py` against `references/script-doc-style.json` (load `references/guide-doc-design.md` first):
   - write the spec from the approved guide (`kind: "guide"`, `notes_band: "Notes for the Moderator"`, `test_artifact: true` on a test run) in the guide layout of `references/guide-doc-design.md` (Key Information: Goal, Research questions, Hypotheses, Background, Format, Participants, Length, one high-level Session flow; Script rows Read aloud → Questions → Watch for / cues → Probes (additional questions); Notes: Pre-session checklist as checkboxes and Post-session debrief as bullets; an interview's Consent table becomes its own **Consent (1 min)** Script row, word for word), add each RACI person's work email to `people` (company directory, only to find the email), and run `python3 scripts/guide_delivery.py validate --spec spec.json` (no PDF);
   - create one empty Google Doc in the confirmed folder (record its ID), then `build --doc-id <id> --spec spec.json` with `gws`, or apply `plan --phase 1` … `6` through the route chosen in Section 1 (a connector that takes native, revision-bound batch requests), fetching the Doc again between phases;
   - The shared builder’s `verify` is a structural check only. Run `python3 scripts/guide_delivery.py plan-pagination --doc fresh.json --spec spec.json` in the private working folder. Apply the emitted revision-bound batch **only through the already authorized route**, skipping empty requests. It keeps group headings with content and removes only surplus empty trailing paragraphs. On conflict re-fetch/replan; do not resend.
   - Fetch the final native JSON and export the PDF of that same known Doc. Re-check the revision after export; discard stale evidence. Run `python3 scripts/guide_delivery.py verify --doc final.json --spec spec.json --pdf final.pdf`. It verifies the one-table template and matches the approved sequence to the printed pages; blank pages and isolated headings fail. Render all pages (`pdftoppm -png -r 110 final.pdf page` in a new private folder) and visually inspect **each**, including the last. Missing/unreadable export or failed inspection blocks delivery; no PDF check is needed for a Markdown-only audit or unmoderated hand-off.
   - **Completion gate:** if the builder cannot run, use plain native Google Docs and disclose it; never claim the template passed. Missing write access, content/parent/permission readback, or render blocks delivery on every path.
5. **Plain native Google Docs (disclosed fallback only):** import the approved Markdown as `application/vnd.google-apps.document` (with `gws`: `drive files create --upload`, run from the private working directory), apply native Title/Heading/body styles and native tables, then read back and render. Use the same page command with `--plain`, inspect every page and compare against every approved block; no template claim.
6. **Test runs:** only when the tester asked for a test Doc, build the same team template Doc in the private, owner-only folder, titled `[TEST] …`, with `test_artifact: true` so the warning sits at the top; never track it. Without a requested test Doc, Step 6 doesn't run: return the labeled approved Markdown and say no Doc was created.
7. **Failure recovery:** on revision conflict or ambiguous update, never resend the old batch. Re-fetch the known Doc; if expected state already exists, record success, otherwise regenerate against the new revision. Execute only the preauthorized partial-Doc policy (trash by verified ID, or retitle `[PARTIAL] …` and restrict to the owner) before any new create attempt; if it cannot be performed, stop and report without improvising another mutation.

When the researcher supplies an example for design, read it **before** composing the reader-facing copy: extract the document ID from its verified Docs URL (not the tab or heading ID) and use the native document read. Confirm the title and inspect the opening, headings, and a dense section. Use the example for styling only, never for study content. If the ID is unavailable or access fails, say which reference was not read; do not call the fallback a match.

### 6.2 Verify and correct

1. Read back the created document, its parent folder, and effective permissions.
2. Compare it against every approved block and the source crosswalk: ownership completeness, parameters, lists, links, one format-correct consent pass, and no restricted participant operations data.
3. **Confirm the approved Markdown ending:** interview → optional Parking Lot, else Post-Session Debrief; internal prototype → Post-Session Debrief; vendor prototype → Communication & Deliverables. No participant log, Master Probe Bank, Bias Checklist, audit output, or pilot reminder inside the guide.
4. **Confirm length against the format ceiling:** interview ~4–5 pages (max 7); prototype ~6–8 pages. If over ceiling, cut moderator-note paragraphs and redundant explanation — never task/observation content.
5. **Check the right table contract:** the prototype **Markdown review draft** has two tables (parameters and session flow). The **native team Doc** has exactly **one Study Overview table**, for both prototype and interview: Key Information → Script → Notes for the Moderator. The Session flow is a Key Information row; probes and cues are labeled groups, not extra tables. Confirm the final moderator checklist and debrief rows. Preserve the approved phase content, including consent and any vendor handoff details; resolve any unrepresented approved material before delivery.
   **Prototype must-haves:** approved prototype/backup links only; every phase keeps its approved construct-matched shape; P8-gated first impressions; observation cues/probes in prose; experimental-design note when applicable; and every supplied objective/RQ/hypothesis mapped to a required evidence-producing guide item appropriate to its construct. Usability phases require Scenario → Expectation → Task → Alignment; reaction-led concept phases require reveal → [P8-approved first impression, when included] → required construct-matched neutral prompts and no invented task.
6. Correct every issue, then re-fetch and re-run content, parent/ACL, `verify`, and `guide_delivery.py verify` plus inspection of every page. If render is unavailable, delivery blocks on every path; plain native is a fallback only when the template builder cannot run and must itself be rendered and labeled accordingly.

### 6.3 Return the verified guide

1. Reserve the final line for **"Here is your Google Doc:"** and a Markdown link to `https://docs.google.com/document/d/<verified-id>/edit`. Use the returned ID after native readback; a folder, search result, or local redirect is not the document. Never open the Doc in the researcher's browser. Above that line, give a short summary of what's in the guide, plus a one-line **pilot reminder** (per Step 4.5 Part 4) to test the guide with a teammate or friendly participant before formal data collection, and one line pointing the moderator to `references/mod-guide-methodology.md` §7–9 (session recovery playbook, observer and note-taker brief, pilot and calibration) as prep. Never paste those sections into the guide.
2. **Field-ready check:** the guide is field-ready only when no `[TBD — …]` or `[Researcher to confirm]` remains (consent, recording, links, N and quotas, RACI names, task success lines) and the Doc's sharing is confirmed. Until then, say **Not field-ready** and list each open item, so the Doc is never forwarded as a finished protocol.
3. State verification status: content/crosswalk checked, links checked, parent and permissions checked, style verifier result, and render inspected—plus any explicit limitation or fallback.
4. Show the **Decisions I made** table (row, choice, source tag: plan wording, inference from the plan, skill default, researcher choice, or proposed plan change; how to change it), every **plan change** with the plan rows to update, and the **What I changed after the audit** table.
5. Place the optional reviewer-panel offer (Step 5) **above** the final Doc link.
6. **Only after the link is shared** is the skill allowed to respond to follow-up questions or correction requests from the researcher. A `[TEST]` Doc is a labeled test draft, never a field-ready protocol.
7. Do not update project trackers or progress files unless the researcher separately asks. Never update them for a demo/mock or for non-study personal content.

---

## Tool Usage

- **AskUserQuestion** — ask the Section 1 questions one at a time (type of study; then, for a moderated study, format; then timing; plus the "Interview vs. your plan" follow-up when it applies) and, when a Doc will be created, the delivery gates (the partial-Doc policy, plus the write route when it applies; the folder is a chat question only when it must be asked). Nothing else.
- **`/two-reviewer-agent-check`** — optional panel in Step 5; invoke only when the researcher asks and reviewer access is authorized.
- **Google Docs / approved enterprise search (e.g., Glean)** — check sign-in at the start of Step 1 without reading content; read non-public plans only after the source-authorization gate.
- **Connected Google Docs / Drive read tools** — read authorized non-public plans and fresh document structure, revisions, parents, and permissions after the applicable gates.
- **Connected Google Docs / Drive tools** — create the guide in the confirmed folder, apply the batch operations from the template builder (or native styles on the plain-native fallback), read it back to verify, and return the link. No personal script required.
- **`scripts/script_doc_layout.py`** + **`references/script-doc-style.json`** + **`references/guide-doc-design.md`** — **default (portable) builder:** the team template, the same file as `/usertesting-script`'s copy (kept identical by a test). `validate` / `plan` / `build` / `verify`.
- **`scripts/option4_guide_layout.py`** — legacy Option 4 — Leadership formatter, no longer the default; kept for older guides only.
- **`references/option4-guide-style.json`** + **`references/option4-guide-style.md`** — legacy Option 4 visual contract, not used for new guides.
- **references/template-prototype-usability.md** — **load in Section 1 when the format is Prototype/Usability.** Holds the prototype Section 1 params, Section 2 blocks, OUTPUT TEMPLATE, and generation rules.
- **references/template-interview.md** — **load in Section 1 when the format is Interview.** Holds the interview Section 1 params, Section 2 blocks, OUTPUT TEMPLATE, and generation rules. (Only the format-neutral shared scaffolding is inline in Step 4; the interview body template lives here.)
- **references/source-and-delivery-safety.md** — load before non-public source access, reviewer handoff, or any Google Doc creation.
- **references/mod-guide-methodology.md** — load on demand for probes/bias, and automatically for concept tests, diary check-ins, and focus groups. §7–9 hold the session recovery playbook, observer and note-taker brief, and pilot, calibration and mid-study-change rules: point to them in the Step 6 summary as moderator prep, and never paste them into the guide.

---

## Sources

- Portigal, S. (2023). *Interviewing Users: How to Uncover Compelling Insights* (2nd ed.). Rosenfeld Media. [portigal.com](https://portigal.com/books/interviewing-users-2/)
- Young, I. *Listening Deeply* and mental model method. [indiyoung.com](https://indiyoung.com/method/)
- Hall, E. (2019). *Just Enough Research* (revised ed.). A Book Apart.
- Sharon, T. (2016). *Validating Product Ideas: Through Lean User Research*. Rosenfeld Media.
- Nielsen Norman Group: Rosala, M. — [6 Mistakes When Crafting Interview Questions](https://www.nngroup.com/articles/interview-questions-mistakes/), [Writing an Effective Guide for a UX Interview](https://www.nngroup.com/articles/interview-guide/), [Why User Interviews Fail](https://www.nngroup.com/articles/why-user-interviews-fail/), [The Critical Incident Technique in UX](https://www.nngroup.com/articles/critical-incident-technique/), [Checklist for Moderating a Usability Test](https://www.nngroup.com/articles/usability-checklist/); Rosala, M. & Pernice, K. — [User Interviews 101](https://www.nngroup.com/articles/user-interviews/); Rosala, M. & Moran, K. — [The Funnel Technique](https://www.nngroup.com/articles/the-funnel-technique-in-qualitative-user-research/); Fessenden, T. — [5 Facilitation Mistakes to Avoid During User Interviews](https://www.nngroup.com/articles/interview-facilitation-mistakes/); Nielsen, J. — [Thinking Aloud: The #1 Usability Tool](https://www.nngroup.com/articles/thinking-aloud-the-1-usability-tool/); Pernice, K. — [Talking with Participants During a Usability Test](https://www.nngroup.com/articles/talking-to-users/).
- Anderson, N. — [User Research Academy](https://www.userresearchacademy.com/) and dscout *People Nerds*.
- Anderson, N. (dscout *People Nerds*) — [17 Pro Tips to Perfect One-on-One Interviews](https://dscout.com/people-nerds/tips-master-researcher-participant-interviews), [Dig Deeper on 1-1 Interviews with Insightful Follow-Up Questions](https://dscout.com/people-nerds/generative-research-questions).
- Nielsen Norman Group (task writing and remote sessions): Schade, A. — [Avoid Leading Questions to Get Better Insights from Participants](https://www.nngroup.com/articles/leading-questions/), [Write Better Qualitative Usability Tasks: Top 10 Mistakes to Avoid](https://www.nngroup.com/articles/better-usability-tasks/); McCloskey, M. — [Turn User Goals into Task Scenarios for Usability Testing](https://www.nngroup.com/articles/task-scenarios-usability-testing/); Moran, K. & Pernice, K. — [Remote Moderated Usability Tests: How to Do Them](https://www.nngroup.com/articles/moderated-remote-usability-test/).
- Torres, T. — [Story-Based Customer Interviews](https://www.producttalk.org/2022/09/story-based-customer-interviews/).
- Clarke, T. (Great Question) — [How to write a discussion guide for user interviews](https://www.greatquestion.com/ux-research/how-to-write-a-discussion-guide-for-user-interviews).
- Ronsen, M. (Lyssna) — [UX research discussion guide template](https://www.lyssna.com/blog/ux-research-discussion-guide-template/); Leyman, D. (Lyssna) — [How to observe user interviews](https://www.lyssna.com/blog/how-to-observe-user-interviews/).
- Krug, S. — [Usability test script](https://sensible.com/downloads/test-script-web.pdf), from *Rocket Surgery Made Easy* (2010).
- Public sources were re-checked against their pages on 2026-12-10. A rule or move with no source named is team practice or a skill default.
