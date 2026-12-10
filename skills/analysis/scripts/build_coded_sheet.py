#!/usr/bin/env python3
"""Create a coded Google Sheet from a sheet packet with gws, then read it back and re-check it.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create PACKET.json [--folder FOLDER_ID] --links-out links.json   (default folder: the researcher's own My Drive)
  verify SPREADSHEET_ID PACKET.json
  export SPREADSHEET_ID --out PACKET.json [--meta ORIGINAL.json]

How it stays safe:
- It never changes a file it did not create. Every file it creates gets a receipt in --links-out's
  .recovery.json before anything is written into it. A retry looks each receipt's file up by its ID
  first: an intact pending file (same title, folder, type and this skill's Drive marker) is resumed;
  a renamed, moved or unmarked one is refused untouched; a confirmed trashed one is set aside. An inaccessible receipt is retained. Any other
  same-title file in the folder is refused untouched.
- A delivered (verified) file is never rewritten: a retry only re-reads it and, if it still matches,
  writes the missing delivery link; if it no longer matches, nothing is changed.
- The Sheet is created in the chosen folder (default: the researcher's own My Drive, private), then filled in size-bounded batches, so a failure
  leaves at most one marked file there. One lock per title and folder (under ~/.cache, shared by
  every run on this Mac) is held from the folder search through read-back and receipts, so a second
  run cannot write in between. Each receipt and link update is file-locked and atomic, with verification recorded before delivery.
- Folder searches page through every result and stop when Drive reports an incomplete search.
- Printed output never contains a file ID or link: IDs this run was given or saw are redacted at any
  length, and long ID-like strings and links are redacted too. IDs go only to --links-out (verified
  deliveries) or to its .recovery.json sibling (anything not verified).
- export and verify exit nonzero when the Sheet fails the sheet check.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Iterator, Mapping, Sequence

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
               "readback_errors", "errors", "resumed", "already_delivered", "links_file")
URL_RE = re.compile(r"https?://\S+")
ID_RE = re.compile(r"\b[A-Za-z0-9_-]{25,}\b")
_KNOWN_IDS: set[str] = set()


SHORT_ID = 8  # IDs shorter than this are matched as whole tokens, so they never garble ordinary words


def remember_id(*values: Any) -> None:
    """IDs this run was given or saw; sanitize() redacts them at any length."""
    for value in values:
        if isinstance(value, str) and value.strip() and value.strip() != MY_DRIVE:
            _KNOWN_IDS.add(value.strip())


def sanitize(text: str) -> str:
    """Strip links, known IDs and Drive-style IDs from text that may be printed."""
    text = URL_RE.sub("[link]", str(text))
    for known in sorted(_KNOWN_IDS, key=len, reverse=True):
        if len(known) >= SHORT_ID:
            text = text.replace(known, "[id]")
        else:
            text = re.sub(r"(?<![A-Za-z0-9_-])" + re.escape(known) + r"(?![A-Za-z0-9_-])", "[id]", text)
    return ID_RE.sub("[id]", text)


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


# gws accepts inline --json only. Keep both the total argv and each argument below
# common exec limits (Linux caps a single argument at 128 KiB on 4 KiB pages).
BATCH_BYTES = 96 * 1024


def encode_body(body: Any) -> str:
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def gws(*args: str, params: Mapping[str, Any] | None = None, body: Any = None) -> Any:
    cmd = [find_gws(), *args]
    if params is not None:
        cmd += ["--params", json.dumps(params)]
    if body is not None:
        cmd += ["--json", encode_body(body)]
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
    """Ordered requests that replace the tabs of a new or owned, unverified Sheet.

    Existing tabs are renamed out of the way, the packet's tabs are added and filled, then the
    old tabs are deleted, so the plan also works when resuming an unverified file.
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


def request_batches(requests: Sequence[dict[str, Any]], limit: int = BATCH_BYTES) -> Iterator[list[dict[str, Any]]]:
    """Preserve request order and cell coordinates while bounding the actual UTF-8 --json argument."""
    overhead = len(encode_body({"requests": []}).encode())

    def pieces(req: dict[str, Any]) -> Iterator[tuple[dict[str, Any], int]]:
        size = len(encode_body(req).encode())
        if size + overhead <= limit:
            yield req, size
            return
        update = req.get("updateCells", {})
        rows, start = update.get("rows", []), update.get("start", {})
        if len(rows) > 1:
            mid = len(rows) // 2
            chunks = ((rows[:mid], start), (rows[mid:], dict(start, rowIndex=start["rowIndex"] + mid)))
        elif len(rows) == 1 and len(rows[0].get("values", [])) > 1:
            values = rows[0]["values"]
            mid = len(values) // 2
            chunks = (([{"values": values[:mid]}], start),
                      ([{"values": values[mid:]}], dict(start, columnIndex=start["columnIndex"] + mid)))
        else:
            raise GwsError("one cell or indivisible request exceeds the gws argument budget; use a Sheets connector")
        for chunk, position in chunks:
            yield from pieces({"updateCells": dict(update, start=position, rows=chunk)})

    batch: list[dict[str, Any]] = []
    used = overhead
    for request in requests:
        for part, size in pieces(request):
            if batch and used + 1 + size > limit:
                yield batch
                batch, used = [], overhead
            used += size + bool(batch)  # comma between adjacent requests
            batch.append(part)
    if batch:
        yield batch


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
        rows = [[str(c) for c in r] + [""] * (len(header) - len(r)) for r in values[1:]]
        tabs.append({"name": name, "role": infer_role(header), "header": header, "rows": rows})
    packet: dict[str, Any] = {"schema_version": 1, "title": info.get("properties", {}).get("title", ""), "tabs": tabs}
    for key in ("lens", "test_artifact", "status_labels", "groups_by_past_behavior"):
        if meta and key in meta:
            packet[key] = meta[key]
    if not meta:
        study = next((r[1] for t in tabs if t["role"] == "start_here" for r in t["rows"] if r and r[0] == "Study"), "")
        status = next((r[1] for t in tabs if t["role"] == "start_here" for r in t["rows"] if r and r[0] == "Status"), "")
        # Prefer an explicit lens over words in the study title; never guess between
        # multiple matches. Legacy Sheets with ambiguous prose can supply --meta.
        words = re.sub(r"[-_ ]+", " ", study.casefold()).replace("check in", "checkin")
        labels = {lens.replace("_", " "): lens for lens in sc.LENSES}
        explicit = {v for k, v in labels.items()
                    if re.search(rf"\b{k} lens\b|\blens\s*[:=]\s*{k}\b", words)}
        matches = explicit or {v for k, v in labels.items() if re.search(rf"\b{k}\b", words)}
        packet["lens"] = matches.pop() if len(matches) == 1 else ""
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
        remember_id(*(f["id"] for f in page.get("files", [])))
        token = page.get("nextPageToken")
        if not token:
            return ids


def verify(sid: str, packet: Mapping[str, Any]) -> dict[str, Any]:
    """Read a created Sheet back, compare title and every cell with the packet, and re-run the check."""
    back = export_packet(sid, packet)
    original = [(t["name"], t["header"], t["rows"]) for t in packet["tabs"]]
    returned = [(t["name"], t["header"], t["rows"]) for t in back["tabs"]]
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


@contextlib.contextmanager
def file_lock(target: Path):
    """Exclusive lock on TARGET's .lock sibling, for read-modify-write of receipts and links."""
    lock_path = target.with_name(target.name + ".lock")
    with open(lock_path, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _read_list(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def _write_list(path: Path, records: list[dict[str, Any]]) -> None:
    """Write atomically: a crash leaves the old file or the new one, never half of either."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, path)


def _ledger(links_out: str) -> list[dict[str, Any]]:
    return _read_list(recovery_path(links_out))


def record_pending(links_out: str, kind: str, title: str, folder_hash: str, file_id: str) -> None:
    """Persist this run's claim on a new file before anything is written into it."""
    path = recovery_path(links_out)
    with file_lock(path):
        records = _read_list(path)
        records.append({"kind": kind, "title": title, "folder": folder_hash, "id": file_id, "status": PENDING})
        _write_list(path, records)


def set_status(links_out: str, file_id: str, status: str) -> None:
    path = recovery_path(links_out)
    with file_lock(path):
        records = _read_list(path)
        changed = False
        for record in records:
            if record.get("id") == file_id and record.get("status") != status:
                record["status"] = status
                changed = True
        if changed:  # an exact retry leaves the receipt file as it was
            _write_list(path, records)


def mark_verified(links_out: str, file_id: str) -> None:
    set_status(links_out, file_id, "verified")


def receipts(links_out: str, kind: str, title: str, folder_hash: str) -> list[dict[str, Any]]:
    """This run's live receipts (pending or verified) for a title in a folder."""
    return [r for r in _ledger(links_out)
            if r.get("kind") == kind and r.get("title") == title and r.get("folder") == folder_hash
            and r.get("status") in (PENDING, "verified")]


def owned_pending(links_out: str, kind: str, title: str, folder_hash: str) -> set[str]:
    return {r["id"] for r in receipts(links_out, kind, title, folder_hash) if r.get("status") == PENDING}


def folder_hash(folder: str) -> str:
    return hashlib.sha256(folder.encode()).hexdigest()[:16]


def lock_dir() -> Path:
    """One place for every run on this Mac (not the per-process temp folder)."""
    return Path(os.environ.get("CODED_OUTPUT_LOCK_DIR") or Path.home() / ".cache" / "coded-output-locks")


@contextlib.contextmanager
def creation_lock(folder: str, title: str):
    """Only one local run may search, create, fill, read back and finalize this title in this folder."""
    directory = lock_dir()
    directory.mkdir(parents=True, exist_ok=True)
    lock = directory / (hashlib.sha256(f"{folder}|{title}".encode()).hexdigest()[:24] + ".lock")
    # An operating-system lock on a persistent per-title file. The kernel drops it when the holding run
    # exits or crashes, so there is no stale-lock cleanup to race on and an empty or leftover file never
    # blocks a retry. The PID written inside is only a hint for a person reading the file.
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise GwsError(f"another run is already creating '{title}' in this folder; wait for it to finish") from None
        os.ftruncate(fd, 0)
        os.write(fd, str(os.getpid()).encode())
        yield
    finally:
        os.close(fd)  # releases the lock; the file itself stays, so no other run can be handed a deleted one


def lookup(file_id: str) -> dict[str, Any]:
    """Only a positive `trashed` result confirms removal. A 404 can mean loss of access."""
    return gws("drive", "files", "get", params={
        "fileId": file_id, "supportsAllDrives": True, "fields": "id,name,mimeType,parents,trashed,appProperties"})


def claim_or_create(kind: str, title: str, folder: str, mime: str, links_out: str, create_fn, *, preflight=None) -> tuple[str | None, str, dict[str, Any]]:
    """Return (file_id, state, refusal); state is 'created', 'resumed' or 'delivered'.
    Never returns a file this run did not create. Call it under creation_lock."""
    if preflight is not None:
        errors = preflight()
        if errors:
            return None, "", {"ok": False, "stage": "source_preflight", "title": title, "errors": errors}
    # Confirm that local recovery storage exists and is writable *before* creating a
    # remote file. If its path is invalid, fail locally rather than orphaning a file.
    links = Path(links_out)
    links.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with file_lock(recovery_path(links_out)), file_lock(links):
        link_records = _read_list(links)
    fh = folder_hash(folder)
    pending: list[str] = []
    delivered: list[str] = []
    # Earlier versions wrote the verified link first. If that process stopped between
    # writes, its pending receipt must still be treated as read-only. A link alone
    # never grants ownership: the receipt, folder and live Drive marker still must match.
    id_field = "doc_id" if kind == "doc" else "spreadsheet_id"
    linked = {r.get(id_field) for r in link_records
              if r.get("kind") == kind and r.get("status") == "verified"}
    for receipt in receipts(links_out, kind, title, fh):
        remember_id(receipt["id"])
        found = lookup(receipt["id"])
        if found.get("trashed") is True:
            if receipt.get("status") == "verified" or receipt["id"] in linked:
                # Something was delivered and handed to the researcher: never replace it behind their back.
                return None, "", {"ok": False, "stage": "delivered_trashed", "title": title,
                                  "errors": [f"the {kind} delivered earlier is in Drive's trash; nothing was changed. "
                                             "Restore it from the trash, or publish under a new title if you want a replacement"]}
            set_status(links_out, receipt["id"], "gone")
            continue
        intact = (found.get("name") == title and folder in (found.get("parents") or [])
                  and found.get("mimeType") == mime
                  and all((found.get("appProperties") or {}).get(k) == v for k, v in MARKER.items()))
        if not intact:
            return None, "", {"ok": False, "stage": "receipt_changed", "title": title,
                              "errors": [f"the {kind} an earlier attempt created was renamed, moved or unmarked in Drive; nothing was changed. "
                                         "Put it back, or remove it in Drive and mark its receipt 'gone', then retry"]}
        (delivered if receipt.get("status") == "verified" or receipt["id"] in linked else pending).append(receipt["id"])
    ours = set(pending) | set(delivered)
    if len(ours) > 1:
        return None, "", {"ok": False, "stage": "duplicates", "title": title,
                          "errors": [f"{len(ours)} {kind}s from earlier attempts are in the folder; keep one, remove the others in Drive, then retry"]}
    foreign = [fid for fid, _ in find_in_folder(title, folder, mime) if fid not in ours]
    if foreign:
        return None, "", {"ok": False, "stage": "title_taken", "title": title,
                          "errors": [f"a {kind} titled '{title}' is already in the folder and this run did not create it; nothing was changed. Use another title, or remove that file in Drive"]}
    if delivered:
        return delivered[0], "delivered", {}
    if pending:
        return pending[0], "resumed", {}
    new_id = create_fn()
    remember_id(new_id)
    record_pending(links_out, kind, title, fh, new_id)
    others = [fid for fid, _ in find_in_folder(title, folder, mime) if fid != new_id]
    if others:
        return None, "", {"ok": False, "stage": "overlap", "title": title,
                          "errors": [f"another run created a {kind} with the same title at the same time; keep one, remove the others in Drive, then retry"]}
    return new_id, "created", {}


def finalize(links_out: str, outcome: dict[str, Any], kind: str, file_id: str, state: str) -> dict[str, Any]:
    """Persist the read-only state before exposing the link. A failed link write is safe to retry."""
    outcome["resumed"] = state != "created"
    outcome["already_delivered"] = state == "delivered"
    if state == "delivered" and not outcome.get("ok"):
        return {"ok": False, "stage": "delivered_changed", "title": outcome.get("title"), "already_delivered": True,
                "errors": [f"this {kind} was already delivered and no longer matches what you are publishing; nothing was changed. "
                           "Publish under a new title for a new version"], "verify": outcome.get("verify")}
    if outcome.get("ok"):
        mark_verified(links_out, file_id)
        outcome["links_file"] = save_links(links_out, outcome, kind)
    else:
        outcome["links_file"] = recovery_path(links_out).name
    return outcome


MY_DRIVE = "root"


def resolve_folder(folder: str | None) -> str:
    """'root' (the default) is the researcher's own My Drive, where new files stay private until they
    share or move them. Return the real folder ID so receipts and parent checks compare like with like."""
    if folder and folder != MY_DRIVE:
        return folder
    found = gws("drive", "files", "get", params={"fileId": MY_DRIVE, "fields": "id"})
    remember_id(found["id"])
    return found["id"]


def create(packet: Mapping[str, Any], folder: str, links_out: str) -> dict[str, Any]:
    result = sc.validate_sheet(packet)
    if not result.ok:
        return {"ok": False, "stage": "validate", "title": packet.get("title"), "errors": result.errors}
    title = packet["title"]
    folder = resolve_folder(folder)
    # Fail before Drive creation if even a single cell cannot fit. Use the largest
    # Sheets ID here so a longer actual ID cannot invalidate the size preflight.
    for _ in request_batches(build_requests(packet, [{"sheetId": 2147483647}])):
        pass

    def new_sheet() -> str:
        return gws("drive", "files", "create", params={"supportsAllDrives": True, "fields": "id"},
                   body={"name": title, "mimeType": SHEET_MIME, "parents": [folder], "appProperties": MARKER})["id"]

    with creation_lock(folder, title):
        sid, state, refusal = claim_or_create("sheet", title, folder, SHEET_MIME, links_out, new_sheet)
        if refusal:
            return refusal
        if state != "delivered":
            current = gws("sheets", "spreadsheets", "get", params={"spreadsheetId": sid, "fields": "sheets.properties(sheetId,title)"})
            existing_tabs = [s["properties"] for s in current.get("sheets", [])]
            for batch in request_batches(build_requests(packet, existing_tabs)):
                gws("sheets", "spreadsheets", "batchUpdate", params={"spreadsheetId": sid}, body={"requests": batch})
        return finalize(links_out, dict(verify(sid, packet)), "sheet", sid, state)


def public_view(outcome: Mapping[str, Any]) -> dict[str, Any]:
    """The only fields ever printed, with every string scrubbed of IDs and links."""
    return scrub({k: outcome[k] for k in PUBLIC_KEYS if k in outcome})


def save_links(path: str, outcome: Mapping[str, Any], kind: str = "sheet") -> str:
    """Verified deliveries go to PATH (one record per file, so a retry never duplicates it);
    anything not verified stays in PATH's .recovery.json sibling."""
    target = Path(path)
    record = {k: outcome[k] for k in ("title", "url", "spreadsheet_id", "doc_id", "ids", "stage") if k in outcome}
    record["kind"] = kind
    file_id = outcome.get("spreadsheet_id") or outcome.get("doc_id")
    if not (outcome.get("ok") and file_id):
        return recovery_path(path).name
    record["status"] = "verified"
    with file_lock(target):
        links = _read_list(target)
        if any((r.get("spreadsheet_id") or r.get("doc_id")) == file_id for r in links):
            return target.name  # already delivered: leave its record, order and extra fields as they are
        links.append(record)
        _write_list(target, links)
    return target.name


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("packet")
    make.add_argument("--folder", default=MY_DRIVE,
                      help="Drive folder ID; default: the researcher's own My Drive (private until they share it)")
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
        remember_id(getattr(args, "folder", None), getattr(args, "spreadsheet_id", None))
        if args.command == "create":
            packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
            outcome = create(packet, args.folder, args.links_out)
            print(json.dumps(public_view(outcome), ensure_ascii=False, indent=2))
            return 0 if outcome.get("ok") else 1
        if args.command == "verify":
            outcome = verify(args.spreadsheet_id, json.loads(Path(args.packet).read_text(encoding="utf-8")))
            print(json.dumps(public_view(outcome), ensure_ascii=False, indent=2))
            return 0 if outcome["ok"] else 1
        meta = json.loads(Path(args.meta).read_text(encoding="utf-8")) if args.meta else None
        packet = export_packet(args.spreadsheet_id, meta)
        Path(args.out).write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = sc.validate_sheet(packet).to_dict()
        print(json.dumps(scrub(result | {"wrote": Path(args.out).name}), ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    except Exception as exc:  # never let a traceback print IDs
        print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
