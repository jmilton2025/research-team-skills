# Baseline Safety & Method Audit (Step 4.5)

Load this at `SKILL.md` Step 4.5 and walk every applicable row. Step 4.5 holds when the audit runs, how many times to re-run it, the post-audit change control, and the format-aware rule (apply only the rows tagged for the chosen format).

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
| **Phase structure** | [Both] | Phases and times match the **chosen format's time-split row** (`mod-guide-methodology.md` §3), displayed per section. Interview: Intro → Warm-up → Core (themes) → Wrap-up. Prototype: Intro → Background → Task Flows → Wrap-up (+ vendor back-matter). Don't force interview phase names onto a prototype guide. (AIxUXR §Prompt A "Calculate and Allocate Time") |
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
| **Closed frequency framing** | [Interview] | "How often…" and "How many…" are closed questions too. Replace them with the neutral incident gate, or leave frequency to the screener or analytics. The one exception is the §2b.5 recent-window count, asked only after the participant has described the behavior and only when the Say-Do module is Included. (Torres, *Story-Based Customer Interviews*) |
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
