---
name: usertesting-script
description: Write or audit a UserTesting script (the question-level document handed to the UserTesting programmer). Use this skill when asked to "write a UserTesting script," "draft test questions," "review a UT script," "tag questions for the programmer," "fix question wording," or to apply platform-tagging discipline (avoiding the Written-Response auto-default bug). Also use it for ANY unmoderated test script on UserTesting or Maze, including "simplify the scripts", "make these changes to the script", a review copy for a manager, behavioral-study scripts per customer group, a multi-agent review or "fix the doc" pass on a script, or "take this Maze test and tell me what to improve". Outputs flat Q1–QN questions with proper VERBAL / SINGLE CHOICE / MULTI-SELECT / DRAG-TO-RANK tags, choice-order rules, action ladders, probing rules, and a warm closing card. Universal — works for any topic.
metadata:
  type: skill
---

# UserTesting Script Skill

Write the question-level script that the UserTesting platform programmer wires up. This skill owns question wording, question-type tagging (the 4-way anti-platform-bug discipline), action-ladder design, choice-order rules, probing rules, and the warm closing card.

For study-level structure (task count, ordering, coverage), hand off to [[usertesting-plan]]. For visual stimuli, hand off to [[usertesting-html]]. For end-to-end pipeline orchestration, use [[usertesting-orchestrator]].

## When to use this skill

Trigger phrases:
- "Write/draft a UserTesting script"
- "Review/audit this script"
- "Fix the question wording"
- "Tag questions for the UserTesting programmer"
- "How do I phrase this question?"
- "Help with the action ladder"
- "What's the closing question?"
- "I don't need the whole plan re-litigated, just the script/questions"
- "Turn this into the UserTesting script" / "Write the questions so I can hand this to the programmer"

**vs. [[usertesting-plan]]:** if the requester treats study structure as already decided — even informally (a task list in a PRD appendix, a Slack thread, "we already agreed on 3 tasks") — this is the right skill. Only redirect to usertesting-plan when they're asking for help deciding structure itself (task count, ordering, coverage levels).

## Core rules

Most rules below (tagging discipline, numbering, probing, closing cards) are format-agnostic and apply to any study topic. A few — the cart-specific action ladders in Rule 6, and "shopper" vs. "picker" in Rule 24 — assume a commerce/cart context. For a non-commerce study (search relevance, onboarding copy, etc.), adapt or skip those two; the rest still applies.

### 1. Question types — only 4 allowed

Never use "Written response." Always pick from:

1. **VERBAL RESPONSE** — participant speaks answer aloud
2. **SINGLE CHOICE** — taps one option
3. **MULTI-SELECT** — taps one or more options
4. **DRAG-TO-RANK** — drags items into order (optional; many studies use single-choice + escape or verbal ranking instead)

A **rating scale** is not a fifth type: build it as a SINGLE CHOICE question whose options are the scale points, in scale order (Rule 9: never randomize a scale).

**Why:** Written response on UserTesting produces shallow surface answers — verbal elicits richer reasoning.

### 2. 4-way platform tagging (anti-platform-bug)

UserTesting sometimes auto-defaults verbal questions to "Written response," which is silently destructive. Belt-and-braces: tag every question in **four** places.

Template for VERBAL:
```
### Question Q[N] — VERBAL RESPONSE

**Verbal response:**
[Prompt body]

Please give a verbal response.

> **USERTESTING QUESTION TYPE: VERBAL RESPONSE** (NOT Written response).
```

Apply the same 4-place pattern to SINGLE CHOICE, MULTI-SELECT, and DRAG-TO-RANK — but do NOT substitute the type name into the spoken trailer literally. "Please give a single choice response" / "Please give a multi-select response" reads as nonsense for a tap-based question. Use the type-appropriate close instead:

- VERBAL RESPONSE → "Please give a verbal response."
- SINGLE CHOICE → "Please select one option."
- MULTI-SELECT → "Please select all that apply."
- DRAG-TO-RANK → "Please drag the items into your preferred order." (DRAG-TO-RANK isn't at risk of the Written-Response auto-default bug, but keep all four tags anyway — header tag, block label, this close, and the programming opener — so the programmer never has to guess a type from context.)

Full copy-paste templates (header tag + block label + close + programming opener, worked for all four types) → `references/question-type-templates.md`.

When adding a new type mid-revision, also update the **top-of-doc banner** so all valid types are declared.

**Top-of-doc banner template:**
```
🚨 READ THIS FIRST — UserTesting Question Type Rules
This study uses ONLY: VERBAL RESPONSE · SINGLE CHOICE · MULTI-SELECT
DO NOT use "Written response" for any question.
```

### 3. Numbering — flat Q1–QN, never compound

Number questions Q1 → Q[final] in one flat sequence across the entire script. Section/task headers can still organize the markdown source, but the question numbers stay flat.

❌ Bad: "Task 1 Q1," "Task 2 Q1," nested "1.1 / 1.2 / T1 / G1 / D1"
✅ Good: Q1, Q2, Q3 … Q31

Pre-task questions consume Q-numbers too — they're the start of the same flat sequence, not a separate block. If there are 2 pre-task questions, the first task's questions start at Q3, not Q1.

**Why:** UserTesting platform handles flat numbering cleanly; compound numbering creates programming overhead and confuses participants.

### 4. Question tags vs. display cards

- **Q# = Question** — tag on the platform
- **Intro cards, context cards, stimulus cards = display-only** — NOT tagged as a question

**Why:** UserTesting counts "Question" tags toward the task list; mistagging display content inflates the count.

### 5. Stimulus pinning — visible across all questions in a task

Once a stimulus screen is set (single cart, dual-phone, single-row card), pin it visible while ALL questions for that task cycle. Letting it disappear forces participants to recall details and degrades response quality.

### 6. Action ladders — mildest first, NEVER randomize

Action ladders are ordinal. Randomizing destroys the ordering.

**4-option cart-level ladder (default for cart-action questions):**
1. Add as-is
2. Edit the cart first (swap, remove, or add items)
3. Buy this cart now and get the missing item(s) elsewhere
4. Skip this and pick a different option

**3-option cart-edit ladder (when "buy elsewhere" is not a relevant option):**
1. Add the cart as-is
2. Edit the cart first
3. I would no longer [continue with this]

**3-option single-row substitution ladder (Accept / Modify / Skip):**
1. Accept — "That works for me"
2. Modify — "I'd swap it myself" / "I'd swap for a smaller size"
3. Skip — "I'd skip it"

Pick the shortest ladder that captures the decision space. The 3-option substitution ladder isn't tied to a single-row layout — use it for any item-level accept/modify/skip decision, including one flagged/badged item inside an otherwise-full cart (e.g., a confidence-badge or signal-detection study). Whether the stimulus renders as an isolated single-row card or as one highlighted item within a full cart is a [[usertesting-html]] layout decision; the ladder wording is the same either way.

### 7. Soft abandonment wording

Use **"I would no longer [shop/use/continue]"** — NEVER "back out," "abandon," "give up," or other harsh phrasing.

**Why:** harsh wording triggers face-saving ("I'd never give up!"); soft wording gets honest answers.

### 8. Probing rule — "Anything else?" max once

For verbal responses, allow ONE probe with "Anything else?" if the answer is short. If the participant says "I don't know" or stops, move on.

**Conditional probe wording** — when probing for a specific missed concept, use *"How would you handle…"* — NOT *"Why didn't you mention…"* "Why didn't you mention X?" implies the participant did something wrong and triggers defensiveness.

### 9. Choice-order rules per question type

| Question type | Randomize? | Why |
|---|---|---|
| Action ladder | Do NOT randomize | Order is ordinal |
| Two-option A/B side-by-side comparison ("image 1 or image 2?") | Randomize L/R of the **physical stimulus**, not the option labels (an asked-vs-delivered comparison keeps the source as Image 1) | Position bias on stimulus; labels stay stable |
| Recap multi-select | Do NOT randomize | Preserve recipe/item order so participants match the recap |
| Pain-point single choice | Randomize first N, pin escape option ("all the same") LAST | Lets users opt out of forcing a preference |
| Stack-rank with no escape | Do NOT randomize | Goal is hierarchy detection |
| Temporal sequence | Do NOT randomize | Order is the variable being tested |
| Ordinal rating scale | Do NOT randomize | Order is the scale |
| Demographics (ordinal — age band, frequency scale) | Do NOT randomize | Order is the scale |
| Demographics (nominal — household size, region, category with no inherent order) | Randomize OK | No ordinal relationship to preserve |

### 10. Recap multi-select before the verbal "why?"

End-of-study recap pattern:
- **MULTI-SELECT first** — "Which of these would you no longer [use]?" + include "None — I would still [use] all of them"
- **VERBAL immediately after** — "Why those? What was the dealbreaker?"

Program on the same screen if the platform allows; otherwise back-to-back. Forces participants to commit before rationalizing.

### 11. Pain-point question format depends on measurement goal

| Goal | Format |
|---|---|
| Detect rank-ordering of pain points | DRAG-TO-RANK, forced (no escape option) |
| Detect single biggest pain point + measure indifference | SINGLE CHOICE, randomize first N, pin "all the same" last |
| Capture hierarchy + reasoning in one slot (≤6 options) | VERBAL ranking with all options displayed on screen, randomized display order |

### 12. Verbal ranking — when to prefer over single-choice + verbal-why

Collapse a single-choice + verbal "why?" pair into one VERBAL ranking when:
- The list is ≤6 options (working-memory limit)
- Reasoning is part of the signal
- You want hierarchy + indifference + reasoning in one slot

**Mechanic:**
- All options displayed on screen so the participant can see them while ranking
- Display order randomized (controls primacy/recency on the displayed list)
- Prompt explicitly invites indifference — e.g., "...and if any of these feel about the same to you, just say so." Unlike SINGLE CHOICE, there's no tappable escape option here, so the indifference signal only survives if the prompt asks for it; forced-ranking framing alone will suppress it.
- One probe: "Anything else stand out about why that's the worst one for you?"
- ~60 sec time budget

Saves ~30–45 sec vs. the split-question pair and removes a platform dependency.

### 13. Standard verbal follow-up wording

For every verbal "why?" follow-up immediately after a single-choice or ranking question, use:

**"State your reason out loud. Why did you pick the previous option? Please give a verbal response."**

**Why:** "previous option" is platform-agnostic — works whether the prior question was tap, drag, or spoken. "That one" assumes a tap-choice; vague forms ("Why did you say that?") cause participants to forget what they just said.

### 14. Side-by-side comparison wording — "Image 1 / Image 2," never "left / right"

Whenever a question references one of two stimuli in a side-by-side comparison, name them by **image number**, not by screen position.

✅ "Look at image 1 and image 2 side by side. Which would you rather have, the image 1 [cart] or the image 2 [cart]?"
❌ "Look at the [cart] on the left and the [cart] on the right…"

**Why:** "left / right" is bound to screen geometry — breaks the moment a participant rotates a device, the platform mirrors, or randomization swaps positions. "Image 1 / Image 2" is stable because it's bound to the labels under each phone (see [[usertesting-html]] Rule on image labels).

This rule governs participant-facing question wording only. A plan doc describing layout internally as "asked left, result right" is fine — that's shorthand for the researcher/programmer, not text a participant reads.

In a two-option A/B comparison, the physical stimulus shown as Image 1 vs Image 2 is still randomized via within-task randomization — labels stay stable; position is what randomizes. In an asked-vs-delivered comparison the source stays Image 1 and is not randomized (see [[usertesting-html]]).

### 15. Instruction CTA must echo stimulus button text verbatim

Whenever a question references an action the participant "took," quote the button/CTA label exactly from the stimulus — including counts and qualifiers.

✅ "Imagine you tapped 'Add all 6 ingredients to cart.'" (button literally says `Add all 6 ingredients to cart`)
❌ "Imagine you added all the ingredients to your cart."
❌ "Imagine you tapped 'Add all to cart.'" (when button says "Add all 6")

**Why:** participants cross-check the prompt against the button. Any mismatch — even a paraphrase — causes them to pause and disambiguate, wasting the first ~5 seconds of every task.

**When no stimulus HTML exists yet** (common in a standalone script-only run, before [[usertesting-html]] has built anything): write the best-available CTA text as a clearly marked placeholder — `[PLACEHOLDER — unconfirmed button text: "Add all 6 ingredients to cart"]` — and list every placeholder CTA together in the Programming Instructions block as an open item for design/HTML to confirm before fielding. Never present an invented quote as if it were confirmed, and never stall the whole script waiting on it. The one-question checker flags a placeholder in participant copy on purpose: the script is not participant-ready until the CTA is confirmed, so don't rename the token to make the check pass.

### 16. Pre-reveal context cards must be neutral

Any context card, caption, or sub-header that appears BEFORE the participant observes the stimulus must be neutral — never name the substitution, mismatch, or failure mode being tested.

❌ Leaky: "Option A · With substitute" / "Cart with quantity mismatch" / "This cart shows the wrong unit"
✅ Neutral: "Here are two [carts] for [recipe]." / "Here's your [cart]." / no caption at all

**Why:** participants are supposed to *discover* the mismatch and react. A caption that pre-labels the variation tells them what to look for and contaminates the unprompted-noticing measurement.

### 17. Concrete-grounding question after abstract one

After an abstract question ("when you're [doing X] and [Y happens] — what do you usually do?"), follow with a concrete-grounding one ("tell me about the last time you [did X] on [platform]").

**Why:** the concrete question elicits richer detail than the abstract one alone.

### 18. Intro card — first screen of every study

First screen = warm intro that:
- Sets time expectation ("This will take about [N] minutes"), using only the approved session length; when none is approved yet, write `[TBD — confirm session length]`, never the internal workload estimate
- States the format ("Speak your answers out loud — there's nothing to type")
- Establishes "no right or wrong answers"
- Includes the personal-preference caveat (see Rule 19)

### 19. Personal-preference caveat — required

Adapt the wording to the subject. **Intro caveat (one rule, identical in the plan and the script).** Always include: *"These [items] are just examples for the study. Please answer based on what's in the [interface] and how it's working, not on whether you personally like the content or have a personal restriction (an allergy, for example)."* Add the proxy sentence *"Imagine you're [acting on behalf of] someone who [engages with all of these] without any issue."* only when the study is a proxy or caregiver scenario (shopping or deciding for someone else) where personal taste could contaminate answers. For a solo-user or perception-only study (for example "does this label look accurate to you"), leave the proxy sentence out: a caveat that does not fit the subject is worse than none.

**Why:** prevents refusals based on personal taste rather than UX evaluation. Without this, you lose data on every item a participant personally objects to.

**Exception (2026-12-04):** when a task asks participants to use their own needs (for example "adapt a recipe to a constraint of your own", or a sample recruited for a dietary restriction), drop the restriction clause and keep only the "not whether you like the example" part. Never ask for medical details.

### 20. Warm thank-you closing card

Always end with a warm, specific thank-you card (display-only, NOT a Question).

✅ "Thank you so much for taking the time to share your thoughts with us today. Your feedback is incredibly helpful and will directly shape how we improve this experience. We really appreciate you."
❌ "Thank you for completing this study."

**Why:** participants who feel valued give higher-quality data on future studies.

### 21. Directive closing prompt, never generic

The final feedback question must be directive — one specific question (Rule 28: one question per prompt), not "any final thoughts?"

✅ "What would you change first to make this experience easier for you?" (~60 sec)
❌ "Any final thoughts?"

**Why:** generic prompts get generic non-answers; specific prompts get specific answers.

### 22. "Add to cart" / mental-model questions belong in Pre-task, NEVER the end

Any "what do you THINK happens when you tap [X]?" question goes in **Pre-task**, before participants see any actual behavior. End-of-study placement turns it into a recall test, which isn't the goal.

### 23. DRAG-TO-RANK fallback to verbal — write inline

If the UserTesting platform doesn't support DRAG-TO-RANK on a specific question, write the verbal fallback INLINE in the script (`Spoken text becomes: …`). Tests can't break if a feature is unavailable; the fallback is pre-written, not improvised.

### 24. Stimulus terminology rules

- Prefer **"shopper"** over "picker" in general writing
- Use "picker" only when referencing an existing platform feature that uses that term

### 25. No redundant question types

If a stack-rank already captures pain-point hierarchy at the end, don't ALSO ask a drag-to-rank earlier in the study. Redundancy fatigues participants and lowers per-question quality.

### 26. Behavioral, unmoderated scripts: first-try checks (added 2026-11-17)

Built from a four-group behavioral study whose scripts took 5 rounds before these checks existed. Run every check before showing ANY version, and on every later round (the researcher's earlier corrections stay locked).

1. **No moderator is there.** Every task and open question tells the participant exactly what to do, where, for how long (an approved time only; never an invented one), and what "done" looks like. Add "If you don't remember, just say so" and a "None of these" / "Doesn't apply to me" exit wherever a forced pick could make up data.
2. **Behavior, by cohort.** Each group's questions ask about what THAT group actually did (last visit, last order, what they did instead), not opinions or hypotheticals. Start with one short "what kind of shopper are you" question so the group is confirmed; drop other warm-up questions.
3. **Every question earns its place.** For each question, write (internally) the one thing it lets the researcher learn. If you can't, cut it ("why are we asking what they did right before?").
4. **Never lead.** No "from opening it to leaving it", no listing the steps you expect, no positive-only statements. Open prompts are neutral ("walk us through what you did").
5. **Core question goes deep, option lists stay short.** The question that matters most is broken into several questions with a "why" for each. Never ask people to rate or pick from 7 things in one go: group options into 3–4 themes, ask which mattered most, then drill only into that one.
6. **Live task → questions right away.** Questions about the task come immediately after it, while the screen is still in view.
7. **Short intro, ~15-minute budget.** Fill the time the researcher set (e.g. 15 min) and no more; run the step 9 time check with think-aloud pace.
8. **Groups in the decision-maker's frame.** Order and name the groups the way the decision-maker set them (for example, the decision-maker's 2×2: the first split first, then the behavior within it).

### 27. Every script Doc uses the team design (updated 2026-12-07)

Whenever a script goes into a Google Doc (a hand-off from `/mod-guide`, a teammate's request, or a review copy for a manager or stakeholder), it uses the one team design in `references/script-doc-design.md`: study topic, title, context line, RACI bullets, then "Study Overview" as one two-column table with dark-green **Key Information**, **Script** and **Notes for the Programmer** bands. Inside the Script band, group the questions under one type label per group ("Verbal response", "Single choice") instead of tagging every question, number them Q1…QN straight through, and show answer options as checkboxes. Build with the shared `scripts/script_doc_layout.py` design builder; then release through `scripts/release_script.py`. A layout-only PASS does not release the script. Do not restyle it by hand. For a study with several groups, one tab per group, each built the same way. Strip what a reviewer doesn't need: timings ("Verbal response — 2 min"), question maps, method appendix, sources. The full programmer version (Output structure below) stays a separate file.

**Why:** one shared design means every script a teammate asks for, runs or reviews looks the same and is read the same way.

### 28. Review and fix passes keep the approved layout; agent edits go to a labelled copy (added 2026-11-18)

An earlier four-agent review rewrote the layout of approved scripts, packed 2–3 questions into single prompts and put the internal Maze setup inside the participant copy. **Why this rule:** reviewers fix content, never the approved format, and the researcher must always be able to tell whose version is whose.

1. **Layout is locked.** A review or fix pass changes wording inside the existing structure: same sections, order, checklist style, question numbering. Restructuring needs the researcher's OK first.
2. **One question per prompt, checked by script.** After every agent pass and before showing any version, run `python3 scripts/check_one_question.py <doc.json|script.md> --expected N` on each copy (N from the approved slot list, not the export). COMPOUND → split the card and rerun. BUILDER NOTE from an unconfirmed CTA placeholder → confirm the CTA (Rule 15); never split or rename it. A PASS is a linter result on the cards it read: a person still checks each card has one intent, and the report's card count must match the script's Q count. Proven 11-18: it flags 9 of 39 prompts in the rejected version and passes the final (0 of 57).
3. **Participant copy only.** Maze setup, programmer notes and timings go in their own tab ("Maze setup, not participant facing"), never in a group's script.
4. **Agent rewrites go to a new copy unless the researcher said "edit the original".** Put `Edited by <Claude Code / model> · <date, time PT>` at the top of every tab so the researcher can compare it with Codex/ChatGPT copies. Leave the original untouched and give both links. When the same request runs in 2+ chats or apps, each writes its own labelled copy. Only one named writer touches the main Doc.
5. **Reviewing one group's Maze test:** first name the group from the Maze title or tab, and load that group's definition from the current study's brief and recruitment rules. Review it for that group only, using that study's own recruitment rules (screener or not), never an earlier study's. When the researcher asks for "a list of what to change", give a numbered list, not a table.
6. **“Take the test” / “is it ready to field?” requires a manual walkthrough.** The helper cannot verify a stable, platform-owned preview signal. An HTTPS Maze URL, a query parameter, and participant-facing “preview” text are not proof. Do not automate opening blocks, entering answers, or submitting responses in any browser. Ask the researcher to open **Preview from the study builder**, independently confirm it is not the participant experience, and manually walk the intended persona through to Thank you. If preview mode cannot be confirmed, stop. For multiple personas, record the last block reached separately for each manual walk. Until there is walkthrough evidence, say **“Not walked”**, not “ready.” A redacted text export can support a wording review, not a fielding verdict.
   - **Optional link check (not a walkthrough):** Only with permission to contact Maze, run `node scripts/maze_walk.js <new-local-report.md>` with a current Node runtime. Supply the link through a protected stdin pipe or an already-set `MAZE_PREVIEW_URL`, never as a command-line argument or shell-history literal. This sends one HTTPS HEAD request; the destination can log that request. No cookies, redirect following, page scripts, or answers. The helper checks the response URL’s origin and refuses redirects, unsupported HEAD responses, and origin changes. Exit 0 means **link check only**, not preview verification. Exit 3 means refused; exit 1 means input, network, or output failure. Do not retry with a browser. Use a new file in a private directory; the report contains no URL, page text, or study identifiers.
7. **Maze facts and change lists (2026-11-20).** Team policy for Maze studies: no branching or skip logic (we have not confirmed what the Maze plan in use supports, so check it before changing this). Rule: **every participant sees every question**, so write questions everyone can answer, with an "I don't remember / doesn't apply" option. Never write builder or routing notes in participant copy ("(Set skip in builder)", "skip ahead"). `check_one_question.py` now fails on them. When the researcher asks "what do I change in Maze?", reply in the chat with a paste-ready numbered list, no table and no file: `N. Block <n> "<title>": replace "<old>" with "<new>"` (or add/delete). End with one line saying what the researcher does next, e.g. "Next: paste 1–6 into Maze, then confirm the manual preview walkthrough". When the researcher pastes Maze AI's reply and asks "so what do I do?", give the one next click or paste, not a new review.

### 29. The approved plan's question budget wins (added 2026-12-04)

When the approved plan names how many questions a part gets (for example "then one question comparing the two variants"), that count includes required follow-ups. Write exactly that many: for "one comparison question", one comparison card and no separate required "why" (Rule 13 applies only when the plan allows a follow-up). Rules 10 (recap), 11 (pain point), 21 (directive closing) and the demographics block are added only when the plan asks for them or leaves room for them; otherwise the study ends with its last planned question and the display-only thank-you card (Rule 20). The budget limits the parts whose count the plan names; parts it doesn't name (for example pre-task warm-ups) stay lean under Rules 26.2 and 26.3 and never add a second question about a named part. List anything dropped for budget in the Programming Instructions as "not asked: outside the plan's question budget".

**Why:** an internal check found an unmoderated script that asked the plan's one comparison question plus a separately numbered reason and a synthesis battery, which broke the approved protocol.

## Standing preferences

- **Hand-off from `/mod-guide` (2026-12-04):** all researcher questions were already asked up front in `/mod-guide` Section 1. Take the plan and the session length from the hand-off, ask nothing, skip the "show 2-3 wording approaches" gate, and deliver the whole script in the same turn. The researcher isn't waiting around for questions.

- **Show 2–3 wording approaches before significant rewrites.** Don't pick one and run. This gate is for reworking existing content or genuinely open structural calls (e.g., which action ladder fits an undocumented stimulus type) — not for a first draft under a stated deadline. When the requester has declined discussion ("just write the script," a hard deadline) or has already locked the structure, draft straight through; still flag every judgment call and invented input inline (per the rule below) instead of silently resolving it.
- **Flag every mismatch explicitly.** If a question references a stimulus element that doesn't exist or has different wording, surface the conflict — don't paper over it.
- **Pending vs. live edits labeled clearly.** Mark `v2-queued (not pushed)` vs. `v1-live (in Google Doc)`. Don't cite pending changes as canonical.
- **Native Doc hand-off:** never open the researcher’s browser. After a permitted write and native readback, end with **Here is your Google Doc:** and a Markdown link to `https://docs.google.com/document/d/<verified-id>/edit`. A folder or Drive search is not the Doc. If chat hides an ID, resolve the existing file through an authorized Docs/Drive read and verify its title; do not create a duplicate.
- **The reader-facing Doc is not the programming copy.** The team design (Rule 27) is for reading and review; keep required per-question tags in the separate programming copy. If a researcher supplies a different design reference, read the actual Doc before building and ask whether it replaces the team design for this study only; if it cannot be read, report that instead of claiming a match.

## Output structure

The script deliverable contains:

1. **Banner** — 🚨 READ THIS FIRST — UserTesting Question Type Rules + all valid types declared
2. **Programming Instructions** — global rules for the platform programmer:
   - **No conditional logic** — every participant sees every question in the same form; no branching, no skip logic. This is the default; the only exception is a conditional follow-up the plan explicitly documented and approved (see [[usertesting-plan]] Discipline notes and [[usertesting-html]] Rule 20) — if one exists, name the trigger condition here in plain English so the programmer builds the branch correctly.
   - Randomization rules (per Rule 9)
   - Stimulus pinning (per Rule 5)
3. **Intro card** — display-only, with time / format / no-right-answers / personal-preference caveat
4. **Pre-task questions** — mental-model + concrete-grounding questions
5. **Task questions** — Q1 → QN, flat numbering, each task block with stimulus + questions
6. **Synthesis tail** — recap multi-select, verbal why, pain-point question, detection timing, directive closing, **only within the approved plan's question budget (Rule 29)**
7. **Demographics** — at the end, never the start
8. **Warm thank-you closing card** — display-only

## Workflow

1. Confirm the plan inputs (task count, stimulus type per task, synthesis-tail format). **"Known" is a low bar:** an informal task list in a PRD appendix, a Slack thread, or "we already agreed on N tasks" counts as known, even with no formal usertesting-plan doc. Invoke [[usertesting-plan]] first only when (a) the request is actually study-design work (matches usertesting-plan's own trigger phrases), or (b) none of the three inputs has been stated in any form at all. Otherwise proceed and self-declare the gaps: note each unconfirmed input in the Programming Instructions block (e.g., "stimulus types unconfirmed — placeholders used, see below") rather than blocking. This applies even to self-initiated research with no stakeholder ask yet — a minimal, clearly-flagged self-declaration beats stalling on a full plan intake.
2. Draft the banner + Programming Instructions block.
3. Draft the intro card + Pre-task questions.
4. For each task, draft the question block with proper 4-way tagging, action ladder, and probing rules.
5. Draft the synthesis tail using the matched format, within the approved plan's question budget (Rule 29).
6. Draft demographics + warm closing card.
7. Run the 4-way tagging audit: every Q has header tag + block label + spoken trailer + programming opener. If MULTI-SELECT appears, banner declares it.
8. Run the wording audit: CTA quotes match stimulus button wording verbatim (Rule 15); side-by-side wording uses "image 1 / image 2" (Rule 14); verbal follow-ups use the standard "previous option" wording (Rule 13).
9. Run a time-budget check: tally realistic per-question time (~10–15 sec for SINGLE CHOICE/MULTI-SELECT, ~20–30 sec for a standard VERBAL, ~60 sec for anything tagged `~60 sec`) against the session-length target from intake (a `/mod-guide` hand-off carries the researcher’s chosen length; if a standalone or incomplete intake lacks a target, estimate the workload, keep the estimate out of participant copy, mark the target fit "unverified", and confirm the session length with the researcher before launch; never assume one). Flag it if the total leaves less than ~15% slack for stimulus-reading and platform lag — don't ship an overloaded script silently.
10. Deliver the script as a Google Doc, always — the native reader is the final handoff, never a Markdown substitute. Build only in the confirmed empty destination with `scripts/script_doc_layout.py build` (test run: private destination, `test_artifact: true`, `[TEST] …` title). **Required final command:** `python3 scripts/release_script.py --doc-id ID --spec spec.json --program programming.md --expected N`. This is a read-only fetch of all tabs; use `--doc reader.json` for an authorized connector’s full native readback. For multiple group tabs, verify each spec/copy with `--tab-id` and `--total-expected` as in `references/script-doc-design.md`. Zero, missing, duplicated or compound prompts block delivery; never rebuild an existing Doc just to repeat the gate. Only after it passes, end with **Here is your Google Doc:** and the verified link. Do not open the researcher’s browser.

## Bundled resources

- `references/question-type-templates.md` — copy-paste templates for each of the 4 question types with full 4-way tagging
- `references/action-ladder-library.md` — pre-written 3-option and 4-option ladders for common decisions
- `references/closing-card-templates.md` — warm thank-you cards and directive closing prompts
- `references/probing-rule-cheatsheet.md` — when to probe, how to probe, soft vs. accusatory wording
- `references/script-doc-design.md` + `references/script-doc-style.json` — the team Google Doc design for every script (Rule 27) and its exact values
- `scripts/script_doc_layout.py` — builds the Doc from a spec in 6 revision-bound phases and verifies it (`validate`, `plan`, `build`, `verify`); example spec in `tests/fixtures/example-script-spec.json`

## Hand-offs

- For study-level structure → invoke [[usertesting-plan]]
- For visual stimuli HTML → invoke [[usertesting-html]]
- For full pipeline → invoke [[usertesting-orchestrator]]
