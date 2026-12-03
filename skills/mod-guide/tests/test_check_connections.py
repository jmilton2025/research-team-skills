#!/usr/bin/env python3
"""Tests for scripts/check_connections.py (the Gohan + gws banner).

Uses a fake `gws` on PATH, so it needs no network, VPN or sign-in.
The same file ships in research-plan, mod-guide and analysis.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "scripts" / "check_connections.py"
SIBLINGS = ("research-plan", "mod-guide", "analysis")

FAKE_GWS = """#!/bin/sh
case "$FAKE_MODE" in
  vpn) echo "Error: VPN not connected" >&2; exit 1 ;;
  signed_out) [ "$1" = auth ] && echo '{"has_refresh_token": false}'; exit 0 ;;
  drive_fails) [ "$1" = auth ] && { echo '{"has_refresh_token": true}'; exit 0; }; echo "500" >&2; exit 1 ;;
  ok) [ "$1" = auth ] && { echo '{"has_refresh_token": true}'; exit 0; }
      echo '{"user": {"displayName": "Test Researcher"}}'; exit 0 ;;
esac
"""


def run_check(mode: str | None, *args: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": f"{tmp}:/usr/bin:/bin", "HOME": tmp}
        if mode is not None:
            fake = Path(tmp) / "gws"
            fake.write_text(FAKE_GWS)
            fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
            env["FAKE_MODE"] = mode
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env
        )


class CheckConnectionsTest(unittest.TestCase):
    def test_all_connected_shows_name(self):
        proc = run_check("ok")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("✅ Gohan: connected", proc.stdout)
        self.assertIn("✅ gws: connected (signed in as Test Researcher)", proc.stdout)

    def test_json_returns_researcher_name(self):
        proc = run_check("ok", "--json")
        self.assertIn('"researcher_name": "Test Researcher"', proc.stdout)

    def test_vpn_down(self):
        proc = run_check("vpn")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("🔴 Gohan: VPN not connected", proc.stdout)
        self.assertIn("Fix: Turn on the company VPN", proc.stdout)

    def test_signed_out(self):
        proc = run_check("signed_out")
        self.assertIn("🔴 gws: not signed in", proc.stdout)
        self.assertIn("gws auth login", proc.stdout)

    def test_drive_does_not_answer(self):
        proc = run_check("drive_fails")
        self.assertIn("🔴 gws: signed in, but Google Drive didn't answer", proc.stdout)

    def test_gws_missing(self):
        proc = run_check(None)
        self.assertIn("🔴 Gohan: not found", proc.stdout)

    def test_copies_match_across_skills(self):
        skills_root = SKILL_DIR.parent
        for name in SIBLINGS:
            other = skills_root / name / "scripts" / "check_connections.py"
            if other.exists():
                self.assertEqual(other.read_text(), SCRIPT.read_text(), f"{name} copy is out of sync")


if __name__ == "__main__":
    unittest.main()
