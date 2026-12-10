# Coded sheet blueprint

Step 1 of every `/analysis` run is a coded Google Sheet built to this blueprint. The findings Doc is written from the Sheet, never the other way round. This file defines structure and rules only. It holds no participant data and no study-specific codes.

The machine check for these rules is `scripts/sheet_contract.py` (also reachable as `analysis_contract.py sheet`). Header text below is exact: the check compares it character for character.

## Tabs

| Tab (role) | When | One row is |
|---|---|---|
| **Start here** (`start_here`) | always | one rule or fact: label + text |
| **Group tab(s)** (`group`) | always; one tab per participant group, audience or source export. Name it for the study (e.g. `Sessions`, `Group 1`, `Parents`) | one participant record |
| **Question map** (`question_map`) | always | one question, task or entry block |
| **Case Coding** (`case_coding`) | always | one completed non-pilot case |
| **Codebook** (`codebook`) | always | one code |
| **Decision audit** (`decision_audit`) | always | one decision objective |
| **Cohort why** (`cohort_why`) | only when participants were recruited into groups by a past behavior | one cohort question or finding |
| **Evidence** (`evidence`) | always for usability, interview, concept test and diary check-in; for unmoderated exports, whenever the Doc quotes anyone (off only when the Doc reports selections and counts alone) | one quote or observed behavior |

A tab that would be empty is left out, never created blank. Tab order is the order above.

## Columns

### Start here

Header: `Label | Text`. Frozen row 1. Required labels, in this order:

| Label | What the text says |
|---|---|
| Study | One line: study name, lens, n, dates |
| Status | Required on test runs: `TEST RUN`, plus `SIMULATED DATA` when input is fictional |
| Record grain | What one group-tab row is, and how a case key is made |
| How to use | Read across a row for one case; read down a column to check coverage |
| Question cells | One block per column; what the cell prefixes mean |
| Missingness | The five markers below, and that they are never merged |
| Restricted fields | Which columns were not copied (names, emails, payment, device IDs) and why |
| Separation | Which evidence lanes this lens has, and that they are not interchangeable |
| Analysis eligibility | What OK, REVIEW and EXCLUDE mean for this study |
| Coding | Who coded, when, codebook version, how many cases |
| `<group tab> source` | One row per group tab: source file, record count, export or session dates |
| Last updated | Date and what changed |

Optional labels after these: Data flags, Routing markers, Progress, Exclusion reasons, Cohort fit.

### Group tab

Frozen row 1 and columns A-B. Header, in order:

`Case key | Source data row | Study disposition | Cohort check | Guide or platform version | Start | Completed | <one column per block> | QA flag | QA reason`

- **Case key:** short, unique across the whole Sheet, no spaces, never a name or a platform tester ID. Use the deidentifier's `P01`, `P02` ... for a single group, or group prefix + participant code, e.g. `G1-P01`, when there are several groups.
- **Source data row:** the 1-based record number in the source file after its header, or the session file name for moderated sessions. A file name is one record wherever it appears, so the same session never sits on two group tabs; a bare row number is a record within its tab's export.
- **Block columns:** header `<block ID> · <prompt or task text>`, where the block ID is a letter plus a number (`Q3`, `T2`, `D5`), with an optional letter suffix to split one block into parts (`D1a`, `Q3b`). One question, task or diary entry per column. Export columns that are not questions use `M` IDs (`M1 · Device`, `M2 · Duration (s)`, lane `Session metadata`); a contact or payment column keeps its question ID, or gets an `R` ID (`R1 · Compensation email`), and holds only `[Restricted; not copied]`.
- **Study disposition:** `Completed non-pilot` | `Unfinished non-pilot` | `Internal pilot • complete` | `Internal pilot • unfinished`.
- **Cohort check:** whether the person's own answers fit the group they were recruited into, e.g. `Self-report fits: Q4 two or more orders`, `MISMATCH: Q4 none`, `No cohort criteria`.
- **QA flag:** `OK` | `REVIEW` (yellow) | `EXCLUDE` (red). Data quality only, never an opinion about the finding. QA reason says why.
- **Cells are never blank.** A cell holds the participant's answer or one of these exact markers:

| Marker | Meaning |
|---|---|
| `[Not applicable on this route]` | the routing or branch skipped the block |
| `[Not asked]` | the moderator skipped the block or ran out of time: the session went on past it and the source has no trace of it |
| `[No response]` | asked, nothing captured |
| `[Not reached or unknown]` | the session ended before the block, or a marked transcript gap or unknown exposure covers it; never use it for a block the session clearly passed |
| `[Restricted; not copied]` | present in the source but not copied (names, emails, payment, device IDs) |

An explicit "no" from the participant is an answer, not a marker.

Cell prefixes keep evidence lanes apart: `Selected / typed response: ...`, `Voice transcript: ...`, `Said: ...`, `Observed: ...`, `Outcome: ...`. Lenses set which prefixes apply.

### Question map

Header: `Group | Block | Sheet question / task | Evidence lane | Source location | Notes`

One row per block column in every group tab. `Group` is the group tab name, `Block` is the block ID, `Sheet question / task` is the exact column header, `Evidence lane` comes from the lens list in `lenses.md`, `Source location` is the CSV column or guide section.

### Case Coding

Frozen row 1 and column A. Header:

`Case key | Group | Source data row | Eligibility status | <summary columns, including Evidence locator> | <one column per code, ALL_CAPS> | QA flag | QA reason`

- One row per case whose Study disposition is `Completed non-pilot`. Pilots and unfinished sessions stay on the group tab only.
- Summary columns are short plain-language fields the lens asks for (for example what was recalled, task outcome, contradiction or competing explanation, future intention). `Contradiction / competing explanation` and `Evidence locator` are required: the locator names the block IDs (`Q4`) or Evidence IDs behind the row. Without an Evidence tab, every `Yes` needs a locator block whose cell holds that case's answer (a missingness marker is not an answer).
- Code cells hold one of: `Yes` | `Not supported by usable answer` | `Not coded for this group` | `Out of scope / no usable branch`. A code whose question offers fixed choices may use those choices instead, declared in the Codebook (see below).
- A code with no single eliciting block (a topic participants raise on their own) has every usable case in its base, unless the session ended before the part of the guide where the topic could come up; name those blocks in Evidence and prompting.
- When the block that would elicit a code was `[Not asked]`, `[No response]` or `[Not reached or unknown]` for that case, the code is `Out of scope / no usable branch`, so the case leaves that code's base. Asked and answered without support is `Not supported by usable answer`.
- A reply to a leading question supports a code only when the participant adds substance beyond the moderator's words; note "asked leadingly" in the Question map Notes for that block.
- A prompted answer that the same participant's observed or captured behavior contradicts is not usable support: code `Not supported by usable answer` and record the conflict in the contradiction column.
- `Yes` only when the usable answer supports the code, and only with evidence: on an Evidence row for that case and code when the Evidence tab exists, otherwise in the Evidence locator.

### Codebook

Header: `Code | Operational definition | Include / exclude | Evidence and prompting | Decision objective | <one "<group tab> support and base" column per group tab> | Action / interpretation`

- One row per code column in Case Coding, and no extra rows.
- Each code names one mechanism. When cases reach the same surface outcome for different reasons, split the code so each count means one thing.
- **Base** = cases in that group whose QA flag is not EXCLUDE and whose value is not `Not coded for this group` or `Out of scope / no usable branch`.
- **Support cell** for a Yes-code: `n of N`, where n counts `Yes` and N is the base, optionally followed by a short note. Use `n/a` when the base is 0.
- **Choice codes:** end the Include / exclude text with `Values: choice A | choice B | choice C`. Their support cell starts `base N`, for example `base 6: Less effort 3, About the same 2, More effort 1`.
- **Evidence and prompting** says whether the code rests on spontaneous, prompted or observed evidence, and names the blocks that elicit it (`Blocks: Q4, T1`). Blocks are required when the Sheet has no Evidence tab: every `Yes` must then point at one of its code's blocks holding that case's answer.

### Decision audit

Header: `Objective | What evidence says | Counterexample or missing data | Confidence / severity | Next validation`

One row per research objective or decision the study serves. No blank cells. Confidence / severity names the weakest of the six confidence dimensions in `SKILL.md`, in one short line. Use Counterexample or missing data to say what is **not claimed**: name each singleton code or one-person observation the Doc leaves out (for example `Not claimed: ONE_OFF_CODE, 1 of 5`), so what is left out is as visible as what is reported. The same column is the "But consider" note for each pattern (the contradicting cases, where it does not hold, who it does not cover), and observations that fit no code stay there as single-source signals.

### Cohort why

Header: `Cohort / source | Question / finding | Result | Applicable base | Type | Source locator | Evidence / interpretation | Limit / counterexample | Supporting case keys | Applicable case keys`

- Leads with the reason behind each group's defining behavior: one row per group for its top reason, then supporting rows.
- A row whose Result is `n of N` must name a group tab in Cohort / source, and may list only eligible cases of that group, each once.
- When Result is `n of N`, n equals the number of Supporting case keys and N equals the number of Applicable case keys. Supporting keys are a subset of Applicable keys.
- When no reason reaches a majority, Result says `Not established` with the top named reason and its count.

### Evidence

Header: `Evidence ID | Case key | Source | Locator | Evidence text | Origin | Attribution | Claim status | Representation | Code or theme | Love / Pain | Where it is used | Source check`

- Evidence ID: `E01`, `E02`, ... unique. The same item can back several codes; list them all in Code or theme. A counterexample is tagged `counter:CODE`; it never backs a `Yes`. A word counts as a code reference only when it is a Codebook code or contains an underscore, so notes such as `contradicts E34` are safe.
- Origin: `observed` | `spontaneous` | `prompted` | `annotation`. Attribution: `certain` | `probable` | `uncertain`. Claim status: `stated` | `inferred`. Representation: `verbatim` | `normalized_verbatim` | `paraphrase` | `observed_description`.
- `n/a`, a blank or a missingness marker is never evidence. Evidence text in quotation marks means verbatim participant speech. A moderator, observer or platform note is never participant speech: copy it exactly as the source writes it, without quotation marks, with Origin `annotation` (or `observed` for an observation line) and Representation `observed_description`.
- Love / Pain: `Love` | `Pain` | `n/a`. Where it is used: finding number in the Doc, or `n/a`. Source check: how the text was verified against the source.

## Rules the check enforces

1. Required tabs present, headers exact and in order, no empty tabs; Cohort why present only when groups were recruited by past behavior.
2. Case keys unique and pattern-safe; no emails or phone numbers anywhere in the Sheet.
3. Study disposition, QA flag, markers, Evidence vocabularies and Evidence lanes come from their lists.
4. Case Coding holds exactly the completed non-pilot cases, with no unknown case keys.
5. Every code column has exactly one Codebook row and every Codebook row has a column.
6. Code cells use the standard values or the code's declared choices; every `Yes` has evidence.
7. Every Codebook support cell matches the Case Coding count and base.
8. Cohort why counts match their case-key lists.
9. Every block column has a Question map row; Start here has a source row per group tab and, on test runs, a Status row.

Operational validation also checks [the pinned deidentified intake](source-integrity.md): complete case/block coverage, exact cell content and missingness, and each Evidence locator. Only explicit `--structure-only` draft lint omits that comparison. Speaker/quote QA is additional: `scripts/check_quotes.py` confirms that every verbatim Evidence row and every quotation in the Doc appears word for word inside one speaker turn (or one CSV cell) that belongs to the credited case, not a moderator, note or observation line and not another participant. A Doc quotation must cite a verbatim row. A quote it cannot tie to a speaker (no speaker labels, a name it cannot map to a case key, text across turns) comes back as `unverified`: confirm it by hand and fix the source labels or locator, or reword it without quotation marks. The reviewers confirm the rest during evidence QA.
