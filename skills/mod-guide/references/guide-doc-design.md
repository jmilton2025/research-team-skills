# Guide Doc design (every moderation guide)

Every moderation guide this skill delivers is a Google Doc in the **team template**: the same design as the unmoderated test script Doc (set 2026-12-07 by the research lead: "this is my template... this is how i want the final google docs to look like"). Exact values live in `script-doc-style.json`; `scripts/script_doc_layout.py` builds and verifies them. No other layout (Option 4, plain Docs, Jedi's Template) is layered on top, and Markdown is never the final output.

## What the Doc looks like, top to bottom

| Part | What goes there for a moderation guide |
|---|---|
| Study topic (gray serif) | The study title, e.g. "Smart Swaps" |
| Title (green serif) | The guide type: "Moderated Usability Test Guide", "Concept Test Guide", "Interview Guide", "Diary Check-in Guide", "Focus Group Guide", or "In-Home Observation Guide" |
| Context line | quarter · mode ("Moderated remote" or "Moderated in person") · device or setting ("Smartphone", "Video call", "Participant's kitchen") · length ("45 minutes") |
| Test banner | Only on a test run |
| RACI | 4 bullets, Responsible / Accountable / Consulted / Informed (Row 9 rules) |
| "Study Overview" | One two-column table with three dark-green bands |
| **Key Information** band | Goal · Research questions (one value per question) · Format · Participants · Length · Session flow (one line: "Intro 2 min · Warm-up 3 min · Task 1 14 min · … · Wrap-up 5 min") · Prototype or stimulus · Recording and privacy · any other parameter row the guide has. Unknowns stay `[TBD — fill in]`. |
| **Script** band | One row per guide part, in order (Consent, Introduction, Background, each Phase / Task / Concept / Theme, Comparison, Wrap-Up). Left: the part name and its minutes ("Task 1: Make it dairy-free (14 min)"). Right: an italic moderator instruction (setup, scenario, stimulus to show), then bold type labels, each once per group: **Read aloud** (round bullets, word for word), **Ask** and **Task** (numbered Q1…QN straight through the guide, bold green), **Probes** and **Watch for** (round bullets). |
| **Notes for the Moderator** band | Pre-session checklist · Observation cues that apply to the whole session · Post-session debrief · Not built (anything the source names but the guide does not cover) |

## Content rules

- Every line the moderator reads, asks or does is copied word for word from the approved guide. Nothing is dropped, nothing is added.
- A participant-facing prompt that expects an answer is a numbered **Ask** or **Task** question; consent and welcome lines are **Read aloud** bullets.
- Time split, Decisions I made and audit results are not in the Doc: the split goes into Session flow, the rest stays in chat.

## The spec

Same schema as `script-doc-design.md` (usertesting-script), plus:

```json
{
  "kind": "guide",
  "notes_band": "Notes for the Moderator",
  "script": [
    {"label": "Introduction (2 min)", "groups": [{"type": "Read aloud", "questions": [{"bullet": "Hi, thanks for joining…"}]}]},
    {"label": "Task 1: Make it dairy-free (14 min)", "instruction": "Share the prototype on the lasagna recipe.",
      "groups": [{"type": "Task", "questions": [{"n": 3, "text": "Imagine you need this recipe to be dairy-free…"}]},
                 {"type": "Probes", "questions": [{"bullet": "What made you pick that one?"}]}]}
  ]
}
```

A group item is either a numbered question `{"n": 3, "text": "…"}` or a round bullet `{"bullet": "…"}`. Numbers run Q1…QN across the whole Script band. For `kind: "guide"`, the Script band does not need to start or end with a card.

## How to build it

```
python3 scripts/script_doc_layout.py validate --spec spec.json
python3 scripts/script_doc_layout.py build --doc-id <new empty Doc id> --spec spec.json
```

With another Docs connector use `plan --phase 1…5` and `verify` (see the docstring). Only a PASS counts.
