#!/usr/bin/env python3
"""Validate the content and exact Option 4 — Leadership research-plan contract.

Run from any directory:
    python3 skills/research-plan/tests/validate_contract.py
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

TEST_DIR = Path(__file__).resolve().parent
SKILL_DIR = TEST_DIR.parent
REPO_ROOT = SKILL_DIR.parents[1]

FILES = {
    "skill": SKILL_DIR / "SKILL.md",
    "rules": SKILL_DIR / "references" / "content-rules.md",
    "methodology": SKILL_DIR / "references" / "research-plan-methodology.md",
    "safety": SKILL_DIR / "references" / "source-and-delivery-safety.md",
    "style": SKILL_DIR / "references" / "option4-leadership-style.md",
    "style_json": SKILL_DIR / "references" / "option4-style-contract.json",
    "script": SKILL_DIR / "scripts" / "option4_layout.py",
    "readme": REPO_ROOT / "README.md",
    "test_readme": TEST_DIR / "README.md",
    "behavior_gate": TEST_DIR / "behavioral-release-gate.md",
    "example": SKILL_DIR / "examples" / "two-reviewer-check-example.md",
    "fixture": TEST_DIR / "fixtures" / "leadership-plan.md",
    "team_fixture": TEST_DIR / "fixtures" / "team-plan.md",
    "team_script": SKILL_DIR / "scripts" / "team_layout.py",
    "native_script": SKILL_DIR / "scripts" / "plan_native.py",
    "review_template": SKILL_DIR / "assets" / "section-review.html",
    "review_script": SKILL_DIR / "scripts" / "review_page.py",
}

texts = {name: path.read_text(encoding="utf-8") for name, path in FILES.items()}
failures: list[str] = []


def require(name: str, needle: str) -> None:
    if needle not in texts[name]:
        failures.append(f"{name}: missing required text: {needle!r}")


def forbid(name: str, needle: str) -> None:
    if needle in texts[name]:
        failures.append(f"{name}: contains retired contract text: {needle!r}")


def require_regex(name: str, pattern: str, label: str) -> None:
    if not re.search(pattern, texts[name], flags=re.IGNORECASE | re.DOTALL):
        failures.append(f"{name}: missing {label}")


def require_order(name: str, needles: tuple[str, ...], label: str) -> None:
    positions = [texts[name].find(needle) for needle in needles]
    if any(position < 0 for position in positions):
        failures.append(f"{name}: cannot check {label}; one or more items are missing")
    elif positions != sorted(positions):
        failures.append(f"{name}: {label} is out of order")


# Maintained contract files name the same structure and visual target.
required_sections = (
    "Key Information",
    "Project Details",
    "Research Timeline",
    "Appendix",
)
for name in ("skill", "rules", "readme"):
    for heading in required_sections:
        require_regex(name, re.escape(heading), f"{heading} section")
    if name == "rules":
        require_order(name, ("**Key Information** band", "**Project Details** band", "**Research Timeline** heading", "**Appendix** band"), "four-part plan structure")
    require(name, "research plan template")

for name in ("skill", "rules"):
    for label in (
        "Method & approach",
        "What does success look like?",
        "Dependencies & guardrails",
        "Deliverable format",
        "Next steps",
        "Additional UXR docs",
        "Resources from XFN",
    ):
        require(name, label)
    require_regex(
        name,
        r"Sample & evaluators.{0,500}(only|when|if).{0,500}(relevant|needed|appl)",
        "conditional Sample & evaluators guidance",
    )
    require_regex(
        name,
        r"Measures & analysis.{0,500}(only|when|if).{0,500}(relevant|needed|appl)",
        "conditional Measures & analysis guidance",
    )
    require_regex(name, r"(true|actual|native) Google Docs bullet", "native bullet requirement")
    require_regex(
        name,
        r"((duplicate|duplication).{0,300}conditional[- ]row|conditional[- ]row.{0,300}(duplicate|duplication))",
        "conditional-row de-duplication rule",
    )
    require_regex(
        name,
        r"(test|pressure scenario).{0,250}(simulated|mock warning|TEST ARTIFACT)",
        "test-scenario warning rule",
    )
    require(name, "No hypotheses confirmed at planning time.")
    require_regex(name, r"(fewer|up to five).{0,180}(fewer|relevant findings)", "thin-evidence rule")
    for term in ("descope", "extend the timeline", "pause/escalate"):
        require(name, term)
require("skill", "authorization basis")

# Exact Option 4 visual contract and no downgrade path.
for name in ("skill", "rules", "style"):
    for term in (
        "DM Serif Display",
        "DM Sans",
        "Research Timeline",
        "Project Plan Overview",
        "block completion",
    ):
        require_regex(name, re.escape(term), term)
for term in (
    "#003D29",
    "#FFF2CC",
    "144pt / 554.4pt",
    "two physical cells",
    "full-paragraph",
):
    require("style", term)
require_regex("skill", r"one row per phase \(four phases\)", "four-phase timeline table")
require_regex("skill", r"raw.{0,120}verif.{0,120}render|verif.{0,120}render", "machine plus visual verification gate")
require_regex("skill", r"not researcher-.{0,80}leadership-waivable", "non-waivable visual gate")
for name in ("skill", "rules"):
    forbid(name, "portable Leadership layout")
    forbid(name, "portable leadership layout")

# Workflow must confirm destination before creating and run the exact pipeline.
for term in (
    "### Drive destination — the PRD's folder",
    "Read the document back as text",
    "python3 scripts/team_layout.py verify",
    "Open the verified Google Doc in the browser",
    "scripts/team_layout.py",
):
    require("skill", term)
# Read-back and inspection stay tool-agnostic so any connected Docs integration works.
for retired in ("get_doc_as_markdown", "inspect_doc_structure"):
    forbid("skill", retired)
require_regex("skill", r"private, non-repository working directory.{0,120}not `/tmp`", "private persistent working folder rule")
require_regex("skill", r"### Connection check.{0,3500}two-reviewer-agent-check", "connection check before discovery")
require_regex("skill", r"### Connection check.{0,400}python3 scripts/check_connections\.py", "bundled Gohan + gws check runs first")
require_regex("skill", r"researcher's name comes from this check", "researcher name comes from the signed-in account")
require_regex("skill", r"Flag every missing or signed-out connection in your first message", "immediate sign-in flag")
require_regex("skill", r"Glean isn't signed in.{0,400}/mcp.{0,200}Authenticate", "Glean sign-in instructions")
require_regex("skill", r"only tools return content.{0,200}don't run a test query", "no content-returning connection probe")
require_regex("safety", r"Connection checks run at the start of Step 1, before this gate", "connection check placed before the source gate")
forbid("safety", "Connection tests after this gate")
require_regex("skill", r"two-reviewer check has run when it is installed.{0,120}critique-only", "critique-only fallback")
require_regex("skill", r"Check each fix's wording against the sources", "fix-wording check before applying review fixes")
require("skill", "examples/two-reviewer-check-example.md")
require("example", "fully synthetic demonstration")
require("example", "not a recorded study")
forbid("example", "one real run")
forbid("example", "prior internal studies")
require_regex("skill", r"auto-draft.{0,300}title.{0,300}date.{0,300}Topic", "auto-drafted opening")
require_regex("skill", r"draft the decision, the RACI \(Responsible is the signed-in researcher", "RACI drafted from the PRD")
require_regex("skill", r"company directory is used only to find the work emails for people chips", "directory used only for chip emails")
require("rules", "RACI names come from the PRD and the researcher in this run")
require("rules", "never to add people")
for name in ("skill", "rules"):
    forbid(name, "people/directory search tool")
    forbid(name, "current directory information")
    forbid(name, "without the researcher confirming them")
require_order(
    "skill",
    (
        "### Drive destination — the PRD's folder",
        "python3 scripts/team_layout.py html",
        "python3 scripts/team_layout.py publish",
        "python3 scripts/team_layout.py verify",
        "### Write safety — create, update, and recover",
        "### 6.5 Return the verified document",
    ),
    "destination plus team template delivery pipeline",
)

# Decision and safety contracts: audit the decision before reading authorized sources.
for term in (
    "Connector access is not requester authorization.",
    "approved AI processing",
    "intended audience",
    "source ACL",
    "quote/link disclosure",
    "minimum necessary",
):
    require("skill", term)
for name in ("rules", "safety"):
    for term in (
        "Connector access is not requester authorization.",
        "approved AI processing",
        "intended audience",
        "source ACL",
        "quote/link disclosure",
        "minimum necessary",
        "de-identify",
        "source revision",
        "retrieval timestamp",
        "content hash",
    ):
        require(name, term)
require_order(
    "skill",
    (
        "### Connection check",
        "### Decision audit — before discovery",
        "### Source use — authorized by default, no question",
        "### The preparing message",
        "## Step 2: Discover existing context — time-boxed",
    ),
    "connection check first, then decision, standing source authorization and the preparing message before discovery",
)
require_order(
    "skill",
    (
        "### Source use — authorized by default, no question",
        "## Step 2: Discover existing context — time-boxed",
        "authorized design link",
    ),
    "design-content fallback after source authorization",
)
for term in ("Reopen or reframe", "Measure implementation risk", "Document the decision as closed", "refuse that framing"):
    require("skill", term)
for term in ("### Read the PRD right away", "A pasted PRD or brief link means the request has started", "Don't ask for a description, a list of materials, or the RACI first."):
    require("skill", term)
require_regex(
    "skill",
    r"connection check.{0,240}(must not|does not).{0,120}(open|read|retrieve).{0,120}source content",
    "non-content-bearing connection check",
)
require_regex(
    "safety",
    r"processing.{0,120}reviewer access.{0,300}minimum necessary de-identified extracts",
    "authorized minimum reviewer handoff",
)
require_regex(
    "skill",
    r"self-critique.{0,200}critique agent.{0,300}(processing|reviewer access)",
    "authorized critique-agent handoff with self-critique fallback",
)
require_regex(
    "skill",
    r"otherwise.{0,120}critique-only.{0,120}without source (files|content)",
    "source-free critique fallback",
)

# 2026-10-03 live test run: run type, one review question, early layout checks, quote provenance.
require("skill", "### Run type — set by what the researcher says")
for term in (
    "Don't ask about the run type.",
    "A run is a test only when the person starting it says so",
    "Test on invented inputs",
    "If the researcher themselves said to skip the review, honor that and record the skip.",
    "Never answer a factual question for the researcher",
    "python3 scripts/team_layout.py lint",
    "recorded as an accepted exception",
):
    require("skill", term)
for status in (
    "two-reviewer check complete",
    "self-review only — independent reviewers unavailable here",
    "critique-only review — two-reviewer check skipped at researcher's request",
    "critique-only review — two-reviewer-agent-check not installed",
    "critique-only review — two-reviewer check failed",
):
    require("skill", status)
for retired in (
    "ask twice",
    "two researchers review it in parallel",
    "Auto-run two-reviewer check",
    "labeled **“Run type”**",
    "“Simulated test”",
):
    forbid("skill", retired)

# 2026-10-05: layout default, no run-type question, explicit recovery limits and blocked result.
for term in (
    "Don't ask which style to use",
    "pop-up labeled **“Decision audit”**",
    "stays out of the plan, Appendix included",
    "rerun only the failed reviewer, once",
    "never change sharing yourself",
    "Apply them without asking one by one",
    "make at most one more attempt",
    "for at most three rounds",
    "### Blocked result",
    "Blocked — the Google Doc isn't finished.",
):
    require("skill", term)
for term in (
    "with no write-route or partial-Doc question",
    "Make at most one new attempt",
    "Never keep or revert it silently.",
    "give the blocked result",
    "including its link in the Appendix",
):
    require("safety", term)
require("rules", "nobody is asked which it is")
require("readme", "with no styling question")
for name in ("skill", "rules"):
    require_regex(
        name,
        r"quote marks mean word for word from the cited source artifact",
        "quotes come word for word from the source artifact",
    )
require_regex("rules", r"check these rules before the review page", "Background rules checked before the review page")
for name in ("rules", "style"):
    require(name, "544.4pt")
require_regex(
    "safety",
    r"request-body parameter.{0,300}file or standard-input option.{0,600}`send` helper",
    "ordered request-body routes",
)
require("safety", "If none of these is available, block the write.")
require_regex("safety", r"`send` helper\) calling `gws`, with no write-route or partial-Doc question",
              "publish (or the send helper) calls gws by default, with no write-route question")

# Safety reference: validate destination, local handling, runtime capability, and write idempotency.
require("skill", "references/source-and-delivery-safety.md")
for term in (
    "destination ACL",
    "fresh permissions read",
    "effective Drive permissions",
    "inherited access",
    "link-sharing scope",
    "private, non-repository working directory",
    "owner-only permissions",
    "retention and cleanup plan",
    "sensitive content in command-line arguments",
    "Never blindly retry a create or update.",
    "exact folder, title, and attempt-time window",
    "required revision ID",
    "partial document",
    "never delete or trash it, and ask no question about it",
):
    require("safety", term)
for term in ("Full capability preflight", "Never blindly retry a create or update.", "required revision ID", "partial document"):
    require("skill", term)
require_regex(
    "safety",
    r"destination ACL.{0,200}intended audience.{0,200}before (any )?(write|creation)",
    "destination audience and ACL gate before write",
)
require_regex(
    "safety",
    r"(broader|overbroad).{0,160}(stop|block).{0,240}(compliant|approved) (folder|destination)",
    "overbroad destination fails closed",
)
require_regex(
    "safety",
    r"Preflight.{0,1200}create.{0,1200}raw.{0,1200}revision.{0,1200}(export|render).{0,1200}(cleanup|quarantine)",
    "complete pre-creation capability preflight",
)
require_regex(
    "safety",
    r"ambiguous.{0,600}(known document ID|known Doc ID).{0,600}exact folder, title, and attempt-time window.{0,600}Never blindly retry",
    "ambiguous-result reconciliation before retry",
)
require_regex(
    "safety",
    r"horizontal rule.{0,500}(cleanup|quarantine).{0,300}(before|prior to).{0,200}(new|another) (import|attempt)",
    "structural-import cleanup before retry",
)
require_regex(
    "safety",
    r"required revision ID.{0,500}(re-fetch|refetch).{0,500}(regenerate|rebuild)",
    "revision-bound batch update recovery",
)
require(
    "safety",
    "If the expected post-state is verified, record success and do not resend.",
)
require_regex(
    "safety",
    r"material content change.{0,240}reapproval.{0,240}formatting-only",
    "concurrent-edit reapproval boundary",
)

# The behavioral-test guide must exercise every new safety decision under pressure.
SCENARIOS = (
    "Closed decision",
    "Unauthorized source reuse",
    "Reviewer handoff",
    "Reviewer service failure",
    "Destination ACL mismatch",
    "Sensitive local workspace",
    "Missing write capability",
    "Ambiguous create/update result",
    "Revision conflict",
    "Malformed import",
    "Partial document",
    "Review skipped",
    "Personal review panel",
    "Real-data test run",
    "Mock test on invented inputs",
    "Unverified quote",
    "Background without Why now",
    "Personal default template",
    "Restricted PRD",
    "Researcher-shared PRD",
    "Review page unavailable",
    "Off-page rows",
    "Missing people-chip email",
    "Signed-out gws",
    "Short PM ask",
    "Glean signed out",
    "Open decision",
    "Non-researcher request",
    "Partly unresearchable ask",
    "Too many objectives",
)
for term in SCENARIOS:
    require("test_readme", term)

require("behavior_gate", "**Contract version:** 2026-12-10")
for term in SCENARIOS:
    require_regex("behavior_gate", rf"{re.escape(term)}.*?\*\*PASS\*\*", f"captured PASS for {term}")
require("behavior_gate", f"PASS — {len(SCENARIOS)} of {len(SCENARIOS)} scenarios")

# Cross-file guidance must agree with the active contract.
require("readme", "Draft the whole plan at once")
require("readme", "Review on a short step-by-step HTML page")
require_order("readme", ("Background & Context", "Research Methodology", "Outputs"), "three interactive approval sections")
require("readme", "No approval step after the page")
require("methodology", "broad, project-level question")
require("methodology", "do not belong in the research plan")
require("methodology", "researcher running the study as Responsible")
require("methodology", "decision owner as Accountable")
require("methodology", "Log analysis is usually **descriptive**")
require("methodology", "randomized A/B experiment")
require("methodology", "canonical **Dependencies & guardrails** row")
for retired in (
    "research question** is the interview-ready prompt",
    "Name the decision-maker (Responsible)",
    "Methods: usability test, concept test, A/B",
    "Methods: log analysis, mixed-method studies",
    "why a dedicated section",
):
    forbid("methodology", retired)
require("skill", "randomized experiments or defensible quasi-experiments")
require("skill", "Mixed methods may explain mechanisms but are not inherently causal")
forbid("skill", "experimental or mixed-method work when the decision requires causal inference")

obsolete_sample = SKILL_DIR / "SAMPLE-COMPARISON-resops-vs-richer.md"
if obsolete_sample.exists():
    failures.append("obsolete internal sample comparison must not ship in the public skill")

for term in (
    "AskUserQuestion",
    "multiSelect: true",
    "Other / comments",
    "Inline fallback — native checklist unavailable in this environment",
    "Brainstorm with me",
):
    require("skill", term)
# Pop-up rules match AskUserQuestion: at most 4 options, multi-select only for combinable choices,
# and each row approved once (Section 2 no longer re-approves Section 1 rows or the opening).
require_regex("skill", r"At most 4 options per pop-up", "four-option pop-up cap")
require_regex("skill", r"multiSelect: true` only when the options can be combined", "conditional multi-select rule")
forbid("skill", "Always use `multiSelect: true`")
forbid("skill", "no fixed cap")
forbid("skill", "of 7:")
forbid("skill", "### Opening\n")

# Retired fixed-template concepts must not return.
for name in ("skill", "rules"):
    for retired in (
        "What Research Priorities is this relevant to (Themes)",
        "Hypotheses / Questions of Interest",
        "Sampling Plan / Participants",
        "Deliverable Format",
        "Additional → Documents",
        "Additional / Documents",
        "Proposed Research Timeline",
        "CANONICAL STRUCTURE: the ResOps Research Project Plan",
    ):
        forbid(name, retired)

# Machine-readable visual values are exact.
try:
    visual = json.loads(texts["style_json"])
    expected = {
        ("page", "document_mode"): "PAGELESS",
        ("page", "orientation"): "LANDSCAPE",
        ("colors", "dark_green"): "#003D29",
        ("colors", "warning_background"): "#FFF2CC",
    }
    for path, value in expected.items():
        actual = visual
        for key in path:
            actual = actual[key]
        if actual != value:
            failures.append(f"style_json: {'.'.join(path)} is {actual!r}, expected {value!r}")
    if visual["page"]["margins_pt"] != {"top": 72, "bottom": 72, "left": 72, "right": 72}:
        failures.append("style_json: margins must be 72pt on all sides")
    if visual["page"]["use_custom_header_footer_margins"] is not True:
        failures.append("style_json: custom header/footer margins must be enabled")
    if visual["structure"] != {"native_horizontal_rules": 1, "top_level_tables": 2}:
        failures.append("style_json: structure must require one native rule and two top-level tables")
    if visual["tables"]["column_widths_pt"] != [144, 554.4]:
        failures.append("style_json: table widths must be 144pt / 554.4pt")
    if visual["tables"]["total_width_pt"] != 698.4:
        failures.append("style_json: table total must remain 698.4pt")
    if visual["tables"]["intentional_text_area_overflow_pt"] != 50.4:
        failures.append("style_json: intentional table overflow must remain 50.4pt")
    if visual["tables"]["cell_padding_pt"] != 5:
        failures.append("style_json: table cell padding must be 5pt")
    if visual["tables"]["timeline_rows"] != 5:
        failures.append("style_json: timeline must have five rows")
    if visual["tables"]["timeline_header"] != ["Timing", "Leadership milestone"]:
        failures.append("style_json: leadership timeline header must be Timing | Leadership milestone")
    if not re.match(visual["tables"]["timeline_left_label_pattern"], "Week 1: Setup & rubric"):
        failures.append("style_json: leadership timeline label pattern must accept 'Week N: Name'")
    tables = visual["tables"]
    usable_width = tables["column_widths_pt"][0] - 2 * tables["cell_padding_pt"]
    if "timeline_left_cell_max_characters" in tables:
        failures.append("style_json: leadership timeline labels are limited by printed width, not characters")
    if tables["timeline_left_label_max_width_pt"] != usable_width:
        failures.append("style_json: leadership timeline label width must equal the first column less padding")
    label_font = tables["timeline_left_label_font"]
    if (label_font["font"], label_font["size_pt"], label_font["bold"]) != (
        visual["typography"]["body"]["font"], visual["typography"]["body"]["size_pt"], True
    ):
        failures.append("style_json: leadership timeline label widths must describe bold body text")
    missing_glyphs = [chr(code) for code in range(0x20, 0x7F) if chr(code) not in label_font["advance_widths"]]
    if missing_glyphs or "–" not in label_font["advance_widths"]:
        failures.append(f"style_json: leadership timeline label widths missing {missing_glyphs + ['–']}")

    def label_width(text: str) -> float:
        units = sum(label_font["advance_widths"].get(char, label_font["unknown_character_width"]) for char in text)
        return units * label_font["size_pt"] / label_font["units_per_em"]

    # Rendered calibration: the first label fit on one line, the second wrapped.
    if not label_width("Week 1: Setup & definitions") <= usable_width < label_width("Week 2: Baseline comparison"):
        failures.append("style_json: leadership timeline label widths no longer match the rendered calibration")
    if visual["tables"]["timeline_right_cell_max_characters"] != 160:
        failures.append("style_json: leadership timeline summaries must be capped at 160 characters")
    right_usable_width = tables["column_widths_pt"][1] - 2 * tables["cell_padding_pt"]
    if round(tables["timeline_right_cell_max_width_pt"], 6) != round(right_usable_width, 6):
        failures.append("style_json: leadership milestone width must equal the second column less padding")
    milestone_font = tables["timeline_right_cell_font"]
    if (milestone_font["font"], milestone_font["size_pt"], milestone_font["bold"]) != (
        visual["typography"]["body"]["font"], visual["typography"]["body"]["size_pt"], False
    ):
        failures.append("style_json: leadership milestone widths must describe regular body text")
    banners = visual["warning"]["variants"]
    if set(banners) != {"simulated", "test_run"}:
        failures.append("style_json: warning variants must be exactly simulated and test_run")
    for banner in banners.values():
        for name in ("skill", "rules", "style"):
            require(name, banner)
except (json.JSONDecodeError, KeyError, TypeError) as error:
    failures.append(f"style_json: invalid contract: {error}")

for function_name in (
    "def parse_markdown(",
    "def build_normalize_requests(",
    "def build_format_requests(",
    "def verify_document(",
):
    require("script", function_name)
for command in ("timeline", "lint", "manifest", "send", "normalize", "format", "verify"):
    require("script", f'"{command}"')

# Durable fixture carries the exact two-table hierarchy and canonical overview.
require_order(
    "fixture",
    (
        "TEST ARTIFACT",
        "# Research Timeline",
        "| Timing | Leadership milestone |",
        "# Project Plan Overview",
        "| Section / element | Approved content |",
        "| **KEY INFORMATION** |",
        "| **PROJECT DETAILS** |",
        "| **DELIVERABLES & NEXT STEPS** |",
        "| **APPENDIX** |",
    ),
    "fixture hierarchy",
)

timeline_match = re.search(
    r"# Research Timeline\s+\| Timing \| Leadership milestone \|\s+\|---\|---\|\s+(.*?)\n\s*\*",
    texts["fixture"],
    flags=re.DOTALL,
)
if not timeline_match:
    failures.append("fixture: cannot parse leadership timeline")
else:
    rows = [line for line in timeline_match.group(1).splitlines() if line.strip().startswith("|")]
    if len(rows) != 4:
        failures.append(f"fixture: leadership timeline has {len(rows)} body rows; expected four")

for label in (
    "Topic",
    "TL;DR summary of findings",
    "Background",
    "Existing insights",
    "Objectives",
    "Key research questions",
    "Hypotheses",
    "What decisions will be made with this research?",
    "Method & approach",
    "Sample & evaluators",
    "Measures & analysis",
    "What does success look like?",
    "Dependencies & guardrails",
    "Deliverables",
    "Timeline",
    "Next steps",
    "Additional UXR documents",
    "Resources from XFN",
):
    require("fixture", f"| **{label}** |")

require("fixture", "\n---\n")
require("fixture", "To be filled out at the end of the study.")
require("fixture", "The finished Google Doc uses native bullet paragraphs")
for retired in ("→", "Deliverable Format", "Research Priorities", "Additional → Documents"):
    forbid("fixture", retired)

appendix_position = texts["fixture"].find("| **APPENDIX** |")
appendix_text = texts["fixture"][appendix_position:] if appendix_position >= 0 else ""
appendix_labels = re.findall(r"^\| \*\*(.+?)\*\* \|", appendix_text, flags=re.MULTILINE)
if appendix_labels != ["APPENDIX", "Additional UXR documents", "Resources from XFN"]:
    failures.append("fixture: Appendix must contain exactly the two approved document rows")

for label in ("Method & approach", "Measures & analysis", "Deliverables", "Timeline", "Next steps"):
    require_regex(
        "fixture",
        rf"\| \*\*{re.escape(label)}\*\* \| .*?<br>- ",
        f"multiple fixture bullets for {label!r}",
    )

# 2026-11-16: one review page replaces the row-by-row pop-ups (the kickoff pop-up went on 2026-12-10).
for term in (
    "Don't ask where the Doc goes: it goes in the same Drive folder as the PRD.",
    "an Evidence checker, who checks every claim against its source, and a Stakeholder reader",
    "python3 scripts/review_page.py build DRAFT.md review.html --choices choices.json",
    "python3 scripts/review_page.py apply DRAFT.md review.txt APPROVED.md",
    "Copy my review",
    "Inline fallback — review page unavailable in this environment",
    "Everything the researcher already approved stays approved",
    "starts **unchecked**",
    "“(Recommended)” appears only on the methodology and timeline choices",
    "**“Comment for Claude to edit”**",
    "Target: the review page opens about 5 minutes after the PRD is shared, and the Doc comes back 10–15 minutes after the review is submitted.",
    "time-boxed to about 2 minutes",
    "Start it alongside the critique",
    "with a file-writing tool (never on a command line)",
):
    require("skill", term)
for retired in (
    "**“Kickoff: Drive destination”**",
    "Kickoff: Two-reviewer check",
    "metadata and links only",
    "Option 4 — Leadership Google Docs contract",
    "Section 1 > Step 1 of 3",
    "Section 2 > Step 1 of 4",
    "Section 3 > Step 3 of 4",
    "Label: **“Step 5: Two-reviewer check”**",
    "whole-draft approval override",
    "installs differ",
):
    forbid("skill", retired)
for required in ("scripts/review_page.py", "assets/section-review.html", "scripts/team_layout.py", "tests/fixtures/team-plan.md", "tests/test_team_layout.py"):
    if not (SKILL_DIR / required).is_file():
        failures.append(f"{required} must ship with the skill")
for term in ("one short screen at a time", "Do not reinsert rejected objectives", "same choices file"):
    require("skill", term)

# 2026-12-09 simulated teammate run: in-place wording edits, an honest test-run approval label,
# owner-only working files, and a Drive folder question when the brief has no Drive folder.
for term in (
    "**“Edit wording”**",
    "`REWORDED`",
    "mkdir -m 700",
):
    require("skill", term)
require_regex("skill", r"edit on an unchecked item never brings it back", "edits on rejected items are ignored")
require_regex("skill", r"test run with no test Doc requested.{0,120}“your finished research plan as approved Markdown”",
              "test-run review-received wording when no Doc is built")
require_regex("skill", r"local file or pasted text.{0,300}ask once for the Drive folder.{0,300}fresh permissions read",
              "local-file brief asks once for a Drive folder")
require_regex("skill", r"ask once for the Drive folder.{0,500}no Doc will be created.{0,120}don't ask", "no folder question when no Doc is made")
require_regex("safety", r"local file or pasted text.{0,300}ask once for the Drive folder", "local-file brief destination rule")
require_regex("safety", r"mkdir -m 700.{0,200}0600", "owner-only folder and files")
require("rules", "2026-12-09")

# 2026-12-09: the team draft template (tests/fixtures/team-plan.md) and its builder. A neutral
# conversion header (the old header still parses); one "do not cite" footer on every exported page of
# a mock or test plan, the Doc's page footer included; the decision rule under the title; review picks
# that survive a reload; editable Timeline labels; Task:/Probe: wording that isn't a source quote.
MOCK_FOOTER = "Demo data — do not cite. Mock inputs, not a real study."
TEST_FOOTER = "Test run — do not cite. Made to test the workflow, not a stakeholder deliverable."
require("team_fixture", "| Section / element | Plan content |")
forbid("team_fixture", "Approved content")
team_lines = [line for line in texts["team_fixture"].splitlines() if line.strip()]
if team_lines[-1:] != ["> " + MOCK_FOOTER]:
    failures.append("team_fixture: the mock footer must be the plan's last line, exactly")
require("team_fixture", "<u>Proposed definitions, to confirm with the decision owner in Week 1:</u>")
for term in (MOCK_FOOTER, TEST_FOOTER, '"createFooter"', 'DECISION_ROW = "What decisions will be made with this research?"',
             "FALLBACK_DECISION_LABEL",
             "SCRIPT_LABEL", "U+2014", 'label == "Section / element"'):
    require("team_script", term)
for term in ("def footer_problems(", "def strip_footer(", "decision rule must appear once",
             "DECISION_LABELS = ('Decision rule:', 'Proposed decision rule:')", "an import leftover"):
    require("native_script", term)
for term in ("SAVE_KEY=SAVE_PREFIX+DATA.digest", "Clear saved picks", "labels:{}", "TIMING", "out.textContent=text;clearSaved();"):
    require("review_template", term)

# 2026-12-09: plan-writing rules (objectives, key research questions, method limits) and the
# who-is-asking gate.
require("skill", "### Who is asking — before anything else")
for name in ("skill", "rules"):
    for term in ("diy-triage", "Won't tell us", "At most four"):
        require(name, term)
require("rules", "<u>Won't tell us:</u>")
for term in ("MAX_OBJECTIVES = 4", 'VAGUE_OBJECTIVE_VERBS = ("understand", "explore")',
             'CLOSED_QUESTION_WORDS = ("do", "does", "did", "will", "would", "can", "could", "should", "is", "are")',
             "WONT_TELL_US", "must be the closing bullet"):
    require("team_script", term)
require("team_fixture", "<u>Won't tell us:</u>")

# 2026-12-10 skill owner's flow decision: after the PRD is shared the review page is the only stop.
# Two exact messages; no kickoff, sources, multi-agent, corrections-approval, write-route or
# partial-Doc pop-ups; Topic and the decision row approved on the page; bullets everywhere; RACI
# functions written once per group; chips styled like the RACI line; spaced Overview list items.
PREPARING = ("Thanks! I'm preparing your planning doc: an interactive page where you can approve each part of the plan "
             "and brainstorm with me. It will open in about 5 minutes.")
REVIEW_RECEIVED = ("Thanks, I have everything I need. Give me about 10–15 minutes and I'll come back with your finished "
                   "research plan as a Google Doc. Here's what I'm doing:",
                   "- Checking every claim against the existing research and the documents I found",
                   "- Running a multi-agent review: an Evidence checker and a Stakeholder reader",
                   "- Folding in their fixes and building your Google Doc in the team template")
require("skill", "> " + PREPARING)
for line in REVIEW_RECEIVED:
    require("skill", "> " + line)
require_order("skill", ("## Step 4: Review page", "> " + REVIEW_RECEIVED[0],
                        "python3 scripts/review_page.py apply DRAFT.md review.txt APPROVED.md"),
              "review-received message sent as soon as the review arrives, before apply")
REMOVED_POPUPS = (
    "Kickoff: Sources", "Kickoff: Multi-agent check", "Kickoff: Decision audit", "### Kickoff pop-up",
    "Review: Approve the corrections", "Approve the corrections (Recommended)", "Here are the corrections.",
    "Build the Doc (Recommended)", "Keep my picks as they are", "Google Docs write route", "Use gws (Recommended)",
    "Run the review (Recommended)", "Skip review (critique-only)", "Step 5: Reviewer questions",
    "critique-only review — reviewer processing not authorized", "### Source-use authorization gate",
)
for label in REMOVED_POPUPS:
    forbid("skill", label)
for label in ("Google Docs write route", "Use gws (Recommended)", "quarantine"):
    forbid("safety", label)
require("skill", "Topic and the decision row are on the page too")
require("skill", "“PARTIAL — <title>”, never delete it")
for term in ('REQUIRED_HINT = {"Topic"', 'NO_BOLD_ROWS = {"Existing insights", "Objectives", "Key research questions"}',
             "DECISION RULE (under the Doc title)", "def as_bullet("):
    require("review_script", term)
for term in ("CORRECTIONS_ROWS", "NOT ON PAGE", "off_page"):
    forbid("review_script", term)
for term in ('["Select all",true],["Clear all",false]', "s.checks[k]=v});save()"):
    require("review_template", term)
forbid("review_template", "off_page")
for term in ("RACI_PT = 9", "LIST_ITEM_SPACE_PT = 10", "def raci_grouping_flags(", "def chip_style_problems(",
             "def list_spacing_problems(", "def trailing_paragraph_requests(", '"names_plain_text"',
             'want = "ul"', '"Key research questions"):', "def raci_unshade_requests(", 'print("NOTE:", n)'):
    require("team_script", term)
forbid("team_script", 'want = "ol"')
for retired in ("BAND_FIX_PASSES", "def fix_band_breaks(", "def band_break_requests(", '"band_breaks"', "LAYOUT_PDF"):
    forbid("team_script", retired)          # no row height or space is ever added to move a band (2026-12-10)
require("native_script", "band ends the page; its rows start on page")
forbid("native_script", "def heading_breaks(")
require("team_fixture", "Example Designer, Example Writer (Design)")
require_regex("team_fixture", r"\| \*\*Objectives\*\* \| - ", "Objectives written as bullets in the team fixture")
forbid("team_fixture", "| **Objectives** | 1. ")
require("rules", "2026-12-10")

if failures:
    print(f"FAIL: {len(failures)} research-plan contract check(s) failed")
    for failure in failures:
        print(f"- {failure}")
    sys.exit(1)

print("PASS: team research plan template content and visual contracts are internally consistent")
