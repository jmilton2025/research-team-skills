# Source and Delivery Safety — Research Plan

Read this reference whenever a run uses non-public material or creates a Google Doc. It defines the authorization, minimization, storage, sharing, and write-recovery rules that the main workflow summarizes.

## 1. Authorize sources before access

**Connector access is not requester authorization.** A working connector proves technical access only; the authorization comes from the standing basis below. Never infer permission from technical access.

**Researcher authorization for research planning (the standing basis; don't ask).** Researchers are authorized to use every internal source they can access (PRDs, prior studies, Drive, Glean, Slack, Docs) for research planning, with **approved AI processing** under the same basis, and reviewer agents may receive the minimum necessary extracts (§2). For every source used, record:

- the basis (this standing authorization, or the researcher-shared PRD basis below);
- the **intended audience** and **source ACL**, and **quote/link disclosure** for that audience: the plan never exposes a quote, link, or fact beyond what its source's audience may see;
- the **minimum necessary** content and how to redact or **de-identify** it before local storage, model processing, or reviewer handoff; and
- provenance: canonical URL or file ID, owner/system, **source revision** or version, **retrieval timestamp**, and **content hash** when available. Mark unavailable provenance fields as unavailable.

Two narrow exceptions apply without asking:

- **Raw participant-level data** (transcripts, recordings, personal data) is never copied into the plan or sent to reviewers; findings from reports are fine.
- **Restricted-label files** (for example, partner-confidential, legal hold, or a source under a consent, contractual, policy, or residency restriction) are skipped.

List anything skipped in the final message. A skipped source remains unverified, cannot support a claim, and stays out of the plan, including its link in the Appendix.

**Researcher-shared PRD basis.** The researcher running this study shares the PRD or brief in this run for this study; it opens with their own signed-in account; and it is an internal product document, not participant data, a partner's confidential material, or a restricted-label file. When all three hold, record the basis as "researcher-shared PRD" and read it. It covers using the PRD in the plan for the plan's internal audience; permission to read is not permission to quote, redistribute, or send to reviewers, which still follow the audience, disclosure, and reviewer rules in this section and §2. When any of the three doesn't hold (a restricted PRD), stop before reading it and ask the researcher: it is the one source case that stops the run.

Connection checks run at the start of Step 1, before this gate, so they must be non-content-bearing authentication, capability, or metadata checks. Do not retrieve source content merely to test a connector; when a connector's only tools return content, rely on its sign-in status instead.

## 2. Minimize local and reviewer data

Create working files in a **private, non-repository working directory** with owner-only permissions (create it with `mkdir -m 700`; the bundled scripts write their files with mode 0600). Do not use `/tmp` for files that later steps require. The review page keeps the researcher's picks and edits in that browser's local storage until they press **Clear saved picks**, until they copy the finished review (which clears them automatically), or for 14 days. At handoff, tell the researcher to press **Clear saved picks** if they stopped partway. Before copying content, define a **retention and cleanup plan**: what is retained, why, where, until when, and who may access it.

Keep only the approved plan and minimum necessary de-identified source extracts, raw document snapshots, request batches, and render needed for the run. At verified handoff or a blocked run, remove files no longer authorized or needed and record any approved retention exception.

Never place credentials, source text, document bodies, or other **sensitive content in command-line arguments** that you type or paste into a shell. Apply each Google Docs request body through the first of these that the integration offers:

1. a connector tool's request-body parameter, only when that tool takes the native Google Docs batch requests unchanged and sends `writeControl.requiredRevisionId` with them. A connector edit tool with its own simplified operation format, or with no revision binding, does not qualify;
2. the CLI's own file or standard-input option;
3. the bundled builder's direct call, for a CLI such as `gws` that takes the body only as an argument: `scripts/team_layout.py publish` builds each batch itself and starts `gws` directly, without a shell (the legacy `send` helper, `python3 scripts/option4_layout.py send BATCH.json --document-id ID --response FILE`, does the same for older Option 4 Docs). The body never appears in a typed command, the shell history, or the chat transcript. While each `gws` call runs, the body is in its process arguments, which other programs on the same computer may be able to read (for example, with `ps`). This is the default route, used without asking: every researcher has `gws`.

If none of these is available, block the write.

A connector that cannot carry these batches can still create, read back, and retitle the Doc (never trash it; §7). A connector Markdown importer that takes the file's contents as a tool parameter is a protected create route. Checked on 2026-10-05, Runlayer's Google Workspace connector worked this way: `import_to_google_doc` turned `---` into one native horizontal rule and kept native headings, tables, and bullets, and `update_drive_file` changed the Doc's Drive metadata (that check trashed it; this skill now only retitles a partial Doc), but its `batch_update_doc` uses a simplified format with no revision binding, which the layout batches need. A connector's readback can stand in for `gws docs documents get` only when it returns the document's raw structure and `revisionId` (Runlayer's `readDocument` did not); otherwise fetch snapshots through the route that applies the batches.

AI processing and reviewer access are authorized under §1: a separate critique agent and `two-reviewer-agent-check` may receive the approved plan and minimum necessary de-identified extracts. Never send them raw participant-level data, a complete source file, or anything from a restricted-label file. When the check doesn't run, run the self-critique and disclose the exact critique-only status from `SKILL.md` Step 5.

## 3. Confirm the destination boundary

The default destination is the Drive folder the PRD lives in; don't ask for a folder. Ask only when that folder isn't the researcher's own or is shared more broadly than the plan's audience. When there is no PRD folder (the brief or PRD was shared as a local file or pasted text, or the ask came as a Slack message): if a Doc will be created, ask once for the Drive folder in the first message and run the same permissions read below, before the page; if no Doc will be created, don't ask.

Confirm the **destination ACL** and **intended audience before any write or creation**, along with the exact folder. Perform the first fresh permissions read as soon as the folder is known, before the review page, so any folder question goes in the first message; read again at creation. Each permissions read that covers effective Drive permissions, inherited access, group access when visible, and link-sharing scope. The destination must be no broader than the permitted source and plan audience.

If permissions cannot be read, or access is broader, stop before writing. Before the page, ask in the first message for a compliant destination, or for the folder's owner to narrow its sharing. If sharing changed after the page (the re-read at creation is broader), block creation and say so in the blocked result; ask no question. Never change sharing yourself or inherit a broader link-sharing policy.

## 4. Preflight every required capability

Before creating the study Doc, verify that the authenticated integration can:

1. create or import a dedicated one-tab Doc in the confirmed folder;
2. return its ID, URL, active tab ID, raw structure, and revision;
3. apply revision-bound native batch updates;
4. re-fetch and read back content and links;
5. export or render a PDF; and
6. perform the partial-artifact cleanup: retitle it “PARTIAL — …” in place, never delete it (§7).

A listed tool or successful sign-in is not proof of these capabilities. Use documented capability metadata and non-content-bearing checks. If proof requires a disposable write that was not authorized, treat the capability as unverified and block before creating the study Doc.

For capability 3, name the request-body route from §2 that the run will use: by default `publish` (or the legacy `send` helper) calling `gws`, with no write-route or partial-Doc question.

## 5. Create idempotently

Before creation, record the confirmed folder, exact approved title, and attempt timestamp. If creation or import has an ambiguous result because of a timeout, disconnect, or lost response, stop and reconcile before another write:

- fetch a known document ID when the response supplied one; or
- search only the confirmed folder using the exact folder, title, and attempt-time window, then inspect candidate IDs and contents.

Reuse one verified match. If there is no match, more than one plausible match, or no safe inspection path, block and report the uncertainty. **Never blindly retry a create or update.**

If import loses the required horizontal rule or produces another malformed structure, do the §7 cleanup (keep the Doc, retitled “PARTIAL — …”) before a new import attempt. Make at most one new attempt, through a different import route when one exists (for example, the connector's import instead of `gws`, or the reverse). If that is malformed too, block.

## 6. Bind and reconcile writes

Immediately before every normalization or formatting write:

1. fetch fresh raw JSON and its revision;
2. generate the batch against that snapshot;
3. bind it to the **required revision ID** or equivalent atomic precondition;
4. apply it through a protected request body, using the first available route in §2's order; and
5. re-fetch and verify the expected post-state.

On a revision mismatch, ambiguous response, or concurrent edit, never reuse or resend the old batch. Re-fetch the known Doc. If the expected post-state is verified, record success and do not resend. Otherwise regenerate against the new snapshot.

A material content change gets no reapproval question after the page: keep it, regenerate against the new revision, and update `APPROVED.md` to match. A formatting-only concurrent edit is reconciled the same way when approved meaning, evidence, and links remain unchanged. For a material change, rerun the critique pass on that row and list the change in the final message, saying whether it adds a claim the reviewers didn't see. Never keep or revert it silently. Block when the state cannot be reconciled.

## 7. Handle partial documents

A failed or incomplete Doc is not a deliverable. Keep it and retitle it “PARTIAL — <approved title>” in place; never delete or trash it, and ask no question about it.

Record its ID, location, and status, then give the blocked result described under “Blocked result” in `SKILL.md`, unless the workflow allows a new attempt (one re-import after a malformed import, §5). Never leave an unlabeled partial document in the stakeholder destination or return it as final.
