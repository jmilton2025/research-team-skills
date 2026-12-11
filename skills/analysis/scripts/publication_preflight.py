"""Read-only source and live Sheet checks at the findings writer boundary."""
import json
from pathlib import Path
import re

import analysis_contract
import build_coded_sheet
import check_quotes
import sheet_contract
import source_contract


def doc_source_errors(sheet_url, sheet_path, findings_path, title, markdown):
    match = re.fullmatch(r'https://docs\.google\.com/spreadsheets/d/([\w-]+)/edit(?:[?#][^\s]*)?', sheet_url or '')
    if not match or not sheet_path or not findings_path:
        return ['supply the verified Google Sheet URL, --sheet-packet and --findings-packet']
    try:
        if any(Path(p).resolve().name.lower().endswith('.key.json') for p in (sheet_path, findings_path)):
            return ['private keys are not analysis inputs']
        sheet, findings = [json.loads(Path(p).read_bytes()) for p in (sheet_path, findings_path)]
        # Check the in-memory bytes that will be rendered, not a re-read of a mutable Markdown path.
        index = source_contract.load_intake()
        if not sheet_contract.lint_sheet(sheet).ok or source_contract.reconcile(sheet, index):
            return ['coded Sheet does not match its pinned, deidentified source; run sheet_contract.py validate']
        if (not analysis_contract.validate_packet(findings).ok or analysis_contract.lint_sheet_crosscheck(findings, sheet)
                or findings['title'] != title or not any(link.get('label') == 'Coded Sheet' and link.get('url') == sheet_url
                                                         for link in findings['links'])):
            return ['findings packet, title or Coded Sheet link does not match the validated Sheet']
        if not check_quotes.audit(sheet, markdown, sorted(index.paths))['ok']:
            return ['quote or selection failed the source audit; inspect locally with check_quotes.py']
        if not build_coded_sheet.verify(match[1], sheet)['ok']:
            return ['linked native Sheet differs from the source-verified packet; no Doc write']
    except (ValueError, OSError, TypeError, KeyError, AttributeError, IndexError):
        return ['cannot verify private source or packet inputs; no Doc write']
    return []
