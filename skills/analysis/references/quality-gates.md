# Analysis Quality Gates

Use this reference twice:

1. **Early Evidence QA** after the coded Sheet (its Evidence tab is the evidence ledger) and draft claims exist, before the Doc is written.
2. **Final Mode-Aware QA** on the Sheet and Doc packets, before delivery.

These gates assess evidence and method. Nothing waives a failed check.

## Status vocabulary

Use only these statuses for final QA:

| Status | Meaning | Action |
|---|---|---|
| **Pass** | The check is satisfied with traceable evidence. | Continue. |
| **Pass with limitation** | A real limitation remains, is disclosed, and does not invalidate the retained claim. | Continue cautiously; preserve the limitation. |
| **Fail** | The check is unsupported, unsafe, methodologically incoherent, or materially misleading. | Revise, remove, or stop. Do not deliver. |
| **N/A** | The check is structurally inapplicable to this mode or sample. | State why; do not use N/A to avoid work. |

Do not use letter grades. Do not convert a failure into a pass because the researcher wants speed.

## Gate 1: Early Evidence QA

Run this gate on every proposed claim before the Doc is written. Start with `sheet_contract.py validate` against the [independently pinned source](source-integrity.md); no source, changed bytes, coverage mismatch or unresolved Evidence locator is a **Fail**, not a limitation.

| Check | Pass condition |
|---|---|
| **Approved scope** | Every evidence item falls inside an exact included task, section, response, timestamp, row, paragraph, or line range. |
| **Source locator** | Another reviewer can find the passage without guessing. |
| **Quote authenticity** | Every quote-marked string is mechanically found in the approved source, or an explicit transcription normalization is documented. On a counts-only Sheet the evidence line is a `Selection` (`Participant G1-P02, Q4: selected "No"`), which must match the case's cell for a block of that code. |
| **Attribution** | Participant/unit identity and speaker attribution match the source; uncertainty is visible. |
| **Evidence origin** | `observed`, `spontaneous`, `prompted`, or `annotation` is recorded and represented accurately. |
| **Stated vs inferred** | Direct statements and analyst inference are visibly separated; the inference explains its evidence path. |
| **Observation vs interpretation** | The observation stays close to source; the interpretation does not masquerade as fact. |
| **Prompt/stimulus context** | The moderator prompt or stimulus needed to understand the response is retained or linked. |
| **Contradictory evidence** | Later, weaker, negative, and boundary evidence was actively checked and either included or documented. |
| **Claim fit** | Wording matches sample, evidence type, and method; no population leap or causal claim is introduced. |
| **Confidence dimensions** | Every major claim has reasoned dimension ratings, not an unexplained overall label. |
| **Privacy** | No direct/contextual identifier is reproduced; an identifier the tool missed was not repeated, and the stripped copy was re-run with `--also-redact`. |
| **Speaker separation** | No Evidence row points to a moderator, facilitator or observer turn, except as tagged elicitation context (an annotation). |
| **Participant coverage** | Every in-scope participant appears in the Sheet's evidence, and patterns were not built from the first few sessions and fitted to the rest. A participant with no retained evidence is listed with the reason (off topic, excluded scope, data quality). |
| **Claim-to-quote meaning** | Beyond string match, each claim keeps the quote's polarity and direction (the quote did not say "no change" while the claim says "change"), and every number counts the same thing in the claim and in the source. |
| **No fabricated numbers** | Every count, percentage and metric traces to the Sheet or the supplied data; none was estimated to fill a gap. |

### Mechanical quote check

1. Extract every string shown in quotation marks anywhere in the draft, not only quote blocks.
2. Search the approved source for each exact string.
3. Record `found`, `normalized`, or `not found`, with locator.
4. For `normalized`, document only harmless transcript normalization such as corrected spacing; do not silently repair meaning.
5. A `not found` quote is a failure: replace it with verified verbatim text, mark a paraphrase without quotation marks, or remove it.

Do not count repeated uses of one quote as independent evidence. Do not use an analyst-created title in quotation marks if it could be mistaken for participant language.

### Red-flag scan for fabricated synthesis

Before writing the Doc, scan for signs that the synthesis drifted from the data:

- quotes that read as written rather than spoken;
- uniformly positive or uniformly negative sentiment;
- counts nobody asked for, or vague quantifiers ("most", "many") with no count behind them;
- people, tools, features or competitors that do not appear in the source;
- no outliers, no "it depends", no contradictions anywhere;
- pain points attributed to the wrong role (for example an admin's problem reported as a shopper's).

Check each hit against the Sheet and either fix it or explain it in the hand-off.

### Early-QA outcome

- Revise or remove every failed evidence item or claim.
- Quarantine unresolved ambiguity rather than smoothing it over.
- Then write the Doc from the cleaned claims, keeping the important limitations visible.
- If n=1–4, show one consolidated draft by default; unit-by-unit review remains available.

## Multidimensional confidence

Rate each material claim on the dimensions below with `High`, `Medium`, `Low`, or `N/A / Not assessable`, plus a one-line rationale.

| Dimension | High | Medium | Low / Not assessable |
|---|---|---|---|
| **Source integrity** | Complete, legible passage with necessary context | Minor gaps or transcription noise that do not change meaning | Material truncation, missing stimulus, or unclear wording |
| **Attribution certainty** | Speaker/unit is explicit and consistent | Attribution is probable from structure but not labeled | Speaker is ambiguous or conflicting |
| **Evidence directness** | Claim closely restates observed behavior or explicit statement | Modest interpretation or prompted self-report | Long inferential leap, annotation-only support, or missing link |
| **Within-case coherence** | Repeated/consistent within the case and no material contradiction | One clear instance or a manageable contradiction | Contradictory, isolated, or context-dependent evidence |
| **Cross-case support** | Exact support across an adequate, relevant sample | Limited or uneven support, reported exactly | `N/A` for n=1; small pilot support cannot establish prevalence |
| **Transferability** | Sample/context aligns with the bounded target and limits are known | Context match is partial or uncertain | `Not assessable` for n=1; major sampling/context gap |

Prompted evidence is not automatically weak; its origin changes what can be claimed about spontaneity. Annotation evidence may explain context but cannot substitute for participant speech or behavior.

Do not average the dimensions. If a summary confidence label is needed, identify which dimension constrains it.

## Gate 2: Final shared QA

Before delivery, check every retained claim and the analysis as a whole.

| Check | Required result |
|---|---|
| **Basis and deidentification** | Basis recorded as researcher-run study analysis; participants were deidentified as P01, P02, P03 ... before the source was read (`deidentify_source.py`, or the researcher's own clean copy), or, for a transcript, recording or pasted text the script cannot strip, the researcher was told once, in the opening line, that it reached the chat as written; every `check_by_hand` location was checked; the key file was never opened; no name or contact detail appears in the Sheet or the Doc. |
| **Scope integrity** | Included/excluded units match the approved scope; no scope bleed occurred. |
| **Coverage** | Every relevant in-scope idea maps to a retained finding, contradiction, exclusion, or documented uncertainty. |
| **Coded Sheet** | `sheet_contract.py validate` passes on the sheet packet, with Codebook counts computed by `fill-support`. This is checked before anything is created; reading the created Sheet back is a delivery step (`delivery-routing.md`). |
| **Doc traces to Sheet** | Every finding's support matches its Codebook row, and its evidence supports the finding's primary code (and choice): a quote with an Evidence ID matching an Evidence row, or, on a counts-only Sheet, a selection matching the case's cell in a block of that code; only a 0-of-N finding may cite counterexamples alone (`analysis_contract.py validate PACKET.json --sheet sheet.json`). |
| **Provenance completeness** | Evidence ledger fields are complete for every cited item; on a counts-only Sheet (no Evidence tab) every cited selection names a case and a block of that code whose cell holds the case's answer. |
| **Quote and attribution audit** | Mechanical quote check (`scripts/check_quotes.py`) passed with nothing missing or unverified: quotes tie to the credited participant's own speaker turn, and quoted selections match the case's cell on the Sheet. A counts-only Doc needs no Evidence row for its selections. |
| **Evidence/claim separation** | Observation, interpretation, implication, and recommendation/hypothesis are not collapsed. |
| **Contradictions** | Disconfirming and boundary evidence is visible and affects confidence where appropriate. |
| **Claim calibration** | Counts, percentages, frequency language, causality, and transferability do not exceed the evidence. |
| **Confidence** | Multidimensional ratings are consistent with the evidence and limitations. |
| **Method coherence** | The work performed matches the named method and variant. |
| **H.E.A.R.T.** | Human authority, participant grounding, privacy, responsible limitations, and AI transparency are visible. |
| **Process transparency** | Method, analysis passes, AI role, deviations, and limitations are documented. |
| **Safety/severity** | Low-frequency evidence with serious harm was not suppressed by pattern thresholds. |
| **Plan crosswalk** | When a research plan exists, every key research question, hypothesis and decision outcome has a status in the Decision audit (SKILL.md section 4); "Not answered" items say why. |
| **Counterevidence** | Every pattern or theme has its "But consider" note in the Decision audit; observations that fit no code stay visible there as single-source signals. |

## Mode-aware QA

Apply only the row for the selected mode. Mark other modes `N/A` with the reason.

### Single-Session Evidence Memo, n=1

- Claims use participant/session-specific language; no “users,” segment, or population leap.
- No themes, cross-user patterns, prevalence, percentages, saturation, or representativeness claims.
- Participant context is not promoted into a product finding without evidence.
- Cross-case support is `N/A`; transferability is `Not assessable`.
- Implications are research-only, and validation priority ranks evidence needs—not product work.
- No product prescription, roadmap owner, effort estimate, or P0/P1/P2 priority appears.

### Pilot Signals, n=2–4

- Output uses `signal`, `convergence`, `divergence`, or `hypothesis`, not generalized themes.
- Every signal reports exact participant support and the cases that contradict it.
- No percentages, saturation, population prevalence, or transferable recommendations are claimed.
- Validation questions and sample limitations accompany each signal.

### General Affinity Synthesis, n=5–10

- Each cluster is built from traceable observations across participants, not repeated excerpts from one person.
- Exact participant counts and denominators are reported; the agreed pattern rule is documented.
- Outliers and below-threshold evidence remain visible as outliers, hypotheses, or safety flags.
- Observation, pattern, insight, and implication follow a traceable ladder without skipping rungs.
- Cluster names are claims, not topics, and not truisms: a reader who sees only the name can guess the implication, and nobody could have written it before the research.
- Each cluster was boundary-tested (could this note sit in another cluster?) across at least two clustering passes.

### Thematic Analysis, usually n=10–30

- The selected variant—reflexive, codebook, or coding reliability—is explicit and coherent.
- Each theme has a central organizing concept and is more than a topic summary.
- Theme construction is traceable through familiarization, coding, generation, review, definition/naming, and write-up.
- Reflexive work uses active construction language and does not claim IRR; agreement checks appear only for compatible variants.
- Boundary cases, researcher reflexivity, and theme relationships are documented.
- Themes cut across the discussion guide instead of mirroring its questions one to one.
- The "cover the extracts" test passes: with every quote hidden, the analytic commentary still reads as an argument, not a paraphrase.
- The analytic choices stated in the method (semantic or latent, inductive or deductive) match the claims actually made.
- The count is disciplined, usually 4 to 8 themes; three solid themes beat six weak ones.

### Tagging, usually n=30+

- Every tag has a name, definition, inclusion criteria, exclusion criteria, and verified example.
- Deductive, inductive, or hybrid orientation and tag-evolution decisions are documented.
- Counts use the correct unit and denominator; excerpt frequency is not presented as participant prevalence.
- Multi-coder reliability is reported only when actually run, with sample, metric, and disagreement handling. When codes are rare, report Gwet's AC1 or raw agreement alongside kappa, because low prevalence depresses kappa even at high agreement.
- Overlap, vague/other codes, uncoded material, cold tags, and drift were checked.

## Independent review

When an independent reviewer or two-reviewer check is available inside the approved data environment, use it before delivery. Give the reviewer the approved scope, the coded Sheet packet (its Evidence tab is the evidence ledger), the draft Doc, the method, and the deidentified source. Ask for:

- quote and locator verification;
- scope and attribution errors;
- unsupported inference or overgeneralization;
- missed contradiction or later-session evidence;
- method-variant coherence;
- confidence and limitation calibration.

Do not move data to a new tool or reviewer outside the authorization boundary. If independent review is unavailable or not permitted, mark it `N/A` with the reason and set the overall gate to at most `Pass with limitation`; never claim it ran.

## Final outcome

Use a compact table:

| Check | Status | Evidence / limitation | Fix |
|---|---|---|---|
| [check] | Pass / Pass with limitation / Fail / N/A | [specific support or reason] | [change made or needed] |

Overall outcome:

- **Pass** — all applicable checks pass.
- **Pass with limitation** — no applicable check fails; one or more disclosed limitations remain but do not invalidate the bounded claims.
- **Fail** — at least one applicable check fails. Revise, remove, or stop before delivery.
- **N/A** — allowed only for an individual structurally inapplicable check, not as the overall result of an analysis run.

After fixes that change analytic meaning (claim wording, evidence basis, confidence, implication, priority, or inclusion/exclusion), re-run the checks on that unit and name the change in the hand-off to the researcher.
