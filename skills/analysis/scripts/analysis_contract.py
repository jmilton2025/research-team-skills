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
        if not valid_url:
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


def _validate_findings(value: Any, mode: str | None, errors: list[str]) -> list[Any]:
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
        allowed_labels = ("Finding —", "Signal —") if mode == "pilot_signals" else ("Finding —",)
        if _is_nonempty_text(finding.get("label")) and not finding["label"].startswith(allowed_labels):
            errors.append(f"{path}.label must start with " + " or ".join(f"'{x}'" for x in allowed_labels))
        _validate_evidence(finding.get("evidence"), path, errors)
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
                errors.append(f"single_session limitations must include {required}")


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
    for label, expression in PILOT_FORBIDDEN.items():
        if expression.search(claim_text):
            errors.append(f"pilot_signals content contains forbidden {label}")
    if declared_set:
        named = {match.group(0) for match in PARTICIPANT_ID.finditer(claim_text)}
        unknown = sorted(named - declared_set)
        if unknown:
            errors.append("pilot_signals content names participants not in method.participant_ids: " + ", ".join(unknown))
    for index, finding in enumerate(_list(packet.get("findings"))):
        if not isinstance(finding, Mapping):
            continue
        path = f"findings[{index}]"
        if "recommendation" in finding:
            errors.append(f"{path}: pilot signals must not contain a recommendation field")
        support = finding.get("support")
        match = PILOT_SUPPORT.match(support) if _is_nonempty_text(support) else None
        if not match:
            errors.append(f"{path}.support must read 'n of N participants'")
        else:
            count, total = int(match.group(1)), int(match.group(2))
            if declared_set and total > len(declared_set):
                errors.append(
                    f"{path}.support base cannot exceed the {len(declared_set)} declared participants"
                )
            if not 1 <= count <= total:
                errors.append(f"{path}.support count must be between 1 and N")
        next_step = finding.get("next_research_step")
        if not isinstance(next_step, Mapping) or next_step.get("kind") != "validation_hypothesis":
            errors.append(f"{path}: pilot signals need a validation_hypothesis next_research_step")
        else:
            _require_text(next_step, "label", f"{path}.next_research_step", errors)
            _require_text(next_step, "text", f"{path}.next_research_step", errors)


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
    findings = _validate_findings(packet.get("findings"), normalized_mode, errors)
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

    return ValidationResult(errors, normalized_mode, len(context_items), len(findings))


def _norm_text(text: Any) -> str:
    text = str(text or "").replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1].strip()
    return text


def _expected_mode(usable: int) -> str:
    return "single_session" if usable == 1 else "pilot_signals" if usable <= 4 else "multi_session"


def crosscheck_sheet(packet: Mapping[str, Any], sheet: Mapping[str, Any], *, validate: bool = True) -> list[str]:
    """Check that the findings rest on the coded Sheet.

    With validate=True (the CLI default) the Sheet itself must pass the sheet check, and the
    packet's mode, roster, group sizes and priorities must match what the Sheet's usable
    Case Coding rows support. Every cited evidence item must match its Evidence row (case and
    text), and every finding's support must equal the count Case Coding gives for its primary
    code, in its group, for its choice when the code is a choice code.
    """
    import sheet_contract as sc

    errors: list[str] = []
    if validate:
        errors.extend(f"sheet: {e}" for e in sc.validate_sheet(sheet).errors)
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

    if validate and usable_all:
        expected_mode = _expected_mode(len(usable_all))
        if packet.get("mode") != expected_mode:
            errors.append(f"mode must be {expected_mode}: the Sheet has {len(usable_all)} usable cases")
        roster = method.get("participant_ids")
        if roster is not None and (not isinstance(roster, list) or set(roster) != usable_all or len(roster) != len(set(roster))):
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

    def check_item(path: str, item: Mapping[str, Any], codes: list[str], group: str | None, wanted: str | None) -> bool:
        """Report mismatches; return True when the item supports the primary code (and its choice)."""
        eid = item.get("id")
        primary = codes[0] if codes else None
        if not facts["evidence"]:
            # Counts-only Sheet: a finding cites a selection, by case and block, never an Evidence ID.
            if re.fullmatch(r"E\d{2,}", str(eid)):
                errors.append(f"{path}: the Sheet has no Evidence tab, so {eid} cannot be cited; cite a selection by case and block")
                return False
            case, locator = item.get("participant_id"), str(item.get("source_locator", ""))
            if case not in facts["blocks"]:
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
            if not words_in(item.get("evidence_text"), cell):
                errors.append(f"{path}: the cited text is not in {case}'s {block} cell")
                return False
            if group and facts["case_group"].get(case) != group:
                errors.append(f"{path}: {case} is in {facts['case_group'].get(case)}, not {group}")
                return False
            return bool(primary) and block in facts["declared_blocks"].get(primary, []) and facts["values"].get((case, primary)) == wanted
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
        if codes and not set(codes) & row["codes"]:
            errors.append(f"{path}: {eid} is not tagged with {primary} on the Sheet's Evidence tab")
            ok = False
        if group and facts["case_group"].get(row["case"]) != group:
            errors.append(f"{path}: {eid} comes from {facts['case_group'].get(row['case'])}, not {group}")
            ok = False
        return (ok and bool(primary) and primary in row["plain"] and row["usable"]
                and facts["values"].get((row["case"], primary)) == wanted)

    for container in _list(packet.get("context_items")):
        if isinstance(container, Mapping):
            for item in _list(container.get("evidence")):
                if isinstance(item, Mapping) and _is_nonempty_text(item.get("id")):
                    check_item(f"context_items {container.get('id', '?')}", item, [], None, None)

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
        if len(groups) > 1:
            group = finding.get("group")
            if group not in groups:
                errors.append(
                    f"{path}.group must name the group its support comes from ({', '.join(groups)}); pooled counts are context, never a finding's support"
                )
                continue
        else:
            group = groups[0] if groups else None
        code = codes[0]
        choices = facts["choices"].get(code) or []
        wanted = finding.get("choice") if choices else "Yes"
        if choices and wanted not in choices:
            errors.append(f"{path}: {code} is a choice code, so the finding must name its choice (one of: {', '.join(choices)})")
            continue
        supported = False
        for item in _list(finding.get("evidence")):
            if isinstance(item, Mapping) and _is_nonempty_text(item.get("id")):
                supported = check_item(path, item, codes, group, wanted) or supported
        stats = facts["support"].get((code, group)) or {}
        positive = stats.get("choices", {}).get(wanted, 0) if choices else stats.get("yes", 0)
        if not supported and positive:
            # A 0-of-N finding ("nobody did X") can only cite counterexamples; any other finding needs a supporting case.
            label = f"{code} = {wanted}" if choices else code
            errors.append(f"{path}: none of the cited evidence supports {label}; cite at least one {label} case (counterexamples may be added)")
        support = finding.get("support")
        match = count.match(support) if _is_nonempty_text(support) else None
        if not match:
            errors.append(f"{path}.support must start 'n of N', copied from the Codebook")
            continue
        stats = facts["support"].get((code, group))
        if not stats or stats["base"] == 0:
            errors.append(f"{path}: {code} has no usable base in {group}; a finding cannot rest on it")
            continue
        expected = (stats["choices"].get(wanted, 0), stats["base"]) if choices else (stats["yes"], stats["base"])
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
    sheet.add_argument("packet", help="path to a coded-sheet JSON packet")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "sheet":
        import sheet_contract

        return sheet_contract.main(["validate", args.packet])
    try:
        packet = _load_packet(args.packet)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    result = validate_packet(packet)
    if args.command == "validate":
        report = result.to_dict()
        ok = result.ok
        if getattr(args, "sheet", None):
            sheet = _load_packet(args.sheet)
            report["sheet_crosscheck"] = crosscheck_sheet(packet, sheet)
            ok = ok and not report["sheet_crosscheck"]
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
