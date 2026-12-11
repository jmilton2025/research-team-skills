# Source-bound preflight

The researcher’s approved, deidentified input is the authority. The Sheet, codebook, findings, reviewer assertions and a previous `ok` receipt are **not** sources. Keep intake files, hashes, packets and locators private in the approved environment; never upload the lock or the reidentification key. No new approval stop is implied.

1. At intake, after the privacy/scope check and **before coding**, retain the deidentifier’s `stripped_sha256` with the authorized input and version. For an already deidentified source, capture its SHA-256 at authorized intake. Keep that receipt outside the packet producer’s control. A digest proves byte identity, not permission or deidentification. Do not hash a candidate or reconstructed Sheet to establish provenance.
2. Map the authorized guide to the scoped deidentified file(s) in a local scope JSON. Map **every** source record, including excluded participants and empty blocks. Use one group per source export, an optional `case_prefix` (e.g. `G1-`) when the same local IDs recur, and explicit `excluded_columns` for non-block fields. Example (substitute the actual intake digest):

   ```json
   {"groups":{"Check-ins":{"file":"stripped.csv","sha256":"<64 lowercase hex from intake>","blocks":{"D1":"First entry","D2":"Second entry","Q1":"Check-in"},"excluded_columns":["Guide version"]}}}
   ```

3. Freeze the mapping **once**, from an authorized scope, not from a proposed packet. Relative input paths are resolved relative to the scope JSON. The lock is create-only, mode 0600. Each invocation parses and hashes the same source bytes; a changed file or mapping blocks the run. Preserve the emitted pin in the separately controlled intake record and pass it to the validation/writer environment:

   ```sh
   python3 scripts/source_contract.py freeze scope.json --out intake.lock
   export ANALYSIS_SOURCE_LOCK=/private/study/intake.lock
   export ANALYSIS_SOURCE_PIN='<original pin retained at intake>'
   python3 scripts/sheet_contract.py validate sheet.json
   python3 scripts/analysis_contract.py validate findings.json --sheet sheet.json
   ```

   Do not recalculate the pin on a retry. If authorized inputs change, record the new intake/version and repeat coding and QA. If the authorized source or its original pin is unavailable, stop at draft lint (`--structure-only`, `source_verified: false`). Neither lint, `fill-support`, a preview manifest nor a quote audit authorizes delivery.

## What is compared

- **Wide CSV/TSV:** unique `Case key,Source row` headers followed by uniquely named fields. A row is identified by the deidentifier’s stable `Source row`, not the current physical line number. All in-scope cases and block IDs must match. A blank/whitespace field maps to `[No response]`; a typed marker or explicit “No” must stay distinct. For known routing/gaps, pin `blank_markers` such as `{"7":{"D2":"[Not asked]"}}`; it applies only to a genuinely empty source cell, never to a nonempty one. Map a dropped restricted block to `[Restricted; not copied]`, not to an identifier column. Ragged records, duplicate rows/columns and ambiguous mappings fail.
- **Long diary/check-in CSV:** add `"block_column":"Slot"` when each row carries one scheduled block ID. The mapping can reuse a response column (`"blocks":{"D1":"Entry","D2":"Entry"}`). First source record is the group row’s locator; each Evidence item uses the actual entry record. An absent scheduled entry is a missing response, never an invented outcome. Duplicate case/block entries need disambiguation at intake.
- **Moderated / other text:** use a reviewed **deidentified** text snapshot with stable lines (including a transcription for recordings). Group spec: `{"sessions":[{"file":"session-P01.txt","sha256":"<intake digest>","case":"P01","blocks":{"T1":[2,3],"Q1":[7,7],"Q2":"[Not asked]"}}]}`. Bounds are inclusive, one-based, non-overlapping; audited gaps use explicit markers. Preserve source wording (speaker labels included) in group cells. Keep interpretation and paraphrases in coding/analysis columns rather than presenting them as literal evidence. Do not backfill a source from an existing summary. Unsupported input grains need a traceable intake mapping, not a bypass.
- **Evidence:** `Source` is the scoped file’s basename; `Locator` is exactly `record 7 · Second entry`, `line 7` or `lines 2-3`. An evidence excerpt must occur in **that case and that nonempty, in-scope cell or passage**, not anywhere in the file. Group cells must preserve the full mapped source content; standard lane prefixes and a trailing `(E01)` tied to the same cell are allowed. For a combined `Outcome: Completed; Observed: …` cell, also pin an independently established classification, e.g. `"outcome_labels":{"7":{"T1":"Completed"}}`. Without one, keep the classification in Case Coding and the source observation in the group cell. The mechanical check does not decide whether a code, an outcome classification, an attributed speaker or an interpretation is sound. Continue the quote/speaker and methodological QA.
- **Writes/read-back:** `build_coded_sheet.py create`, including retries, runs the source gate before contacting Drive. `verify` and `export` recheck the returned cells. The Doc writer also checks the findings, quotes and exact linked native Sheet against the pinned source before creation/resumption. If using an alternate connector, run these same local source gates against the exact proposed payload and native read-back; if that cannot be done, do not write or declare readiness.
