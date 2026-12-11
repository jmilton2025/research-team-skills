# Check the files a participant or teammate will actually receive

Use a local copy of each final self-contained HTML file. The renderer uses Node 20+, Playwright and its Chromium browser. Use an existing installation, or in a **local tooling directory** (not the shared skill) install `playwright` and run `npx playwright install chromium`; expose that directory's `node_modules` with `NODE_PATH` if needed. Missing tools or unsupported paints are **unverified**, not PASS. The commands below run from the installed `usertesting-html` directory; they don't open or contact study URLs.

```sh
# Mirrored A/B: one pair of images per order, positional Image 1 / Image 2 only.
node scripts/check_stimulus.cjs --labels 2 --mirrored order-1.html order-2.html
# Fixed source/result: allow only the reviewed neutral nouns.
node scripts/check_stimulus.cjs --labels 2 --descriptor Recipe --descriptor Cart fixed.html
# Single screen: no numbered panels are expected.
node scripts/check_stimulus.cjs --labels 0 notice.html
```

Take counts from the plan; `--labels 2,2` means two distinct tasks with two images each. Mark labels `.phone-label`, `figcaption` or `[data-image-label]`. For mirrored orders use a `figure`, `.phone-col` or `[data-panel]` per panel, with `.phone`, `.screen`, `section` or `[data-panel-content]` for the stimulus itself. The gate reads the computed foreground and its painted solid background at **320, 393 and 1280 CSS pixels**. Each label must clear **4.5:1 unrounded** in each file. For gradients, overlays, non-textual differences or dynamic states the helper can't resolve, measure the actual rendered pixels and review each state; don't waive a failure on the basis of a design token. This is not a whole-page accessibility audit.

For a comparison, keep the image numbers in reading order and swap the **stimuli**, not the numbers. Identify both on the small screen without zoom, lateral scrolling or turning the phone. If simultaneous viewing is essential but the pair stacks, don't silently field: change the stimulus or agree on device eligibility. Otherwise record device + assigned order and the sequential exposure in the programmer notes. Check manually that the tab title, context, alt text and UI **do not tell participants which difference to notice or which answer to give**. Product copy actually under test can remain. Keep task maps, conditional notes and variant keys in researcher-only notes, not the participant file.

## HTML links from the review / handoff Doc

Use short, unambiguous link text such as **Participant screen**, **Order 1**, **Order 2**. Keep a test/draft warning separately; nested bracket titles can become literal Markdown on import. Make `expected-links.json` from verified **component receipts**, not from links discovered in the notes. Example (synthetic destinations):

```json
{"Order 1":"https://example.invalid/order-one", "Order 2":"https://example.invalid/order-two"}
```

```sh
# If converting Markdown, check the actual converter output BEFORE the write.
node scripts/check_links.cjs converted-notes.html expected-links.json
# After an authorized write, fetch the actual native Doc, including all tabs.
node scripts/check_links.cjs notes-readback.json expected-links.json
# At 320 and 393 px, test a reviewer-facing HTML export or its compact link list.
node scripts/check_links.cjs --phone handoff-export.html expected-links.json
```

Rerun on every relabel, re-export, conversion or destination replacement. A visible URL, a folder, or the correct pair of URLs on swapped labels doesn't count. Fix the source/link styles within the approved destination and check a fresh readback. This tests anchors, **not** sharing settings, live access or permission to publish. Give the reviewer a one-column list of links rather than a table that requires panning on a phone.
