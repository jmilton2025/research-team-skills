# Release checks for a linked kit

Run these on a new kit **and after every revision**. A previous run, a receipt without readback, or a spot-check of the edited artifact is not sufficient.

1. From `usertesting-script`, run `scripts/release_script.py` on the native reader and separate programmer copy with the approved prompt count. From `usertesting-html`, check the **final** participant HTML(s) per `references/participant-release.md`, including both mirrored orders. Record device/order limits separately from researcher Doc layout.
2. For each control quoted in the copy, run `node scripts/check_references.cjs kit-check.json` from this skill. Use the same local Playwright/Chromium setup as the HTML gate. Paths resolve relative to the manifest. Read the accessible/visible label from the actual control, not a string search of the HTML. List retired labels from the previous approved revision. Quote the exact label in prose or store it as the full value of a structured field; a substring of a longer label is not a match. Map **all required uses** (including prototype notes and task instructions) before editing, then provide the expected number per artifact. Use the current native `documents.get` readbacks of the plan and reader and the delivered programmer file; a local spec is useful for draft diagnostics, not final proof.

   ```json
   {
     "html":"screen.html", "selector":"button[aria-controls='options']",
     "previous":["Open choices"],
     "references":{
       "plan":{"file":"plan-readback.json","uses":1},
       "reader":{"file":"reader-readback.json","uses":2},
       "program":{"file":"program.md","uses":2},
       "handoff":{"file":"shared-context.json","uses":1}
     }
   }
   ```

   For a first version, use `previous: []`. For an unquoted, unaided discovery task, don't insert a control name to make a check pass. Run the label check only where the study **calls for** a quoted control and map the expected references; use zero for roles deliberately without that label. When the control is state-dependent, check the matching authorized offline state export. If a readback or state is missing, say which comparison is unverified. Independently check each mapped question still uses that label for the right action, in the right task and state. Never rewrite the master research question to clear drift.
3. Build the component-link map from confirmed destination receipts. Run `node ../usertesting-html/scripts/check_links.cjs handoff-readback.json expected-links.json`. If importing notes, run it on the converted HTML before import too. Check the plan, reader, programmer copy and every participant HTML order (and any other promised component). Report missing or stale targets separately from content mismatches.
4. At the top of the handoff, place an untabled, phone-readable list: **decision → first task → assigned file/order → direct component links → blocker**. For a browser export run `node ../usertesting-html/scripts/check_links.cjs --phone handoff-export.html expected-links.json` at 320 and 393 px; if the matrix pans, keep the matrix for desktop and give a one-column route to all essential instructions. Identify whether the check used a browser export or the native mobile Docs app. Never claim one from testing the other.
