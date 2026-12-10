# Script Doc design (every unmoderated test script)

This is the team template for every Google Doc the research skills deliver: every unmoderated test script here, and every moderation guide in `/mod-guide` (see its `references/guide-doc-design.md`; the builder and style file are identical copies, checked by a test). Every unmoderated test script this skill delivers as a Google Doc uses this one design, for every researcher and every study. Exact values live in `script-doc-style.json`; `scripts/script_doc_layout.py` builds and checks them. Do not restyle by hand and do not layer another template on top.

## What the Doc looks like, top to bottom

| Part | Look |
|---|---|
| Study topic | DM Serif Display 16 bold, gray, e.g. "Example Study: Pantry List Filter Chips" |
| Title | DM Serif Display 26 bold, dark green #003D29: "Unmoderated Usability Test Script" |
| Context line | DM Sans 10: quarter · platform ("UserTesting or Maze", never one platform alone) · device · length |
| Test banner | Only for a demo or mock run: yellow strip, bold brown "⚠️ TEST ARTIFACT …" |
| RACI | 4 bullets, bold role label: Responsible, Accountable, Consulted, Informed |
| Heading | "Study Overview" (DM Serif Display 20 bold) |
| One table, 2 columns (144 / 554.4 pt) | Dark-green band rows spanning both columns, white DM Serif 14 text: **Key Information**, **Script**, **Notes for the Programmer** |
| Key Information rows | Goal · Format · Participants · Versions · Prototypes · Length (only rows the plan supports; unknown values say `[TBD — fill in]`) |
| Script rows | Left: part name in bold ("Intro card", "Before the prototype", "First design", …, "Thank-you card"). Right: italic participant instruction, then each **type label** in bold ("Verbal response", "Single choice") once per group, then the questions as **Q1** (bold green) + two spaces + text. Answer options are checkboxes under their question. Cards are italic. |
| Notes for the Programmer rows | Short label left, one plain sentence right: question types, versions/order, logic and shuffling, keep the prototype open, recording, anything not asked for budget |

Body text is DM Sans 10 at 115% line spacing. Page is landscape 792 × 612 pt with 72 pt margins, pageless.

## Content rules that go with the design

- Questions are numbered Q1…QN straight through the whole Script band (no restart per part).
- One type label per group, never a type tag on every question; the programmer reads the type from the label above.
- Timings, question maps, method notes and sources stay out of this Doc. Programmer instructions live only in the Notes band.
- Participant-facing text (cards, instructions, questions, options) is word-for-word the approved script.

## The spec (content the script turns into the Doc)

```json
{
  "topic": "Example Study: Pantry List Filter Chips",
  "title": "Unmoderated Usability Test Script",
  "context": ["Q4 2026", "UserTesting or Maze", "Smartphone", "20 minutes"],
  "test_artifact": false,
  "raci": [["Responsible", "Name (UX Research)"], ["Accountable", "Name (Product)"],
           ["Consulted", "Names (Engineering, Design)"], ["Informed", "[TBD — fill in]"]],
  "key_information": [["Goal", "…"], ["Format", "…"], ["Participants", "…"], ["Length", "20 minutes"]],
  "script": [
    {"label": "Intro card", "card": "Thanks for joining! …"},
    {"label": "First design", "instruction": "Open the first link on your phone. …",
     "groups": [
       {"type": "Verbal response", "questions": [{"n": 1, "text": "Before you tap anything, …"}]},
       {"type": "Single choice", "questions": [{"n": 2, "text": "How well …?",
                                                "options": ["It fits completely", "It fits partly"]}]}]},
    {"label": "Thank-you card", "card": "Thank you so much …"}
  ],
  "programmer_notes": [["Question types", "Program each question as the type it sits under. …"]]
}
```

Rules the script enforces: RACI in R-A-C-I order; questions numbered 1…N in order; the Script starts with the intro card and ends with the thank-you card; every script part has either a `card` or `groups`. A full example is `tests/fixtures/example-script-spec.json`.

## How to build it

**First, create the empty destination Doc.** In Google Docs (or with your Docs connector's create-document tool), make a blank Doc titled `[TEST] <study name>` for a test run or `<study name>` for a real one, in the Drive folder the researcher named. Copy its ID from the URL (the long string between `/d/` and `/edit`); that is `NEW_EMPTY_DOC_ID` below. Check it is empty before building, and never reuse a Doc that was already delivered.

**Main route: any Docs connector.** The shared builder works in 6 phases, each write bound to the Doc revision it was planned on. Run `plan --phase N --doc <fetched Doc JSON> --spec spec.json` for N = 1…6, apply each request list with the connector's batchUpdate, and fetch the Doc again before the next phase. Finish with `python3 scripts/release_script.py --doc reader.json --spec spec.json --program programming.md --expected N` using fresh native JSON (all tabs) and the independently approved count. Layout and prompt checks must both pass.

**Shortcut, only if `gws` is already installed and signed in** (run it outside the sandbox). The builder then runs all 6 phases itself, reads the Doc back and prints PASS or the list of design checks that failed:

```
python3 scripts/script_doc_layout.py validate --spec spec.json
python3 scripts/script_doc_layout.py build --doc-id "$NEW_EMPTY_DOC_ID" --spec spec.json &&
  python3 scripts/release_script.py --doc-id "$NEW_EMPTY_DOC_ID" --spec spec.json --program programming.md --expected "$N"
```

For separately numbered groups in different tabs, supply the whole native readback and run the release gate for **each** group’s spec, programmer copy, `--tab-id`, `--expected` (group budget) and `--total-expected` (combined approved budget). This checks all tabs for uninspected or compound prompts and the selected group against its own layout. Do not deliver until every group passes.
