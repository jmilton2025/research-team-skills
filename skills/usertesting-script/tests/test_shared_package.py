#!/usr/bin/env python3
"""Finding 9: skills shipped company-wide must not depend on one researcher's setup, study, or people."""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
FILES = [SKILLS / "usertesting-script" / "SKILL.md", SKILLS / "usertesting-script" / "scripts" / "maze_walk.js",
         SKILLS / "report" / "SKILL.md"]
PERSONAL = [r"\bJedida\b", r"\bSean\b", r"\bP15\b", r"playwright-skill", r"style-gdoc-full\.py", r"apply_jedida_reporting",
            r"~/Documents/Claude", r"DS lists mean no screener", r"\bHer call\b"]


class SharedPackageTest(unittest.TestCase):
    def test_no_personal_setup_in_shared_skills(self):
        for f in FILES:
            text = f.read_text()
            for pat in PERSONAL:
                self.assertIsNone(re.search(pat, text), f"{f.relative_to(SKILLS)} still contains {pat!r}")

    def test_walker_loads_playwright_normally(self):
        js = (SKILLS / "usertesting-script" / "scripts" / "maze_walk.js").read_text()
        self.assertIn("require('playwright')", js)


if __name__ == "__main__":
    unittest.main()
