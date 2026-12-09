# Analysis Delivery Routing

These are the default delivery rules for the `analysis` skill only. They do not set delivery defaults for `research-plan`, `mod-guide`, `report`, or any other skill; each skill owns its own delivery default. Requesting analysis with this skill selects the analysis delivery default below. Google Doc creation still waits for analytic approval, final QA, and a confirmed destination.

## Decision matrix

| Scenario | Default completed deliverable | Google Doc creation rule | Style rule | If Google Docs is unavailable |
| --- | --- | --- | --- | --- |
| **Any researcher · real study** | One coded Google Sheet (built to `coded-sheet-blueprint.md`) plus one Instacart Green Google Doc written from it. | After analysis approval and final QA, create and verify the Sheet, then the Doc, in the confirmed project folder. If the destination is unknown or ambiguous, ask once for it and wait. Do not ask for output-format or style confirmation. | Apply Instacart Green automatically. | Return the complete analysis in Markdown, preserve the Instacart Green structure as far as Markdown allows, and state that Drive placement, native Docs formatting, and link verification remain incomplete. |
| **Any researcher · skill test or mock run** | One clearly labelled coded Google Sheet plus one clearly labelled Instacart Green Google Doc, both titled `[TEST] ...` and private. | After analysis approval and final QA, create and verify the test Sheet and test Doc only in a confirmed test/project folder. If the destination is unknown or ambiguous, ask once for it and wait; do not choose a Drive location. | Apply Instacart Green automatically and retain the required test/provenance label. | Return the complete, correctly labelled test artifact in Markdown and state the Docs-specific limitation. Missing Docs tooling is a delivery limitation, not an analysis failure. |
| **Explicit researcher override** | Change only the requested dimension: a format-only override keeps Instacart Green; a style-only override keeps one Google Doc. If both are specified, change both. | Follow the requested format. For any external write, ask once for a destination that is unknown or ambiguous, then wait. | Use an explicitly requested style; otherwise retain Instacart Green. | Return the complete content in an available format and identify only the unavailable format-specific verification. |
| **Google Docs or GWS unavailable** | A complete Markdown artifact, not a partial preview. | Do not claim a Doc was created. Do not install or mandate a connector without separate authorization. | Preserve the selected structure and style semantics as far as Markdown allows. | Provide the artifact plus a short statement of what remains: Drive placement, native Docs formatting, and link verification. |

The default route authorizes one completed Google Sheet and one completed Google Doc after the analysis and final-QA gates pass; it does not authorize early drafts, extra copies, sharing, or writing to an inferred destination. If Google Sheets is unavailable, return the validated sheet packet JSON plus one CSV per tab and state that the Sheet was not created. Before retrying after an ambiguous creation result, check the confirmed folder for the Doc to avoid duplicates. An explicit researcher request for a different format or style overrides the default.

## Status labels are distinct

Place applicable labels above the masthead and repeat their meaning in the footer or Method note. Do not use one as a synonym for another.

| Label | Use when | Do not imply |
| --- | --- | --- |
| **TEST RUN** | The artifact's primary purpose is to evaluate the skill, workflow, prompts, or renderer. | It does not mean the input is synthetic. If authorized real input was used, say so in Method without presenting the test as a completed real-study deliverable. |
| **SIMULATED DATA** | Participant data, quotes, sessions, or results were generated or fictional. | It is not real participant evidence and must not support product or organizational decisions. |
| **DRAFT REAL STUDY** | The artifact analyzes authorized real-study data but is still under researcher review and has not been approved as final. | It is not a skill test and it is not simulated. Remove or replace the label only when the study's approval process supports doing so. |

Labels may be combined only when both facts are independently true. The clearest valid combination is `TEST RUN` + `SIMULATED DATA`. Avoid combining `TEST RUN` with `DRAFT REAL STUDY`; choose the artifact's primary purpose and state input provenance explicitly in Method.

## Output structure routing

- **One participant/session:** use the single-session/n=1 variant in `instacart-green-analysis-skeleton.md`. It keeps participant context separate from findings and uses `Validation priority · Research question / next step · Rationale · Evidence status` plus `Analysis · Confidence · Next research step · Quote`. Validation priority ranks the need for more evidence, never product work. It never uses P0/P1/P2 or Recommendation language.
- **Two to four participants:** use Variant P (pilot signals). It uses `Signal · Support · Confidence (weakest dimension) · Validation question` and `Support · Analysis · Confidence · Validation question · Quote`. No priority codes, percentages or Recommendation lines.
- **Multiple sessions with adequate cross-participant evidence:** use the multi-session variant. It uses `Priority · Action · Confidence basis` and `Analysis · Confidence · Recommendation · Quote`.
- **Multiple sessions without adequate evidence for prioritization:** use the n=1 evidence language or a descriptive cross-session memo, and explain the limitation. Do not manufacture priority codes to fill a template.

Participant IDs such as `Participant P01` are evidence-source identifiers. Priority codes `P0`, `P1`, and `P2` are action-ranking labels used only in a supported multi-session priority table.

## Adapter routing

After the route's approval, QA, and destination requirements are met, use the available supported adapter:

- native Google Docs MCP; or
- `gws`/raw Google Docs API.

Neither is universally required. Follow `instacart-green-analysis-style.md` for equivalent formatting operations, adapter-specific line-spacing units, and verification. If no adapter is available, use the fallback in the matrix and report the exact limitation.

## Offline content and render contract

For a structured render or a skill regression test, serialize the approved content into a JSON packet using `../tests/fixtures/single_session_mock.json` as the n=1 example. That public fixture is fully simulated and carries both `TEST RUN` and `SIMULATED DATA`; it contains no actual participant evidence. Run the stdlib-only regression suite and validator before any external creation:

```bash
python3 skills/analysis/tests/test_analysis_contract.py
python3 skills/analysis/scripts/analysis_contract.py validate PACKET.json
python3 skills/analysis/scripts/analysis_contract.py manifest PACKET.json --backend custom_mcp --tab-id t.0
```

Findings packet values the validator expects, beyond the fixture:

| Field | Values |
| --- | --- |
| `mode` | `single_session` (n=1), `pilot_signals` (n=2–4), `multi_session` (n=5+) |
| finding `label` | starts `Finding` + em dash + space; pilot packets may use `Signal` + em dash + space |
| pilot finding `support` | `n of N participants`, N no larger than `method.participant_ids` |
| `evidence_kind` | free text naming the evidence type, e.g. `self_report`, `observed_behavior`, `annotation` |
| confidence `rating` | `high`, `medium`, `low`; `N/A` for cross-case support at n=1; `not_assessable` for transferability at n=1 (pilot: `low` or `not_assessable`) |
| `next_research_step.kind` | `validation_hypothesis` for single-session and pilot packets |
| `method.group_usable_n` | optional: the Sheet's usable Case Coding rows are the source of truth; if given, e.g. `{"Group 1": 4, "Group 2": 5}`, it must match them |
| finding `choice` | for a choice code: the declared choice whose count is the support's n (`choice: "Easier"` with `base 2: Easier 1, Same 1` gives `1 of 2 participants`) |
| evidence on a counts-only Sheet | no Evidence IDs: `participant_id` is the case key, `source_locator` names a block of the finding's code, `evidence_text` is text from that cell |
| `priority_actions[].rests_on` | the groups an action's support comes from; each must have 5+ usable cases |

Check the coded Sheet the same way before it is created, and again after reading it back:

```bash
python3 -m unittest discover -s skills/analysis/tests -p 'test_*.py'
python3 skills/analysis/scripts/sheet_contract.py fill-support SHEET.json --out SHEET.json
python3 skills/analysis/scripts/sheet_contract.py validate SHEET.json
python3 skills/analysis/scripts/analysis_contract.py validate PACKET.json --sheet SHEET.json
python3 skills/analysis/scripts/build_coded_sheet.py create SHEET.json --folder FOLDER_ID --links-out links.json
python3 skills/analysis/scripts/render_findings_doc.py create FINDINGS.md --title "[TEST] ... findings" --folder FOLDER_ID --links-out links.json --sheet-url SHEET_URL
```

Final QA runs on these packets before anything is created. Creation and read-back are delivery steps. `build_coded_sheet.py` uses `gws` (run it outside the sandbox): it refuses an invalid packet, creates the Sheet inside the confirmed folder, fills it in one atomic batch (plain-text cells, frozen rows, header styling, QA-flag row colors), reads every cell and the title back and re-runs the check. `render_findings_doc.py` needs `--sheet-url` and Markdown whose Links line carries `[Coded Sheet]`; it imports the Doc into the same folder, applies the section bands and compares the returned Doc with the approved Markdown block by block (every paragraph in order, every table row and cell), plus the bands and the Sheet URL on every Coded Sheet label. Both scripts change only files they created. Each new file gets a receipt in the `.recovery.json` sibling of `--links-out` before anything is written into it; a retry looks the receipt's file up by its ID, resumes it only if it still has its title, folder, type and the skill's Drive marker, refuses it if it was renamed, moved or unmarked, and sets it aside if it was deleted. Any other same-title file is refused untouched. A file already delivered is never rewritten: a retry only re-reads it and, if it still matches, writes the missing link; if it no longer matches, publish under a new title. One lock per title and folder (in `~/.cache/coded-output-locks`, shared by every run on the Mac) is held from the folder search through read-back and receipts; receipts and links are written under a file lock, atomically, link first. They stop when a Drive search is incomplete, print no file IDs or links (IDs they were given are redacted at any length), and keep IDs only in `--links-out` (verified) or its `.recovery.json` sibling (not verified). SHEET_URL comes from that links file. `build_coded_sheet.py export` and `verify` exit nonzero when the Sheet fails the sheet check. Neither is mandatory when a Sheets or Docs connector is available.

Use `--backend docs_api` for `gws` or raw Google Docs API rendering. The manifest records the adapter-specific spacing and tab ID; it does not call a network service, authorize delivery, or replace evidence QA. A local `TEST RUN` may truthfully use an empty `links` list with a `links_note` instead of fabricated URLs.
