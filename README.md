# Research Team — Claude Code Skills

Shared Claude Code skills for UX researchers at Instacart. Built for the Research AI Enablement OKR (H1 2026).

Each skill is grounded in methodology from the most trusted voices in UX research — leading UX researchers in the industry and research teams at major big tech companies.

## Skills

| Command | Skill | What it does |
|---------|-------|--------------|
| `/research-plan` | Research Plan | Generates a structured research plan from your PRD, lets you approve it on a short review page, and delivers a verified Google Doc in the team research plan template (Claude Code only: it needs `gws`) |
| `/mod-guide` | Moderation Guide | Builds interview or prototype/usability guides, audits them for protocol and method safety, and delivers a verified Google Doc in the team template. It is also the one entry point for unmoderated tests: pick Unmoderated remote (UserTesting or Maze) and it runs `/usertesting-script` for you |
| `/analysis` | Analysis | Asks no intake questions: deidentifies Google Sheet tabs and CSV exports as P01, P02, P03 ... before reading them (a transcript can't be stripped by the script, so it says so up front), then builds a coded Google Sheet (five study-type lenses: usability, interview, unmoderated, concept test, diary check-in) and a short findings Doc written from it, both private in your own Drive; pilot signals, affinity, thematic analysis and tagging |
| `/report` | Research Report | Research reports with executive summaries, findings, recommendations, and next steps |
| `/two-reviewer-agent-check` | Two-Reviewer Agent Check | Before anything is shared, two researcher reviewers check the finished deliverable in parallel — an Evidence checker (quotes, numbers, claim strength) and a Stakeholder reader (clarity, actionability) — and return one fix list with a Ready / Fix-first verdict |
| `/usertesting-plan` | UserTesting Plan | Designs the study-level structure for an unmoderated UserTesting study — task count, ordering, coverage levels, stimulus type per task, synthesis tail |
| `/usertesting-script` | UserTesting Script | Writes the question-level script handed to the UserTesting programmer — 4-way platform tagging, action ladders, choice-order rules, warm closing card |
| `/usertesting-html` | UserTesting HTML | Builds the visual stimuli HTML — dual-phone / two-cart / single-row card patterns, design tokens, image labels, subtotal audit, image-quality QA |
| `/usertesting-orchestrator` | UserTesting Orchestrator | Coordinates the full plan → script → HTML pipeline end-to-end, owns shared-context handoffs, runs the 3-layer triangulation audit |

All skills use collaborative approval gates: Claude recommends starting content, the researcher can accept, edit, or brainstorm alternatives, and nothing advances until the current decision is approved.

**`/research-plan` contract:**

**The review page is the only stop.** It opens about 5 minutes after the PRD is shared; the finished Google Doc follows 10–15 minutes after the review is submitted, with no other questions.

1. **Read the PRD under the researcher-shared PRD basis:** the researcher running the study shares it in this run for this study, it opens under their own signed-in account, and it is an internal product document (not participant data, partner-confidential material, or a restricted-label file). If any condition is unmet or unclear, stop and ask before reading. Record the basis; permission to read is not permission to quote, redistribute, or send to reviewers. See [source and delivery safety](skills/research-plan/references/source-and-delivery-safety.md#1-authorize-sources-before-access).
2. **No kickoff questions:** the decision is drafted and approved on the review page (a decision audit pop-up appears only when the decision is already closed or the ask is to prove it right); researchers are authorized to use internal sources by default; the multi-agent check (`/two-reviewer-agent-check`: an Evidence checker and a Stakeholder reader) always runs.
3. **Discover** existing evidence in parallel, time-boxed to about 2 minutes, and recommend the minimum valid research design, weighing speed and researcher bandwidth.
4. **Draft the whole plan at once** across three sections: **Background & Context → Research Methodology → Outputs**.
5. **Review on a short step-by-step HTML page:** six screens with a big Next button, starting with Business context. Every item is an unchecked checkbox the researcher ticks to keep; "(Recommended)" appears only on method, sample and timeline choices; every block has a "Comment for Claude to edit" box. **Copy my review** passes the picks back. The page ships inside `/research-plan`; no plugin or web server is required.
6. **No approval step after the page:** Claude applies the review, makes rule-required corrections automatically, and lists the meaningful ones with the finished Doc.
7. Critique plus the multi-agent check, then copyedit, build, publish, verify, render, and only then return the Google Doc link.

Every final plan uses the team's research plan template automatically, with no styling question: gray pipe breadcrumb, dark-green serif title, RACI with Google people chips, the Project Plan Overview with **Key Information** and **Project Details** bands, a four-phase **Research Timeline** table, and an **Appendix** of Google file chips and links, where confirmed files and links are clickable and TBD placeholders stay plain. `scripts/team_layout.py` builds and checks it, so colleagues don't need a private reference Doc. Final delivery needs `gws` (via Gohan); if the layout can't be applied and checked, the skill blocks completion instead of returning a downgraded document. Project Details stays adaptive: **Method & approach**, **What does success look like?**, and **Dependencies & guardrails** are core; fields such as **Sample & evaluators** and **Measures & analysis** appear only when the study needs them. The Appendix contains only **Additional UXR docs** and **Resources from XFN**.

A run is a test only when the researcher says so (for example, “this is a mock test”); otherwise it's treated as a real study, with no question asked. Test runs keep artifacts out of Drive unless the tester explicitly asks for a test document, and always carry a test banner: **TEST ARTIFACT** for invented inputs, **TEST RUN** for any other test, including one on real, authorized inputs. The multi-agent check is offered once before the Doc is created; a researcher can skip it, and the returned Doc then states that the run was critique-only and why.

The bundled scripts need Python 3.9 or later (the macOS `/usr/bin/python3` from Apple's Command Line Tools works) and nothing beyond the standard library.

**`/mod-guide` contract:**

1. Authorize and minimize non-public source material before access; participant operations data stays outside the guide.
2. Ask only the type of study, the format (moderated only) and the session length, one question at a time and all up front; decide every other parameter from the plan and list it in a **Decisions I made** table. No per-block approval pop-ups.
3. Run the mandatory safety/method audit; the enhanced two-reviewer panel is optional and receives only approved, de-identified material.
4. When a Doc will be created, put it in the plan's Drive folder (asked only when there is none of the researcher's own), with a fresh permissions read; a failed Doc is trashed automatically, and the write route is never asked. A test run creates no Doc unless the tester asks for one.
5. Create once; build the team template with `scripts/script_doc_layout.py` in revision-bound phases; read back content, folder and permissions; export the PDF of the same revision, run `scripts/guide_delivery.py verify` and look at every rendered page before returning the link.

The Markdown review draft uses `# Moderation Guide` plus the study title; the Google Doc's title follows the team template (for example "Interview Guide"). Interview drafts use nested question/probe bullets and one Consent table; prototype drafts use bold-label read/do lists and keep only the Parameter and Session Flow tables; the Doc puts everything in one Study Overview table. Recording, privacy, anonymity, retention, and incentive language comes only from an approved plan or ResOps protocol and is copied word for word. Every guide uses the **team template** (`skills/mod-guide/references/guide-doc-design.md`); plain native Google Docs is only a disclosed fallback when the builder can't run, and Option 4 is kept for older guides only.

## Need a self-serve, no-researcher-required read instead?

The lighter, self-serve pipeline (`/diy-triage`, `/diy-research-plan`, `/screener`, `/unmod-script`, `/diy-packet`) moved to its own repo on 2026-09-03: [diy-research-skills](https://github.com/jmilton2025/diy-research-skills). It's for designers, PMs, and content leads who need a fast tactical read without a researcher running it, and it hands off to the skills in *this* repo (`/research-plan`, `/mod-guide`, `/report`) whenever a question actually needs one.

## Install

See [INSTALL.md](./INSTALL.md).

## Contributing

Found a better methodology? Want to add a new skill? Open a PR. Each skill lives in `skills/{skill-name}/SKILL.md`. Heavy methodology references live in `skills/{skill-name}/references/`.

Before changing `/research-plan`, run its contract check and every test suite:

```bash
python3 skills/research-plan/tests/validate_contract.py
python3 -m unittest discover -s skills/research-plan/tests -p 'test_*.py'
```

The behavioral release gate (pressure scenarios), the team-template fixture, and the legacy Option 4 tests are documented in `skills/research-plan/tests/README.md`. Rerun the behavioral gate whenever the flow changes.

Before changing `/mod-guide`, run every one of its tests:

```bash
python3 skills/mod-guide/tests/validate_contract.py
python3 skills/mod-guide/tests/test_native_pages.py
python3 skills/mod-guide/tests/test_doc_handoff.py
python3 skills/mod-guide/tests/test_check_connections.py
python3 skills/mod-guide/tests/test_option4_guide_layout.py
```

`test_option4_guide_layout.py` covers the legacy Option 4 formatter, kept for older guides.

The current template fixtures, revision/idempotency regressions, and behavioral acceptance scenarios are documented in `skills/mod-guide/tests/README.md`.

## Credits

Published by **[Jedida Milton](https://github.com/jmilton2025)** for the Research team.

This credit lives only here. The skills themselves never use the publisher's name: every plan, guide and analysis names the researcher who runs it, taken from their signed-in Google account.

Methodology grounded in the published work of the following researchers and organizations. Click any name to go directly to their work:

### Individual researchers & authors

- [Erika Hall](https://mule.design/) — co-founder, Mule Design; author of *Just Enough Research*
- [Indi Young](https://indiyoung.com/) — author of *Listening Deeply* and *Mental Models*
- [Steve Portigal](https://www.portigal.com/) — author of *Interviewing Users* and *Doorbells, Danger, and Dead Batteries*
- [Tomer Sharon](https://www.tomersharon.com/) — author of *Validating Product Ideas*
- [Nikki Anderson](https://userresearchacademy.com/) — founder, User Research Academy
- [Virginia Braun & Victoria Clarke](https://www.thematicanalysis.net/) — authors of *Thematic Analysis: A Reflexive Approach*

### Research publications & blogs

- [Nielsen Norman Group (nngroup.com)](https://www.nngroup.com/articles/)
- [dscout People Nerds](https://dscout.com/people-nerds)
- [UserTesting Blog](https://www.usertesting.com/blog)
- [Maze Research Blog](https://maze.co/blog/)
- [User Research Academy (Nikki Anderson)](https://userresearchacademy.com/)

### Big tech research teams

- [Meta Research](https://research.facebook.com/)
- [Google Design](https://design.google/)
- [Microsoft Research](https://www.microsoft.com/en-us/research/)
- [Amazon Science](https://www.amazon.science/)
