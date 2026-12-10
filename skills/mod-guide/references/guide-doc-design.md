# Guide Doc design (every moderation guide)

Every moderation guide this skill delivers is a Google Doc in the **team template**: the same design as the unmoderated test script Doc (set 2026-12-07 by the research lead: "this is my template... this is how i want the final google docs to look like"), with the guide layout she set the same evening. Exact values live in `script-doc-style.json`; `scripts/script_doc_layout.py` builds and verifies them. No other layout (Option 4, plain Docs, Jedi's Template) is layered on top, and Markdown is never the final output of a real study (a test run makes no Doc unless the tester asks for one). The Doc is a script a moderator can follow live: short, one flow per part, nothing they have to decode.

## Top block

| Part | What goes there |
|---|---|
| Study topic (gray serif) | The study title, e.g. "Smart Swaps" |
| Title (green serif) | "Moderated Usability Test Guide", "Concept Test Guide", "Interview Guide", "Diary Check-in Guide", "Focus Group Guide" or "In-Home Observation Guide" |
| Context line | quarter · mode ("Moderated remote" / "Moderated in person") · device or setting · length ("45 minutes") |
| Test banner | Only on a test run |
| RACI | 4 bullets (Responsible, Accountable, Consulted, Informed), bold role label, **every named person as a Google people chip** (the same as `/research-plan`): put each named person's work email in the spec's `people` map, found in the company directory (used only to find the email, never to add people). `[TBD — fill in]` stays plain. A name with no email found stays plain text and is listed in the delivery note. |

The Markdown review draft keeps `# Moderation Guide` as its title (SKILL.md, Shared scaffolding); only the Doc uses the titles above.

## Study Overview table

Exactly one native table for every guide, interview or prototype; the two-table prototype rule is for the Markdown review draft only.

**Key Information** band, in this order, nothing else:

1. **Goal**
2. **Research questions** (one line each)
3. **Hypotheses** (one line each; "None stated in the plan" when the source has none)
4. **Background** (2 to 3 sentences)
5. **Format** (e.g. "Moderated usability test, remote, on a smartphone")
6. **Participants**
7. **Length**
8. **Session flow**: the whole session at a high level, one line per step, with what is tested and its link. This one row replaces task order, prototype/stimulus and links. Usability example:
   - Introduction (5 min): welcome, think-aloud setup and warm-up questions
   - Phase 1 (14 min): Smart Swaps prototype, Variant A: make the lasagna dairy-free. Link: [TBD — fill in]
   - Phase 2 (12 min): the second prototype, if there is one. Link: [TBD — fill in]
   - Conclusion (5 min): wrap-up questions
   Interview: Introduction · Theme 1 … · Conclusion. Rotation or task order goes on the phase lines ("order rotates per participant").

No Recording and privacy row, no separate Links, Task order or Prototype rows.

**Script** band, one row per part, label with minutes:

| Row | Right-hand cell, in this order |
|---|---|
| **Introduction & think-aloud (N min)** | **Read aloud**: short bullets for the welcome and purpose and for think aloud and no wrong answers; then, only when recording or observation is planned, the approved consent lines word for word |
| **Warm-up questions (background questions) (N min)** | **Read aloud** (one short bullet, if any) → numbered questions Q1, Q2 … → **Watch for / cues** bullets |
| **Phase 1: [what is tested] (N min)** | italic moderator setup line (what to share, link) → **Read aloud** (the scenario) → numbered questions and tasks Q3, Q4 … → **Watch for / cues** bullets → **Probes (additional questions)** bullets |
| Phase 2 …, Comparison … | same shape |
| **Wrap-up (N min)** | numbered questions → **Read aloud** thank-you bullet |

Interview guides use the same shape: **Consent (1 min)**, Introduction & rapport, Warm-up questions (background questions), one row per theme, Wrap-up. The interview's Consent table from the Markdown draft becomes the **Consent (1 min)** row: a **Read aloud** group with each approved consent line word for word, one bullet per line, and no extra table. Questions are numbered Q1…QN straight through the Script band (bold green). The only group labels are **Read aloud**, **Questions**, **Watch for / cues** and **Probes (additional questions)**.

**Notes for the Moderator** band, two rows only:

- **Pre-session checklist**: one checkbox per item.
- **Post-session debrief**: one round bullet per item.

No observation-cue row, no pacing, decisions or "not built" rows (those stay in chat).

## Content rules

- Questions, tasks, probes and cues keep the approved guide's wording. The welcome and think-aloud lines of the Introduction are the one place to shorten, to a few short bullets. **Consent, recording, observation and privacy lines are copied word for word** and never shortened, merged or paraphrased, wherever they sit (the prototype Introduction or the interview Consent row).
- A prototype task's **Expected path:**, **Success:** and **If stuck:** lines (SKILL.md Content Generation Rule 19) go in its **Watch for / cues** group, with any `[Researcher to confirm]` tag kept.
- Time split, Decisions I made and audit results are not in the Doc beyond the Session flow minutes.

## The spec

Same schema as `script-doc-design.md` (usertesting-script), plus:

```json
{
  "kind": "guide",
  "notes_band": "Notes for the Moderator",
  "people": {"Priya Raman": "<her work email>"},
  "key_information": [["Session flow", ["Introduction (5 min): …", "Phase 1 (14 min): …"]]],
  "script": [
    {"label": "Introduction & think-aloud (2 min)", "groups": [{"type": "Read aloud", "questions": [{"bullet": "Thanks for joining…"}]}]},
    {"label": "Phase 1: Make it dairy-free (14 min)", "instruction": "Share the Smart Swaps prototype.",
      "groups": [{"type": "Read aloud", "questions": [{"bullet": "Imagine you…"}]},
                 {"type": "Questions", "questions": [{"n": 3, "text": "…"}]},
                 {"type": "Watch for / cues", "questions": [{"bullet": "…"}]},
                 {"type": "Probes (additional questions)", "questions": [{"bullet": "…"}]}]}
  ],
  "programmer_notes": [["Pre-session checklist", [{"check": "Prototype link tested"}]],
                       ["Post-session debrief", [{"bullet": "Task outcomes per phase"}]]]
}
```

A full example is `tests/fixtures/example-guide-spec.json`. A Key Information or Notes value can be a string, a list of strings (one line each), `{"bullet": "…"}` (round bullet) or `{"check": "…"}` (checkbox).

## How to build it

```
python3 scripts/guide_delivery.py preflight
python3 scripts/guide_delivery.py validate --spec spec.json
python3 scripts/script_doc_layout.py build --doc-id <new empty Doc id> --spec spec.json
```

`build` runs 6 phases (the 6th turns RACI names into people chips) and prints PASS only when layout, fonts, colors, bands, question numbers, bullets, checkboxes, chips and text all match. With another Docs connector use `plan --phase 1…6` and `verify`.

**Builder limits (what the Doc can't copy from a template):** the Docs API can't change named-style definitions, so a paragraph someone adds by hand later gets Docs' default style; a person chip needs a work email (a name alone stays plain text); file chips aren't made.

The shared structural verifier alone never releases a guide. Follow Step 6: generate the guide-only `plan-pagination` batch from fresh readback, apply it on the approved route, export the known revision, run `python3 scripts/guide_delivery.py verify --doc final.json --spec spec.json --pdf final.pdf`, then inspect every rendered page. A missing export, blank leaf or heading without content is blocking even when the Doc is pageless.
