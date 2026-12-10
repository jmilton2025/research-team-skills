# Intake Checklist: the 8 questions, with disambiguation guidance

These are the same 8 questions, in the same order and with the same numbers, as the Intake section of SKILL.md. A test keeps the two lists identical. Refer to them as "intake 1" to "intake 8"; the letter Q is reserved for script questions.

Copy this per study run. Ask in the batches SKILL.md's intake section instructs (max 4 per batch: 1 to 4 first, then 5 to 8 once the first batch is answered, or fewer per batch if the requester has already answered some inline).

The examples below span multiple domains on purpose: a badge, an onboarding flow, a search result, a recipe card, a cart. None of them is the "real" template; swap in whatever surface this study is actually testing.

---

## 1. Subject matter

What is being tested, and which decision does it inform? The one-sentence "why", not only the topic.

- Good answer: "Whether to ship the substitution confidence badge as-is, or redesign the wording before it goes to more users."
- Too vague to build from: "Feedback on the new feature." Push back once: "Feedback that would change what: ship/no-ship, which of two wordings, or something else?"

## 2. Failure modes

The thing that would be bad if it happened and this study didn't catch it: a user missing a wrong substitution, a user not noticing a badge at all, a user misreading a confidence label as a warning. This drives which tasks are mandatory (see rules 2 and 3 in SKILL.md: a baseline task first and a wrong-item / unprompted-detection task last, for failure-mode studies).

- If the requester says "I don't know, just general feedback", offer 2 or 3 candidate failure modes based on intake 1 and 3 and ask them to pick or add their own, rather than defaulting to "no failure mode". That would silently drop the last-task default.
- A study with genuinely no failure modes (pure reaction, no comparison) is allowed: record the opt-out, with the reason, in Discipline notes.

## 3. Coverage / variation set

Name the axis explicitly. This is what the comparison-pair rule and the coverage matrix both key off. An axis is a dimension with at least two named points on it, not a single condition.

- Generalized worked example: if the study is testing a trust-signal treatment across severity levels, the axis might be "signal wording x how wrong the underlying data is", for example a treatment shown when the system is very confident, barely confident, or wrong. Name your own axis the same way: [dimension] x [the specific values that dimension takes in this study].
- If the requester gives you a single condition ("test the badge"), ask what it's being compared against: a prior version, no badge at all, a competitor's pattern, or nothing (pure reaction, no comparison). "No comparison" is a valid answer; document it as such rather than inventing one.
- A bare number like "5 conditions" can't be turned into a coverage matrix: get the axes named.

## 4. Stimulus type

The actual screen, component, or flow, and what participants will see: dual-phone, two-cart comparison, single-row card, ingredient-list-only, single-cart-annotated. Get specific enough to build a mockup from; a name alone ("the badge") isn't enough if there are multiple states or placements.

- Ask for: where it lives (which screen or flow), what states it can be in (for example high/medium/low confidence, or first-time vs. repeat), and whether a PRD or design file already exists to pull exact copy and visuals from.
- Also ask here about content constraints: real product names vs. placeholders, specific recipes or items that must (or must not) appear, brand voice constraints on copy, accessibility requirements, and whether the stimulus HTML is built by [[usertesting-html]] or supplied separately as screenshots.

## 5. Session length budget

How many minutes? The default for unmoderated is about 15. Flag immediately, before drafting the task list, if the coverage from intake 3 looks unlikely to fit; see "Time budgeting" in SKILL.md. Never silently cut a condition and never silently let the session run long.

## 6. Group split

Is this one study, or split into A/B groups testing different failure-mode families? Ask here, too, who the target participant is for each group: role or persona, platform (app vs. web), and any must-have or must-exclude behavior (for example "has placed a grocery order in the last 30 days", "has never used the feature before"). If self-initiated with no separate screener document, this answer becomes the screener draft.

## 7. Sample size

How many completes? If the requester doesn't have a number, don't invent one: flag it as an open blocker in the plan's Discipline notes and offer both options (a directional pilot commonly runs n=5 to 15; a higher-confidence read runs n=30+). Say plainly that sourcing the final number is on the requester or a data-science partner; this pipeline does not size studies statistically.

## 8. Fielding window

When this needs to go live and when results are needed back. Drives whether the study can afford multiple task types and failure modes or needs to cut scope (see "Time budgeting" in SKILL.md). If the date is tight against still having to build the script ([[usertesting-script]]) and HTML ([[usertesting-html]]), flag that risk now.

---

## Cross-cutting disambiguation notes

- **Jargon-free rephrasing.** If a requester answers with UserTesting platform jargon they don't actually mean precisely (for example calling everything a "survey"), don't correct them mid-intake. Capture their intent in your own words in the plan, and let [[usertesting-script]] handle the precise platform-tag translation later.
- **Partial answers folded into the original ask.** If the requester's kickoff message already answers 3 of the 8 (common when a PRD or Slack thread is attached), restate those back for confirmation rather than re-asking, and only actively ask for the remainder.
- **"Just use your judgment" requests.** Still surface the 2 or 3 candidate answers for any genuinely open question (this is a standing preference, not optional), but keep the ask tight: one batch, clearly labeled as decisions the requester can rubber-stamp rather than open-ended questions.
