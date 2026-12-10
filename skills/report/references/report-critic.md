# /report Report Critic (Step 6)

Load this file at Step 6. Run the assembled draft (Step 5) against every row of the checklist, applying the three personas in sequence (Staff/Senior Sparring Partner, then Product Manager, then Senior Leadership). Surface only the rows that fail or need the researcher's judgment, and never append this critique to the stakeholder report. Rule numbers refer to the CONTENT GENERATION RULES in `../SKILL.md`.

Source: the Report Critic framework in the AIxUXR Playbook (Instacart Research, 2025; internal, ask the Research team for access), extended with claim-scope rows from the December 2026 pre-launch QA.

## Checklist

| Dimension | Pass criteria |
|-----------|---------------|
| **BLUF presence** | First 3 sentences answer what / so what / now what. No methodology leads. A reader who stops after paragraph 1 can still decide. |
| **Finding → Insight → Recommendation ladder** | Each rung is distinct. No finding labeled as an insight. No recommendation without a traceable insight parent — in the Exec variant, which has no standalone Insights section, the insight can be folded into the Bottom Line or Finding language instead, but the "so what" still has to be present somewhere, not skipped. Tense discipline intact (past / present / imperative). |
| **Evidence depth** | Every finding carries ≥1 verbatim quote OR a quantitative observation with denominator. Strong patterns have 3 quotes (Portigal's rule). No sanitized grammar. |
| **Participant attribution** | P-coding (P01, P02…) used throughout. One demographic tag per quote. No names. No PII. |
| **Actionability of recommendations** | Every rec has a named human owner, priority emoji, effort estimate, impact estimate, and cites its parent insight (or parent finding in an evaluative study). "We should consider…" does not appear; "Don't act" is acceptable when the evidence supports it. |
| **Audience-fit** | The variant matches the primary audience from Q2. Exec variant ≤ 2 pages. Engineering variant leads with failure modes, not user quotes. Research-team variant carries full methodology. |
| **Business framing (for Exec & Product-PM)** | P0/P1 recs have business framing — what it unlocks, cost of delay, OKR alignment. For Exec, this is the one-line "Why now" under The Ask; for Product-PM, it's the full Business Framing block/table. No fabricated dollar figures, and no invented OKR name when none exists yet. |
| **Researcher authorship** | The named "Responsible" researcher has actually reviewed this, or — if someone else supplied the input on their behalf — the delivery message says so and flags it for that researcher's sign-off before it ships as final. |
| **Visual hierarchy** | One idea per slide; the executive summary slide alone carries the argument. Priority pills (P0/P1/P2) lead findings and recommendation rows. No dense paragraphs (>3 lines → split the slide, or convert to a table or cards). In the markdown working copy, 2-column tables and emoji priorities as before. |
| **Executive scannability** | A skimmer reading only headers, bolded phrases, and the first cell of each table gets the argument. Bolded keywords guide the scan. |
| **Rec-to-insight ratio** | Every recommendation has a grounding insight (or, in an evaluative study, a finding). More recs than insights is a flag to check, not an automatic cut: one insight may spawn two differently-prioritized recs, and a "fund a follow-up study" ask needs no partner (rules 10 and 24). Cut any rec with no grounding. |
| **Hedging discipline** | Sample limitations caveated once in Methodology, not re-apologized for in every finding. |
| **Data-centric grounding** | Every claim traces to provided data. No external facts, no invented quotes, no unsupported metric claims. If the researcher didn't give a number, the report doesn't manufacture one. |
| **Transparency (H.E.A.R.T. "T")** | AI assist is attributable. The researcher is the accountable human author. The report does not pretend to be anything other than a researcher-validated deliverable. |
| **Confidence calibration** | Where data is thin or ambiguous, the report says so. "Indicative, not statistically generalizable" beats false precision. |
| **Measured vs claimed** | No outcome, cause, speed, trust or rate is stated that the study didn't measure ("slower than a list" needs a timing task; "lost trust" needs a trust measure). A number sitting nearby doesn't make a claim supported. Causal and evaluative words ("drives", "fails", "because", "leads to", "significant", "most") are claims too (rule 17). |
| **People vs events** | Counts of people are never written as counts of events: "9 of 12 people missed at least one request" ≠ "most requests were missed". |
| **Self-report vs observed** | Recalled or stated behavior keeps its hedge ("said", "recalled", "would"); only observed behavior is written as fact. Stated intent ("would abandon") is not an abandonment rate. |
| **Fix fits the evidence** | A recommendation doesn't prescribe a specific fix or root cause the study couldn't confirm; it names what to find out first. |
| **Claim headings** | A skimmer who reads only the headings gets the argument; no heading is a topic label or a truism (rule 19). |
| **Plan answered** | When a research plan exists, every research question has an answer status, every hypothesis a verdict, and the decision readout uses the plan's exact terms (rule 27). |
| **Confidence-to-wording** | No Low or Unverified claim is stated as fact; Medium claims are attributed or bounded (rule 26). |
| **Dissent visible** | Each finding says whether anyone contradicted it and how (rule 21). |
| **Severity vs priority** | When severity was rated, it is shown separately from P0/P1/P2 (rule 23). |
| **Decision test** | Three months from now, could the team name the decision this report informed? Remembered but not used is "insight theater"; a pile of observations is a data dump. Fix whichever applies. |
| **Open questions surfaced** | Every study has follow-ons. If the Open Questions section is empty, the report is over-claiming. |

## Critic personas to apply

Borrowed from the AIxUXR Playbook's Prompts 1b, 2, and 3 (internal). Run each pass silently:

| Persona | What they check | What they'd ask |
|---------|----------------|------------------|
| **Staff/Senior Sparring Partner** | Strategic integrity, method→goal alignment, decision framework | "What pre-defined decision thresholds does this report enable?" |
| **Product Manager (skeptical)** | Actionability, connection to roadmap, KPI relevance | "What in this report will change what my team ships next sprint?" |
| **Senior Leadership / Director** | Strategic alignment, resource justification, opportunity cost | "Which OKR does this ladder to? What's the cost of *not* acting?" |

---

## Common report failures

| Failure | Symptom | Fix |
|---------|---------|-----|
| Methodology-led intro | Page 1 describes sample, not findings | Lead with BLUF. Move method to §3 (or bottom for exec). |
| Finding mislabeled as insight | "Users want X" with no interpretation | Interpret in context or demote to finding. |
| Unowned recommendation | "We should consider…" | Assign named owner or move to Open Questions. |
| Evidence-less claim | Finding with no quote/clip | Add evidence or soften language ("some participants"). |
| Audience mismatch | Exec reading a 15-page doc | Re-scope to variant. Exec gets 1-2 pages. |
| Over-hedging | Every finding caveated individually | Caveat once in Methodology. |
| Clip overload | 12 quotes per finding | Curate to 3 hero quotes. Rest in appendix. |
| No open questions | Report reads as final word | Every study has follow-ons. List them. |
| Rec-to-insight inflation | 12 recs from 6 insights | Cut every rec with no grounding insight or finding (rule 10). |
| Sanitized quotes | Every quote perfect grammar | Restore verbatim. Authenticity matters. |
| Topic-label headings | "Onboarding", "Pricing" | Rewrite as a claim (rule 19). |
| Guide-order report | Findings follow the discussion guide question by question | Re-order by decision impact (rule 20). |
| Causal leaps | "Shoppers abandon because fees are hidden" with no evidence linking the two | Report co-occurrence as co-occurrence, or cite the evidence for the link (rule 17). |
| Smoothed-over dissent | Every finding reads as unanimous | Say who contradicted it and how (rule 21). |
| Plan ignored | The report never says whether the plan's questions were answered | Add What We Set Out to Answer (rule 27). |
