# /report output templates

Load this file at Step 2 (to propose the structure for the chosen audience variant) and keep it at hand through Steps 4 and 5 (drafting and assembling). The rules that govern the content are the CONTENT GENERATION RULES in `../SKILL.md`; this file holds the shapes. Every value in square brackets is a placeholder. Rows marked *Example, replace* show the pattern only: never copy their wording or numbers into a real report.

## Report structures by audience variant (Step 2)

#### Executive variant (1-2 pages)
```
1. Header + RACI
2. BLUF (3 sentences)
3. Top 3-5 findings with priority emojis (no methodology here)
4. The single ask (decision needed)
5. Methodology (one paragraph, at the bottom)
```

**Format-conversion note (AIxUXR Playbook — Presentation ↔ Reference Guide):**

Executive and Product-PM readouts often start life as slide decks or end up needing to be converted into one. Use this guidance when the audience shifts:

| Scenario | Convert to | Why |
|----------|-----------|-----|
| Default: any readout | **Instacart slide deck** (this skill's default, Step 8) | Stakeholders scan visuals, not paragraphs. Executive summary first, one finding per slide, recommendations as a table. |
| Researcher has the deck, audience now wants a durable doc | **Reference Guide format** (a Google Doc, on request) | A reference guide becomes a source of truth for future PMs, ENG, and onboarding new researchers. Distill, don't recap slide-by-slide. |
| Mixed audience (live exec review + durable doc for PM team) | **Generate both** | Keep the full evidence trail (every quote, denominator, limitation) in the deck's appendix and speaker notes so nothing is lost; the doc distills from the same approved content. |

When converting slide content → reference doc, apply the Playbook rules: (1) distill, don't summarize slide-by-slide; (2) extract frameworks prominently; (3) clarify Finding vs. Insight; (4) standardize messy workshop examples into clean "Example A / B" format; (5) authoritative tone, no conversational filler.

#### Product / PM variant (8-15 pages) — Default
```
1. Header + RACI
2. Executive Summary (BLUF + 3-5 key findings with priority)
3. Methodology (compact: who/what/when/how/sample/limitations)
4. Findings (ordered by priority or narrative arc; each with evidence)
5. Insights (the "so what" — interpretation)
6. Recommendations (prioritized 2-col table with owner and effort/impact)
7. Next Steps / Open Questions
8. Appendix (participant demographics, discussion guide, additional quotes)
```

#### Engineering variant (6-10 pages)
```
1. Header + RACI
2. BLUF
3. Methodology (compact)
4. Failure modes summary (priority matrix)
5. Behavior findings (task-level, with device/OS/error-state detail)
6. Edge cases observed (numbered; single sightings are leads for QA, not patterns)
7. Insights (short; recommendations cite them)
8. Recommendations (bug-like: repro steps, priority, owner)
9. Appendix (full error catalog, session recordings index)
```

#### Research team variant (15-25 pages)
```
1. Header + RACI
2. Executive Summary
3. Methodology (full — design rationale, what worked/didn't)
4. Findings (all, with full evidence trail)
5. Insights
6. Recommendations
7. Methodological learnings for next study
8. Open Questions
9. Appendix (discussion guide, coded data, affinity diagrams, analyst notes)
```

**When a research plan exists,** every variant except Executive adds *What We Set Out to Answer* right after the Executive Summary (or BLUF); the Executive variant folds the plan's decision readout into the Bottom Line.

---

## OUTPUT TEMPLATES

### Product / PM variant (default)

```
*UX Research | Research Report | [Quarter Year]*

# [Study Title — Answer-Led, Not Method-Led]

Last updated: [Month Year]

- **Responsible:** [Researcher name] (UX Researcher)
- **Consulted:** [Name] (Role), [Name] (Role)
- **Informed:** [Name] (Role), [Name] (Role)

| Parameter | Detail |
|-----------|--------|
| **Study Type** | [Usability / Interview / Concept Test / Diary / etc.] |
| **Method** | [Moderated Remote / Unmoderated / In-Person] |
| **Sample** | [N participants, profile] |
| **Fielded** | [Start – End dates] |
| **Research Goal** | [1-2 sentence goal] |

---

## Executive Summary

| Label | Detail |
|-------|--------|
| **Bottom Line** | **[3 sentences max. Sentence 1: what we learned. Sentence 2: what it means for the business. Sentence 3: the single most important ask.]** |
| **Top Findings** | 🔴 **P0 — [Finding 1 in one line]**<br><br>🔴 **P0 — [Finding 2 in one line]**<br><br>🟡 **P1 — [Finding 3 in one line]**<br><br>🟡 **P1 — [Finding 4 in one line]**<br><br>🟢 **P2 — [Finding 5 in one line]** |
| **Decision Needed** | [Single clear ask — "Approve X" / "Fund Y" / "Accept Z risk"] |

## What We Set Out to Answer

[Include only when a research plan exists. Use the plan's exact research-question wording and decision terms (rule 27).]

| Label | Detail |
|-------|--------|
| **Research questions** | - **[RQ 1, verbatim]**: [Answered / Partially answered / Not answered]. [One-line answer.] See Findings [N].<br><br>- **[RQ 2, verbatim]**: … |
| **Hypotheses** | - **H1 [statement]**: [Supported / Challenged / Mixed / Not testable with this data]. [One line on the evidence, including what contradicted it.] |
| **Decision readout** | [The plan's outcome term, e.g. **narrow**, and why, or "Not decision-ready: [what's missing]".] |

## Methodology

| Label | Detail |
|-------|--------|
| **Objective** | [1-2 sentence research objective tied to PRD or OKR] |
| **Method** | [e.g., 8 moderated remote usability sessions, 60 min each, think-aloud protocol] |
| **Participants** | [Profile + count. e.g., "8 Instacart weekly shoppers, mix of iOS/Android, ages 25-55, 3 Express members"] |
| **Tasks / Topics** | 1. [Task or topic]<br><br>2. [Task or topic]<br><br>3. [Task or topic] |
| **Analysis** | [e.g., Thematic analysis in Dovetail, 3-round affinity clustering, severity rating by researcher + 1 peer reviewer] |
| **Limitations** | [e.g., "n=8 qualitative — patterns indicative, not statistically generalizable. No new-user segment."] |

## Findings

[For each finding, generate a 2-col table subsection. Order by decision impact: the finding that should most change the reader's next action comes first (rule 20). Headlines are claims, not topic labels (rule 19). Every finding needs ≥1 piece of primary evidence (quote, clip, or screenshot reference).]

### Finding 1 — 🔴 P0 [Claim headline, past tense: a statement a reader could disagree with, e.g. "Riders missed the pickup code", not "Pickup"]

| Label | Detail |
|-------|--------|
| **What we saw** | [The observed pattern — past tense, specific numbers with denominator: "7 of 10 participants…"] |
| **Evidence** | > "[Verbatim quote — do NOT clean up grammar]"<br>— P04, 34F, weekly shopper<br><br>> "[Second quote from a different participant]"<br>— P07, 28M, occasional shopper<br><br>[Optional: link to video clip or screenshot reference] |
| **Who said this** | [N of N total participants — e.g., "7 of 10" — or by segment if relevant] |
| **Who disagreed** | [Participants who contradicted this and how, e.g. "2 of 10 found it right away (both Express members)", or "No one contradicted this"] (rule 21) |

### Finding 2 — 🔴 P0 [headline]
[Repeat 2-col table structure]

### Finding 3 — 🟡 P1 [headline]
[Repeat]

[A finding that confirms something works is never 🔴 P0: unless the researcher gives it a P1 or P2, head it "### Finding N — What worked · keep [headline]" (rule 8).]

[...continue for all findings]

## Insights

[Interpretation of findings in context. Each insight explains "so what?" Present tense. Use Nikki Anderson's template where relevant.]

| # | Insight |
|---|---------|
| **1** | **[Insight headline — interpretive, present tense]**<br><br>[2-4 sentence explanation that ties the findings together with business context, prior research, or user need. Cite the findings that support it: "Supported by Findings 1, 3."]<br><br>*User voice:* "I am a [persona] trying to [goal] but [barrier] because [root cause], which makes me feel [emotion]." |
| **2** | **[Insight 2 headline]**<br><br>[explanation]<br><br>*User voice:* "[...]" |
| **3** | **[Insight 3 headline]**<br><br>[explanation] |

## Recommendations

[Every recommendation is a row. Every row has an owner. Every row cites the insight it flows from. Keep the count ≤ the number of insights — if you have more recs than insights, you are speculating. In an evaluative study that stops at findings, cite the finding instead (rule 24). "Don't act" or "Monitor" is a valid row when the evidence supports it (rule 22).]

| Priority | Recommendation | Owner | From Insight | Effort | Impact |
|----------|---------------|-------|--------------|--------|--------|
| 🔴 **P0** | [Imperative verb — "Move," "Add," "Remove," "Rewrite"]. [Brief spec of what changes] | [Named human] ([Team]) | #1 | S | H |
| 🔴 **P0** | [Rec 2] | [Named human] ([Team]) | #1 | M | H |
| 🟡 **P1** | [Rec 3] | [Named human] ([Team]) | #2 | M | M |
| 🟢 **P2** | [Rec 4] | [Named human] ([Team]) | #3 | L | M |

**Priority key:** 🔴 P0 · 🟡 P1 · 🟢 P2, highest to lowest. Add timing only in the researcher's own words (e.g. "P0 before the retest"); never a default timeline the study didn't set.
**Effort:** S = <1 sprint · M = 1-2 sprints · L = >2 sprints
**Impact:** H / M / L on the metric tied to the study's research goal
**Severity vs priority:** when the analysis rated usability severity, show it next to priority; severity says how bad the problem is, priority says when to fix it (rule 23).

### Business Framing (AIxUXR Playbook — Biz Justification)

For each P0 or P1 recommendation, generate a one-line business-impact framing. Pull from the stakeholder's revenue, retention, CX, or ops-efficiency language — not research jargon. This converts the rec from a "nice-to-have" into a "mandatory, risk-mitigating investment" (AIxUXR Playbook, internal).

**Which format to use:** the 2-column Label/Detail block below is for a single P0 rec you're spotlighting (or as a fallback when you only have one). The moment there are 2+ P0/P1 recs — the normal case for a Product/PM report — use the 4-column "Example table pattern" instead, one row per rec, so business framing doesn't get lost after the first recommendation.

| Label | Detail |
|-------|--------|
| **What unlocks** | [If we ship this, we unlock: quantified impact — e.g., "+X% basket completion," "−Y% cart-abandon," "$Z annualized retention impact," "N fewer CS tickets/week"] |
| **Cost of delay** | [What happens if we don't ship this — competitor catches up, metric degrades, rework gets more expensive] |
| **Strategic alignment** | [Which company OKR / team goal this ladders to — cite by name, not just theme] |

**Table pattern for 2+ P0/P1 recs (drop in after the Recommendations table):**

| Recommendation | Business Unlock | Cost of Delay | OKR Alignment |
|----------------|-----------------|---------------|---------------|
| *Example, replace:* 🔴 Move brand badge above title | +2pp private-label repeat purchase (est. $X/yr) | Competitor launched same pattern Q2; window closing | H2 OKR: "Grow private-label penetration by 15%" |

**Rules:**
- Never fabricate a dollar figure. If you don't have one, say "estimated impact TBD", and name who will size it ("pairs with DS for sizing") only when the researcher said so. When no row is sized, write each unlock in words and say "estimated impact TBD" once, under the table, not in every row.
- Frame as **investment vs. cost of inaction**, not just "we should do X."
- Cite the OKR or PRD by name. Vague alignment ("supports retention") is weaker than specific alignment ("supports the Q3 'new-user activation +15%' OKR"). **If there genuinely isn't a standing OKR or PRD yet** (self-initiated or exploratory research is the common case), don't invent one — say so directly: "No standing OKR currently covers this — this report's ask is to open that conversation for planning," mirroring the dollar-figure fallback above.

## Next Steps & Open Questions

| Label | Detail |
|-------|--------|
| **Decisions Needed** | - [Decision 1 — who needs to decide, by when]<br><br>- [Decision 2] |
| **Open Questions** | - [Question the study did NOT answer — candidate for follow-on research]<br><br>- [Question 2] |
| **Proposed Follow-Ons** | - [Suggested next study — e.g., "Quant validation with n=500 survey"]<br><br>- [Follow-on 2] |

## Appendix

| Label | Detail |
|-------|--------|
| **Participant Demographics** | [Table: P01, P02, … with age, segment, device, tenure] |
| **Discussion Guide** | [Link to Google Doc] |
| **Coded Data** | [Link to Dovetail / Miro / Sheet] |
| **Additional Quotes** | [3-8 quotes that didn't fit above, grouped by finding] |
```

### Executive variant (1-2 pages — aggressive cuts)

```
*UX Research | Exec Brief | [Quarter Year]*

# [Answer-led title]

Last updated: [Month Year]

- **Responsible:** [Researcher]
- **Informed:** [Exec name(s)]

## Bottom Line

**[3 sentences. What we learned. What it means for the business (metric impact). What to do, in the plan's decision term (for example go / narrow / no-go) when a plan exists.]**

## What We Found

| Priority | Finding | Business Impact |
|----------|---------|-----------------|
| 🔴 P0 | [Finding 1] | [Est. $ / metric impact] |
| 🔴 P0 | [Finding 2] | [Impact] |
| 🟡 P1 | [Finding 3] | [Impact] |

## The Ask

**[Single clear decision needed. Bold. One line.]**

*Decision owner: [Name, Role] · Why now: [one-line business unlock or cost of delay — this is the Exec variant's Business Framing, condensed to one line instead of a table]*

## Evidence (one hero each)

> "[The single strongest verbatim quote]"
> — P04, weekly shopper

[One hero metric or chart reference]

## Methodology (compact)

[One paragraph: method, sample, fielded dates, limitations. That's it.]
```

### Engineering variant (diagnostic, behavior-first)

```
*UX Research | Eng Report | [Quarter Year]*

# [Failure mode or behavior-led title]

[RACI block — Responsible + Consulted + Informed, same 3-row shape as the Product/PM variant above, not the 2-row Exec version]

## Bottom Line

**[BLUF focused on failure rate, affected cohorts, and the technical surface area.]**

## Failure Modes Summary

| Priority | Failure | Repro Rate | Surface | Owner |
|----------|---------|-----------|---------|-------|
| 🔴 P0 | [Specific failure — e.g., "Cart fails to sync on slow network"] | 6 of 10 | PDP → Cart | [Team] |
| 🔴 P0 | [Failure 2] | [rate] | [surface] | [team] |
| 🟡 P1 | [Failure 3] | [rate] | [surface] | [team] |

## Methodology (compact)
[1 paragraph]

## Behavior Findings

[Per-task sections with device/OS/error-state detail. Screenshots of failure states.]

## Edge Cases Observed
[Bullet list]

## Recommendations (bug-like)

| # | Priority | Recommendation | Repro Steps | Owner | From Insight | Effort | Impact |
|---|----------|---------------|-------------|-------|--------------|--------|--------|
| 1 | 🔴 P0 | [Find and fix X; name what to confirm first if the root cause is unknown] | 1. …<br>2. …<br>3. … | [owner] | #N | S | H |

## Appendix
[Full error catalog, session recording index, device matrix]
```
