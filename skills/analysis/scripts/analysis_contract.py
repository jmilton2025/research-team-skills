#!/usr/bin/env python3
"""Validate analysis content and emit an offline rendering manifest.

This module performs no API calls. It gives the analysis skill a deterministic
gate between approved research content and either the custom Docs MCP adapter or
the raw Google Docs API adapter.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

import style_instacart_green as style


CANONICAL_TEST_WARNING = (
    "⚠️ TEST RUN — generated to test the analysis skill and workflow, not as an "
    "approved research deliverable. Input may be authorized real data or simulated "
    "data; see Method for provenance. Do not file or share as approved research."
)
MODES = {"single_session", "pilot_signals", "multi_session"}
BACKENDS = {"custom_mcp", "docs_api"}
STATUS_LABELS = {"TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY"}
INPUT_PROVENANCE = {"authorized_real_data", "simulated_data", "mixed"}
CONFIDENCE_DIMENSIONS = {
    "source_integrity",
    "attribution_certainty",
    "evidence_directness",
    "within_case_coherence",
    "cross_case_support",
    "transferability",
}
SINGLE_SESSION_FORBIDDEN = {
    "theme language": re.compile(r"\bthemes?\b", re.IGNORECASE),
    "cluster language": re.compile(r"\bclusters?\b", re.IGNORECASE),
    "pattern language": re.compile(r"\bpatterns?\b", re.IGNORECASE),
    "percentage": re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|percent\b)", re.IGNORECASE),
    "1-of-1 framing": re.compile(r"\b1\s*(?:of|/)\s*1\b", re.IGNORECASE),
    "priority code": re.compile(r"\bP[0-2]\b", re.IGNORECASE),
    "build/ship recommendation": re.compile(
        r"\b(?:build|ship|launch|implement)\w*\b.{0,50}"
        r"\b(?:feature|view|screen|interface|ui|product|experience|roadmap)\b",
        re.IGNORECASE,
    ),
    "product/roadmap priority language": re.compile(
        r"\b(?:product|roadmap)\s+priorit(?:y|ies|ization|ise|ize|ized)\b",
        re.IGNORECASE,
    ),
}

PILOT_FORBIDDEN = {
    label: expression
    for label, expression in SINGLE_SESSION_FORBIDDEN.items()
    if label != "1-of-1 framing"
}
PILOT_FORBIDDEN["saturation claim"] = re.compile(r"\bsaturat\w*", re.IGNORECASE)
PILOT_SUPPORT = re.compile(r"^(\d+) of (\d+) participants?\b")

# An unqualified fraction can count tasks, diary entries, etc. Only compare study-unit
# ratios, explicitly labelled support, or ratios with a clear participant predicate.
COUNT_WORDS = {word: n for n, word in enumerate("zero one two three four five six seven eight nine ten".split())}
COUNT_TOKEN = r"(\d+|" + "|".join(COUNT_WORDS) + ")"
PROSE_RATIO = re.compile(rf"(?<![\w./-]){COUNT_TOKEN}(?:\s*/\s*|\s+(?:out\s+)?of\s+(?:the\s+)?){COUNT_TOKEN}\b", re.I)
SUPPORT_UNIT = re.compile(
    r"\s+(?:(?:usable|eligible|coded|independent|study)\s+)*(?:participants?|sessions?|cases?|"
    r"respondents?|shoppers?|users?|testers?|people|customers?|employees?)\b", re.I
)
SUBJECT_START = re.compile(r"(?:^|[.!?;:—])\s*(?:only\s+)?$", re.I)
SUPPORT_VERB = re.compile(r"\s+(?:found|said|chose|agreed|(?:reported|selected|rated|noticed|preferred)"
                          r"(?=\s+(?:the|a|an|it|that)\b))\b", re.I)


@dataclass(frozen=True)
class ValidationResult:
    errors: list[str]
    mode: str | None
    context_count: int
    finding_count: int

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "mode": self.mode,
            "counts": {
                "context_items": self.context_count,
                "findings": self.finding_count,
            },
            "errors": self.errors,
        }


class ContractError(ValueError):
    """Raised when a render manifest is requested for invalid content."""


def _is_nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _require_text(container: Mapping[str, Any], key: str, path: str, errors: list[str]) -> None:
    if not _is_nonempty_text(container.get(key)):
        errors.append(f"{path}.{key} must be non-empty text")


def _validate_confidence(
    value: Any, path: str, errors: list[str], *, mode: str | None
) -> None:
    if not isinstance(value, Mapping):
        errors.append(f"{path}.confidence must be an object")
        return
    if set(value) != CONFIDENCE_DIMENSIONS:
        expected = ", ".join(sorted(CONFIDENCE_DIMENSIONS))
        errors.append(f"{path}.confidence must contain exactly: {expected}")
        return
    for dimension in sorted(CONFIDENCE_DIMENSIONS):
        detail = value.get(dimension)
        if not isinstance(detail, Mapping):
            errors.append(f"{path}.confidence.{dimension} must be an object")
            continue
        _require_text(detail, "rating", f"{path}.confidence.{dimension}", errors)
        _require_text(detail, "basis", f"{path}.confidence.{dimension}", errors)
    if mode == "single_session":
        cross_case = value.get("cross_case_support", {})
        if isinstance(cross_case, Mapping) and cross_case.get("rating") != "N/A":
            errors.append(f"{path}.confidence.cross_case_support rating must be N/A")
        transferability = value.get("transferability", {})
        if (
            isinstance(transferability, Mapping)
            and transferability.get("rating") != "not_assessable"
        ):
            errors.append(
                f"{path}.confidence.transferability rating must be not_assessable"
            )
    if mode == "pilot_signals":
        cross_case = value.get("cross_case_support", {})
        if isinstance(cross_case, Mapping) and str(cross_case.get("rating", "")).lower() == "high":
            errors.append(f"{path}.confidence.cross_case_support cannot be high for pilot signals")
        transferability = value.get("transferability", {})
        if isinstance(transferability, Mapping) and str(
            transferability.get("rating", "")
        ).lower() not in {"low", "not_assessable"}:
            errors.append(
                f"{path}.confidence.transferability must be low or not_assessable for pilot signals"
            )


def _validate_evidence(value: Any, path: str, errors: list[str]) -> None:
    evidence = _list(value)
    if not evidence:
        errors.append(f"{path}.evidence must contain at least one item")
        return
    for index, item in enumerate(evidence):
        item_path = f"{path}.evidence[{index}]"
        if not isinstance(item, Mapping):
            errors.append(f"{item_path} must be an object")
            continue
        for key in (
            "id",
            "task",
            "participant_id",
            "source",
            "source_locator",
            "evidence_origin",
            "evidence_kind",
            "attribution_certainty",
            "claim_status",
            "scope_status",
            "text_representation",
            "evidence_text",
        ):
            _require_text(item, key, item_path, errors)
        evidence_origin = item.get("evidence_origin")
        if not _is_nonempty_text(evidence_origin) or evidence_origin not in {
            "observed",
            "spontaneous",
            "prompted",
            "annotation",
        }:
            errors.append(
                f"{item_path}.evidence_origin must be observed, spontaneous, prompted, or annotation"
            )
        attribution = item.get("attribution_certainty")
        if not _is_nonempty_text(attribution) or attribution not in {
            "certain",
            "probable",
            "uncertain",
        }:
            errors.append(
                f"{item_path}.attribution_certainty must be certain, probable, or uncertain"
            )
        claim_status = item.get("claim_status")
        if not _is_nonempty_text(claim_status) or claim_status not in {"stated", "inferred"}:
            errors.append(f"{item_path}.claim_status must be stated or inferred")
        representation = item.get("text_representation")
        if not _is_nonempty_text(representation) or representation not in {
            "verbatim",
            "normalized_verbatim",
            "paraphrase",
            "observed_description",
            "selection",
        }:
            errors.append(
                f"{item_path}.text_representation must be verbatim, normalized_verbatim, paraphrase, observed_description, or selection"
            )
        if representation == "normalized_verbatim":
            _require_text(item, "normalization_note", item_path, errors)


def _validate_links(
    value: Any,
    errors: list[str],
    *,
    allow_empty_local_test: bool,
    links_note: Any,
) -> None:
    if not isinstance(value, list):
        errors.append("links must be a list")
        return
    links = value
    if not links:
        if allow_empty_local_test:
            if not _is_nonempty_text(links_note):
                errors.append(
                    "local test runs with no links require a non-empty links_note"
                )
            return
        errors.append("links must contain at least one item")
        return
    for index, link in enumerate(links):
        path = f"links[{index}]"
        if not isinstance(link, Mapping):
            errors.append(f"{path} must be an object")
            continue
        _require_text(link, "label", path, errors)
        url = link.get("url")
        try:
            parsed = urlparse(url) if _is_nonempty_text(url) else None
            valid_url = bool(
                parsed
                and parsed.scheme in {"http", "https"}
                and parsed.hostname
            )
        except ValueError:
            valid_url = False
        # Before delivery the Sheet does not exist yet: its link may be the [Coded Sheet] placeholder,
        # replaced with the verified Sheet URL once build_coded_sheet.py has read the Sheet back.
        pending_sheet = url == "[Coded Sheet]" and "coded sheet" in str(link.get("label", "")).lower()
        if not valid_url and not pending_sheet:
            errors.append(f"{path}.url must be an http(s) URL")


def _validate_context_items(
    value: Any, errors: list[str], *, mode: str | None
) -> list[Any]:
    items = _list(value)
    if not items:
        errors.append("context_items must contain at least one item")
        return items
    for index, item in enumerate(items):
        path = f"context_items[{index}]"
        if not isinstance(item, Mapping):
            errors.append(f"{path} must be an object")
            continue
        for key in ("id", "label", "claim"):
            _require_text(item, key, path, errors)
        if _is_nonempty_text(item.get("label")) and not item["label"].startswith("Context —"):
            errors.append(f"{path}.label must start with 'Context —'")
        _validate_evidence(item.get("evidence"), path, errors)
        _validate_confidence(item.get("confidence"), path, errors, mode=mode)
    return items


def _validate_findings(value: Any, mode: str | None, errors: list[str], group_sizes: Any) -> list[Any]:
    findings = _list(value)
    if not findings:
        errors.append("findings must contain at least one item")
        return findings
    for index, finding in enumerate(findings):
        path = f"findings[{index}]"
        if not isinstance(finding, Mapping):
            errors.append(f"{path} must be an object")
            continue
        for key in ("id", "label", "title", "analysis"):
            _require_text(finding, key, path, errors)
        grouped = mode == "multi_session" and _is_nonempty_text(finding.get("group"))
        n = group_sizes.get(finding["group"]) if grouped and isinstance(group_sizes, Mapping) else None
        # If group sizes are omitted, the Sheet cross-check resolves the group's label and limits.
        pilot_group = grouped and type(n) is int and 0 < n < 5
        allow_signal = mode == "pilot_signals" or pilot_group or (grouped and n is None)
        allowed_labels = ("Finding —", "Signal —") if allow_signal else ("Finding —",)
        if _is_nonempty_text(finding.get("label")) and not finding["label"].startswith(allowed_labels):
            errors.append(f"{path}.label must start with " + " or ".join(f"'{x}'" for x in allowed_labels))
        _validate_evidence(finding.get("evidence"), path, errors)
        if pilot_group:
            _validate_pilot_group(finding, path, n, errors)
        else:
            _validate_confidence(finding.get("confidence"), path, errors, mode=mode)
        if mode == "single_session":
            if "recommendation" in finding:
                errors.append("single_session findings must not contain a recommendation field")
            next_step = finding.get("next_research_step")
            if not isinstance(next_step, Mapping) or next_step.get("kind") != "validation_hypothesis":
                errors.append(
                    "single_session findings must use a validation_hypothesis next_research_step, not a product action"
                )
                continue
            _require_text(next_step, "label", f"{path}.next_research_step", errors)
            _require_text(next_step, "text", f"{path}.next_research_step", errors)
            validation_priority = next_step.get("validation_priority")
            if not isinstance(validation_priority, Mapping):
                errors.append(
                    f"{path}.next_research_step.validation_priority must be an object"
                )
            else:
                priority_level = validation_priority.get("level")
                if (
                    not _is_nonempty_text(priority_level)
                    or priority_level not in {"High", "Medium", "Low"}
                ):
                    errors.append(
                        f"{path}.next_research_step.validation_priority.level must be High, Medium, or Low"
                    )
                _require_text(
                    validation_priority,
                    "rationale",
                    f"{path}.next_research_step.validation_priority",
                    errors,
                )
            raw_cues = next_step.get("analyst_generated_cues")
            if not isinstance(raw_cues, list):
                errors.append(
                    f"{path}.next_research_step.analyst_generated_cues must be a list"
                )
                cues = []
            else:
                cues = raw_cues
            for cue_index, cue in enumerate(cues):
                cue_path = f"{path}.next_research_step.analyst_generated_cues[{cue_index}]"
                if not isinstance(cue, Mapping):
                    errors.append(f"{cue_path} must be an object")
                    continue
                _require_text(cue, "cue", cue_path, errors)
                if cue.get("label") != "analyst_generated":
                    errors.append(f"{cue_path}.label must be 'analyst_generated'")
    return findings


def _validate_limitations(value: Any, mode: str | None, errors: list[str]) -> None:
    limitations = _list(value)
    if not limitations:
        errors.append("limitations must contain at least one item")
        return
    types: set[str] = set()
    for index, limitation in enumerate(limitations):
        path = f"limitations[{index}]"
        if not isinstance(limitation, Mapping):
            errors.append(f"{path} must be an object")
            continue
        _require_text(limitation, "type", path, errors)
        _require_text(limitation, "text", path, errors)
        if _is_nonempty_text(limitation.get("type")):
            types.add(limitation["type"])
    if mode == "single_session":
        for required in ("consent_provenance", "speaker_separation"):
            if required not in types:
                errors.append(f"single_session limitations must include a '{required}' entry: "
                              f"{SINGLE_SESSION_LIMITATIONS[required]}")


SINGLE_SESSION_LIMITATIONS = {
    "consent_provenance": "the basis for the analysis (researcher-run study analysis) and the deidentification status",
    "speaker_separation": "how moderator and participant speech were told apart",
}


def _analysis_text(packet: Mapping[str, Any]) -> str:
    content = {
        "context_items": packet.get("context_items", []),
        "findings": packet.get("findings", []),
    }
    return json.dumps(content, ensure_ascii=False)


def _claim_text(packet: Mapping[str, Any]) -> str:
    """Return analyst-authored claim text, excluding evidence and limitations."""
    text: list[str] = []
    for item in _list(packet.get("context_items")):
        if isinstance(item, Mapping):
            text.extend(
                value
                for value in (item.get("label"), item.get("claim"))
                if _is_nonempty_text(value)
            )
    for finding in _list(packet.get("findings")):
        if not isinstance(finding, Mapping):
            continue
        text.extend(
            value
            for value in (
                finding.get("label"),
                finding.get("title"),
                finding.get("analysis"),
            )
            if _is_nonempty_text(value)
        )
        next_step = finding.get("next_research_step")
        if isinstance(next_step, Mapping):
            text.extend(
                value
                for value in (next_step.get("label"), next_step.get("text"))
                if _is_nonempty_text(value)
            )
            validation_priority = next_step.get("validation_priority")
            if isinstance(validation_priority, Mapping) and _is_nonempty_text(
                validation_priority.get("rationale")
            ):
                text.append(validation_priority["rationale"])
    return "\n".join(text)


def _all_evidence(packet: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [
        evidence_item
        for item in _list(packet.get("context_items")) + _list(packet.get("findings"))
        if isinstance(item, Mapping)
        for evidence_item in _list(item.get("evidence"))
        if isinstance(evidence_item, Mapping)
    ]


def _validate_single_session_boundaries(packet: Mapping[str, Any], errors: list[str]) -> None:
    if "priority_actions" in packet:
        errors.append("single_session packets must not contain priority_actions")
    claim_text = _claim_text(packet)
    for label, expression in SINGLE_SESSION_FORBIDDEN.items():
        if expression.search(claim_text):
            errors.append(f"single_session content contains forbidden {label}")
    serialized = _analysis_text(packet)
    evidence = _all_evidence(packet)
    participant_ids = {
        item.get("participant_id")
        for item in evidence
        if _is_nonempty_text(item.get("participant_id"))
    }
    if len(participant_ids) != 1:
        errors.append("single_session evidence must reference exactly one participant")
    method = packet.get("method")
    declared = method.get("participant_ids") if isinstance(method, Mapping) else None
    declared_is_text = isinstance(declared, list) and all(
        _is_nonempty_text(item) for item in declared
    )
    if not declared_is_text:
        errors.append("method.participant_ids must contain only participant ID text")
    elif len(declared) != 1 or set(declared) != participant_ids:
        errors.append(
            "single_session method.participant_ids must exactly match the evidence participant"
        )
    raw_annotations = packet.get("excluded_annotations", [])
    if not isinstance(raw_annotations, list):
        errors.append("excluded_annotations must be a list")
        raw_annotations = []
    for index, annotation in enumerate(raw_annotations):
        path = f"excluded_annotations[{index}]"
        if not isinstance(annotation, Mapping):
            errors.append(f"{path} must be an object")
            continue
        _require_text(annotation, "value", path, errors)
        if annotation.get("reason") != "platform_annotation":
            errors.append(f"{path}.reason must be 'platform_annotation'")
        value = annotation.get("value")
        if _is_nonempty_text(value) and value.casefold() in serialized.casefold():
            errors.append(f"{path}.value appears in analysis content and was not excluded")


PARTICIPANT_ID = re.compile(r"(?<![\w-])(?:[A-Za-z0-9]+-)*P\d{2,}(?![\w-])")
_NOT_AUTHORED = {"evidence", "limitations", "test_artifact_warning", "links", "links_note", "status_labels",
                 "excluded_annotations", "confidence", "method"}


def _authored_text(value: Any, key: str = "") -> str:
    """All analyst-written strings in the packet, outside evidence, limitations and labels."""
    if key in _NOT_AUTHORED:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        return "\n".join(_authored_text(v, k) for k, v in value.items())
    if isinstance(value, list):
        return "\n".join(_authored_text(v, key) for v in value)
    return ""


def _validate_pilot_language(text: str, path: str, errors: list[str]) -> None:
    for label, expression in PILOT_FORBIDDEN.items():
        if expression.search(text):
            errors.append(f"{path} content contains forbidden {label}")


def _validate_pilot_signals(packet: Mapping[str, Any], errors: list[str]) -> None:
    """Pilot Signals (n=2-4): exact support, validation questions, no theme or action language."""
    if "priority_actions" in packet:
        errors.append("pilot_signals packets must not contain priority_actions")
    method = packet.get("method")
    declared = method.get("participant_ids") if isinstance(method, Mapping) else None
    declared_set: set[str] = set()
    if (
        isinstance(declared, list)
        and all(_is_nonempty_text(item) for item in declared)
        and 2 <= len(set(declared)) <= 4
    ):
        declared_set = set(declared)
    else:
        errors.append("pilot_signals method.participant_ids must list 2 to 4 participants")
    evidence_participants = {
        item.get("participant_id")
        for item in _all_evidence(packet)
        if _is_nonempty_text(item.get("participant_id"))
    }
    if declared_set and not evidence_participants <= declared_set:
        errors.append("pilot_signals evidence must come from the declared participants")
    claim_text = _claim_text(packet) + "\n" + _authored_text(packet)
    _validate_pilot_language(claim_text, "pilot_signals", errors)
    if declared_set:
        # The document title is metadata: a study or project tag such as "P17" is not speech about
        # another participant. Scan every finding, claim and all other narrative (bare IDs and explicit
        # attributions included), but not the packet's own title.
        scan = {key: value for key, value in packet.items() if key != "title"}
        named = {m.group(0) for m in PARTICIPANT_ID.finditer(_claim_text(packet) + "\n" + _authored_text(scan))}
        unknown = sorted(named - declared_set)
        if unknown:
            errors.append("pilot_signals content names participants not in method.participant_ids: " + ", ".join(unknown))
    for index, finding in enumerate(_list(packet.get("findings"))):
        if not isinstance(finding, Mapping):
            continue
        _validate_pilot_finding(finding, f"findings[{index}]", len(declared_set) or None, errors)


def _validate_pilot_finding(finding: Mapping[str, Any], path: str, n: int | None, errors: list[str]) -> None:
    if "recommendation" in finding:
        errors.append(f"{path}: pilot signals must not contain a recommendation field")
    support = finding.get("support")
    match = PILOT_SUPPORT.match(support) if _is_nonempty_text(support) else None
    if not match:
        errors.append(f"{path}.support must read 'n of N participants'")
    else:
        count, total = int(match.group(1)), int(match.group(2))
        if n is not None and total > n:
            errors.append(
                f"{path}.support base cannot exceed the {n} declared participants"
            )
        if total == 0 or count > total:
            errors.append(f"{path}.support count must be between 0 and N with a positive base")
    next_step = finding.get("next_research_step")
    if not isinstance(next_step, Mapping) or next_step.get("kind") != "validation_hypothesis":
        errors.append(f"{path}: pilot signals need a validation_hypothesis next_research_step")
    else:
        _require_text(next_step, "label", f"{path}.next_research_step", errors)
        _require_text(next_step, "text", f"{path}.next_research_step", errors)


def _validate_pilot_group(finding: Mapping[str, Any], path: str, n: int, errors: list[str]) -> None:
    """Apply the pilot ceiling to this group's finding, not to the whole multi-session report."""
    _validate_pilot_finding(finding, path, n, errors)
    _validate_confidence(finding.get("confidence"), path, errors, mode="pilot_signals")
    prose = _authored_text({k: v for k, v in finding.items() if k not in {"id", "group", "codes", "choice"}})
    _validate_pilot_language(prose, path, errors)


def _validate_group_priorities(packet: Mapping[str, Any], errors: list[str]) -> None:
    """When per-group sizes are declared, priorities may rest only on groups of 5+ usable cases."""
    method = packet.get("method")
    group_n = method.get("group_usable_n") if isinstance(method, Mapping) else None
    actions = packet.get("priority_actions")
    if not isinstance(group_n, Mapping) or not isinstance(actions, list):
        return
    small = {g for g, n in group_n.items() if not isinstance(n, int) or n < 5}
    for index, action in enumerate(actions):
        if not isinstance(action, Mapping) or action.get("code") == "Guardrail":
            continue
        rests_on = action.get("rests_on")
        if not isinstance(rests_on, list) or not rests_on:
            errors.append(
                f"priority_actions[{index}].rests_on must list the groups the action rests on when method.group_usable_n is declared"
            )
        elif not set(rests_on) <= set(group_n):
            errors.append(f"priority_actions[{index}].rests_on names a group that is not in method.group_usable_n")
        elif set(rests_on) & small:
            errors.append(
                f"priority_actions[{index}] rests on a group with fewer than 5 usable cases; write it as a validation question instead"
            )


def _validate_priority_actions(value: Any, errors: list[str]) -> None:
    if value is None:
        return
    actions = _list(value)
    if value is not None and not isinstance(value, list):
        errors.append("priority_actions must be a list")
        return
    for index, action in enumerate(actions):
        path = f"priority_actions[{index}]"
        if not isinstance(action, Mapping):
            errors.append(f"{path} must be an object")
            continue
        try:
            style.priority_color(action.get("code"))
        except ValueError:
            errors.append(f"{path}.code must be P0, P1, P2, or Guardrail")
        _require_text(action, "action", path, errors)
        _require_text(action, "confidence", path, errors)


def validate_packet(packet: Any) -> ValidationResult:
    """Validate a single-session memo, pilot-signals read or multi-session synthesis packet."""
    errors: list[str] = []
    if not isinstance(packet, Mapping):
        return ValidationResult(["packet must be a JSON object"], None, 0, 0)

    mode = packet.get("mode")
    if not _is_nonempty_text(mode) or mode not in MODES:
        errors.append("mode must be 'single_session', 'pilot_signals' or 'multi_session'")
        normalized_mode = None
    else:
        normalized_mode = mode
    if packet.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    for key in ("title", "research_question"):
        _require_text(packet, key, "packet", errors)
    audience = _list(packet.get("audience"))
    if not audience or not all(_is_nonempty_text(item) for item in audience):
        errors.append("audience must contain at least one non-empty label")
    method = packet.get("method")
    if not isinstance(method, Mapping):
        errors.append("method must be an object")
    else:
        _require_text(method, "name", "method", errors)
        _require_text(method, "scope", "method", errors)

    raw_status_labels = packet.get("status_labels", [])
    status_labels = raw_status_labels if isinstance(raw_status_labels, list) else []
    status_labels_valid = isinstance(raw_status_labels, list) and all(
        _is_nonempty_text(label) and label in STATUS_LABELS
        for label in raw_status_labels
    )
    if not status_labels_valid:
        errors.append(
            "status_labels may contain only TEST RUN, SIMULATED DATA, or DRAFT REAL STUDY"
        )

    is_test = packet.get("test_artifact")
    if not isinstance(is_test, bool):
        errors.append("test_artifact must be true or false")
    elif is_test:
        if not str(packet.get("title", "")).startswith("[TEST]"):
            errors.append("test artifact title must start with [TEST]")
        if "TEST RUN" not in status_labels:
            errors.append("test artifacts must include the TEST RUN status label")
        if packet.get("test_artifact_warning") != CANONICAL_TEST_WARNING:
            errors.append("test artifact warning is missing or non-canonical")
        input_provenance = (
            method.get("input_provenance") if isinstance(method, Mapping) else None
        )
        if (
            not _is_nonempty_text(input_provenance)
            or input_provenance not in INPUT_PROVENANCE
        ):
            errors.append(
                "test artifact method.input_provenance must identify real, simulated, or mixed input"
            )
        elif input_provenance in {"simulated_data", "mixed"} and "SIMULATED DATA" not in status_labels:
            errors.append(
                "simulated or mixed test input must include the SIMULATED DATA status label"
            )
        elif input_provenance == "authorized_real_data" and "SIMULATED DATA" in status_labels:
            errors.append(
                "authorized real test input must not be labelled SIMULATED DATA"
            )
        if "DRAFT REAL STUDY" in status_labels:
            errors.append("TEST RUN and DRAFT REAL STUDY must not be combined")
    _validate_links(
        packet.get("links"),
        errors,
        allow_empty_local_test=is_test is True and "TEST RUN" in status_labels,
        links_note=packet.get("links_note"),
    )
    context_items = _list(packet.get("context_items"))
    if normalized_mode == "single_session":
        context_items = _validate_context_items(
            packet.get("context_items"), errors, mode=normalized_mode
        )
    elif "context_items" in packet:
        context_items = _validate_context_items(
            packet.get("context_items"), errors, mode=normalized_mode
        )
    group_sizes = method.get("group_usable_n") if isinstance(method, Mapping) else None
    findings = _validate_findings(packet.get("findings"), normalized_mode, errors, group_sizes)
    # One evidence item may back several findings; an ID may repeat only for the identical item.
    seen_evidence: dict[str, str] = {}
    conflicting_ids = False
    for item in _all_evidence(packet):
        evidence_id = item.get("id")
        if not _is_nonempty_text(evidence_id):
            continue
        canonical = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if seen_evidence.setdefault(evidence_id, canonical) != canonical:
            conflicting_ids = True
    if conflicting_ids:
        errors.append("evidence IDs must be unique")
    _validate_limitations(packet.get("limitations"), normalized_mode, errors)
    if normalized_mode == "single_session":
        _validate_single_session_boundaries(packet, errors)
    elif normalized_mode == "pilot_signals":
        _validate_pilot_signals(packet, errors)
    elif normalized_mode == "multi_session":
        _validate_priority_actions(packet.get("priority_actions"), errors)
        _validate_group_priorities(packet, errors)
    _validate_needs_report(packet, normalized_mode, errors)

    return ValidationResult(errors, normalized_mode, len(context_items), len(findings))


NEEDS_TEXT_KEYS = ("masthead", "title", "byline", "summary", "method_note")
NEEDS_AUTHORED_KEYS = ("summary", "fix_first", "question")
NEEDS_RACI = ("responsible", "accountable", "consulted", "informed")
NEEDS_SNAPSHOT_LINES = ("background", "objective", "test")
SNAPSHOT_MAX_WORDS = 45


def _validate_needs_report(packet: Mapping[str, Any], mode: str | None, errors: list[str]) -> None:
    """The Needs layout (references/needs-layout.md): needs reference findings; counts live only in findings."""
    layout = packet.get("layout")
    if layout is None:
        return
    if layout != "needs":
        errors.append("layout must be 'needs' when it is given")
        return
    if mode == "single_session":
        errors.append("the Needs layout is for two or more usable cases; n=1 keeps the single-session memo")
        return
    report = packet.get("needs_report")
    if not isinstance(report, Mapping):
        errors.append("layout 'needs' requires a needs_report object")
        return
    for key in NEEDS_TEXT_KEYS:
        _require_text(report, key, "needs_report", errors)
    raci = report.get("raci")
    if not isinstance(raci, Mapping) or not all(_is_nonempty_text(raci.get(k)) for k in NEEDS_RACI):
        errors.append("needs_report.raci needs responsible, accountable, consulted and informed, copied from the "
                      "research plan (write 'Not named in the research plan' for a role it leaves out)")
    snapshot = report.get("snapshot")
    if not isinstance(snapshot, Mapping):
        errors.append("needs_report.snapshot needs background, objective, research_questions and test")
    else:
        for key in NEEDS_SNAPSHOT_LINES:
            line = snapshot.get(key)
            if not _is_nonempty_text(line):
                errors.append(f"needs_report.snapshot.{key} is required")
            elif len(line.split()) > SNAPSHOT_MAX_WORDS:
                errors.append(f"needs_report.snapshot.{key} must be one short line ({SNAPSHOT_MAX_WORDS} words at most)")
            elif any(SUPPORT_UNIT.match(line[m.end():]) for m in PROSE_RATIO.finditer(line)):
                errors.append(f"needs_report.snapshot.{key} holds a count; counts belong in findings")
        questions = _list(snapshot.get("research_questions"))
        if not 1 <= len(questions) <= 5 or not all(_is_nonempty_text(q) and q.strip().endswith("?") for q in questions):
            errors.append("needs_report.snapshot.research_questions must list 1 to 5 questions, each ending with '?'")
    lead = report.get("lens_lead")
    if not isinstance(lead, Mapping) or not _is_nonempty_text(lead.get("title")) \
            or not _list(lead.get("header")) or not _list(lead.get("rows")):
        errors.append("needs_report.lens_lead needs a title, a header and at least one row")
    else:
        width = len(lead["header"])
        for index, row in enumerate(_list(lead["rows"])):
            if not isinstance(row, list) or len(row) != width or not all(_is_nonempty_text(c) for c in row):
                errors.append(f"needs_report.lens_lead.rows[{index}] must have {width} non-empty cells")
        status_columns = lead.get("status_columns", [])
        if not isinstance(status_columns, list) or not all(type(c) is int and 0 < c < width for c in status_columns):
            errors.append("needs_report.lens_lead.status_columns must list column numbers after the first column")
    needs = _list(report.get("needs"))
    if not 1 <= len(needs) <= 6:
        errors.append("needs_report.needs must list 1 to 6 needs")
    finding_ids = {f.get("id") for f in _list(packet.get("findings")) if isinstance(f, Mapping)}
    seen: set[str] = set()
    for index, need in enumerate(needs):
        path = f"needs_report.needs[{index}]"
        if not isinstance(need, Mapping):
            errors.append(f"{path} must be an object")
            continue
        _require_text(need, "want", path, errors)
        if mode == "pilot_signals":
            if "needs_to" in need:
                errors.append(f"{path}: pilot signals use validation_question, not needs_to")
            _require_text(need, "validation_question", path, errors)
        else:
            _require_text(need, "needs_to", path, errors)
        refs = _list(need.get("working")) + _list(need.get("friction"))
        if not refs:
            errors.append(f"{path} must reference at least one finding in working or friction")
        for fid in refs:
            if fid not in finding_ids:
                errors.append(f"{path} references unknown finding {fid!r}")
            elif fid in seen:
                errors.append(f"{path}: finding {fid!r} is used by more than one need")
            seen.add(fid)
    for finding in _list(packet.get("findings")):
        if isinstance(finding, Mapping):
            for key in ("title", "analysis"):
                if _is_nonempty_text(finding.get(key)) and re.search(r"\b(?:Finding|Signal) \d+\b", finding[key]):
                    errors.append(f"finding {finding.get('id')!r} {key} points to a numbered finding; the Needs layout "
                                  "has no finding numbers, so name the need or the finding instead")
    hmw = _list(report.get("hmw"))
    if not hmw or not all(_is_nonempty_text(h) and h.strip().lower().startswith("how might we") for h in hmw):
        errors.append("needs_report.hmw must list questions that start 'How might we'")
    if mode == "multi_session" and not _list(packet.get("priority_actions")):
        errors.append("the Needs layout's 'What to do first' table needs priority_actions in multi_session packets")
    profiles = report.get("profiles")
    if profiles is not None:
        ids = set(_list((packet.get("method") or {}).get("participant_ids"))) if isinstance(packet.get("method"), Mapping) else set()
        if not isinstance(profiles, Mapping) or not all(_is_nonempty_text(v) for v in profiles.values()):
            errors.append("needs_report.profiles must map case keys to short descriptions")
        elif ids and not set(profiles) <= ids:
            errors.append("needs_report.profiles names a case key that is not in method.participant_ids")
    for key in NEEDS_AUTHORED_KEYS:
        text = report.get(key)
        if _is_nonempty_text(text):
            for match in PROSE_RATIO.finditer(text):
                if SUPPORT_UNIT.match(text[match.end():]):
                    errors.append(f"needs_report.{key}: '{match.group()}' is a count; counts belong in findings, "
                                  "where they are checked against the Sheet")
    for index, need in enumerate(needs):
        if isinstance(need, Mapping):
            for key in ("want", "needs_to", "validation_question"):
                text = need.get(key)
                if _is_nonempty_text(text) and any(SUPPORT_UNIT.match(text[m.end():]) for m in PROSE_RATIO.finditer(text)):
                    errors.append(f"needs_report.needs[{index}].{key} holds a count; counts belong in findings")


def _norm_text(text: Any) -> str:
    text = str(text or "").replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1].strip()
    return text


def _check_prose_support(finding: Mapping[str, Any], path: str, code: str,
                         expected: tuple[int, int], errors: list[str]) -> None:
    for field in ("label", "title", "headline", "analysis"):
        text = finding.get(field)
        if not _is_nonempty_text(text):
            continue
        for match in PROSE_RATIO.finditer(text):
            prefix, suffix = text[:match.start()], text[match.end():]
            if not (SUPPORT_UNIT.match(suffix) or (SUBJECT_START.search(prefix) and SUPPORT_VERB.match(suffix))
                    or re.search(r"\bsupport\s*[:=]\s*$", prefix, re.I) or match.group() == text.strip()):
                continue
            count = tuple(int(token) if token.isdecimal() else COUNT_WORDS[token.lower()] for token in match.groups())
            if count != expected:
                errors.append(f"{path}.{field}: '{match.group()}' contradicts the Sheet: "
                              f"Case Coding gives {expected[0]} of {expected[1]} for {code}")


def _expected_mode(usable: int) -> str:
    return "single_session" if usable == 1 else "pilot_signals" if usable <= 4 else "multi_session"


def crosscheck_sheet(packet: Mapping[str, Any], sheet: Mapping[str, Any]) -> list[str]:
    """Findings readiness: the Sheet must match both the findings and the actual intake."""
    from source_contract import source_errors
    return lint_sheet_crosscheck(packet, sheet) or source_errors(sheet)


def lint_sheet_crosscheck(packet: Mapping[str, Any], sheet: Mapping[str, Any], *, validate: bool = True) -> list[str]:
    """Check that the findings rest on the coded Sheet.

    With validate=True (the CLI default) the Sheet itself must pass the sheet check, and the
    packet's mode, roster, group sizes and priorities must match what the Sheet's usable
    Case Coding rows support. Citations must preserve their Sheet source and evidence labels;
    a counts-only citation must quote a substantive selection. Each finding needs an eligible
    primary-code case and the group's Case Coding count (for the named choice, if applicable).
    For zero of a positive base, cite a case in that base with a different outcome.
    """
    import sheet_contract as sc

    if not isinstance(packet, Mapping) or not isinstance(sheet, Mapping):
        return ["both findings and Sheet packets must be JSON objects"]
    errors: list[str] = []
    if validate:
        errors.extend(f"sheet: {e}" for e in sc.lint_sheet(sheet).errors)
    facts = sc.sheet_facts(sheet)
    codebook_groups: list[str] = []
    codebook_codes: set[str] = set()
    for tab in _list(sheet.get("tabs")):
        if isinstance(tab, Mapping) and tab.get("role") == "codebook":
            header = [str(h) for h in _list(tab.get("header"))]
            codebook_groups = [h[: -len(" support and base")] for h in header if h.endswith(" support and base")]
            codebook_codes = {str(r[0]) for r in _list(tab.get("rows")) if isinstance(r, list) and r}
    groups = facts["groups"] or codebook_groups
    usable = facts["usable"]
    derived = {g: len(keys) for g, keys in usable.items()}
    usable_all = set().union(*usable.values()) if usable else set()
    method = packet.get("method") if isinstance(packet.get("method"), Mapping) else {}

    sheet_labels = _list(sheet.get("status_labels"))
    packet_labels = _list(packet.get("status_labels"))
    if sheet.get("test_artifact") is True and packet.get("test_artifact") is not True:
        errors.append("a TEST RUN Sheet cannot support a non-test findings packet")
    if "SIMULATED DATA" in sheet_labels and (
        "SIMULATED DATA" not in packet_labels or "DRAFT REAL STUDY" in packet_labels
        or method.get("input_provenance") == "authorized_real_data"
    ):
        errors.append("a SIMULATED DATA Sheet requires simulated-data labelling, not a real-study claim")

    if validate and usable_all:
        expected_mode = _expected_mode(len(usable_all))
        if packet.get("mode") != expected_mode:
            errors.append(f"mode must be {expected_mode}: the Sheet has {len(usable_all)} usable cases")
        roster = method.get("participant_ids")
        if "participant_ids" in method and (
            not isinstance(roster, list) or not all(_is_nonempty_text(case) for case in roster)
            or set(roster) != usable_all or len(roster) != len(usable_all)
        ):
            errors.append("method.participant_ids must equal the usable Case Coding cases: " + ", ".join(sorted(usable_all)))
        declared = method.get("group_usable_n")
        if declared is not None and declared != derived:
            errors.append(f"method.group_usable_n must match the Sheet: {derived}")
        for index, action in enumerate(_list(packet.get("priority_actions"))):
            if not isinstance(action, Mapping) or action.get("code") == "Guardrail":
                continue
            rests_on = action.get("rests_on")
            if rests_on is None and len(groups) == 1:
                rests_on = groups
            if not isinstance(rests_on, list) or not rests_on:
                errors.append(f"priority_actions[{index}].rests_on must list the groups the action rests on")
            elif not set(rests_on) <= set(derived):
                errors.append(f"priority_actions[{index}].rests_on names a group that is not on the Sheet")
            elif any(derived[g] < 5 for g in rests_on):
                errors.append(
                    f"priority_actions[{index}] rests on a group with fewer than 5 usable cases on the Sheet; write it as a validation question instead"
                )

    marker_cells = {"[Not applicable on this route]", "[Not asked]", "[No response]", "[Not reached or unknown]", "[Restricted; not copied]"}

    def words_in(needle: str, hay: str) -> bool:
        needle, hay = _norm_text(needle), _norm_text(hay)
        return bool(needle) and re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", hay) is not None

    def answer_text(text: str) -> str:
        # Group cells can have several labelled lanes and embedded Evidence locators.
        lanes = (sc.answer_core(part) for part in _norm_text(text).split(";"))
        return re.sub(r"\bE\d{2,}\b", "", "; ".join(lanes))

    def check_item(path: str, item: Mapping[str, Any], codes: list[str], group: str | None,
                   eligible: set[str], *, zero: bool = False) -> bool:
        """Report citation mismatches; only primary-code evidence from an eligible case can back the count."""
        eid = item.get("id")
        primary = codes[0] if codes else None
        if not facts["evidence"]:
            # Counts-only Sheet: a finding cites a selection, by case and block, never an Evidence ID.
            if re.fullmatch(r"E\d{2,}", str(eid)):
                errors.append(f"{path}: the Sheet has no Evidence tab, so {eid} cannot be cited; cite a selection by case and block")
                return False
            case, locator = item.get("participant_id"), str(item.get("source_locator", ""))
            if not _is_nonempty_text(case) or case not in facts["blocks"]:
                errors.append(f"{path}: {case} is not a case on the Sheet")
                return False
            if item.get("text_representation") != "selection":
                errors.append(f"{path}: {eid} text_representation must be 'selection' on a counts-only Sheet")
            if item.get("source") != facts["case_group"].get(case):
                errors.append(f"{path}: {eid} source must be the group tab '{facts['case_group'].get(case)}' that holds the selection")
            allowed = [b for c in codes for b in facts["declared_blocks"].get(c, [])] if codes else list(facts["blocks"][case])
            hits = [b for b in re.findall(r"\b([A-Z]\d+[a-z]?)\b", locator) if b in facts["blocks"][case]]
            if not hits:
                errors.append(f"{path}: {eid} names no block of {case} in source_locator")
                return False
            block = hits[0]
            if codes and block not in allowed:
                errors.append(f"{path}: block {block} is not one of {primary}'s blocks ({', '.join(allowed)})")
            cell = facts["blocks"][case][block]
            core = sc.answer_core(cell)
            if not cell or cell in marker_cells or core in marker_cells or core.lower() in sc.NOT_EVIDENCE:
                errors.append(f"{path}: {case}'s {block} cell holds no usable answer")
                return False
            selection = item.get("evidence_text")
            substantive = answer_text(selection)
            if not (words_in(selection, cell) and re.search(r"\w", substantive)
                    and words_in(substantive, answer_text(cell))):
                errors.append(f"{path}: the cited text is not in {case}'s {block} cell")
                return False
            if group and facts["case_group"].get(case) != group:
                errors.append(f"{path}: {case} is in {facts['case_group'].get(case)}, not {group}")
                return False
            return case in eligible and block in facts["declared_blocks"].get(primary, [])
        row = facts["evidence"].get(eid)
        if row is None:
            errors.append(f"{path}: evidence {eid} is not on the Sheet's Evidence tab")
            return False
        ok = True
        if item.get("participant_id") != row["case"]:
            errors.append(f"{path}: {eid} belongs to {row['case']} on the Sheet, not {item.get('participant_id')}")
            ok = False
        if _norm_text(item.get("evidence_text")) != _norm_text(row["text"]):
            errors.append(f"{path}: {eid} text differs from the Sheet's Evidence row")
            ok = False
        if _norm_text(item.get("source")) != _norm_text(row["source"]):
            errors.append(f"{path}: {eid} source differs from the Sheet's Evidence row")
            ok = False
        if _norm_text(item.get("source_locator")) != _norm_text(row["locator"]):
            errors.append(f"{path}: {eid} locator differs from the Sheet's Evidence row")
            ok = False
        for field, sheet_field in (("evidence_origin", "origin"), ("text_representation", "representation"),
                                   ("attribution_certainty", "attribution"), ("claim_status", "claim_status")):
            if item.get(field) != row[sheet_field]:
                errors.append(f"{path}: {eid} {field} differs from the Sheet's Evidence row")
                ok = False
        if codes and not set(codes) & row["codes"]:
            errors.append(f"{path}: {eid} is not tagged with {primary} on the Sheet's Evidence tab")
            ok = False
        if group and facts["case_group"].get(row["case"]) != group:
            errors.append(f"{path}: {eid} comes from {facts['case_group'].get(row['case'])}, not {group}")
            ok = False
        return ok and row["case"] in eligible and row["usable"] and primary in row["codes" if zero else "plain"]

    for container in _list(packet.get("context_items")):
        if isinstance(container, Mapping):
            for item in _list(container.get("evidence")):
                if isinstance(item, Mapping) and _is_nonempty_text(item.get("id")):
                    check_item(f"context_items {container.get('id', '?')}", item, [], None, set())

    count = re.compile(r"^(\d+) of (\d+)")
    for index, finding in enumerate(_list(packet.get("findings"))):
        if not isinstance(finding, Mapping):
            continue
        path = f"findings[{index}]"
        codes = finding.get("codes")
        if not isinstance(codes, list) or not codes or not all(_is_nonempty_text(c) for c in codes):
            errors.append(f"{path}.codes must list the Codebook codes the finding rests on (primary code first)")
            continue
        missing = [c for c in codes if c not in codebook_codes]
        if missing:
            errors.append(f"{path}.codes not in the Codebook: " + ", ".join(missing))
            continue
        if len(groups) > 1 or "group" in finding:
            group = finding.get("group")
            if group not in groups:
                errors.append(
                    f"{path}.group must name the group its support comes from ({', '.join(groups)}); pooled counts are context, never a finding's support"
                )
                continue
        else:
            group = groups[0] if groups else None
        if packet.get("mode") == "multi_session" and group in derived:
            if 0 < derived[group] < 5:
                _validate_pilot_group(finding, path, derived[group], errors)
            elif str(finding.get("label", "")).startswith("Signal —"):
                errors.append(f"{path}.label must start with 'Finding —' for a group of {derived[group]}")
        code = codes[0]
        choices = facts["choices"].get(code) or []
        wanted = finding.get("choice") if choices else "Yes"
        if choices and wanted not in choices:
            errors.append(f"{path}: {code} is a choice code, so the finding must name its choice (one of: {', '.join(choices)})")
            continue
        stats = facts["support"].get((code, group))
        if not stats or stats["base"] == 0:
            errors.append(f"{path}: {code} has no usable base in {group}; a finding cannot rest on it")
            continue
        expected = (stats["choices"].get(wanted, 0) if choices else stats["yes"], stats["base"])
        zero = expected[0] == 0
        eligible = set()
        for case in usable.get(group, set()):
            value = facts["values"].get((case, code))
            if value is not None and value not in sc.BASE_OUT and (value != wanted if zero else value == wanted):
                eligible.add(case)
        supported = False
        for item in _list(finding.get("evidence")):
            if isinstance(item, Mapping) and _is_nonempty_text(item.get("id")):
                supported = check_item(path, item, codes, group, eligible, zero=zero) or supported
        if not supported:
            label = f"{code} = {wanted}" if choices else code
            if zero:
                errors.append(f"{path}: a zero count for {label} needs an in-base counterexample for {code}")
            else:
                errors.append(f"{path}: none of the cited evidence supports {label}; cite at least one {label} case (counterexamples may be added)")
        _check_prose_support(finding, path, code, expected, errors)
        support = finding.get("support")
        match = count.match(support) if _is_nonempty_text(support) else None
        if not match:
            errors.append(f"{path}.support must start 'n of N', copied from the Codebook")
            continue
        if (int(match.group(1)), int(match.group(2))) != expected:
            errors.append(
                f"{path}.support '{match.group(0)}' does not match the Sheet: Case Coding gives {expected[0]} of {expected[1]} for {code}"
            )
    return errors


def build_manifest(
    packet: Mapping[str, Any], *, backend: str = "custom_mcp", tab_id: str = style.DEFAULT_TAB_ID
) -> dict[str, Any]:
    """Return a deterministic, adapter-aware rendering manifest."""
    result = validate_packet(packet)
    if not result.ok:
        raise ContractError("; ".join(result.errors))
    if backend not in BACKENDS:
        raise ValueError("backend must be 'custom_mcp' or 'docs_api'")
    if not _is_nonempty_text(tab_id):
        raise ValueError("tab_id must be non-empty text")

    content_blocks = [
        {"type": "context", "id": item["id"], "label": item["label"]}
        for item in _list(packet.get("context_items"))
    ]
    content_blocks.extend(
        {"type": "finding", "id": item["id"], "label": item["label"]}
        for item in _list(packet.get("findings"))
    )
    style_manifest = {
        "backend": backend,
        "tab_id": tab_id,
        "normal_line_spacing": style.normal_line_spacing(backend),
    }
    if packet["mode"] == "multi_session":
        style_manifest["priority_colors"] = {
            code: style.priority_color(code)
            for code in ("P0", "P1", "P2", "Guardrail")
        }
    return {
        "schema_version": 1,
        "mode": packet["mode"],
        "document": {
            "title": packet["title"],
            "test_artifact": packet["test_artifact"],
            "status_labels": packet.get("status_labels", []),
            "test_artifact_warning": packet.get("test_artifact_warning"),
            "links": packet["links"],
            "links_note": packet.get("links_note"),
        },
        "style": style_manifest,
        "content_blocks": content_blocks,
        "validation": result.to_dict(),
    }


def _load_packet(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate an analysis JSON packet or emit an offline render manifest."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="validate content only")
    validate.add_argument("packet", help="path to an analysis JSON packet")
    validate.add_argument("--structure-only", action="store_true", help="offline draft lint only; never source-verified")
    validate.add_argument("--sheet", help="also check findings against this coded-sheet packet")
    manifest = subparsers.add_parser("manifest", help="validate and emit a render manifest")
    manifest.add_argument("packet", help="path to an analysis JSON packet")
    manifest.add_argument(
        "--backend", choices=sorted(BACKENDS), default="custom_mcp"
    )
    manifest.add_argument("--tab-id", default=style.DEFAULT_TAB_ID)
    sheet = subparsers.add_parser(
        "sheet", help="validate a coded-sheet packet (same as sheet_contract.py validate)"
    )
    sheet.add_argument("--structure-only", action="store_true")
    sheet.add_argument("packet", help="path to a coded-sheet JSON packet")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "sheet":
        import sheet_contract

        return sheet_contract.main(["validate", args.packet] + (["--structure-only"] if args.structure_only else []))
    try:
        packet = _load_packet(args.packet)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    result = validate_packet(packet)
    if args.command == "validate":
        report = result.to_dict()
        ok = result.ok
        report["source_verified"] = False
        if args.sheet:
            try:
                sheet = _load_packet(args.sheet)
            except (OSError, ValueError):
                report["sheet_crosscheck"] = ["cannot read the specified coded-sheet packet"]
            else:
                check = lint_sheet_crosscheck if args.structure_only else crosscheck_sheet
                report["sheet_crosscheck"] = check(packet, sheet)
                report["source_verified"] = not args.structure_only and not report["sheet_crosscheck"]
            ok = ok and not report["sheet_crosscheck"]
        elif not args.structure_only:
            report["errors"].append("readiness requires --sheet and the pinned deidentified intake; use --structure-only for draft lint")
            ok = False
        report["ok"] = ok
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    if not result.ok:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 1
    manifest = build_manifest(packet, backend=args.backend, tab_id=args.tab_id)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
