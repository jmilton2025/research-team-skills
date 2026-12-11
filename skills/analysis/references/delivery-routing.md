# Analysis Delivery Routing

These are the default delivery rules for the `analysis` skill only. They do not set delivery defaults for `research-plan`, `mod-guide`, `report`, or any other skill; each skill owns its own delivery default. Requesting analysis with this skill selects the analysis delivery default below. Google Doc creation waits for final QA only; there is no approval stop. Placement is not a question: files are created private in the researcher's own My Drive unless they named a folder, and the researcher gets both links to move or share them.

## Decision matrix

| Scenario | Default completed deliverable | Google Doc creation rule | Style rule | If Google Docs is unavailable |
| --- | --- | --- | --- | --- |
| **Any researcher · real study** | One coded Google Sheet (built to `coded-sheet-blueprint.md`) plus one Instacart Green Google Doc written from it. | After final QA, create and verify the Sheet, then the Doc, private in the researcher's own My Drive (or the folder they named), and give both links. Do not ask where they should go, and do not ask for output-format or style confirmation. | Apply Instacart Green automatically. | Return the complete analysis in Markdown, preserve the Instacart Green structure as far as Markdown allows, and state that Drive placement, native Docs formatting, and link verification remain incomplete. |
| **Any researcher · skill test or mock run** | One clearly labelled coded Google Sheet plus one clearly labelled Instacart Green Google Doc, both titled `[TEST] ...` and private. | After final QA, create and verify the test Sheet and test Doc private in the researcher's own My Drive (or the folder they named), and give both links. Do not ask where they should go. | Apply Instacart Green automatically and retain the required test/provenance label. | Return the complete, correctly labelled test artifact in Markdown and state the Docs-specific limitation. Missing Docs tooling is a delivery limitation, not an analysis failure. |
| **Explicit researcher override** | Change only the requested dimension: a format-only override keeps Instacart Green; a style-only override keeps one Google Doc. If both are specified, change both. | Follow the requested format. External writes go private to the researcher's own My Drive unless they named a folder. | Use an explicitly requested style; otherwise retain Instacart Green. | Return the complete content in an available format and identify only the unavailable format-specific verification. |
| **Google Docs or GWS unavailable** | A complete Markdown artifact, not a partial preview. | Do not claim a Doc was created. Do not install or mandate a connector without separate authorization. | Preserve the selected structure and style semantics as far as Markdown allows. | Provide the artifact plus a short statement of what remains: Drive placement, native Docs formatting, and link verification. |

The default route authorizes one completed Google Sheet and one completed Google Doc after the evidence and final-QA gates pass; it does not authorize early drafts, extra copies, sharing, or writing into a shared or team folder the researcher did not name. If Google Sheets is unavailable, return the validated sheet packet JSON plus one CSV per tab and state that the Sheet was not created. Before retrying after an ambiguous creation result, check the same folder for the Doc to avoid duplicates. An explicit researcher request for a different format or style overrides the default.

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
- **Two or more participants (default):** use the Needs layout in `needs-layout.md`, rendered with `render_needs_doc.py`. Pilot signals (2 to 4) put a Validation question in each need panel and a What to validate next table in place of priorities; multi-session (5+) puts a `So <subject> needs to` line in each panel and a `Priority · Action · Owner · From · Confidence` table. The skeleton's Variants P and B below are the classic layout, used when the researcher asks for it.
- **Two to four participants, classic layout:** use Variant P (pilot signals). It uses `Signal · Support · Confidence (weakest dimension) · Validation question` and `Support · Analysis · Confidence · Validation question · Quote`. No priority codes, percentages or Recommendation lines.
- **Multiple sessions with adequate cross-participant evidence, classic layout:** use the multi-session variant. It uses `Priority · Action · Confidence basis` and `Analysis · Confidence · Recommendation · Quote`.
- **Multiple sessions without adequate evidence for prioritization:** use the n=1 evidence language or a descriptive cross-session memo, and explain the limitation. Do not manufacture priority codes to fill a template.

Participant IDs such as `Participant P01` are evidence-source identifiers. Priority codes `P0`, `P1`, and `P2` are action-ranking labels used only in a supported multi-session priority table.

## Adapter routing

After the route's QA requirements are met, use the available supported adapter:

- native Google Docs MCP; or
- `gws`/raw Google Docs API.

Neither is universally required. Follow `instacart-green-analysis-style.md` for equivalent formatting operations, adapter-specific line-spacing units, and verification. If no adapter is available, use the fallback in the matrix and report the exact limitation.

## Offline content and render contract

For a structured render or a skill regression test, serialize the approved content into a JSON packet using `../tests/fixtures/single_session_mock.json` as the n=1 example. That public fixture is fully simulated and carries both `TEST RUN` and `SIMULATED DATA`; it contains no actual participant evidence. Run the stdlib-only regression suite and validator before any external creation:

```bash
python3 skills/analysis/tests/test_analysis_contract.py
python3 skills/analysis/scripts/analysis_contract.py validate PACKET.json --structure-only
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

Worked evidence item on a counts-only Sheet (no Evidence tab). The `id` is a local label, not an Evidence ID; `source` is the group tab that holds the answer; `source_locator` is the block (`Q4`); `text_representation` and `evidence_kind` are both `selection`; `evidence_text` is the answer exactly as the case's cell holds it:

```json
{"id": "SEL-G1-P02-Q4", "task": "Q4 Did the swap work for you?", "participant_id": "G1-P02", "source": "Group 1",
 "source_locator": "Q4", "evidence_origin": "prompted", "evidence_kind": "selection", "attribution_certainty": "certain",
 "claim_status": "stated", "scope_status": "included", "text_representation": "selection", "evidence_text": "No"}
```

Set the external intake lock and pin as described in [source-integrity.md](source-integrity.md). The preceding content-only checks are not authorization to publish. Run the source-bound checks before creation and again against native read-back:

```bash
python3 -m unittest discover -s skills/analysis/tests -p 'test_*.py'
python3 skills/analysis/scripts/sheet_contract.py fill-support SHEET.json --out SHEET.json
python3 skills/analysis/scripts/sheet_contract.py validate SHEET.json
python3 skills/analysis/scripts/analysis_contract.py validate PACKET.json --sheet SHEET.json
python3 skills/analysis/scripts/build_coded_sheet.py create SHEET.json --links-out links.json
python3 skills/analysis/scripts/render_needs_doc.py create PACKET.json --sheet-packet SHEET.json --sheet-url SHEET_URL --links-out links.json
python3 skills/analysis/scripts/render_findings_doc.py create FINDINGS.md --title "[TEST] ... findings" --links-out links.json --sheet-url SHEET_URL --sheet-packet SHEET.json --findings-packet PACKET.json
```

The first Doc command is the default (Needs layout, two or more usable cases; the Doc title is the packet title). The second renders the n=1 memo or the classic layout from skeleton Markdown.

Final QA runs on the packets before anything is created. Creation and read-back are delivery steps. A native connector is an alternate transport, not an alternate source gate: validate the exact packet against the original intake before writing; re-export and validate the linked native Sheet before any Doc write.

- **Sheet:** The writer validates the packet and the size of each request before creating a file. It writes plain-text cells, frozen rows, header styling and QA colors in size-bounded batches. Large jobs can leave a partially filled **unverified** file on interruption. Retry with the same title, folder and `--links-out` path; do not share it. A link is delivered only after every cell and the title have been read back and the Sheet passes validation. If even one cell is too large for the CLI, use a native Sheets connector for that packet. `export` and `verify` return a nonzero exit code when validation fails.
- **Findings packet:** until the Sheet exists, its link is `{"label": "Coded Sheet", "url": "[Coded Sheet]"}`; after `build_coded_sheet.py create` reads the Sheet back, put the verified URL there and re-run `validate --sheet`.
- **Findings Doc:** Start the visible `**Links** —` line with `[Coded Sheet]` and pass the verified Sheet URL from the links file as `--sheet-url`. Supply other confirmed links as `[Research plan](https://example.org/plan)`; leave a link you truly cannot supply as an explicit `[Unavailable ...]` marker (a bare skeleton label such as `[Research plan]` stops creation). The writer imports the approved Markdown into the chosen folder (your own My Drive unless you named one) and verifies paragraph order, every table cell, section bands and link destinations.
- **Safe retries:** Use one links file per project/run. The writer records its Drive file ID in the `.recovery.json` sibling, then checks the ID, folder, title, type and skill marker before resuming. It refuses an unrelated file, a renamed or moved file, or a file it cannot access. A Drive `404` can mean lost access, so it does **not** discard the receipt. Restore access, confirm removal with the owner, or choose a new title. Only a confirmed trashed file is automatically set aside.
- **Once verified, read only:** The verified receipt is saved before the link. If link delivery fails, rerunning verifies the existing content without rewriting it. Earlier deliveries whose link was saved first are also read-only. If the file has changed, publish a new version under a new title. Title/folder locks serialize local writers, and the receipt and links files are atomically replaced under lock. An incomplete Drive listing stops creation. Do not publish either local file or raw source data to GitHub.

Use `--backend docs_api` for `gws` or raw Google Docs API rendering. The manifest records the adapter-specific spacing and tab ID; it does not call a network service, authorize delivery, or replace evidence QA. A local `TEST RUN` may truthfully use an empty `links` list with a `links_note` instead of fabricated URLs.
