# Study-type lenses

Route every analysis by **study type first, sample size second**. The lens decides how the coded Sheet is laid out (what a group tab, a row and a block column mean, which evidence lanes exist). Sample size then decides how strong the claims in the findings Doc may be (see the routing table in `SKILL.md`).

The lens identifiers below are exact; the sheet check uses them (`lens` field in the sheet packet). Evidence lane names are exact too.

## Pick the lens

| Lens (`id`) | Pick it when the input is | Not this lens when |
|---|---|---|
| **Usability** (`usability`) | Moderated or in-person sessions where participants try tasks on a product, prototype or live site, with think-aloud | There are no tasks, only conversation (interview) |
| **Interview** (`interview`) | Moderated conversations organized by topic blocks: past behavior, current practice, needs, attitudes | Participants react to a shown concept as the main activity (concept test) |
| **Unmoderated** (`unmoderated`) | A platform export (UserTesting, Maze or similar): CSV rows per tester, selected and typed answers, optional voice transcripts | A moderator was present (use the matching moderated lens) |
| **Concept test** (`concept_test`) | Moderated sessions where participants react to one or more concepts, storyboards or static designs, often in rotated order | Participants complete working tasks (usability) |
| **Diary check-in** (`diary_checkin`) | Diary entries logged over days plus a check-in conversation that refers back to them | Entries only, no check-in: still this lens, check-in blocks become `[Not asked]` |

Mixed studies: pick the lens that matches the research question's main evidence and name the secondary lane in Start here > Separation. In-person kitchen or home observation is `usability` when the participant does set tasks, otherwise `interview` with `Observed:` cells.

Common evidence lanes, usable in every lens: `Study instructions` | `Restricted` | `Screener` | `Wrap-up reflection` | `Session metadata`.

## Usability (`usability`)

| Sheet part | Meaning |
|---|---|
| Group tab | `Sessions`, or one tab per recruited segment |
| Row | One participant session |
| Block columns | Every block in guide order: `Q#` warm-up questions, `T#` tasks (with their pre-task and post-task prompts), `Q#` wrap-up questions |
| Cells | Task: `Outcome: Completed / Completed with help / Not completed / Abandoned; Observed: ...; Said: "..."`. Question: `Said: ...` |
| Evidence lanes | `Observed behavior` \| `Think-aloud` \| `Pre-task expectation` \| `Post-task answer` \| `Moderator note` \| `Recall / background` |
| Case Coding summary | `Task outcomes (observed)` \| `Main obstacle (observed)` \| `Expectation vs outcome (said)` \| `Contradiction / competing explanation` \| `Evidence locator` |
| Typical codes | Task success unaided, element missed, label misread, expectation met or broken, trust concern |
| Evidence tab | Always |
| Cohort why | Only when segments were recruited by past behavior |

Checks for this lens: observed behavior and what the participant said stay separate; a moderator note such as "completed with help" is an annotation, and a goal the participant did not meet is recorded as the outcome even if the note disagrees; time on task appears only if it was measured; a pre-set success criterion is reported as `x of n so far` when only part of the sample is in.

Findings Doc leads with: a task-by-participant outcome table, then the obstacles behind any non-completed task.

For usability sessions also read [usability-analysis.md](usability-analysis.md): assisted and unassisted success reported separately, a root-cause issue inventory and severity ratings.

## Interview (`interview`)

| Sheet part | Meaning |
|---|---|
| Group tab | `Interviews`, or one tab per segment |
| Row | One participant |
| Block columns | `Q#` per guide question or topic block, in guide order |
| Cells | `Said: <one-line summary> (E07, E08)`, with the verbatim on the Evidence tab |
| Evidence lanes | `Recalled behavior` \| `Current practice` \| `Observed behavior` \| `Opinion / attitude` \| `Hypothetical / future intention` \| `Prompted reaction` |
| Case Coding summary | `Current practice (recalled)` \| `Key need or tension` \| `Contradiction / competing explanation` \| `Future intention (stated)` \| `Evidence locator` |
| Typical codes | Practices, workarounds, needs, tensions, triggers, barriers |
| Evidence tab | Always |
| Cohort why | Only when segments were recruited by past behavior |

Checks for this lens: what people did (recalled behavior) outranks what they say they would do, and a self-description ("I plan everything on Sunday") is not behavior: when the walk-through of a real week differs, code from the walk-through and record the conflict; a reply to a leading question supports a code only when the participant adds substance beyond the moderator's words; a topic the moderator introduced is `prompted`, even when the reply is enthusiastic; a guide question the moderator skipped is `[Not asked]`, never a no.

Findings Doc leads with: the needs and tensions behind current practice, each with its `n of N`.

## Unmoderated (`unmoderated`)

| Sheet part | Meaning |
|---|---|
| Group tab | One per audience or export file (e.g. `Group 1`, `Group 2`) |
| Row | One tester record from the export, pilots and unfinished records included and labelled |
| Block columns | `Q#` or `T#` per exported question or task block, headers summarizing the block |
| Cells | `Selected / typed response: ...`, `Voice transcript: ...` and `Platform result: ...` (mission result, end-of-task cart) as exported, except that platform notes such as `[no audio detected]` become a missingness marker (with the platform's words in QA reason) and restricted or irrelevant sensitive details are not copied |
| Evidence lanes | `Prompted study task` \| `Platform-captured result` \| `Recall / background` \| `Future intention` \| `Think-aloud` |
| Case Coding summary | `Recalled behavior` \| `Task outcome (participant report)` \| `Task outcome (platform captured)` \| `Contradiction / competing explanation` \| `Evidence locator` \| `Future intention (selected examples)` |
| Typical codes | Reason behind the group's defining behavior, task outcome reasons, alternative routes, confusion points |
| Evidence tab | On whenever the Doc quotes anyone (every Doc quote carries an Evidence ID); off only when the Doc reports selections and counts alone |
| Cohort why | On when audiences were recruited by past behavior (the usual case) |

Checks for this lens: pilot, unfinished, off-task or low-effort records get a QA flag and reason, they are not hidden; compensation and contact columns keep their header and hold `[Restricted; not copied]`; a tester whose own answer contradicts the audience they were recruited into gets `MISMATCH: ...` in Cohort check; the task was prompted, so task reports are `Prompted study task`, not past behavior; a platform label such as "Direct success" is an annotation, so check it against what the platform captured (the cart, the screen path) and code the outcome from that. A prompted answer (a question that describes the screen or feature) that the same tester's captured behavior or think-aloud contradicts does not support an understanding or success code: code it `Not supported by usable answer` and record the conflict in the contradiction column.

Findings Doc leads with: one block per group, first line = the top reason behind the group's defining behavior (with base), or `Not established`.

**Internal or self-guided tests where nobody was recruited by past behavior** (Cohort why off): lead with a tester-by-task outcome table instead, one row per tester case key, one column per task, the outcome in each cell, and write no recruiting-behavior line. In the Doc, a tester who skipped a question or task *skipped* it (`[No response]` on the Sheet); "not asked" is only for a moderator who never put the question.

## Concept test (`concept_test`)

| Sheet part | Meaning |
|---|---|
| Group tab | `Sessions`, or one tab per segment |
| Row | One participant |
| Block columns | `Q#` per concept and prompt, header names the concept: `Q3 · Concept A · first reaction`. Add `Q1 · Concept order` as the first block |
| Cells | `First reaction: ...`, `Rating: 4 of 5`, `Said: ...` |
| Evidence lanes | `First reaction (unprompted)` \| `Comprehension check` \| `Prompted rating` \| `Concern / trust probe` \| `Preference / comparison` \| `Stated intent` \| `Recall / background` |
| Case Coding summary | `Concept order` \| `First reaction (unprompted)` \| `Comprehension` \| `Concerns` \| `Contradiction / competing explanation` \| `Evidence locator` |
| Typical codes | Understands the core idea, value named unprompted, specific concern, prefers concept X (choice code) |
| Evidence tab | Always |
| Cohort why | Only when segments were recruited by past behavior |

Checks for this lens: comprehension comes before appeal (a liked but misunderstood concept is not a positive signal); record concept order and report it as counts (who saw each concept first, and how many preferred the concept they saw first), because first-seen concepts get an advantage; stated intent ("I'd use this") is not behavior and never supports a usage claim; ratings are prompted.

Findings Doc leads with: comprehension, then value, then concerns, then preference, with concept order noted.

## Diary check-in (`diary_checkin`)

| Sheet part | Meaning |
|---|---|
| Group tab | `Participants`, or one tab per segment |
| Row | One participant |
| Block columns | `D#` per diary day or prompt (`D3 · Day 3 dinner entry`), then `Q#` per check-in question. When the check-in asks the same questions about each participant's own entries, keep one `Q#` column per question, start each cell with the entry it is about (`D3: ...`), and say "asked per entry" in the Question map Notes |
| Cells | Entry: `Entry (in the moment): ...`, `Entry (logged later): ...` or, when the export has no logging times, `Entry: ...`; check-in: `Said: ...` |
| Evidence lanes | `In-the-moment entry` \| `Retrospective entry` \| `Diary entry (timing unknown)` \| `Check-in answer` \| `Researcher follow-up` \| `Moderator note` \| `Recall / background` |
| Case Coding summary | `Entries logged` \| `Planning moments` \| `Cooking outcome` \| `Check-in change vs entries` \| `Contradiction / competing explanation` \| `Evidence locator` |
| Typical codes | Moment types (planning, shopping, cooking, skipping), logging friction, change over time |
| Evidence tab | Always; locators carry the day (`D4 entry`, `check-in 12:40`) |
| Cohort why | Only when segments were recruited by past behavior |

Checks for this lens: diary entries answer the diary prompt, so their Origin is `prompted` unless the entry goes clearly beyond it; a moderator's pre-call note or read-aloud recap of entries is a `Moderator note` (annotation), never participant evidence; a missed day is `[No response]`, never "did not cook"; an entry typed or worded as a plan ("planned", "tonight I'll make") is not a cooked meal, so count something as done only when an entry or check-in answer says it happened; an in-the-moment entry outranks a later recollection of the same moment (when the export has no logging times, use `Diary entry (timing unknown)` and say so in Start here > Separation); when the check-in story differs from the entries, record it in the contradiction column instead of choosing one.

Findings Doc leads with: what happened over time (entries), then what participants made of it (check-in).

## How many codes

| Cases in Case Coding | Normal codebook size | Note |
|---|---|---|
| 1–4 | 4–8 codes | Codes describe signals, not themes |
| 5–10 | 8–15 codes | |
| 10–30 | 12–25 codes | Write include / exclude rules for every code |
| 30+ | Full codebook | Include / exclude plus one example per code; consider a second coder |
