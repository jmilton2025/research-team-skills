#!/usr/bin/env python3
"""Build and check the research plan Google Doc in the team's research plan template design.

The design follows the team's standard research plan (gray pipe breadcrumb, dark-green serif
title, RACI with people chips, Project Plan Overview with Key Information / Project Details /
Appendix bands, a Phase x Week timeline table, and Appendix file chips). Everything it needs is
bundled here: no personal template, reference Doc, or local script is required.

  team_layout.py lint APPROVED.md                 # layout failures, content-rule flags, quotes to confirm
  team_layout.py html APPROVED.md plan.html       # the import-ready HTML
  team_layout.py publish plan.html --name "Title" --folder FOLDER_ID --people people.json [--gws PATH]
  team_layout.py verify final-doc.json APPROVED.md

`publish` imports the HTML into the confirmed Drive folder, sets landscape pages, fixed column
widths and cell padding, clears stray highlight on divider lines, then replaces RACI names with
people chips (needs each person's work email in people.json) and Google file links in the
Appendix with file chips. It prints the new Doc ID and URL. `verify` re-reads the Doc and checks
the structure, chips, and that every Appendix item is clickable.
"""
from __future__ import annotations

import argparse
import html as H
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

OVERVIEW, TIMELINE = "# Project Plan Overview", "# Research Timeline"
BANDS = {"KEY INFORMATION": "Key Information", "PROJECT DETAILS": "Project Details", "APPENDIX": "Appendix"}
REQUIRED = ["Topic", "TL;DR Summary of findings", "Background", "Existing insights", "Objectives",
            "Key research questions", "Hypotheses", "What decisions will be made with this research?",
            "Method & approach", "What does success look like?", "Dependencies & guardrails",
            "Deliverable format", "Next steps", "Additional UXR docs", "Resources from XFN"]
APPENDIX_ROWS = ["Additional UXR docs", "Resources from XFN"]
BANNERS = ("⚠️ TEST ARTIFACT — mock inputs, not a real study. Do not use as a deliverable.",
           "⚠️ TEST RUN — real, authorized inputs, created to test the workflow. Not a stakeholder deliverable.")
TIMING = re.compile(r"^(Weeks?|Days?|Months?) (\d+)(?:\s*[–-]\s*(\d+))?: (.+)$")
QUOTE = re.compile(r'"([^"]+)"|“([^”]+)”')
GWS_FALLBACK = Path.home() / ".config" / "gohan" / "bin" / "gws"
PAGE_W, PAGE_H, MARGIN = 792, 612, 54          # landscape letter, 0.75in margins
OVERVIEW_COLS, TIMELINE_LABEL_COL = [150, 534], 160
GREEN, GRAY, LIGHT_GREEN, CHIP = "#003D29", "#D9D9D9", "#D9EAD3", "#E8EAED"


class LayoutError(ValueError):
    pass


def cells(line: str) -> list[str]:
    return [s.strip().replace(r"\|", "|") for s in re.split(r"(?<!\\)\|", line.strip()[1:-1])]


def cell_lines(value: str) -> list[str]:
    return [s.strip() for s in re.split(r"\s*<br\s*/?>\s*", value) if s.strip()]


def plain(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"</?u>|\*\*|\*", "", text).strip()


def parse(markdown: str) -> dict:
    lines = markdown.splitlines()
    try:
        o = lines.index(OVERVIEW)
        t = lines.index(TIMELINE, o + 1)
    except ValueError as exc:
        raise LayoutError("Expected '# Project Plan Overview' then '# Research Timeline'") from exc
    pre = [s for s in lines[:o] if s.strip() and not s.lstrip().startswith("<!--")]
    title = next((s[2:].strip() for s in pre if s.startswith("# ")), "")
    crumb = next((s.strip() for s in pre if not s.startswith(("#", "-", ">", "Last updated"))), "")
    updated = next((s.strip() for s in pre if s.startswith("Last updated")), "")
    raci = [s[2:].strip() for s in pre if s.startswith("- ")]
    banner = next((plain(s.lstrip("> ").strip()) for s in pre if "⚠️" in s), None)
    rows, band = [], ""
    for s in lines[o + 1:t]:
        if not s.strip().startswith("|"):
            continue
        pair = cells(s)
        label = pair[0].strip("*").strip()
        if re.fullmatch(r":?-{3,}:?", label) or label == "Section / element":
            continue
        if label in BANDS:
            band = label
            continue
        if len(pair) != 2:
            raise LayoutError(f"Overview row needs two cells: {label}")
        rows.append({"band": band, "label": label, "lines": cell_lines(pair[1])})
    milestones, note = [], ""
    for s in lines[t + 1:]:
        if s.strip().startswith("|"):
            pair = cells(s)
            if pair[0] == "Timing" or re.fullmatch(r":?-{3,}:?", pair[0]):
                continue
            milestones.append({"label": pair[0], "text": pair[1] if len(pair) > 1 else ""})
        elif s.strip().startswith("*") and s.strip().endswith("*"):
            note = s.strip().strip("*").strip()
    return {"crumb": crumb, "title": title, "updated": updated, "raci": raci, "banner": banner,
            "rows": rows, "milestones": milestones, "note": note}


def items(row: dict) -> list[str]:
    return [l for l in row["lines"] if not is_subhead(l)]


def is_subhead(line: str) -> bool:
    return bool(re.fullmatch(r"(<u>)?\*\*[^*]+\*\*(</u>)?", line.strip()))


def lint(markdown: str) -> tuple[list[str], list[str], list[str]]:
    p = parse(markdown)
    failures, flags, quotes = [], [], []
    labels = [r["label"] for r in p["rows"]]
    for label in REQUIRED:
        if label not in labels:
            failures.append(f"Missing overview row: {label}")
    for label in labels:
        if labels.count(label) > 1:
            failures.append(f"Duplicate overview row: {label}")
    if not p["crumb"] or "|" not in p["crumb"]:
        failures.append("Breadcrumb must use the team format: 'Area | Topic Research Project Plan | Quarter Year'")
    if not p["title"]:
        failures.append("Missing title line ('# …')")
    roles = [plain(r).split(":")[0] for r in p["raci"]]
    if roles != ["Responsible", "Accountable", "Consulted", "Informed"]:
        failures.append("RACI must list Responsible, Accountable, Consulted, Informed in that order")
    if p["banner"] and p["banner"] not in BANNERS:
        failures.append("Unrecognized warning banner; use the TEST ARTIFACT or TEST RUN line exactly")
    if len(p["milestones"]) != 4:
        failures.append(f"Research Timeline needs 4 phases; found {len(p['milestones'])}")
    for m in p["milestones"]:
        if not TIMING.match(m["label"]):
            failures.append(f"Timeline label must start with its timing, e.g. 'Week 1: Setup & launch': {m['label']!r}")
    rows = {r["label"]: r for r in p["rows"]}
    if "Background" in rows:
        bg = items(rows["Background"])
        if not 3 <= len(bg) <= 6:
            flags.append(f"Background has {len(bg)} bullets; the rule is 3–6.")
        why = [b for b in bg if plain(b).lstrip("- ").lower().startswith("why now")]
        if not why:
            flags.append("Background needs a Why now bullet: '<u>Why now:</u> … <u>Strategic fit:</u> …' (use [TBD — fill in] when no source names it).")
        elif "Strategic fit" not in why[0]:
            flags.append("The Why now bullet must include Strategic fit — the priority a source names, or [TBD — fill in].")
    if "Hypotheses" in rows:
        hyps = items(rows["Hypotheses"])
        if not (len(hyps) == 1 and "No hypotheses confirmed at planning time" in hyps[0]):
            for h in hyps:
                if "(Researcher hypothesis" not in h and "(Stakeholder assumption" not in h:
                    flags.append(f"Hypothesis has no origin label: {plain(h)[:90]!r}")
    for label in ("Existing insights", "Objectives"):
        if label in rows and any("**" in l for l in items(rows[label])):
            flags.append(f"{label}: no bold inside this row (team template style); underline a lead-in instead.")
    for label in APPENDIX_ROWS:
        for l in items(rows.get(label, {"lines": []})):
            if not re.search(r"\[[^\]]+\]\(https?://", l) and not plain(l).lstrip("- ").upper().startswith("TBD"):
                failures.append(f"{label}: every item must be a link, or start with 'TBD': {plain(l)[:80]!r}")
    for r in p["rows"]:
        for l in r["lines"]:
            for mt in QUOTE.finditer(l):
                q = mt.group(1) or mt.group(2)
                if len(q.split()) >= 4:
                    quotes.append(f"{r['label']}: “{q}”")
    return failures, flags, quotes


def inline(text: str) -> str:
    out = H.escape(text, quote=False)
    out = out.replace("&lt;u&gt;", "<u>").replace("&lt;/u&gt;", "</u>")
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: f'<a href="{H.escape(m[2])}">{m[1]}</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<i>\1</i>", out)
    return out


def google_file(url: str) -> bool:
    return bool(re.match(r"https://(docs|drive)\.google\.com/", url))


def appendix_item(text: str) -> str:
    m = re.fullmatch(r"\[([^\]]+)\]\((https?://[^)\s]+)\)\.?", text.strip())
    if m and google_file(m[2]):
        return f'<span class="chip"><a class="lk" href="{H.escape(m[2])}">{H.escape(m[1])}</a></span>'
    if m:
        return f'<a class="ext" href="{H.escape(m[2])}">{H.escape(m[1])}</a>'
    return inline(text)


def raci_line(text: str) -> str:
    m = re.match(r"\*\*(.+?):\*\*\s*(.*)$", text)
    if not m:
        return inline(text)
    role, rest = m[1], m[2]
    if "TBD" in rest or not rest.strip():
        return f"<b>{H.escape(role)}:</b> {inline(rest)}"
    parts = []
    for names, team in re.findall(r"([^()]+?)(?:\s*\(([^)]*)\))?(?:,\s*|$)", rest):
        if not names.strip():
            continue
        chips = ", ".join(f'<span class="chip">{H.escape(n.strip())}</span>' for n in names.split(",") if n.strip())
        parts.append(chips + (f" ({H.escape(team)})" if team else ""))
    return f"<b>{H.escape(role)}:</b> " + ", ".join(parts)


def cell_html(row: dict) -> str:
    out, mode = [], None
    numbered = row["label"] == "Objectives"
    is_appendix = row["label"] in APPENDIX_ROWS
    first = True
    for line in row["lines"]:
        if is_subhead(line):
            if mode:
                out.append(f"</{mode}>"); mode = None
            cls = "scope" if line.startswith("<u>") else ("sub" if first else "sub2")
            out.append(f'<p class="{cls}">{H.escape(plain(line))}</p>')
        else:
            m = re.match(r"^(?:-|\d+\.)\s+(.*)$", line)
            if m:
                want = "ol" if numbered else "ul"
                if mode != want:
                    if mode:
                        out.append(f"</{mode}>")
                    out.append(f"<{want}>"); mode = want
                out.append("<li>" + (appendix_item(m[1]) if is_appendix else inline(m[1])) + "</li>")
            else:
                if mode:
                    out.append(f"</{mode}>"); mode = None
                out.append(f"<p>{inline(line)}</p>")
        first = False
    if mode:
        out.append(f"</{mode}>")
    return "".join(out)


CSS = f"""body{{font-family:'DM Sans';font-size:10pt;color:#000}}p{{margin:0}}
.crumb{{font-family:'DM Serif Display';font-size:13pt;color:#666666;margin-bottom:6pt}}
.title{{font-family:'DM Serif Display';font-size:24pt;color:{GREEN};margin-bottom:8pt}}
.updated{{font-size:9pt;margin-bottom:6pt}}.raci li{{font-size:9pt}}.chip{{background-color:{CHIP}}}
h2{{font-family:'DM Serif Display';font-size:18pt;font-weight:normal;color:#000;margin-top:16pt;margin-bottom:12pt}}
table{{border-collapse:collapse}}td{{border:1px solid #000;vertical-align:top;padding:6pt;font-family:'DM Sans';font-size:10pt}}
.gh{{background:{GREEN};color:#fff;font-weight:bold}}.ph{{background:{GRAY};font-weight:bold}}.on{{background:{LIGHT_GREEN}}}
.lab{{font-weight:bold}}.band{{background:{GREEN};color:#fff;font-family:'DM Serif Display';font-size:15pt}}
.sub{{font-weight:bold}}.sub2{{font-weight:bold;margin-top:10pt}}.scope{{font-weight:bold;text-decoration:underline}}
.note{{font-style:italic;font-size:9pt;margin-top:4pt}}ul,ol{{margin:0}}a.lk{{color:#000;text-decoration:none}}
a.ext{{color:#1155CC;text-decoration:underline}}"""


def weeks(milestones: list[dict]) -> tuple[str, list[int], list[tuple[str, set[int], str]]]:
    unit, phases, columns = "Week", [], set()
    for k, m in enumerate(milestones, 1):
        g = TIMING.match(m["label"])
        if not g:
            raise LayoutError(f"Timeline label must start with its timing: {m['label']!r}")
        unit = g[1].rstrip("s")
        span = set(range(int(g[2]), int(g[3] or g[2]) + 1))
        columns |= span
        phases.append((f"Phase {k}: {g[4]}", span, m["text"]))
    return unit, sorted(columns), phases


def to_html(markdown: str) -> str:
    p = parse(markdown)
    unit, cols, phases = weeks(p["milestones"])
    out = [f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>",
           f'<p class="crumb">{H.escape(p["crumb"])}</p>', f'<p class="title">{H.escape(p["title"])}</p>',
           f'<p class="updated">{H.escape(p["updated"])}</p>', '<ul class="raci">']
    out += [f"<li>{raci_line(r)}</li>" for r in p["raci"]] + ["</ul>"]
    if p["banner"]:
        out.append(f'<p style="margin-top:10pt;margin-bottom:6pt"><span style="background-color:#FFF2CC;color:#7F6000;font-weight:bold">{H.escape(p["banner"])}</span></p>')
    out.append("<hr><h2>Project Plan Overview</h2><table>")
    band = ""
    main = [r for r in p["rows"] if r["band"] != "APPENDIX" and r["label"] != "Timeline"]
    for r in main:
        if r["band"] != band and r["band"]:
            band = r["band"]
            out.append(f'<tr><td class="band" colspan="2">{BANDS[band]}</td></tr>')
        out.append(f'<tr><td class="lab">{H.escape(r["label"])}</td><td>{cell_html(r)}</td></tr>')
    out.append("</table><hr><h2>Research Timeline</h2><table>")
    out.append('<tr><td class="gh">Phase</td>' + "".join(f'<td class="gh">{unit} {c}</td>' for c in cols) + "</tr>")
    for name, span, text in phases:
        first = min(span)
        out.append(f'<tr><td class="ph">{H.escape(name)}</td>' + "".join(
            f'<td class="on">{inline(text) if c == first else ""}</td>' if c in span else "<td></td>" for c in cols) + "</tr>")
    out.append("</table>")
    note = (p["note"] + " " if p["note"] else "") + "Green = target dates."
    out.append(f'<p class="note">Note: {inline(note)}</p><p style="margin-top:14pt"> </p><table>')
    out.append('<tr><td class="band" colspan="2">Appendix</td></tr>')
    for r in [r for r in p["rows"] if r["band"] == "APPENDIX"]:
        out.append(f'<tr><td class="lab">{H.escape(r["label"])}</td><td>{cell_html(r)}</td></tr>')
    out.append("</table></body></html>")
    return "\n".join(out)


def resolve_gws(explicit: str | None) -> str:
    for c in ([explicit] if explicit else []) + [shutil.which("gws"), str(GWS_FALLBACK)]:
        if c and Path(c).expanduser().is_file():
            return str(Path(c).expanduser())
    raise LayoutError("gws not found on PATH or at ~/.config/gohan/bin/gws; pass --gws PATH")


def gws(binary: str, *args: str, body: dict | None = None, cwd: str | None = None) -> dict:
    cmd = [binary, *args] + (["--json", json.dumps(body)] if body is not None else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=cwd or os.getcwd())
    if r.returncode:
        raise LayoutError("gws failed: " + r.stderr.strip()[-400:])
    return json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else {}


def pt(m: float) -> dict:
    return {"magnitude": m, "unit": "PT"}


def layout_requests(doc: dict) -> list[dict]:
    c = doc["body"]["content"]
    reqs = [{"updateDocumentStyle": {"documentStyle": {"pageSize": {"width": pt(PAGE_W), "height": pt(PAGE_H)},
             "marginTop": pt(MARGIN), "marginBottom": pt(MARGIN), "marginLeft": pt(MARGIN), "marginRight": pt(MARGIN)},
             "fields": "pageSize,marginTop,marginBottom,marginLeft,marginRight"}}]
    usable = PAGE_W - 2 * MARGIN
    for t in [e for e in c if "table" in e]:
        n, rows = t["table"]["columns"], t["table"]["rows"]
        widths = OVERVIEW_COLS if n == 2 else [TIMELINE_LABEL_COL] + [(usable - TIMELINE_LABEL_COL) / (n - 1)] * (n - 1)
        for i, w in enumerate(widths):
            reqs.append({"updateTableColumnProperties": {"tableStartLocation": {"index": t["startIndex"]}, "columnIndices": [i],
                         "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pt(w)}, "fields": "widthType,width"}})
        reqs.append({"updateTableCellStyle": {"tableRange": {"tableCellLocation": {"tableStartLocation": {"index": t["startIndex"]},
                     "rowIndex": 0, "columnIndex": 0}, "rowSpan": rows, "columnSpan": n},
                     "tableCellStyle": {"paddingTop": pt(6), "paddingBottom": pt(9), "paddingLeft": pt(6), "paddingRight": pt(6)},
                     "fields": "paddingTop,paddingBottom,paddingLeft,paddingRight"}})
    for e in c:
        para = e.get("paragraph")
        if para and any("horizontalRule" in x for x in para["elements"]):
            reqs.append({"updateTextStyle": {"range": {"startIndex": e["startIndex"], "endIndex": e["endIndex"]},
                         "textStyle": {}, "fields": "backgroundColor"}})
    return reqs


def walk_runs(content: list):
    for e in content:
        if "paragraph" in e:
            for x in e["paragraph"]["elements"]:
                yield e, x
        if "table" in e:
            for row in e["table"]["tableRows"]:
                for cell in row["tableCells"]:
                    yield from walk_runs(cell["content"])


def chip_requests(doc: dict, people: dict[str, str]) -> tuple[list[dict], list[str]]:
    ops, missing = [], []
    for _, x in walk_runs(doc["body"]["content"]):
        tr = x.get("textRun")
        if not tr or not tr.get("textStyle", {}).get("backgroundColor", {}).get("color"):
            continue
        txt, url = tr["content"], tr["textStyle"].get("link", {}).get("url", "")
        if url and google_file(url):
            ops.append((x["startIndex"], x["endIndex"], {"insertRichLink": {"richLinkProperties": {"uri": url}}}))
        elif not url and txt.strip() and "TEST" not in txt:
            email = people.get(txt.strip())
            if email:
                ops.append((x["startIndex"], x["endIndex"], {"insertPerson": {"personProperties": {"email": email}}}))
            else:
                missing.append(txt.strip())
    reqs = []
    for start, end, ins in sorted(ops, key=lambda o: -o[0]):
        reqs.append({"deleteContentRange": {"range": {"startIndex": start, "endIndex": end}}})
        key = next(iter(ins)); ins[key]["location"] = {"index": start}; reqs.append(ins)
    return reqs, missing


def publish(html_path: str, name: str, folder: str, people_path: str | None, binary: str) -> dict:
    people = json.loads(Path(people_path).read_text()) if people_path else {}
    source = Path(html_path).expanduser().resolve()
    if not source.is_file():
        raise LayoutError(f"HTML file not found: {source}; nothing was created")
    # gws uploads only files in its working folder, so run it from the file's own folder: the file
    # uploaded is always the one named here, never a same-named file wherever the caller stands.
    created = gws(binary, "drive", "files", "create", "--upload", source.name, "--upload-content-type", "text/html",
                  "--params", json.dumps({"fields": "id,webViewLink"}),
                  body={"name": name, "mimeType": "application/vnd.google-apps.document", "parents": [folder]}, cwd=str(source.parent))
    doc_id = created["id"]
    def fetch():
        return gws(binary, "docs", "documents", "get", "--params", json.dumps({"documentId": doc_id}))
    def batch(reqs, rev):
        if reqs:
            gws(binary, "docs", "documents", "batchUpdate", "--params", json.dumps({"documentId": doc_id}),
                body={"requests": reqs, "writeControl": {"requiredRevisionId": rev}})
    d = fetch(); batch(layout_requests(d), d["revisionId"])
    d = fetch(); reqs, missing = chip_requests(d, people); batch(reqs, d["revisionId"])
    return {"id": doc_id, "url": created.get("webViewLink"), "chips": len(reqs) // 2, "names_without_email": missing}


def _cell_text(cell: dict) -> str:
    return "".join(x.get("textRun", {}).get("content", "") for e in cell.get("content", [])
                   for x in e.get("paragraph", {}).get("elements", [])).strip()


def _destinations(cell: dict) -> list[str]:
    out = []
    for e in cell.get("content", []):
        for x in e.get("paragraph", {}).get("elements", []):
            uri = x.get("richLink", {}).get("richLinkProperties", {}).get("uri") or x.get("textRun", {}).get("textStyle", {}).get("link", {}).get("url")
            if uri:
                out.append(_norm_url(uri))
    return out


def _norm_url(url: str) -> str:
    m = re.search(r"https://(?:docs|drive)\.google\.com/.*?/d/([A-Za-z0-9_-]+)", url)
    return "gdoc:" + m[1] if m else url.rstrip("/")


def _green(cell: dict) -> bool:
    rgb = cell.get("tableCellStyle", {}).get("backgroundColor", {}).get("color", {}).get("rgbColor", {})
    return bool(rgb) and rgb != {"red": 1, "green": 1, "blue": 1}


def raci_names(raci_lines: list[str]) -> list[str]:
    names = []
    for line in raci_lines:
        m = re.match(r"\*\*(.+?):\*\*\s*(.*)$", line)
        if not m or "TBD" in m[2] and not re.sub(r"\[TBD[^\]]*\]", "", m[2]).strip(" ,"):
            continue
        rest = re.sub(r"\[TBD[^\]]*\]", "", m[2])
        for chunk, _team in re.findall(r"([^()]+?)(?:\s*\(([^)]*)\))?(?:,\s*|$)", rest):
            names += [n.strip() for n in chunk.split(",") if n.strip()]
    return names


def verify(doc: dict, markdown: str, people: dict[str, str] | None = None) -> list[str]:
    """Compare the Doc with the approved plan: rows, timeline periods, RACI people, Appendix destinations."""
    p = parse(markdown); problems = []
    if round(doc.get("documentStyle", {}).get("pageSize", {}).get("width", {}).get("magnitude", 0)) != PAGE_W:
        problems.append("Pages are not landscape letter")
    content = doc["body"]["content"]
    tables = [e for e in content if "table" in e]
    if len(tables) != 3:
        return problems + [f"Expected 3 tables (overview, timeline, appendix); found {len(tables)}"]
    first_table = content.index(tables[0])
    # RACI: people chips only in the opening, matching the approved names (or their work emails)
    opening_people = [x["person"]["personProperties"] for e in content[:first_table]
                      for x in e.get("paragraph", {}).get("elements", []) if "person" in x]
    expected = raci_names(p["raci"])
    if people:
        want = [people[n].lower() for n in expected if n in people]
        got = [pp.get("email", "").lower() for pp in opening_people]
    else:
        want = [n.lower() for n in expected]
        got = [pp.get("name", "").lower() for pp in opening_people]
    if got != want:
        problems.append(f"RACI people chips don't match the approved plan: expected {want}; found {got}")
    elsewhere = sum(1 for _, x in walk_runs(content[first_table:]) if "person" in x)
    if elsewhere:
        problems.append(f"{elsewhere} person chip(s) outside the RACI")
    # Overview: every row label in order, with bands
    want_rows, band = [], ""
    for r in p["rows"]:
        if r["band"] == "APPENDIX" or r["label"] == "Timeline":
            continue
        if r["band"] and r["band"] != band:
            band = r["band"]; want_rows.append(BANDS[band])
        want_rows.append(r["label"])
    got_rows = [_cell_text(row["tableCells"][0]) for row in tables[0]["table"]["tableRows"]]
    if got_rows != want_rows:
        problems.append(f"Overview rows don't match the approved plan: expected {want_rows}; found {got_rows}")
    # Timeline: header, phase names, and which periods are green
    unit, cols, phases = weeks(p["milestones"])
    trows = tables[1]["table"]["tableRows"]
    header = [_cell_text(c) for c in trows[0]["tableCells"]]
    if header != ["Phase"] + [f"{unit} {c}" for c in cols]:
        problems.append(f"Timeline header doesn't match: {header}")
    if len(trows) - 1 != len(phases):
        problems.append(f"Timeline has {len(trows) - 1} phase rows; expected {len(phases)}")
    for k, ((name, span, _), row) in enumerate(zip(phases, trows[1:]), 1):
        cells_ = row["tableCells"]
        green = {c for c, cl in zip(cols, cells_[1:]) if _green(cl)}
        if _cell_text(cells_[0]) != name or green != span:
            problems.append(f"Timeline row {k}: expected {name!r} in {sorted(span)}; found {_cell_text(cells_[0])!r} in {sorted(green)}")
    # Appendix: labels, destinations in order, and every item clickable
    want_app = [r for r in p["rows"] if r["band"] == "APPENDIX"]
    arows = tables[2]["table"]["tableRows"][1:]
    if [_cell_text(r["tableCells"][0]) for r in arows] != [r["label"] for r in want_app]:
        problems.append("Appendix rows don't match the approved plan")
    for r, row in zip(want_app, arows):
        want_urls = [_norm_url(u) for l in r["lines"] for u in re.findall(r"\]\((https?://[^)\s]+)\)", l)]
        if _destinations(row["tableCells"][-1]) != want_urls:
            problems.append(f"Appendix {r['label']}: destinations don't match the approved links")
        for e in row["tableCells"][-1]["content"]:
            para = e.get("paragraph")
            if not para:
                continue
            words = "".join(x.get("textRun", {}).get("content", "") for x in para["elements"]).strip()
            ok = any("richLink" in x or x.get("textRun", {}).get("textStyle", {}).get("link") for x in para["elements"])
            if not ok and words and not words.upper().startswith("TBD"):
                problems.append(f"Appendix item is not clickable: {words[:70]!r}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint"); s.add_argument("plan")
    s = sub.add_parser("html"); s.add_argument("plan"); s.add_argument("out")
    s = sub.add_parser("publish"); s.add_argument("html"); s.add_argument("--name", required=True)
    s.add_argument("--folder", required=True); s.add_argument("--people"); s.add_argument("--gws")
    s = sub.add_parser("verify"); s.add_argument("doc_json"); s.add_argument("plan"); s.add_argument("--people")
    a = ap.parse_args()
    try:
        if a.cmd == "lint":
            failures, flags, quotes = lint(Path(a.plan).read_text())
            for f in failures: print("FAIL:", f)
            for f in flags: print("FIX OR ACCEPT:", f)
            for q in quotes: print("CONFIRM QUOTE:", q, "— keep the quote marks only if this is word for word in the cited source")
            print(f"lint: {len(failures)} layout failure(s), {len(flags)} to fix or accept, {len(quotes)} quote(s) to confirm" if failures or flags or quotes else "PASS")
            return 1 if failures else 0
        if a.cmd == "html":
            Path(a.out).write_text(to_html(Path(a.plan).read_text()), encoding="utf-8")
            print(f"PASS: team-template HTML written -> {a.out}"); return 0
        if a.cmd == "publish":
            result = publish(a.html, a.name, a.folder, a.people, resolve_gws(a.gws))
            print(json.dumps(result)); return 0
        people = json.loads(Path(a.people).read_text()) if a.people else None
        problems = verify(json.loads(Path(a.doc_json).read_text()), Path(a.plan).read_text(), people)
        for pr in problems: print("FAIL:", pr)
        print("PASS: team template layout, chips, timeline, and clickable Appendix" if not problems else f"verify: {len(problems)} problem(s)")
        return 1 if problems else 0
    except (LayoutError, OSError, KeyError, subprocess.TimeoutExpired) as e:
        print(f"FAIL: {e}", file=sys.stderr); return 1


if __name__ == "__main__":
    sys.exit(main())
