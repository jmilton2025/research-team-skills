# Install the Research Team Skills

## Install from GitHub

Keep the checkout somewhere permanent: Claude Code reads the skills through links, not copies. You need Git, Bash and Python **3.9 or later**. The `/analysis` scripts and install smoke use only the Python standard library; there is no `pip install` step.

```bash
git clone https://github.com/jmilton2025/research-team-skills.git "$HOME/research-team-skills" &&
  cd "$HOME/research-team-skills" &&
  python3 -B tests/test_analysis_install.py -v &&
  ./install.sh
```

The smoke test uses a disposable home; only `./install.sh` installs into your account. For a pre-merge review, add `--branch BRANCH_NAME` to `git clone`, using the branch your teammate shared. If the smoke test is absent, check the revision before installing. For a downloaded or manually placed checkout, run `bash ./install.sh` from its root. **Use the same installer; don't copy `SKILL.md` or create links with `ln -sf`.** The scripts, references and fixtures must stay together.

Open a new Claude Code session and type `/`. Look for `/analysis`, `/research-plan`, `/mod-guide`, `/report`, `/two-reviewer-agent-check`, `/usertesting-plan`, `/usertesting-script`, `/usertesting-html` and `/usertesting-orchestrator`.

### What the installer changes

- Installs those nine directory links under `~/.claude/skills/`. Correct links are left alone. It does not sign in, edit Claude settings, or remove unrelated skills. If `~/.claude/skills` itself links to this checkout’s skills directory, nothing needs changing; if it links elsewhere, installation stops rather than modifying that collection.
- If a name is occupied by a personal directory, file, or different link (even a broken one), the installer moves **that entry**, not the link's target, to a fresh `~/.claude/skill-backups/<skill>.<unique-id>/<skill>` and prints the path. A later install cannot overwrite or nest into an earlier backup. Older `*.bak` entries are left alone.

## Before the first live `/analysis` run

| Need | Set up or confirm |
| --- | --- |
| **Google account** | Install Gohan, connect to the company VPN and run `gws auth login` **in your own Terminal**, outside the Claude Code sandbox. Use your own approved research account. `gws` must be on `PATH` or at `~/.config/gohan/bin/gws`. Keep credentials in the normal per-user setup/keychain, never in the clone, fixtures, or CI. |
| **Sheets, Docs and Drive** | The default delivery is **one coded Google Sheet first**, then **one findings Google Doc** linked to that Sheet. The signed-in account needs Sheets and Docs create/update/read-back capabilities, and Drive access to find, create and verify files in **your own My Drive** (or a folder you name). An approved Sheets/Docs connector can perform creation in place of the bundled `gws` writers. |
| **Privacy and placement** | `/analysis` does not ask for approval or a folder. It deidentifies the data as P01, P02, P03 ... before reading it (Google Sheet tabs and CSV exports through its own script, which drops the identifier columns it recognizes by header and swaps the participants' names it was given for case keys; it is a strong first pass, not a guarantee, so Claude confirms the kept columns and checks the stripped copy before analysis; a transcript or pasted text can't be stripped by the script, so it reaches the chat as written and `/analysis` says so in its opening line), and creates the Sheet and the Doc **private in your own My Drive**; you get both links to move or share. Creation waits for [source-bound validation](skills/analysis/references/source-integrity.md) and final QA; links come only after read-back. See [delivery rules and offline fallbacks](skills/analysis/references/delivery-routing.md). |

For a **live, metadata-only** connection check, run this from your Terminal (not as part of installation or the smoke test):

```bash
python3 "$HOME/.claude/skills/analysis/scripts/check_connections.py"
```

The banner checks Gohan/`gws` and the signed-in Drive identity. A green banner does **not** prove write access to a particular folder or successful Sheet/Doc delivery. A sandbox/keychain block is not a sign-out; run the check outside the sandbox before changing authentication.

## Verify offline, from any directory

```bash
python3 -B "$HOME/research-team-skills/tests/test_analysis_install.py" -v
```

Use your clone's path if different. The smoke installs twice in a disposable `HOME`, checks the nine skill links and `/analysis` reference paths, and runs the installed CLIs from a separate study directory. It deidentifies an independent synthetic CSV, freezes its intake digest and block map, recomputes Codebook support, and checks the installed Sheet and findings validators against the source. A missing source, an invented result in a blank diary day, and a mismatched finding must fail; the restored input must pass again. No Claude session, VPN, Google authentication or live files are needed. To run a helper yourself from a study directory, use its installed path, e.g. `python3 "$HOME/.claude/skills/analysis/scripts/sheet_contract.py" --help`.

## Other team skills

Skills that deliver a Google Doc, including `/research-plan` and `/mod-guide`, need Docs create, batch-update and export access. `/research-plan`, `/mod-guide` and `/usertesting-script` check for `gws` at the start. To read a linked PRD or plan through Glean, authenticate Glean from `/mcp` in Claude Code; alternatively, paste authorized text. Glean is not needed for the offline smoke. The `/research-plan` interactive review page ships in the skill and needs only a local browser. Before `/mod-guide` creates a Doc, its page check needs Poppler (`pdftohtml` and `pdftoppm`); on a Mac, run `brew install poppler`.

`/report` builds its deck with Claude Slides (the artifacts tools in Claude), so the default deck needs no Google sign-in. Reading a linked Google Doc needs a Google Docs or company-search connector (or paste authorized text). The Google Slides fallback and an optional Google Doc need Drive plus Slides or Docs access, and are created private. Its pre-delivery review uses `/two-reviewer-agent-check` (installed with this repo) and Python 3.9 or later for `scripts/review_gate.py`.

## Update or uninstall

Update **between** runs. From the checkout, run `git pull --ff-only`, then rerun the smoke and `./install.sh`. Existing links pick up changed files immediately; rerunning the installer links any newly listed skills. If you update while a `/research-plan` run is open, restart that run so it reads the new files. If you still have the older `/multi-agent-check` name, remove it only after checking that it is an obsolete link into this checkout, not a personal skill.

To remove one team link, run this **from the checkout root** (change `skill` for another command). The guard leaves personal files, directories and links to other checkouts alone:

```bash
skill=analysis
dst="$HOME/.claude/skills/$skill"
if [ -L "$dst" ] && [ "$dst" -ef "$PWD/skills/$skill" ]; then unlink "$dst"; fi
```

To restore a personal version, select the specific saved entry printed by the installer and move it back to its original name **only after that name is free**, including of dangling links. A relative symlink regains its original meaning there. No backups are restored or deleted automatically.

For the self-serve DIY skills, see [diy-research-skills](https://github.com/jmilton2025/diy-research-skills).
