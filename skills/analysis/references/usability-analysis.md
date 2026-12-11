# Usability-Session Analysis Overlay

Read this when the data come from moderated or unmoderated usability, prototype or task-based concept sessions (the `usability` lens, and the task parts of `unmoderated` and `concept_test`). It adds task-level structure on top of the route chosen by sample size (SKILL.md section 3). It never relaxes that route's claim limits.

## 1. The group tab is the observation grid

For usability sessions the group tab already is a participant by task grid: one row per session, one column per task block. Keep it that way, and keep each cell to what was observed:

- **One behavior per cell entry.** "Hesitated and then gave up" is two observations, so write both.
- **Observations only.** Conclusions, interpretations and solutions do not belong in group-tab cells; they come later, on the ladder from evidence to implication.
- **Plan the expected path first.** Before reading sessions, turn each task's expected path and each hypothesis from the plan or guide into observable yes/no checks, then add what you did not expect.
- **Keep do and say apart.** Behavior goes in the group tab (Origin `observed`); what the participant said goes in the Evidence tab with its own origin (`spontaneous` or `prompted`).
- **Discard led moments.** If a moderator prompt led the participant at a step, flag that cell (QA flag `REVIEW`, reason "moderator-influenced") and keep it out of counts.

## 2. Task outcomes

Report per task:

- **Unassisted success, assisted success and not completed, separately.** Never fold assisted into success.
- **Count first, then percentage:** "3 of 6 (50%) completed unassisted". Never a bare percentage. For n of 4 or fewer, counts only.
- **Time on task** only when the plan measures it. For small n give the individual values and the median, and watch for two clusters.
- **The most common first error.** It often points to the root cause.
- **A worst-case rollup for scanning:** red when any participant failed the task unassisted, amber when any needed help, green otherwise. It is a navigation aid, not a severity rating.
- **Post-task ratings** (for example SEQ or SUS) only when the guide collected them. Show the distribution, not only the mean.

## 3. Issue inventory, then root causes

1. **Inventory.** List every issue observed, with case key, task and Evidence IDs.
2. **Cluster by root cause.** Issues that are the same underlying problem merge; the inventory rows stay linked.
3. **Rate severity** per root-cause issue (section 4).
4. **Write the finding** on the ladder: observation, pattern, interpretation, implication.

A participant's suggestion ("you should add a button here") is evidence of the problem they felt, not a requirement. Record it as that.

## 4. Severity rating

Use the 0 to 4 severity scale from Nielsen's usability heuristics work, judged on **frequency** (how many hit it), **impact** (how hard it is to overcome) and **persistence** (whether people overcome it once or keep hitting it):

| Rating | Meaning |
|---|---|
| 0 | Not a usability problem |
| 1 | Cosmetic: fix if time allows |
| 2 | Minor: low priority |
| 3 | Major: important to fix, high priority |
| 4 | Catastrophe: fix before release |

- **One rater's severity is unreliable.** Offer the AI's ratings as one independent rater; the researcher rates independently first, and disagreements are discussed, not averaged. Record both ratings and the resolution in the Decision audit.
- **Severity is not prevalence.** A 4 from one participant is still `1 of N`; the claim language follows the route's limits and the confidence dimensions still apply.
- **Severity is not priority.** Priority (P0/P1/P2), owners and effort depend on business context the analysis does not hold; they belong in `/report`.

## 5. QA additions for usability data

Add these to the Gate 1 and final checks in [quality-gates.md](quality-gates.md):

- Every count taken from the group tab traces to a session locator.
- Assisted and unassisted outcomes are reported separately.
- Every percentage sits next to its count and base ("3 of 6 (50%)"); none appears for n of 4 or fewer.
- Each severity rating records both raters and the resolution.
- Moderator-influenced cells are excluded from counts.

## Where these ideas come from

Named from the team's October 2026 scan of public research practice: Jakob Nielsen's severity ratings for usability problems, Nielsen Norman Group's guidance on quantitative metrics in qualitative studies, Tomer Sharon's "rainbow spreadsheet", and the GOV.UK user research blog's write-up of spreadsheet-based usability analysis. The links were not re-checked when this file was ported; treat the names as pointers, and check a source before quoting it.
