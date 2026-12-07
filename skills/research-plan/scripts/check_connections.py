#!/usr/bin/env python3
"""Quick Gohan + gws connection check, shown at the top of a skill run.

Shared by research-plan, mod-guide and analysis. Each skill ships its own
identical copy, because each skill is installed on its own. Keep them in sync:
tests/test_check_connections.py in every skill checks that the copies match.

What it checks (it never reads any document content):
  1. Gohan  - the gws wrapper is installed and the company VPN is reachable.
  2. gws    - gws is signed in and Google Drive answers a tiny metadata call.
              That call also returns the signed-in researcher's display name,
              which the skill uses as the researcher's name in the output.

Usage:
  python3 check_connections.py          # prints the banner
  python3 check_connections.py --json   # machine-readable result for the skill

Exit code: 0 when both are connected, 1 otherwise.

Run it outside the Claude Code sandbox: gws reads the system keychain, which
the sandbox blocks. A sandbox block is reported as such, never as "signed out".
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TIMEOUT_SECONDS = 15
DEFAULT_GWS = Path.home() / ".config" / "gohan" / "bin" / "gws"
SANDBOX_MARKERS = ("operation not permitted", "sandbox", "keychain", "keyring")

FIX_VPN = "Turn on the company VPN (Tailscale), wait about 10 seconds, then say retry."
FIX_INSTALL = "Install Gohan (the company setup tool that provides gws), then say retry."
FIX_LOGIN = "Run `gws auth login` in your Terminal, finish signing in, then say retry."
FIX_SANDBOX = "The check was blocked by the Claude Code sandbox. Re-run it outside the sandbox."


def find_gws() -> str | None:
    on_path = shutil.which("gws")
    if on_path:
        return on_path
    if DEFAULT_GWS.is_file() and os.access(DEFAULT_GWS, os.X_OK):
        return str(DEFAULT_GWS)
    return None


def run(cmd: list[str]) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, cwd=str(Path.home())
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timed out"
    except OSError as exc:
        return 126, "", str(exc)


def looks_sandboxed(text: str) -> bool:
    low = text.lower()
    return any(marker in low for marker in SANDBOX_MARKERS)


def check() -> dict:
    result = {
        "gohan": {"ok": False, "message": "", "fix": ""},
        "gws": {"ok": False, "message": "", "fix": ""},
        "researcher_name": None,
        "all_ok": False,
    }
    gohan, gws_row = result["gohan"], result["gws"]

    gws = find_gws()
    if not gws:
        gohan.update(message="Gohan: not found (no gws on PATH or at ~/.config/gohan/bin/gws)", fix=FIX_INSTALL)
        gws_row.update(message="gws: skipped (Gohan not found)")
        return result

    code, out, err = run([gws, "auth", "status"])
    combined = f"{out}\n{err}"
    if "vpn not connected" in combined.lower():
        gohan.update(message="Gohan: VPN not connected", fix=FIX_VPN)
        gws_row.update(message="gws: skipped (VPN down)")
        return result
    if code == 124:
        gohan.update(message="Gohan: no answer within 15 seconds", fix=FIX_VPN)
        gws_row.update(message="gws: skipped (Gohan didn't answer)")
        return result
    if code != 0 and looks_sandboxed(combined):
        gohan.update(message="Gohan: blocked by the sandbox", fix=FIX_SANDBOX)
        gws_row.update(message="gws: skipped (sandbox)")
        return result

    gohan.update(ok=True, message="Gohan: connected")

    signed_in = False
    try:
        signed_in = bool(json.loads(out).get("has_refresh_token"))
    except (ValueError, AttributeError):
        signed_in = '"has_refresh_token": true' in out
    if not signed_in:
        gws_row.update(message="gws: not signed in", fix=FIX_LOGIN)
        return result

    code, out, err = run(
        [gws, "drive", "about", "get", "--params", json.dumps({"fields": "user(displayName)"})]
    )
    if code != 0:
        if looks_sandboxed(f"{out}\n{err}"):
            gws_row.update(message="gws: blocked by the sandbox", fix=FIX_SANDBOX)
        else:
            gws_row.update(message="gws: signed in, but Google Drive didn't answer", fix=FIX_LOGIN)
        return result

    try:
        name = json.loads(out).get("user", {}).get("displayName") or None
    except (ValueError, AttributeError):
        name = None
    result["researcher_name"] = name
    gws_row.update(ok=True, message="gws: connected" + (f" (signed in as {name})" if name else ""))
    result["all_ok"] = True
    return result


def banner(result: dict) -> str:
    lines = ["┌─ Connection check ─────────────────────────────"]
    for key in ("gohan", "gws"):
        row = result[key]
        if row["ok"]:
            icon = "✅"
        elif "skipped" in row["message"]:
            icon = "⚪"
        elif row["fix"] == FIX_SANDBOX:
            icon = "🟡"
        else:
            icon = "🔴"
        lines.append(f"│ {icon} {row['message']}")
    lines.append("│")
    fix = result["gohan"]["fix"] or result["gws"]["fix"]
    if result["all_ok"]:
        lines.append("│ ✅ Ready: signed in, and a Drive metadata read worked. Creating, sharing and rendering the Doc are checked at delivery.")
    elif fix == FIX_SANDBOX:
        lines.append("│ 🟡 Not checked yet: the sandbox blocked the check.")
        lines.append(f"│ Fix: {fix}")
    else:
        lines.append("│ 🔴 Not ready: the final Google Doc can't be created yet.")
        lines.append(f"│ Fix: {fix}")
    lines.append("└────────────────────────────────────────────────")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()
    result = check()
    print(json.dumps(result, indent=2) if args.json else banner(result))
    return 0 if result["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
