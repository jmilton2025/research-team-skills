# Shared scaffolding and formatting rules (Markdown review draft, both formats)

Load this with the format template (`template-interview.md` or `template-prototype-usability.md`) when assembling the Markdown review draft in `SKILL.md` Step 4. It holds the shared spine both formats wrap around their body, the format-specific body order, and the structural formatting rules. The native Google Doc is laid out by `guide-doc-design.md` instead (one Study Overview table).

## Draft template

```
# Moderation Guide

## [Study Title — derived from research goal]

*[Source-approved study period or TBD — fill in]*

- **Responsible:** [TBD — fill in] ([TBD — fill in])
- **Accountable:** [TBD — fill in] ([TBD — fill in])
- **Consulted:** [TBD — fill in]
- **Informed:** [TBD — fill in]

[Prototype only — a Links row containing only audience-approved study/prototype links; never participant grids, schedules, biographies, or recording links]

| Parameter | Detail |
|-----------|--------|
| **Study Type & Format** | [Combined — e.g. "Moderated usability test — in-person" or "Moderated cognitive interview — remote via Zoom"] |
| **Duration** | [X] minutes |
| **Participants** | N=[N] — [screening criterion] |
| [Prototype only] **Stimulus** | [Link to stimulus — Phase A: [link] · Phase B: [link]] |
| **Goal** | [1-sentence research goal] |

---

[Prototype only: Session Flow, then Objectives & Research Questions, go here, before the Pre-Session Checklist. Interview: Research Objectives (and the path (b) Interpretation limit) go here.]

## Pre-Session Checklist

[Bullet list with ☐ checkboxes — NOT a table:]
- ☐ Participant validated — [screening criterion confirmed]
- ☐ [Prototype loaded & tested; backup ready — prototype only]
- ☐ Device — [participant on their own device / remote-control handoff; in person: own phone or a provided test device, as the source says, else [TBD — fill in]]
- ☐ [Approved recording/observation setup confirmed; omit when not applicable]

---

[FORMAT-SPECIFIC CONSENT + BODY — build from the matching reference]

---

## Post-Session Debrief

[Numbered list, NOT a table. Within 5 min of session end:]
1. **[Primary field — interview: top themes / prototype usability: per-flow task outcomes / concept test: per-concept reaction and preferred concept / in-person observation: where the activity broke down]:** ☐ [A] · ☐ [B] · ☐ [C] · ☐ Mixed
2. **[Secondary field — interview: most surprising / prototype: top friction point]:** ☐ … — plus a one-line rationale
3. **Most diagnostic verbatim quote:** one sentence, exact words from the participant
```

### OUTPUT TEMPLATE — the format-specific body

Build the consent and body from the matching reference:

- **Interview** → Research Objectives (plain goals; plus Interpretation limit on path (b)) → Pre-Session Checklist → Consent table → Introduction & Rapport → Background → thematic deep-dive blocks → Wrap-Up → optional Parking Lot. Keep participant operations in a separate restricted artifact.
- **Prototype/Usability** → Session Flow → Objectives/RQs (supplied hypotheses/priorities only) → Pre-Session Checklist → Introduction with consent/think-aloud → Background → construct-matched stimulus/task phases → optional Comparisons/Recap → Wrap-Up → optional vendor back-matter. Only Parameter and Session Flow are tables.

The shared scaffolding above wraps this body identically for both formats.

**IMPORTANT:**
- The Markdown review draft ends at optional Parking Lot (or Post-Session Debrief) for interview; Post-Session Debrief for internal prototype; or vendor Communication & Deliverables for vendor prototype. Do not add participant logs, Master Probe Bank, Bias Checklist, audit output, or pilot reminder inside the guide.
- **Read-aloud tables contain only participant-facing lines.** Parameter and Session Flow tables contain only their approved metadata. Probes, watch-fors, observation cues, tagging guidance, "don'ts," and methodology rationale always live in prose outside participant-facing tables and read/do lists.

## Formatting rules (structural, Markdown review draft only)

- **Interview tables:** only the Parameter dashboard and Consent script. Core questions are nested prose bullets.
- **Prototype tables:** only the Parameter dashboard and Session Flow. Every phase/task is a bold-label read/do list.
- **Probes, watch-fors, "don'ts," tagging guidance, and rationale stay outside read/do lines.**
- **Use `>` blockquotes** for one-line moderator reminders that follow a table (e.g. "Wait for the protocol's required explicit consent before recording.").
- **No `<br><br>` line breaks inside table cells.** Each cell holds one short scannable line. If a question has multiple parts, split into separate rows (`Q12`, `Q12 follow-up`) or sub-questions (`Q6a`, `Q6b`, …).
- **Pre-Session Checklist and Post-Session Debrief are bullets/numbered lists, NOT tables** (they aren't questions).
- **Total target length is format-dependent: interview ~4–5 pages (max 7); prototype/usability ~6–8 pages** (task lists + screens push it longer). If a guide exceeds its ceiling, cut moderator-note paragraphs and redundant explanation — never the task/observation content.
- **Comparison-cohort studies:** label each cohort's theme or flow/stimulus assignment consistently with the approved experimental design.

## Multi-cohort studies (comparison-cohort branching)

When the research plan specifies more than one cohort (e.g. an "abandoner" cohort vs. a "non-abandoner" comparison cohort — the same contrastive-design pattern the upstream `/research-plan` skill supports), don't leave per-cohort differences to be improvised inline. Label any Section 1 question or Section 2 theme/phase that diverges per cohort with an explicit `(Cohort A) / (Cohort B)` suffix (or however many cohorts exist) — e.g. "Theme 2 (Cohort A)" / "Theme 2 (Cohort B)".

**For a prototype/usability guide the cohorts often see *different stimuli or task flows*, not just differently-worded questions** — a between-subjects design (Section 1 Row P6). In that case the `(Cohort A)/(Cohort B)` label goes on the **flow/stimulus assignment** itself (which prototype variant or flow each cohort runs), and the cohort labels must be the same structure as the P6 experimental design and its counterbalance grid — one coherent scheme, not two unrelated mechanisms. State the per-cohort stimulus/flow assignment once, up top, alongside the experimental-design note.
