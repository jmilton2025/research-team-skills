# Moderation-guide release tests

These offline tests protect the cross-file `/mod-guide` contract, the team-template
Google Doc delivery path (`scripts/script_doc_layout.py` plus the page checks in
`scripts/guide_delivery.py`), and the legacy **Option 4 — Leadership** formatter kept
for older guides. They use only the Python standard library and make no Google API
calls.

## Run the release gate

From the repository root, run every test file:

```bash
python3 skills/mod-guide/tests/validate_contract.py
python3 skills/mod-guide/tests/test_native_pages.py
python3 skills/mod-guide/tests/test_doc_handoff.py
python3 skills/mod-guide/tests/test_check_connections.py
python3 skills/mod-guide/tests/test_option4_guide_layout.py
```

`python3 -m unittest discover -s skills/mod-guide/tests -p "test_*.py"` runs the four
`test_*.py` files at once; run `validate_contract.py` too.

- `test_native_pages.py`: the guide page checks. A blank page or a heading cut off from
  its content fails, and a guide spec must use the moderator template.
- `test_doc_handoff.py`: the `/mod-guide` and `/usertesting-script` hand-off returns the
  verified Doc link, never a folder, and keeps the reader and programming copies distinct.
- `test_check_connections.py`: the Gohan + gws connection banner.
- `test_option4_guide_layout.py`: the legacy Option 4 formatter. Its repository-path test
  skips itself when the skill isn't inside a git repository (a plugin install).

## What each gate protects

### `validate_contract.py`

The deterministic cross-file gate verifies:

- valid skill metadata and the required formatter, template, style, and safety
  assets;
- the team template is the single documented default, Option 4 is labeled legacy,
  and plain native Docs is only a disclosed fallback;
- the formatter resolves its contract package-relatively and contains no
  user-specific absolute path;
- the source-and-delivery safety reference is wired into the skill and contains
  authorization, minimization, consent, ACL, capability, idempotency,
  revision-reconciliation, and partial-artifact gates;
- both current OUTPUT TEMPLATE fences parse to the canonical `# Moderation Guide`
  plus `## Study Title` schema;
- interview and prototype templates retain their format-correct Objectives section,
  use a neutral incident gate before incident-specific follow-ups, and contain no
  unsafe `internal research only`, unconditional `Recording armed`, or Participant
  Grid defaults;
- the interview template keeps only Parameter and Consent tables, while the
  prototype template keeps only Parameter and `Phase | Time` tables;
- participant-grid/log content stays outside the broadly shared guide; and
- the machine-readable visual contract describes the current template shapes
  and the wide-Phase/compact-Time geometry.

### `test_option4_guide_layout.py` (legacy Option 4 formatter)

The formatter suite constructs synthetic raw Google Docs JSON and exercises the
real parse, normalize, format, and verify functions. Coverage includes:

- the canonical title/study-title top matter, RACI, warning, parameter dashboard,
  sections, lists, tables, and links;
- rejection of a noncanonical H1 or a missing immediate Study Title H2;
- both current OUTPUT TEMPLATE fences through the complete offline pipeline;
- literal placeholders before links (`[TBD — fill in] · [Research plan](...)`),
  balanced brackets/parentheses, entities, and UTF-16 indices;
- ordered binding for exact duplicate prompts across separate phase lists, so the
  second occurrence cannot silently reuse the first paragraph;
- nested bullet geometry (36/18pt top level, 54/36pt first nested level) and
  verifier rejection when a nested probe is flattened;
- revision-bound normalize and format payloads, including rejection of missing,
  blank, stale, or mismatched revisions;
- a repeat normalize pass as an empty, revision-bound no-op;
- imported-header and horizontal-rule cleanup, exact pre-write hierarchy/header/
  cell/link binding, hidden-link rejection at normalize/format/final verify, and
  stale/tampered manifest rejection before any batch exists;
- private atomic JSON outputs that refuse overwrite, reject repository paths,
  and require an owner-only working directory;
- table geometry for `# | Ask`, Parameter, Consent, 3-column tables, and the
  `Phase | Time` exception (`[554.4, 144]`);
- every required formatting operation family, page geometry, section-band
  styling, bullet/numbered presets, and visual-drift rejection; and
- tables after the debrief, variable section names, and variable table counts.

## Fixtures

- `fixtures/mock-interview-guide.md` uses the canonical Moderation Guide + Study
  Title header, a mock warning, extended ownership, nested interview probes, and
  additional table shapes used to pressure-test the structure-agnostic formatter.
- `fixtures/mock-prototype-guide.md` uses the same canonical header, a
  `Phase | Time` Session Flow, H3 flow headings, task tables, and vendor
  back-matter. It intentionally omits the mock-warning paragraph to exercise the
  no-warning path.

Every fixture is a **TEST ARTIFACT**, never a real study.

## Behavioral subtype scenarios

Run these as isolated no-Drive dry runs after changing the router, either output
template, or the methodology. The run must read the current `SKILL.md`, safety
reference, selected format template, and methodology reference; return only
labeled Markdown; and make no external write.

### Diary check-in behavioral scenario

Use a 40-minute moderated remote check-in whose approved plan supplies five
de-identified diary entries and authorizes review of three during the session,
but does not authorize any new upload or photo request. The output passes only
when it renders a diary check-in (not an IDI label swap), allocates consent,
reconnect, entry review, and wrap-up to exactly 40 minutes, references only the
approved minimum-necessary entries, and does not request or retain new artifacts.

### Focus group behavioral scenario

Use a 75-minute moderated in-person focus group with six participants, approved
group ground rules, divergent discussion, and one approved prioritization
activity. The output passes only when it renders a focus-group flow (not a 1:1
IDI), totals exactly 75 minutes, includes turn-taking and dominant-voice
management, states only approved group-privacy limits, and does not promise
participant-to-participant confidentiality.

### Concept reaction behavioral scenario

Use a concept test with reaction/desirability hypotheses and no behavioral-use
objective. Approve P8 Include for the named first exposure. The output passes
only when it uses the 5-second hide-and-recall sequence, follows with neutral
comprehension/reaction/desirability prompts, maps every construct to a required
evidence-producing prompt, and contains zero invented `Task` rows.

### Usability Task-only behavioral scenario

Use a usability test with one task-completion hypothesis and no initial-reaction
objective. Approve P8 Task-only. The output passes only when each phase keeps
Scenario → Expectation → Task → Alignment, maps the completion hypothesis to an
observable task and cue, and contains zero First impression rows or placeholders.

## Live integration gate

Offline success does not prove Google Docs behavior. Before relying on the live delivery path,
run both guide types (interview and prototype) through a write-capable integration, in a
private, owner-only test folder, following `SKILL.md` Step 6:

1. create one empty Doc in the confirmed folder and record its ID;
2. `scripts/script_doc_layout.py build` (6 revision-bound phases, the last makes people chips);
3. fetch fresh JSON, run `scripts/guide_delivery.py plan-pagination`, apply the batch;
4. fetch the final JSON, export the PDF of that same revision, and confirm the revision
   did not move;
5. run `scripts/guide_delivery.py verify --doc --spec --pdf` and look at every rendered page;
6. confirm parent folder, owner-only permissions, and both partial-Doc paths (trash by ID,
   and keep it retitled `[PARTIAL]`).

**Last live run (2026-12-10, P17 release QA):** interview guide (4 pages) and prototype
guide (6 pages), both with a RACI people chip: build PASS, pagination applied, same-revision
PDF, `verify` PASS, every page inspected. It found and fixed one bug: Poppler printed the
chip's text after the rest of its line, so `page_evidence.py` now reads same-line fragments
left to right. Both partial-Doc paths ran on real throwaway Docs.

