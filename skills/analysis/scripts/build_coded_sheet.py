#!/usr/bin/env python3
"""Create a coded Google Sheet from a sheet packet with gws, then read it back and re-check it.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create PACKET.json --folder FOLDER_ID --links-out links.json
  verify SPREADSHEET_ID PACKET.json
  export SPREADSHEET_ID --out PACKET.json [--meta ORIGINAL.json]

How it stays safe:
- It never changes a file it did not create. A same-title file in the folder is resumed only when
  this run's recovery record (written to --links-out's .recovery.json before any formatting) names
  it and the file carries this skill's Drive marker; any other match is refused untouched.
- The Sheet is created inside the confirmed folder, then filled by one atomic batch, so a failure
  leaves at most one marked file there. A local lock stops two runs creating the same title at once.
- Folder searches page through every result and stop when Drive reports an incomplete search.
- Printed output never contains a file ID or link. IDs go only to --links-out (verified
  deliveries) or to its .recovery.json sibling (anything not verified).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import tempfile
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sheet_contract as sc  # noqa: E402
import style_instacart_green as style  # noqa: E402

DEFAULT_GWS = Path.home() / ".config" / "gohan" / "bin" / "gws"
SHEET_MIME = "application/vnd.google-apps.spreadsheet"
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
MARKER = {"analysisSkill": "coded-output"}
PENDING = "created, not verified"
PUBLIC_KEYS = ("ok", "stage", "title", "title_matches", "readback_matches", "readback_counts",
               "readback_errors", "errors", "resumed")
URL_RE = re.compile(r"https?://\S+")
ID_RE = re.compile(r"\b[A-Za-z0-9_-]{25,}\b")


def sanitize(text: str) -> str:
    """Strip links and Drive-style IDs from text that may be printed."""
    return ID_RE.sub("[id]", URL_RE.sub("[link]", str(text)))


def scrub(value: Any) -> Any:
    """sanitize() applied to every string inside a value that is about to be printed."""
    if isinstance(value, str):
        return sanitize(value)
    if isinstance(value, Mapping):
        return {k: scrub(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(v) for v in value]
    return value


class GwsError(RuntimeError):
    def __init__(self, message: str) -> None:
        super().__init__(sanitize(message))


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
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    except subprocess.TimeoutExpired:
        raise GwsError(f"gws {' '.join(args)} timed out after 180 seconds") from None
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
        if h == "QA flag":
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


def _col_letter(index: int) -> str:
    letter, n = "", index + 1
    while n:
        n, r = divmod(n - 1, 26)
        letter = chr(65 + r) + letter
    return letter


def qa_color_requests(packet: Mapping[str, Any], base: int = 0) -> list[dict[str, Any]]:
    requests = []
    for index, tab in enumerate(packet["tabs"]):
        if tab["role"] not in ("group", "case_coding"):
            continue
        header = tab["header"]
        letter = _col_letter(len(header) - 2)
        target = {"sheetId": base + index, "startRowIndex": 1, "endRowIndex": len(tab["rows"]) + 1,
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


def build_requests(packet: Mapping[str, Any], existing: Sequence[Mapping[str, Any]] = ()) -> list[dict[str, Any]]:
    """One atomic batch that replaces whatever tabs the file has with the packet's tabs.

    Existing tabs are renamed out of the way, the packet's tabs are added and filled, then the
    old tabs are deleted, so the batch works on a brand-new file and when resuming a partial one.
    """
    header_format = {
        "backgroundColor": rgb(style.CASHEW),
        "textFormat": {"bold": True, "foregroundColor": rgb(style.KALE), "fontFamily": style.SANS, "fontSize": 10},
        "wrapStrategy": "WRAP",
        "verticalAlignment": "TOP",
    }
    body_format = {"textFormat": {"fontFamily": style.SANS, "fontSize": 10}, "wrapStrategy": "WRAP", "verticalAlignment": "TOP"}
    base = max([int(s["sheetId"]) for s in existing] + [0]) + 1
    requests: list[dict[str, Any]] = [
        {"updateSheetProperties": {"properties": {"sheetId": s["sheetId"], "title": f"__old_{s['sheetId']}"}, "fields": "title"}}
        for s in existing
    ]
    for index, tab in enumerate(packet["tabs"]):
        header, rows, role = tab["header"], tab["rows"], tab["role"]
        sid = base + index
        requests.append({"addSheet": {"properties": {
            "sheetId": sid, "title": tab["name"], "index": index,
            "gridProperties": {"rowCount": len(rows) + 21, "columnCount": len(header),
                               "frozenRowCount": 1, "frozenColumnCount": FROZEN_COLUMNS.get(role, 0)},
        }}})
    requests += [{"deleteSheet": {"sheetId": s["sheetId"]}} for s in existing]
    for index, tab in enumerate(packet["tabs"]):
        header, rows, role = tab["header"], tab["rows"], tab["role"]
        sid = base + index
        row_data = [{"values": [{"userEnteredValue": {"stringValue": h}, "userEnteredFormat": header_format} for h in header]}]
        row_data += [{"values": [{"userEnteredValue": {"stringValue": c}, "userEnteredFormat": body_format} for c in row]}
                     for row in rows]
        requests.append({"updateCells": {"start": {"sheetId": sid, "rowIndex": 0, "columnIndex": 0},
                                         "rows": row_data, "fields": "userEnteredValue,userEnteredFormat"}})
        for ci, width in enumerate(column_widths(role, header)):
            requests.append({"updateDimensionProperties": {
                "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": ci, "endIndex": ci + 1},
                "properties": {"pixelSize": width}, "fields": "pixelSize"}})
    requests += qa_color_requests(packet, base)
    requests.append({"updateSpreadsheetProperties": {"properties": {"title": packet["title"]}, "fields": "title"}})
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


def find_in_folder(title: str, folder: str, mime: str) -> list[tuple[str, dict[str, Any]]]:
    """(id, appProperties) of every non-trashed file with exactly this title and type in the folder."""
    escaped = title.replace("\\", "\\\\").replace("'", "\\'")
    ids: list[tuple[str, dict[str, Any]]] = []
    token = None
    while True:
        params: dict[str, Any] = {
            "q": f"name = '{escaped}' and '{folder}' in parents and mimeType = '{mime}' and trashed = false",
            "fields": "nextPageToken,incompleteSearch,files(id,appProperties)", "pageSize": 100,
            "supportsAllDrives": True, "includeItemsFromAllDrives": True}
        if token:
            params["pageToken"] = token
        page = gws("drive", "files", "list", params=params)
        if page.get("incompleteSearch"):
            raise GwsError("Drive reported an incomplete search, so an existing file cannot be ruled out; retry later")
        ids += [(f["id"], f.get("appProperties") or {}) for f in page.get("files", [])]
        token = page.get("nextPageToken")
        if not token:
            return ids


def verify(sid: str, packet: Mapping[str, Any]) -> dict[str, Any]:
    """Read a created Sheet back, compare title and every cell with the packet, and re-run the check."""
    back = export_packet(sid, packet)
    original = {(t["name"], json.dumps([t["header"], t["rows"]])) for t in packet["tabs"]}
    returned = {(t["name"], json.dumps([t["header"], t["rows"]])) for t in back["tabs"]}
    check = sc.validate_sheet(back)
    title_matches = back.get("title") == packet["title"]
    return {
        "ok": check.ok and original == returned and title_matches,
        "title": packet["title"],
        "spreadsheet_id": sid,
        "url": f"https://docs.google.com/spreadsheets/d/{sid}/edit",
        "title_matches": title_matches,
        "readback_matches": original == returned,
        "readback_counts": check.counts,
        "readback_errors": check.errors,
    }


def recovery_path(links_out: str) -> Path:
    return Path(links_out).with_suffix(".recovery.json")


def _ledger(links_out: str) -> list[dict[str, Any]]:
    path = recovery_path(links_out)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def _write_ledger(links_out: str, records: list[dict[str, Any]]) -> None:
    recovery_path(links_out).write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record_pending(links_out: str, kind: str, title: str, folder_hash: str, file_id: str) -> None:
    """Persist this run's claim on a new file before anything is written into it."""
    records = _ledger(links_out)
    records.append({"kind": kind, "title": title, "folder": folder_hash, "id": file_id, "status": PENDING})
    _write_ledger(links_out, records)


def mark_verified(links_out: str, file_id: str) -> None:
    records = _ledger(links_out)
    for record in records:
        if record.get("id") == file_id:
            record["status"] = "verified"
    _write_ledger(links_out, records)


def owned_pending(links_out: str, kind: str, title: str, folder_hash: str) -> set[str]:
    return {r["id"] for r in _ledger(links_out)
            if r.get("kind") == kind and r.get("title") == title and r.get("folder") == folder_hash and r.get("status") == PENDING}


def folder_hash(folder: str) -> str:
    return hashlib.sha256(folder.encode()).hexdigest()[:16]


@contextlib.contextmanager
def creation_lock(folder: str, title: str):
    """Only one local run may allocate a file with this title in this folder at a time."""
    lock_dir = Path(tempfile.gettempdir()) / "coded-output-locks"
    lock_dir.mkdir(exist_ok=True)
    lock = lock_dir / (hashlib.sha256(f"{folder}|{title}".encode()).hexdigest()[:24] + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise GwsError(f"another run is already creating '{title}' in this folder; wait for it to finish, or delete {lock} if it crashed") from None
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def claim_or_create(kind: str, title: str, folder: str, mime: str, links_out: str, create_fn) -> tuple[str | None, bool, dict[str, Any]]:
    """Return (file_id, resumed, refusal). Never returns a file this run did not create."""
    fh = folder_hash(folder)
    matches = find_in_folder(title, folder, mime)
    ours = owned_pending(links_out, kind, title, fh)
    mine = [fid for fid, props in matches if fid in ours and all(props.get(k) == v for k, v in MARKER.items())]
    foreign = [fid for fid, _ in matches if fid not in mine]
    if foreign:
        return None, False, {"ok": False, "stage": "title_taken", "title": title,
                             "errors": [f"a {kind} titled '{title}' is already in the folder and this run did not create it; nothing was changed. Use another title, or remove that file in Drive"]}
    if len(mine) > 1:
        return None, False, {"ok": False, "stage": "duplicates", "title": title,
                             "errors": [f"{len(mine)} {kind}s from earlier attempts are in the folder; keep one, remove the others in Drive, then retry"]}
    if mine:
        return mine[0], True, {}
    new_id = create_fn()
    record_pending(links_out, kind, title, fh, new_id)
    after = find_in_folder(title, folder, mime)
    if len(after) > 1:
        return None, False, {"ok": False, "stage": "overlap", "title": title,
                             "errors": [f"another run created a {kind} with the same title at the same time; keep one, remove the others in Drive, then retry"]}
    return new_id, False, {}


def create(packet: Mapping[str, Any], folder: str, links_out: str) -> dict[str, Any]:
    result = sc.validate_sheet(packet)
    if not result.ok:
        return {"ok": False, "stage": "validate", "title": packet.get("title"), "errors": result.errors}
    title = packet["title"]

    def new_sheet() -> str:
        return gws("drive", "files", "create", params={"supportsAllDrives": True, "fields": "id"},
                   body={"name": title, "mimeType": SHEET_MIME, "parents": [folder], "appProperties": MARKER})["id"]

    with creation_lock(folder, title):
        sid, resumed, refusal = claim_or_create("sheet", title, folder, SHEET_MIME, links_out, new_sheet)
        if refusal:
            return refusal
        current = gws("sheets", "spreadsheets", "get", params={"spreadsheetId": sid, "fields": "sheets.properties(sheetId,title)"})
        existing_tabs = [s["properties"] for s in current.get("sheets", [])]
        gws("sheets", "spreadsheets", "batchUpdate", params={"spreadsheetId": sid},
            body={"requests": build_requests(packet, existing_tabs)})
    outcome = verify(sid, packet) | {"resumed": resumed}
    if outcome["ok"]:
        mark_verified(links_out, sid)
    return outcome


def public_view(outcome: Mapping[str, Any]) -> dict[str, Any]:
    """The only fields ever printed, with every string scrubbed of IDs and links."""
    return scrub({k: outcome[k] for k in PUBLIC_KEYS if k in outcome})


def save_links(path: str, outcome: Mapping[str, Any], kind: str = "sheet") -> str:
    """Verified deliveries go to PATH; anything not verified goes to PATH's .recovery.json sibling."""
    target = Path(path)
    record = {k: outcome[k] for k in ("title", "url", "spreadsheet_id", "doc_id", "ids", "stage") if k in outcome}
    record["kind"] = kind
    if not (outcome.get("ok") and (outcome.get("spreadsheet_id") or outcome.get("doc_id"))):
        return recovery_path(path).name
    record["status"] = "verified"
    links = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else []
    links.append(record)
    target.write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target.name


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("packet")
    make.add_argument("--folder", required=True, help="Drive folder ID confirmed by the researcher")
    make.add_argument("--links-out", required=True, help="JSON file that keeps the file IDs and links")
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
            outcome = create(packet, args.folder, args.links_out)
            view = public_view(outcome) | {"links_file": sanitize(save_links(args.links_out, outcome))}
            print(json.dumps(view, ensure_ascii=False, indent=2))
            return 0 if outcome.get("ok") else 1
        if args.command == "verify":
            outcome = verify(args.spreadsheet_id, json.loads(Path(args.packet).read_text(encoding="utf-8")))
            print(json.dumps(public_view(outcome), ensure_ascii=False, indent=2))
            return 0 if outcome["ok"] else 1
        meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta else None
        packet = export_packet(args.spreadsheet_id, meta)
        Path(args.out).write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(sc.validate_sheet(packet).to_dict(), ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:  # never let a traceback print IDs
        print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
