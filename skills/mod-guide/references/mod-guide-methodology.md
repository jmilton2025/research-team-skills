# Moderation Guide — Methodology Reference

Deep reference for the `/mod-guide` skill. Load on demand when the researcher asks about a specific probe type, bias, study-type nuance, or wants example scripts beyond the main template.

Grounded in: Portigal (*Interviewing Users*, 2nd ed.), Young (*Listening Deeply* / mental models), Hall (*Just Enough Research*), Sharon (*Validating Product Ideas*), NN/g (Rosala, Pernice, Moran, Fessenden, Nielsen, Schade, McCloskey), Torres, Great Question, Lyssna, Krug, Anderson (User Research Academy), dscout *People Nerds*. Moves with no source named are team practice or a skill default.

---

## 0. Guiding Philosophy — H.E.A.R.T. (from Instacart's AIxUXR Playbook)

Every guide the skill produces, and every session it supports, upholds the **H.E.A.R.T.** framework. The moderator is the final authority; the skill is a co-pilot, not the driver.

| Principle | What It Means for a Moderation Guide |
|-----------|--------------------------------------|
| **H — Human-centered** | Prioritize the participant's context, comfort, and dignity. Questions serve their lived experience, not our curiosity. |
| **E — Experience-focused** | Every interaction in the session (consent, warm-up, probes, close) must feel intuitive, respectful, and positive. A clunky moderator moment is bad research. |
| **A — Amplifying** | AI drafts the protocol; the human researcher drives strategy, synthesis, and empathy. The guide is a starting point, not a script cage. |
| **R — Responsible** | Proactive about ethics, PII, consent, and bias mitigation — not a box-check. Scrub PRDs/RPPs of PII before pasting. |
| **T — Transparent** | Disclose AI-assisted drafting to stakeholders. Disclose the approved study purpose and any planned recording/observation to participants. Trust is the currency. |

---

## 1. Named Probing Taxonomy

Use these names **in-line** in generated guides so moderators build muscle memory. Each probe has a one-line rule, an example, and a source.

| # | Probe | Rule | Example phrase | Source |
|---|-------|------|----------------|--------|
| 1 | **Echo** | Repeat the participant's last phrase with a slight interrogatory tone. Lets them expand without leading. | Participant: "The table was weird." → Moderator: "Table was weird?" | Pernice — NN/g *Talking with Participants During a Usability Test* |
| 2 | **Silence** | Count 5-10 seconds after an answer. Silence is a tool; participants fill the void with richer content. | (Pause. Count to 10 before re-prompting.) | Portigal; Hall; Anderson |
| 3 | **Tell-Me-More** | The evergreen open probe. Works anywhere. | "Tell me more about that." | Anderson (TEDW); NN/g |
| 4 | **Laddering / Why-chain** | Climb from behavior → reason → value. Stop when they hit a terminal value or say "I just do." | "Why was that important to you?" / "In what sense?" / "How so?" | Portigal; dscout |
| 5 | **Critical Incident Technique (CIT)** | Replace typical-behavior questions with a neutral incident gate. Closes recall and say-do gaps without presupposing the event. | "What is the most recent time, if any, that you [behavior]?" → if confirmed: "Walk me through what happened." | Flanagan (1954) via NN/g |
| 6 | **Contrast** | Compare two experiences to surface implicit criteria. | "How did that compare to [prior experience]?" | Portigal |
| 7 | **Specificity** | When a vague or emotionally loaded word appears (frustrating, confusing, easy, annoying), unpack it immediately. | "What do you mean by 'frustrating'?" / "Can you give me an example of that?" | NN/g; dscout |
| 8 | **Hypothetical / Projective** | Use **sparingly and late**. Good for dreams / 5-year-out / magic-wand; bad for predicting actual future behavior. | "If we came back in 5 years, what would be different?" / "If you had a magic wand…" | Portigal; avoid per NN/g 6 Mistakes |
| 9 | **Boomerang** | Return the participant's question to them. Common in usability tests when they ask for help. | "What do you think?" / "What would you normally do?" | Pernice — NN/g |
| 10 | **Columbo** | Trail off mid-sentence; let the participant complete the thought. Acts like an investigator, not an expert. | "So you clicked on that because…" (trail off) | Pernice — NN/g |
| 11 | **Mirroring** | Match tone and energy. Build comfort. | (Non-verbal: lean in, nod, match pace.) | dscout *17 Pro Tips* |
| 12 | **Participatory / Artifact** | Ask them to sketch, show, or walk through a real artifact. Grounds abstract talk in evidence. | "Can you walk me through your last order on your phone right now?" / "Can you draw how you think about this?" | Portigal |

**Key usage rule:** name the probe in the `[Moderator Note]` of the guide so the moderator sees *why* each follow-up is suggested. Example: `• Probe (Echo): "The list was overwhelming?"` Not just a probe — a labeled technique.

---

## 2. Say-Do Gap Module — Full Playbook

Use when stated behavior likely diverges from actual behavior. NN/g: *"Interviews do not produce reliable data about user behavior."*

### 2a. Diagnostic — when is say-do risk Medium/High?

| Signal | Risk |
|--------|------|
| Study asks about stated preferences, intent, or willingness to pay | **High** |
| Study asks about frequency of everyday behaviors (cooking, shopping, reading labels) | **High** |
| Study asks about sensitive identity-adjacent behavior (dietary, health, parenting) | **High** — compounded by social desirability |
| Study asks what participants *would* do with a new feature | **High** |
| Study observes actual behavior with planned follow-up | **Low** |
| Study is a usability test (watching, not asking) | **Low** |

### 2b. Probes to include when risk is Medium/High

1. **Replace typical with a neutral incident gate.** Instead of "How often do you cook at home?" ask "What is the most recent time, if any, that you cooked dinner?" If they confirm one, follow with "Walk me through what happened." If none, ask for the closest relevant experience.
2. **Ground in artifact after confirmation and permission.** After the participant confirms a recent order and agrees to show it: "Please walk me through that order." Use only approved, minimum-necessary artifacts.
3. **Protected diary / photo pre-work.** Diary/photo pre-work and participant artifact collection are off unless the approved plan and protocol explicitly define the collection, participant permission/consent, transfer channel, audience/access, and retention/deletion. When those conditions are met, use only the approved prompt, channel, and minimum necessary artifact set; otherwise keep the guide conversational.
4. **Probe the gap directly (non-accusatory).** When stated and shown diverge: "Earlier you mentioned X — I'm curious how that connected to [what I just saw]." Never: "But you said…"
5. **Ask about frequency via recent window.** "In the last 7 days, how many times did you…" beats "How often…"
6. **Avoid future-prediction questions entirely.** "Would you use this?" / "Would you pay for X?" — NN/g: *"people are bad at predicting their future behavior."*

### 2c. Social-desirability counter-moves (Indi Young, Portigal)

- **Remove evaluation pressure without asserting what others do.** Do not normalize with invented prevalence claims. Say, "There is no right or wrong answer here. What happened for you?" or use the neutral incident gate: "What is the most recent time, if any, that you [behavior]?"
- **Decouple from identity.** "I'm not evaluating you — I'm learning about the product."
- **Use third-person framing.** "What do you think other people in your situation do?" (Recognizes that people will project their own behavior onto "others" more honestly than onto themselves.)
- **Focus on the problem space, not the solution space.** Indi's *listening session* stays in purpose/cognition and avoids priming with specific products until very late.

---

## 3. Interview Structure by Study Type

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

### 3a. In-Depth Interview (IDI) — 60 min example (the skill's interview default is 45 min; the Time split table above has the worked splits)

| Section | Time | Purpose |
|---------|------|---------|
| Consent + introduction | 3 min | Approved protocol + set tone |
| Warm-Up / Background | 5 min | Rapport, calibrate vocabulary |
| Core Discussion (3-4 topics) | 47 min | Main data |
| Wrap-Up / Debrief | 5 min | Catch-all, surprises, magic wand |

*(Sums to 60. The Time split table at the top of §3 has the worked splits for 30 to 90 minutes.)*

Funnel each topic: broad → specific → optional factual clarifier (NN/g Rosala). A closed clarifier may confirm one fact after an open response; it must not replace the open generative question.

### 3b. Usability Test (Think-Aloud) — 60 min default

| Section | Time | Purpose |
|---------|------|---------|
| Consent + session setup | 2 min | — |
| Warm-Up + Think-Aloud Intro | 5 min | Rapport + protocol training |
| Task 1 | 16 min | Observe (any approved post-task rating fits inside) |
| Task 2 | 16 min | Observe |
| Task 3 | 16 min | Observe |
| Wrap-Up | 5 min | Subjective reactions, what changed |

*(Sums to 60, tasks 80%. The Time split table at the top of §3 has the worked splits for 45 to 90 minutes.)*

**Think-aloud intro script (adapted from NN/g's think-aloud guidance):**
> "As you use this, please think out loud — say whatever comes to mind. What are you looking for, what do you expect, what surprises or confuses you. There's no right way to do this; just narrate your thinking. If you go quiet for a bit, I may gently remind you to keep talking."

**Demo it** with a short example before Task 1 (NN/g: show a video or demonstrate).

**When they go silent:** after ~10 seconds, prompt with "What are you thinking?" or "What are you looking for?" — never "Do you see X?" (leading).

### 3c. Concept Test — 45 min default

| Section | Time | Purpose |
|---------|------|---------|
| Consent | 2 min | — |
| Warm-Up | 5 min | Baseline context |
| Stimulus 1 presentation + reactions | 10 min | First impressions + desirability |
| Stimulus 2 presentation + reactions | 10 min | Same |
| Comparison | 10 min | Trade-offs, preference |
| Wrap-Up | 5-8 min | — |

Use the 5-second rule only when the approved concept-test objective, RQ, or hypothesis measures initial recall, comprehension, reaction, or desirability and that first exposure is selected in P8: show the stimulus for 5 seconds, hide it, and ask one at a time: "What do you remember?" After the response: "How did it make you feel?" When no approved construct depends on that unaided exposure, P8 is Task-only; omit the exercise and leave no placeholder. A researcher may also approve Task-only as a material method amendment, but the crosswalk must then show how the affected construct will still be tested or flag a method mismatch.

### 3d. Diary Study Check-in — 30-45 min

| Section | Time | Purpose |
|---------|------|---------|
| Consent / recording check | 1 min | Follow the approved protocol each session; never assume session-1 consent covers later recording or observation |
| Warm-Up / How did the week go | 4-6 min | Reconnect |
| Entry Review (pick 3-5 entries) | 20-30 min | Probe specific entries — "Tell me what was going on when you wrote this one" |
| Wrap-Up + Next Week Prompts | 5-8 min | Instructions for next phase |

Diary studies close the say-do gap structurally — you probe *recorded* behavior, not memory.

### 3e. Focus Group — 60-90 min

| Section | Time | Purpose |
|---------|------|---------|
| Consent + Ground Rules | 5 min | "One voice at a time, no wrong answers, disagreement welcome" |
| Intros around the table | 5-10 min | — |
| Divergent Discussion | 30-45 min | Broad topics, go-arounds |
| Convergent Activity | 15-20 min | Sort, rank, or prioritize together |
| Wrap-Up | 5-10 min | — |

**Manage dominant voices.** "Let's hear from someone who hasn't spoken yet." Call on quieter participants by name.

---

## 4. Full Bias-Mitigation Checklist

### 4a. In the guide (prevent upstream)
- [ ] **Open-ended phrasing** — "Tell me about…" not "Do you…?" (Hall, NN/g)
- [ ] **No compound questions** — one question at a time (NN/g 6 Mistakes)
- [ ] **No clarifier with interpretation** — "Tell me why you chose that" not "Was it because it was faster?" (NN/g)
- [ ] **Specific incidents, not typical patterns** (NN/g CIT)
- [ ] **No future-prediction hypotheticals** (NN/g; Sharon)
- [ ] **Vague study purpose in intro** — don't prime ("a chat about cooking" not "a chat about meal-kit preferences") (NN/g Rosala)

### 4b. In the room (prevent in-session)
- [ ] **Brain-dump hypotheses before starting** — so you're not hunting for confirmation (Portigal)
- [ ] **Participant talks about 80% of the time** (NN/g Fessenden, for interviews)
- [ ] **Neutral body language** — no head-shakes, no "great!", no frowns (NN/g; Portigal)
- [ ] **Don't finish their sentences** — Columbo/Silence instead (NN/g Pernice; Portigal)
- [ ] **Remove evaluation pressure without prevalence claims** — "I didn't design this, you won't hurt my feelings" (Portigal)
- [ ] **Third-person framing for sensitive topics** (Indi Young)
- [ ] **At most two observers**, muted and off camera (Lyssna); in person, out of the participant's line of sight
- [ ] **Avoid the word "interview"** — call it a "chat" (NN/g)

### 4c. Specific biases to name and counter

| Bias | What it looks like | Counter |
|------|--------------------|--------|
| **Social desirability** | "I always read ingredient labels" (when they don't) | Use non-evaluative framing and a neutral incident gate; ground in an approved artifact only after confirmation and permission |
| **Acquiescence (yea-saying)** | "Yes" to every question regardless | Use open questions, avoid yes/no framing |
| **Recall bias** | Participants reconstruct rather than remember | Anchor to specific recent incidents (CIT), within roughly the last two months (SKILL.md Content Generation Rule 17) |
| **Query effect** (NN/g) | Preferences form *because* you asked | Don't ask about preferences for things they haven't used; observe instead |
| **Confirmation (moderator)** | Moderator hears what confirms hypothesis | Pre-session hypothesis brain-dump; have a note-taker; review tape |
| **Hawthorne / observer effect** | Behavior changes because observed | Small footprint; observers silent + out of frame |
| **Leading-question bias** | "Was it because X?" shapes answer | Neutral clarifiers: "Tell me why…" |
| **Sunk-cost rationalization** | Participants justify past choices | Ask about the choice *situation*, not whether it was "right" |

---

## 5. Moderator Do's and Don'ts (Quick Reference)

### Do
- ✅ **Shut up and listen.** Hall: "Conducting a good interview is actually about shutting up."
- ✅ **Use silence as a probe.** Count to 10.
- ✅ **Echo their words**, don't paraphrase into your framing.
- ✅ **Gate, then anchor to a recent event.** Ask "What is the most recent time, if any, that you [behavior]?" If they confirm one: "Walk me through what happened."
- ✅ **Watch body language** — hesitation, squinting, emotional shifts — and probe them: "I noticed you paused — what was going through your mind?"
- ✅ **Write top 3 impressions within 5 minutes of session end** (memory decays fast).

### Don't
- ❌ **Don't use "interview"** — call it a "chat" (NN/g).
- ❌ **Don't answer their questions about the product.** Boomerang: "What would you normally do?"
- ❌ **Don't say "great!"** or react approvingly — you're rewarding the answer.
- ❌ **Don't rescue silence.** That's where the richest data is.
- ❌ **Don't ask hypotheticals about future behavior.** People are bad at predicting it.
- ❌ **Don't ask compound questions.** One at a time.
- ❌ **Don't reveal the hypothesis** — keep study purpose vague in the intro.

---

## 6. Opening and Closing Script Library (Swap In)

### 6a. Opening variations

**Default (60-sec consent + rapport):** use the selected template's one approved consent pass.

**Short (30-sec — for follow-up sessions or low-stakes):**
> "Hi [name], thanks for joining. Quick recap: we're discussing [brief topic] for about [duration]. [If recording or observing: insert only the approved modality, observer, access/use, and consent language.] Any questions before we dive in?"

**Indi Young style (listening session — explicit problem-space frame):**
> "Today I'm not going to ask you about any specific product. I just want to understand how you think about [purpose — e.g., 'feeding your family during a busy week']. Whatever comes up, I want to hear it in your own words. There's no agenda I'm trying to confirm."

### 6b. Closing variations

**Default:** See SKILL.md Wrap-Up.

**Usability-test close:**
> Ask one at a time: "What is the one thing you would change?" Then: "What else, if anything, would you like to flag?"

**Concept-test close:**
> Ask one at a time: "If a friend asked you to describe [concept] in one sentence, what would you say?" Then: "Who does this seem designed for?" Then: "Who, if anyone, does it seem less suited to?"

**Magic wand (works everywhere):**
> "If you had a magic wand and could change anything about [topic/product], what would you do?"

---

## 7. Session Recovery Playbook

Moderator-facing moves for the moments a guide can't script. They are moderator prep: never read-aloud lines, and never pasted into the guide. Each study still gets its own drafted **If stuck** line per task (SKILL.md Content Generation Rule 19), which the researcher confirms.

| Situation | Move | Source |
|---|---|---|
| Participant is stuck on a task | Wait before helping (about 30 seconds, a skill default): struggle is data. Then a neutral nudge ("What are you looking for?"). Give a hint only as a last resort, and record the task as assisted. | Team practice |
| Participant says "I give up" | Acknowledge it, end the task without judgment, and record it as not completed unassisted. Then anchor to real life: "When something like this has happened outside a session like this, what have you done, if anything?" | Team practice |
| Participant asks you a question | Boomerang ("What do you think?") or defer: "I want to hear your thoughts first; I'm happy to answer at the end." Say this in the intro too. | NN/g Pernice, *Talking with Participants*; Krug test script |
| Participant blames themselves | "If it was confusing, that's exactly what we need to know. We're testing the design, not you." | Krug test script (the same reassurance in its intro) |
| Participant redesigns the screen | "That's a helpful idea; I'll note it." Then refocus on the task as they'd do it now. Suggestions are not findings. | Team practice |
| Participant drifts off-topic | Let a tangent run only while it serves an objective. Then acknowledge and steer: "That's really useful. I want to make sure we get to [topic]; can we come back to [question]?" | Team practice |
| Participant jumps between their story and generalities | At a natural pause, guide them back to the specific instance they named. | Torres, *Story-Based Customer Interviews* |
| Participant gets emotional | Pause. Acknowledge ("That sounds really hard; take your time"). Offer to skip or stop; don't rush to the next question. | Team practice |
| You realize you asked a leading question | Recover neutrally: "Let me ask that differently: in your own words, what was that like?" Flag the segment in your notes so analysis can discount it. | Team practice |
| Answers sound polite rather than true | "You seem to be weighing something. What's going through your mind?" | Team practice |

**Think-aloud nudges.** After 10 to 15 seconds of silence, rotate neutral prompts: "What are you looking at?", "What are you looking for?", "Keep thinking out loud for me." Never "Are you confused?", "Did you see the button?" or "Is this hard?": each suggests an answer.

**Why-chains.** Stop after two or three "why"s in a row; it starts to feel like an interrogation. "What were you thinking there?" works better than "Why did you do that?"

## 8. Observer and Note-Taker Brief

Share before the first session, outside the guide:

- **At most two observers on the call** (Lyssna); the moderator is the only one who talks to the participant.
- **Observers stay muted and off camera** (in person, out of the participant's line of sight) and send their questions through the moderator (Lyssna). The moderator collects them before the wrap-up: "I'm going to check whether the team has any follow-up questions."
- **Give each observer a lens** (quotes, usability problems, or one business question) so notes don't overlap.
- **Notes separate what happened from what it means** (Lyssna): two columns, observation and interpretation, with a timestamp per note.
- **Per task:** start and end time, Complete / Partial / Fail, assists given, errors, path taken.
- **No solutioning during sessions**; save it for the debrief.

Source: Leyman, D. (Lyssna), *How to Observe User Interviews*. Points without a source are team practice.

## 9. Running the Study: Pilot, Calibration and Mid-Study Changes

- **Pilot** with a teammate, or with a friendly participant who has no internal access (or in an incognito window), so you catch prototype permissions and stale data. Re-check task dates and prototype links the day before.
- **Remote task delivery.** Paste each task into the chat and ask the participant to read it aloud before starting (NN/g Moran & Pernice, *Remote Moderated Usability Tests*).
- **Calibrate moderators.** When several moderators share a guide, run one session together and debrief before fieldwork starts.
- **Change the guide mid-study only on purpose** (Great Question). Ask: is the question broken because of its wording, or because the objective was unclear? Have I asked it enough times to know it isn't working? If I change it, can I still compare sessions? Log every change with the session number it took effect from (a skill default).
- **Moderator self-check after each session.** Did the participant talk about 80% of the time (NN/g Fessenden, for interviews)? Did I ask anything leading? Did I probe surface answers? Did I use silence? Capture the 3 to 5 most vivid moments within the hour.

## 10. Sources — Full List

**Books (primary canon):**
- Portigal, S. (2023). *Interviewing Users: How to Uncover Compelling Insights* (2nd ed.). Rosenfeld Media.
- Young, I. *Practical Empathy* and *Mental Models*. Rosenfeld Media. [indiyoung.com](https://indiyoung.com/books/)
- Young, I. *Listening Deeply* and the mental model method. [indiyoung.com](https://indiyoung.com/method/)
- Hall, E. (2019). *Just Enough Research* (revised ed.). A Book Apart.
- Sharon, T. (2016). *Validating Product Ideas: Through Lean User Research*. Rosenfeld Media.
- Flanagan, J. C. (1954). "The Critical Incident Technique." *Psychological Bulletin*.

**Nielsen Norman Group articles:**
- Rosala, M. & Pernice, K. — [User Interviews 101](https://www.nngroup.com/articles/user-interviews/)
- Rosala, M. — [6 Mistakes When Crafting Interview Questions](https://www.nngroup.com/articles/interview-questions-mistakes/)
- Rosala, M. — [Writing an Effective Guide for a UX Interview](https://www.nngroup.com/articles/interview-guide/)
- Rosala, M. & Moran, K. — [The Funnel Technique in Qualitative User Research](https://www.nngroup.com/articles/the-funnel-technique-in-qualitative-user-research/)
- Fessenden, T. — [5 Facilitation Mistakes to Avoid During User Interviews](https://www.nngroup.com/articles/interview-facilitation-mistakes/)
- Rosala, M. — [Why User Interviews Fail](https://www.nngroup.com/articles/why-user-interviews-fail/)
- Rosala, M. — [The Critical Incident Technique in UX](https://www.nngroup.com/articles/critical-incident-technique/)
- Nielsen, J. — [Thinking Aloud: The #1 Usability Tool](https://www.nngroup.com/articles/thinking-aloud-the-1-usability-tool/)
- Pernice, K. — [Talking with Participants During a Usability Test](https://www.nngroup.com/articles/talking-to-users/)
- Rosala, M. — [Checklist for Moderating a Usability Test](https://www.nngroup.com/articles/usability-checklist/)
- NN/g — [Qualitative Usability Testing: Study Guide](https://www.nngroup.com/articles/qual-usability-testing-study-guide/)
- Schade, A. — [Avoid Leading Questions to Get Better Insights from Participants](https://www.nngroup.com/articles/leading-questions/)
- Schade, A. — [Write Better Qualitative Usability Tasks: Top 10 Mistakes to Avoid](https://www.nngroup.com/articles/better-usability-tasks/)
- McCloskey, M. — [Turn User Goals into Task Scenarios for Usability Testing](https://www.nngroup.com/articles/task-scenarios-usability-testing/)
- Moran, K. & Pernice, K. — [Remote Moderated Usability Tests: How to Do Them](https://www.nngroup.com/articles/moderated-remote-usability-test/)

**Added 2026-12-10 (each re-checked against its page):**
- Torres, T. — [Story-Based Customer Interviews](https://www.producttalk.org/2022/09/story-based-customer-interviews/)
- Clarke, T. (Great Question) — [How to write a discussion guide for user interviews](https://www.greatquestion.com/ux-research/how-to-write-a-discussion-guide-for-user-interviews)
- Ronsen, M. (Lyssna) — [UX research discussion guide template](https://www.lyssna.com/blog/ux-research-discussion-guide-template/)
- Leyman, D. (Lyssna) — [How to observe user interviews](https://www.lyssna.com/blog/how-to-observe-user-interviews/)
- Krug, S. — [Usability test script](https://sensible.com/downloads/test-script-web.pdf), from *Rocket Surgery Made Easy* (2010)

**Author-led / community:**
- Anderson, N. — [User Research Academy](https://www.userresearchacademy.com/) / [UXR Strategist Substack](https://www.uxrstrategist.com/)
- dscout *People Nerds* — [17 Pro Tips to Perfect One-on-One Interviews](https://dscout.com/people-nerds/tips-master-researcher-participant-interviews), [Dig Deeper on 1-1 Interviews with Insightful Follow-Up Questions](https://dscout.com/people-nerds/generative-research-questions) (both by Nikki Anderson)
- Hall, E. — [Interviewing Humans (Medium)](https://medium.com/research-things/interviewing-humans-fa198f809c40)
