# Needs layout

The default findings Doc for two or more usable cases (chosen by the research lead on 2026-12-11 from three trial layouts). It is modelled on the team's own analysis decks: a "Consumers want to / So Instacart needs to / What's working / Pain points" panel, a numbered contents list, and How Might We questions to close. The coded Sheet stays the source of every count and quote; this file only sets how the findings packet is laid out.

## When to use it

| Mode | Findings Doc |
|---|---|
| `single_session` (n=1) | Variant A memo in [instacart-green-analysis-skeleton.md](instacart-green-analysis-skeleton.md), rendered with `render_findings_doc.py` (unchanged) |
| `pilot_signals` (n=2-4) | Needs layout with the pilot rules below |
| `multi_session` (n=5+) | Needs layout |
| The researcher asks for the classic layout | Variant P or B of the skeleton, rendered with `render_findings_doc.py` |

## Sections, in order

| # | Section | What it holds |
|---|---|---|
| Top | Masthead, RACI, Study snapshot | The breadcrumb, title and byline; a RACI table (Responsible, Accountable, Consulted, Informed); then the Study snapshot: Background, Objective, Key research questions and What we tested, one short line each (the questions as a numbered list). Readers see what was studied, why and how before any finding |
| 01 | Summary | A box with the headline read (`summary`) and an optional `fix_first` line |
| 02 | The lens lead (its `title` is yours, e.g. "What each tester tried") | The lead `lenses.md` asks for, as a table. Columns listed in `status_columns` are colored by how each cell starts: ✓ / Yes (green), ⚠ / Partly (orange), ✗ / No (red) |
| 03 | N shopper needs | One panel per need. Left, a subtle light green panel with dark green text: "Shoppers want to:" and the `want`. Right: "So <subject> needs to:" (`needs_to`) or, for pilot signals, "Validation question:"; then **What's working** (each finding's title, support, analysis and Evidence IDs) and **Where participants hit friction** (each finding's title, support, analysis and its verbatim quote with the Participant and Evidence ID). A source line with the Coded Sheet link and Evidence IDs closes each panel |
| 04 | What to do first (multi-session) or What to validate next (pilot) | Multi: `Priority · Action · Owner · From · Confidence` from `priority_actions` (P0 red, P1 orange, P2 ochre, Guardrail dark green). Pilot: `Signal · Support · Validation question` from each friction finding's `next_research_step` |
| 05 | Other findings | Every finding no need uses, one line each with support and Evidence IDs; left out when there are none. An optional "Who took part" profile table follows |
| 06 | How might we | Analyst-written questions, labelled as such; not participant evidence |
| 07 | Method, links and limits | `method_note`, the Coded Sheet link first, then the other packet links, then the limitations |

The test-run banner (status labels, the canonical warning and an optional `provenance_line`) sits above the masthead (`masthead`, `title`, an optional `question`, `byline`).

Take the RACI and the snapshot from the research plan: copy the RACI names and teams exactly as the plan gives them, and never guess a name (write `Not named in the research plan` for a role it leaves out). Background and Objective are one line each from the plan's Background and Objectives; the research questions are the plan's key research questions; What we tested is one sentence on the method, sample and tasks as they actually ran. With no plan, take them from the request and the guide, and say so in `method_note`.

## Packet fields

Add these to the findings packet, next to `findings`:

```json
"layout": "needs",
"needs_report": {
  "subject": "the strip",
  "masthead": "Research  |  <Study> · Analysis synthesis  |  Q4 2026",
  "title": "<Study title>",
  "question": "<one-line question>",
  "byline": "<Researcher>  ·  <Month Year>  ·  <n> participants  ·  <method>",
  "provenance_line": "optional: one plain line on simulated or test input",
  "raci": {"responsible": "<name (team)>", "accountable": "<names (team)>", "consulted": "<names (team)>", "informed": "<team>"},
  "snapshot": {
    "background": "<one line: what the product or feature is and why it matters now>",
    "objective": "<one line: the decision this study serves>",
    "research_questions": ["<key research question 1>?", "<question 2>?"],
    "test": "<one sentence: method, sample and tasks as run>"
  },
  "summary": "<the headline read, no counts>",
  "fix_first": "optional, multi-session only",
  "lens_lead": {"title": "What each tester tried", "header": ["Tester", "..."], "rows": [["P01", "..."]], "status_columns": [2, 3]},
  "needs": [{"want": "<the need in the participant's terms>", "needs_to": "<capability>", "working": ["F6"], "friction": ["F1", "F2"]}],
  "hmw": ["How might we ...?"],
  "profiles_title": "Who took part",
  "profiles": {"P01": "<short, non-identifying description>"},
  "method_note": "<method, verification counts copied from the scripts, AI role>",
  "provenance_footer": "optional italic last line"
}
```

Multi-session `priority_actions` may add `owner` and `from` (the need it comes from). Pilot needs use `validation_question` instead of `needs_to`.

## Rules

Checked by `analysis_contract.py validate` (with or without `--sheet`):

- `needs` lists 1 to 6 needs; each references at least one finding in `working` or `friction`; a finding sits in at most one need, and unknown IDs are refused.
- Counts live only in findings, where `--sheet` checks them. `goal`, `summary`, `fix_first`, `question`, `want`, `needs_to` and `validation_question` may not hold an `n of N participants` count.
- Pilot signals use `validation_question`, never `needs_to`, and get no priority table; the pilot language rules apply to every authored line.
- Multi-session packets need `priority_actions` for the What to do first table.
- n=1 packets cannot use this layout.
- `hmw` items start with "How might we"; `profiles` keys must be in `method.participant_ids`.
- `raci` names all four roles. `snapshot` has `background`, `objective` and `test` (45 words at most each, no counts) and 1 to 5 `research_questions`, each ending with a question mark.

Writing rules the checks cannot see:

- A `want` is the participant's need in their terms ("Trust the changed recipe before I cook it"), not a feature request. `needs_to` is a capability, not a ticket.
- Put a finding under friction when the need was not met, under working when it was. Contradicting cases stay in the finding's analysis.
- A test run's summary states what stood out; it never makes the go / revise / rethink call its own guardrail forbids.
- The How Might We questions are yours; label them as analyst-written, never as participant evidence.

## Commands

```bash
python3 scripts/render_needs_doc.py html FINDINGS.json --out preview.html --sheet-url SHEET_URL
python3 scripts/render_needs_doc.py text FINDINGS.json --out report.md --sheet-url SHEET_URL
python3 scripts/check_quotes.py --sheet SHEET.json --doc report.md SOURCE_FILE ...
python3 scripts/render_needs_doc.py create FINDINGS.json --sheet-packet SHEET.json --sheet-url SHEET_URL --links-out links.json
python3 scripts/render_needs_doc.py widen DOC_ID [--tab TAB_ID]
```

**Width.** Drive's HTML import fixes every table at a portrait width (468 pt), which leaves wide empty sides, most of all in a pageless Doc. `create` therefore sets a landscape page with 54 pt side margins and stretches every table to the 684 pt content width the team's research plans use, keeping column proportions, and the read-back checks it. When the researcher pastes the report into a study Doc as a new tab, run `widen` with that tab's ID: it changes only that tab.

`create` runs the same publication preflight, lock and recovery record as `render_findings_doc.py`, imports the Doc private to the researcher's My Drive (or the folder they name), then reads it back and checks every expected line in order, the test label on test runs and the Sheet link on every "Coded Sheet" label. Write the Markdown or HTML from a script, not a chat editing tool: some editing hooks rewrite em dashes.
