# /report review page (Review-page flow)

Load this when the researcher asks for fewer questions, a review page, or "show me the slides before you build it". It replaces the item-by-item approvals of Steps 3–4 with one approval of the whole deck. The content rules, the critique, the two-reviewer check and the deck build do not change.

Added after the December 2026 pre-launch QA: on a live test the researcher asked to "mostly show the slides and ask to be approved before being built", then approved all 18 slides in one pass.

## When to use it

| Situation | Flow |
|---|---|
| Researcher asks for fewer questions, a review page, or to see the slides first | Review page (this file) |
| Researcher wants to shape each finding and insight with you | Step by step (Steps 3–4) |
| Researcher wants the whole report as text first | Whole-draft override (Step 4) |

## Steps

1. **Ask only what the sources can't answer.** Step 1's source-authorization pop-up always comes first. Then one batch at most: primary audience (single-select), owners when the recommendations have none, anything else no source gives (a Slack channel, a decision date). Everything else comes from the approved `/analysis` output and the research plan. Verify RACI names in the directory as Step 1 says.
2. **Draft everything** with the content rules: BLUF, findings, insights, plan answers, recommendations, business case, next steps. Order findings by decision impact. Keep the BLUF inside its length budget.
3. **Critique before you show it.** Run the Step 6 Report Critic silently and fold in clear fixes, so the researcher reviews a draft that already passed it.
4. **Fill the deck in a scratch folder** (Step 8.1, steps 4–7: the variant's slides, test labels for a mock run, speaker notes as talking points). Copy links from the source files, never retype them.
5. **Check fit before showing anything.** Render every slide headless at 1920 × 1080 (the Slides type's `viewer.md` way) and split any slide whose content runs into the footer band. Showing a slide that won't fit wastes the approval.
6. **Build the page:** `python3 scripts/build_review_page.py <deck_root> <out.html> --title "<deck title>" [--test-label "<TEST ARTIFACT line>"] [--note "<a call you made>"]…`. Each `--note` names one judgment call for the researcher to check, such as a priority you set or a rule you applied. Publish the page as a private Claude artifact (or open it locally when no artifacts tools exist) and give the link. Say what to do in one line: approve or change each slide, then paste the copied review.
7. **Read the pasted review.** Approved slides lock their content. Apply each requested change, re-check fit, and show only the changed slides again (an updated page or the before/after in chat).
8. **Then the quality gate:** Step 7's two-reviewer check runs on the approved content (the Markdown copy of the slides, with speaker notes). Reviewer fixes that change approved wording come back to the researcher in one pop-up with before/after; formatting-only fixes go in without asking.
9. **Then the build:** Step 8 publishes the reviewed files. Before publishing, check that the files match the reviewed Markdown, for example by regenerating it and comparing hashes.

## What the page shows

- The deck title, the slide count and, for a mock run, the TEST ARTIFACT line.
- "Calls made while drafting": the `--note` lines.
- Every slide in deck order, at half size, rendered from the deck's own `deck.css` and slide HTML, with its speaker notes, Approve / Change buttons and a comment box. A comment marks the slide Change.
- A bar with Approve all, a running count, and Copy my review. Copy my review puts a plain-text summary on the clipboard: approved slide numbers, each change with its note, and any slide not reviewed. When the clipboard is refused, the summary appears in a box to copy by hand.
- Choices are kept in the reviewer's own browser only, so a reload keeps them. Nothing is sent anywhere.

## Rules

- The page is a review copy: it starts private and is never shared for the researcher.
- Nothing is published to the deck before the researcher approves.
- An approval covers the content shown. Any later change to wording the researcher approved goes back to them once (one pop-up, before/after), including changes from the reviewers.
- Speaker notes on the page are the deck's talking points. No builder guidance, review notes or rule names.
