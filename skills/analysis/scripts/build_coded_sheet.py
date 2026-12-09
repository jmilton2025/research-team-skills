#!/usr/bin/env python3
"""Create a coded Google Sheet from a sheet packet with gws, then read it back and re-check it.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create PACKET.json --folder FOLDER_ID [--links-out links.json]
      refuses an invalid packet; writes every cell as plain text; freezes header rows,
      styles headers, colors REVIEW / EXCLUDE rows; moves the file into the folder;
      reads every tab back and re-runs the sheet check.
  export SPREADSHEET_ID --out PACKET.json [--meta ORIGINAL.json]
      reads a coded Sheet back into a sheet packet (roles inferred from headers).

The spreadsheet ID and URL are written to --links-out (JSON) so a chat that hides IDs
can still hand the researcher a working link.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sheet_contract as sc  # noqa: E402
import style_instacart_green as style  # noqa: E402

DEFAULT_GWS = Path.home() / ".config" / "gohan" / "bin" / "gws"
REVIEW_FILL = "#FFF2CC"
EXCLUDE_FILL = "#F4CCCC"
FROZEN_COLUMNS = {"group": 2, "case_coding": 1, "codebook": 1, "decision_audit": 1, "cohort_why": 1, "evidence": 1}
WIDTHS = {
    "start_here": [180, 640],
    "question_map": [120, 70, 320, 170, 150, 220],
    "decision_audit": [220, 320, 280, 220, 240],
    "cohort_why": [140, 220, 110, 120, 160, 160, 260, 220, 160, 200],
    "evidence": [80, 90, 140, 100, 360, 100, 100, 100, 140, 180, 80, 120, 160],
}


class GwsError(RuntimeError):
    pass


def find_gws() -> str:
    found = shutil.which("gws")
    if found:
        return found
    if DEFAULT_GWS.is_file() and os.access(DEFAULT_GWS, os.X_OK):
        return str(DEFAULT_GWS)
    raise GwsError("gws not found; install Gohan or use a Sheets connector instead")


def gws(*args: str, params: Mapping[str, Any] | None = None, body: Any = None) -> Any:
    cmd = [find_gws(), *args]
    if params is not None:
        cmd += ["--params", json.dumps(params)]
    if body is not None:
        cmd += ["--json", json.dumps(body)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip().splitlines()[-3:]
        raise GwsError(f"gws {' '.join(args)} failed: {' | '.join(detail)}")
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def rgb(hex_color: str) -> dict[str, float]:
    h = hex_color.lstrip("#")
    return {k: int(h[i:i + 2], 16) / 255 for k, i in (("red", 0), ("green", 2), ("blue", 4))}


def column_widths(role: str, header: Sequence[str]) -> list[int]:
    if role in WIDTHS and len(WIDTHS[role]) == len(header):
        return WIDTHS[role]
    widths = []
    for i, h in enumerate(header):
        if h in ("QA flag",):
            widths.append(90)
        elif h in ("QA reason", "Evidence locator", "Action / interpretation", "Operational definition", "Include / exclude"):
            widths.append(240)
        elif role == "group" and i >= len(sc.GROUP_START) and sc.BLOCK_RE.match(h):
            widths.append(280)
        elif role == "case_coding" and sc.CODE_RE.match(h):
            widths.append(150)
        else:
            widths.append(140 if i < 4 else 200)
    return widths


def build_body(packet: Mapping[str, Any]) -> dict[str, Any]:
    header_format = {
        "backgroundColor": rgb(style.CASHEW),
        "textFormat": {"bold": True, "foregroundColor": rgb(style.KALE), "fontFamily": style.SANS, "fontSize": 10},
        "wrapStrategy": "WRAP",
        "verticalAlignment": "TOP",
    }
    body_format = {"textFormat": {"fontFamily": style.SANS, "fontSize": 10}, "wrapStrategy": "WRAP", "verticalAlignment": "TOP"}
    sheets = []
    for index, tab in enumerate(packet["tabs"]):
        header, rows, role = tab["header"], tab["rows"], tab["role"]
        row_data = [{"values": [{"userEnteredValue": {"stringValue": h}, "userEnteredFormat": header_format} for h in header]}]
        row_data += [
            {"values": [{"userEnteredValue": {"stringValue": c}, "userEnteredFormat": body_format} for c in row]}
            for row in rows
        ]
        sheets.append({
            "properties": {
                "sheetId": index,
                "title": tab["name"],
                "index": index,
                "gridProperties": {
                    "rowCount": len(rows) + 21,
                    "columnCount": len(header),
                    "frozenRowCount": 1,
                    "frozenColumnCount": FROZEN_COLUMNS.get(role, 0),
                },
            },
            "data": [{
                "startRow": 0,
                "startColumn": 0,
                "rowData": row_data,
                "columnMetadata": [{"pixelSize": w} for w in column_widths(role, header)],
            }],
        })
    return {"properties": {"title": packet["title"], "locale": "en_US"}, "sheets": sheets}


def qa_color_requests(packet: Mapping[str, Any]) -> list[dict[str, Any]]:
    requests = []
    for index, tab in enumerate(packet["tabs"]):
        if tab["role"] not in ("group", "case_coding"):
            continue
        header = tab["header"]
        qa_col = len(header) - 2
        letter = ""
        n = qa_col + 1
        while n:
            n, r = divmod(n - 1, 26)
            letter = chr(65 + r) + letter
        target = {"sheetId": index, "startRowIndex": 1, "endRowIndex": len(tab["rows"]) + 1,
                  "startColumnIndex": 0, "endColumnIndex": len(header)}
        for value, fill in (("EXCLUDE", EXCLUDE_FILL), ("REVIEW", REVIEW_FILL)):
            requests.append({"addConditionalFormatRule": {"index": 0, "rule": {
                "ranges": [target],
                "booleanRule": {
                    "condition": {"type": "CUSTOM_FORMULA", "values": [{"userEnteredValue": f'=${letter}2="{value}"'}]},
                    "format": {"backgroundColor": rgb(fill)},
                },
            }}})
    return requests


def infer_role(header: Sequence[str]) -> str:
    header = list(header)
    if header == sc.START_HEADER:
        return "start_here"
    if header[: len(sc.GROUP_START)] == sc.GROUP_START:
        return "group"
    if header == sc.QUESTION_MAP_HEADER:
        return "question_map"
    if header[: len(sc.CASE_START)] == sc.CASE_START:
        return "case_coding"
    if header[: len(sc.CODEBOOK_START)] == sc.CODEBOOK_START:
        return "codebook"
    if header == sc.DECISION_HEADER:
        return "decision_audit"
    if header == sc.COHORT_HEADER:
        return "cohort_why"
    if header == sc.EVIDENCE_HEADER:
        return "evidence"
    return "unknown"


def export_packet(spreadsheet_id: str, meta: Mapping[str, Any] | None = None) -> dict[str, Any]:
    info = gws("sheets", "spreadsheets", "get", params={
        "spreadsheetId": spreadsheet_id, "fields": "properties.title,sheets.properties.title"})
    tabs = []
    for sheet in info.get("sheets", []):
        name = sheet["properties"]["title"]
        values = gws("sheets", "spreadsheets", "values", "get", params={
            "spreadsheetId": spreadsheet_id, "range": "'" + name.replace("'", "''") + "'",
            "valueRenderOption": "FORMATTED_VALUE"}).get("values", [])
        header = [str(h) for h in values[0]] if values else []
        rows = [[str(c) for c in r] + [""] * (len(header) - len(r)) for r in values[1:] if any(str(c).strip() for c in r)]
        tabs.append({"name": name, "role": infer_role(header), "header": header, "rows": rows})
    packet: dict[str, Any] = {"schema_version": 1, "title": info.get("properties", {}).get("title", ""), "tabs": tabs}
    for key in ("lens", "test_artifact", "status_labels", "groups_by_past_behavior"):
        if meta and key in meta:
            packet[key] = meta[key]
    if not meta:
        study = next((r[1] for t in tabs if t["role"] == "start_here" for r in t["rows"] if r and r[0] == "Study"), "")
        status = next((r[1] for t in tabs if t["role"] == "start_here" for r in t["rows"] if r and r[0] == "Status"), "")
        packet["lens"] = next((lens for lens in sc.LENSES if lens.replace("_", " ") in study.lower() or lens in study.lower()), "")
        packet["status_labels"] = [label for label in ("TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY") if label in status]
        packet["test_artifact"] = "TEST RUN" in status
        packet["groups_by_past_behavior"] = any(t["role"] == "cohort_why" for t in tabs)
    return packet


def find_in_folder(title: str, folder: str, mime: str) -> list[str]:
    """IDs of non-trashed files with exactly this title and type in the folder."""
    escaped = title.replace("\\", "\\\\").replace("'", "\\'")
    found = gws("drive", "files", "list", params={
        "q": f"name = '{escaped}' and '{folder}' in parents and mimeType = '{mime}' and trashed = false",
        "fields": "files(id)", "supportsAllDrives": True, "includeItemsFromAllDrives": True})
    return [f["id"] for f in found.get("files", [])]


def verify(sid: str, packet: Mapping[str, Any]) -> dict[str, Any]:
    """Read a created Sheet back, compare it with the packet and re-run the sheet check."""
    back = export_packet(sid, packet)
    original = {(t["name"], json.dumps([t["header"], t["rows"]])) for t in packet["tabs"]}
    returned = {(t["name"], json.dumps([t["header"], t["rows"]])) for t in back["tabs"]}
    check = sc.validate_sheet(back)
    return {
        "ok": check.ok and original == returned,
        "title": packet["title"],
        "spreadsheet_id": sid,
        "url": f"https://docs.google.com/spreadsheets/d/{sid}/edit",
        "readback_matches": original == returned,
        "readback_counts": check.counts,
        "readback_errors": check.errors,
    }


SHEET_MIME = "application/vnd.google-apps.spreadsheet"


def create(packet: Mapping[str, Any], folder: str) -> dict[str, Any]:
    result = sc.validate_sheet(packet)
    if not result.ok:
        return {"ok": False, "stage": "validate", "errors": result.errors}
    existing = find_in_folder(packet["title"], folder, SHEET_MIME)
    if existing:
        return {"ok": False, "stage": "duplicate", "existing_ids": existing,
                "errors": ["a Sheet with this title is already in the folder; run `verify` on it instead of creating another"]}
    created = gws("sheets", "spreadsheets", "create", body=build_body(packet))
    sid = created["spreadsheetId"]
    requests = qa_color_requests(packet)
    if requests:
        gws("sheets", "spreadsheets", "batchUpdate", params={"spreadsheetId": sid}, body={"requests": requests})
    parents = gws("drive", "files", "get", params={"fileId": sid, "fields": "parents", "supportsAllDrives": True}).get("parents", [])
    gws("drive", "files", "update", params={
        "fileId": sid, "addParents": folder, "removeParents": ",".join(p for p in parents if p != folder),
        "fields": "id,parents", "supportsAllDrives": True}, body={})
    return verify(sid, packet)


def _append_link(path: str, record: Mapping[str, Any]) -> None:
    target = Path(path)
    links = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else []
    links.append({k: record[k] for k in ("title", "url", "spreadsheet_id") if k in record} | {"kind": "sheet"})
    target.write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("packet")
    make.add_argument("--folder", required=True, help="Drive folder ID confirmed by the researcher")
    make.add_argument("--links-out", help="append {title, url, id} to this JSON file")
    check = sub.add_parser("verify", help="read an existing coded Sheet back and re-check it")
    check.add_argument("spreadsheet_id")
    check.add_argument("packet", help="the packet the Sheet was built from")
    read = sub.add_parser("export")
    read.add_argument("spreadsheet_id")
    read.add_argument("--out", required=True)
    read.add_argument("--meta", help="original packet to copy lens / labels from")
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
            outcome = create(packet, args.folder)
            if args.links_out and outcome.get("url"):
                _append_link(args.links_out, outcome)
            printable = {k: v for k, v in outcome.items() if k not in ("url", "spreadsheet_id")}
            printable["link_saved_to"] = args.links_out
            print(json.dumps(printable, ensure_ascii=False, indent=2))
            return 0 if outcome.get("ok") else 1
        if args.command == "verify":
            outcome = verify(args.spreadsheet_id, json.loads(Path(args.packet).read_text(encoding="utf-8")))
            print(json.dumps({k: v for k, v in outcome.items() if k not in ("url", "spreadsheet_id")}, ensure_ascii=False, indent=2))
            return 0 if outcome["ok"] else 1
        meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta else None
        packet = export_packet(args.spreadsheet_id, meta)
        Path(args.out).write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(sc.validate_sheet(packet).to_dict(), ensure_ascii=False, indent=2))
        return 0
    except GwsError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
