#!/usr/bin/env python3
"""Offline regression tests for the analysis content and style helpers."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


TEST_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = TEST_DIR.parent / "scripts"
FIXTURE = TEST_DIR / "fixtures" / "single_session_mock.json"
sys.path.insert(0, str(SCRIPT_DIR))

import analysis_contract  # noqa: E402
import style_instacart_green as style  # noqa: E402


class SingleSessionRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.packet = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_mock_fixture_has_one_context_item_and_one_finding(self) -> None:
        result = analysis_contract.validate_packet(self.packet)
        self.assertEqual([], result.errors)
        self.assertEqual(1, len(self.packet["context_items"]))
        self.assertEqual(1, len(self.packet["findings"]))

    def test_mock_fixture_avoids_cross_session_and_action_claims(self) -> None:
        analysis_body = {
            key: value
            for key, value in self.packet.items()
            if key != "excluded_annotations"
        }
        serialized = json.dumps(analysis_body, ensure_ascii=False)
        forbidden = (
            r"\bthemes?\b",
            r"\bclusters?\b",
            r"\bpatterns?\b",
            r"\b\d+(?:\.\d+)?\s*%",
            r"\b1\s*(?:of|/)\s*1\b",
            r"\bP[0-2]\b",
            r"\b(?:build|ship|launch|implement)\b",
            r"\brecommendations?\b",
        )
        for expression in forbidden:
            with self.subTest(expression=expression):
                self.assertIsNone(re.search(expression, serialized, re.IGNORECASE))

    def test_mock_finding_preserves_evidence_boundaries(self) -> None:
        finding = self.packet["findings"][0]
        self.assertTrue(finding["label"].startswith("Finding —"))
        self.assertTrue(
            any(
                item["task"] == "Task 4"
                and item["evidence_origin"] == "prompted"
                and item["evidence_kind"] == "self_report"
                for item in finding["evidence"]
            )
        )
        next_step = finding["next_research_step"]
        self.assertEqual("validation_hypothesis", next_step["kind"])
        self.assertEqual("High", next_step["validation_priority"]["level"])
        self.assertTrue(next_step["validation_priority"]["rationale"])
        self.assertEqual(
            {"analyst_generated"},
            {cue["label"] for cue in next_step["analyst_generated_cues"]},
        )

    def test_mock_context_uses_correct_task_provenance(self) -> None:
        evidence = self.packet["context_items"][0]["evidence"]
        self.assertEqual(
            ["Task 1", "Task 2", "Task 3", "Task 3", "Task 3"],
            [item["task"] for item in evidence],
        )
        self.assertIn("Market One and Pantry Two", evidence[0]["evidence_text"])
        self.assertIn("two adults", evidence[1]["evidence_text"])
        self.assertIn("rice pouches", evidence[2]["evidence_text"])
        self.assertIn("Canned beans", evidence[3]["evidence_text"])
        self.assertIn("do not buy meal bundles", evidence[4]["evidence_text"])

    def test_public_fixture_uses_only_explicitly_simulated_input(self) -> None:
        self.assertEqual("simulated_data", self.packet["method"]["input_provenance"])
        self.assertEqual(["TEST RUN", "SIMULATED DATA"], self.packet["status_labels"])
        self.assertIn("fully invented", self.packet["method"]["scope"])
        for item in self.packet["context_items"] + self.packet["findings"]:
            for evidence in item["evidence"]:
                self.assertEqual("synthetic fixture transcript", evidence["source"])

    def test_mock_finding_cites_all_three_portion_cues(self) -> None:
        evidence_text = " ".join(
            item["evidence_text"] for item in self.packet["findings"][0]["evidence"]
        )
        self.assertIn("pack weight in grams", evidence_text)
        self.assertIn("count of pouches", evidence_text)
        self.assertIn("my last order", evidence_text)
        self.assertNotIn("…", evidence_text)
        self.assertEqual(
            {"verbatim"},
            {
                item["text_representation"]
                for item in self.packet["findings"][0]["evidence"]
            },
        )

    def test_mock_has_no_fake_external_links(self) -> None:
        self.assertEqual([], self.packet["links"])
        self.assertIn("no external links or artifacts", self.packet["links_note"])

    def test_mock_excludes_platform_annotations_from_evidence(self) -> None:
        excluded = self.packet["excluded_annotations"]
        self.assertEqual(
            [
                {"value": "Dislike", "reason": "platform_annotation"},
                {"value": "Pain point", "reason": "platform_annotation"},
            ],
            excluded,
        )
        analysis_text = json.dumps(
            {
                "context_items": self.packet["context_items"],
                "findings": self.packet["findings"],
            },
            ensure_ascii=False,
        )
        self.assertNotIn("Dislike", analysis_text)
        self.assertNotIn("Pain point", analysis_text)

    def test_mock_discloses_source_limitations_and_confidence_dimensions(self) -> None:
        limitation_types = {item["type"] for item in self.packet["limitations"]}
        self.assertTrue({"consent_provenance", "speaker_separation"} <= limitation_types)
        expected_dimensions = {
            "source_integrity",
            "attribution_certainty",
            "evidence_directness",
            "within_case_coherence",
            "cross_case_support",
            "transferability",
        }
        for item in self.packet["context_items"] + self.packet["findings"]:
            with self.subTest(item=item["id"]):
                self.assertEqual(expected_dimensions, set(item["confidence"]))


class ContractValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.packet = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_single_session_rejects_product_action_and_priority_codes(self) -> None:
        self.packet["findings"][0]["next_research_step"] = {
            "label": "Recommendation",
            "kind": "product_action",
            "text": "Build the new view as P0.",
            "analyst_generated_cues": [],
        }
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "single_session findings must use a validation_hypothesis next_research_step, not a product action",
            result.errors,
        )
        self.assertTrue(any("priority code" in error for error in result.errors))
        self.assertTrue(any("build/ship recommendation" in error for error in result.errors))

    def test_test_artifact_requires_test_run_label_and_canonical_warning(self) -> None:
        self.packet["status_labels"] = []
        self.packet.pop("test_artifact_warning")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn("test artifacts must include the TEST RUN status label", result.errors)
        self.assertIn("test artifact warning is missing or non-canonical", result.errors)

    def test_test_artifact_requires_input_provenance(self) -> None:
        self.packet["method"].pop("input_provenance")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "test artifact method.input_provenance must identify real, simulated, or mixed input",
            result.errors,
        )

    def test_simulated_test_input_requires_simulated_data_label(self) -> None:
        self.packet["status_labels"].remove("SIMULATED DATA")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "simulated or mixed test input must include the SIMULATED DATA status label",
            result.errors,
        )

    def test_real_test_input_rejects_simulated_data_label(self) -> None:
        self.packet["method"]["input_provenance"] = "authorized_real_data"
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "authorized real test input must not be labelled SIMULATED DATA",
            result.errors,
        )

    def test_test_run_rejects_draft_real_study_label(self) -> None:
        self.packet["status_labels"].append("DRAFT REAL STUDY")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "TEST RUN and DRAFT REAL STUDY must not be combined",
            result.errors,
        )

    def test_links_require_label_and_http_url(self) -> None:
        for malformed_url in ("https://@", "https://[bad"):
            with self.subTest(url=malformed_url):
                self.packet["links"] = [
                    {"label": "Transcript", "url": malformed_url}
                ]
                result = analysis_contract.validate_packet(self.packet)
                self.assertIn("links[0].url must be an http(s) URL", result.errors)

    def test_coded_sheet_link_may_wait_for_delivery(self) -> None:
        self.packet["links"] = [{"label": "Coded Sheet", "url": "[Coded Sheet]"}]
        self.assertNotIn("links[0].url must be an http(s) URL", analysis_contract.validate_packet(self.packet).errors)
        self.packet["links"] = [{"label": "Transcript", "url": "[Coded Sheet]"}]
        self.assertIn("links[0].url must be an http(s) URL", analysis_contract.validate_packet(self.packet).errors)

    def test_local_test_run_requires_a_note_when_links_are_empty(self) -> None:
        self.packet.pop("links_note")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "local test runs with no links require a non-empty links_note",
            result.errors,
        )

    def test_single_session_rejects_multiple_participants(self) -> None:
        self.packet["findings"][0]["evidence"][0]["participant_id"] = "P02"
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "single_session evidence must reference exactly one participant",
            result.errors,
        )

    def test_single_session_declared_participant_must_match_evidence(self) -> None:
        self.packet["method"]["participant_ids"] = ["P02"]
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "single_session method.participant_ids must exactly match the evidence participant",
            result.errors,
        )

    def test_declared_participants_and_status_labels_require_text_items(self) -> None:
        self.packet["method"]["participant_ids"] = [["P01"]]
        self.packet["status_labels"] = [{"label": "TEST RUN"}]
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn("method.participant_ids must contain only participant ID text", result.errors)
        self.assertIn(
            "status_labels may contain only TEST RUN, SIMULATED DATA, or DRAFT REAL STUDY",
            result.errors,
        )

    def test_single_session_rejects_spelled_percentage(self) -> None:
        self.packet["findings"][0]["analysis"] = "This occurred for 50 percent of people."
        result = analysis_contract.validate_packet(self.packet)
        self.assertTrue(any("percentage" in error for error in result.errors))

    def test_excluded_annotation_is_rejected_anywhere_in_analysis_content(self) -> None:
        self.packet["findings"][0]["analysis"] += " Pain point"
        result = analysis_contract.validate_packet(self.packet)
        self.assertTrue(any("appears in analysis content" in error for error in result.errors))

    def test_excluded_annotations_must_be_a_list(self) -> None:
        self.packet["excluded_annotations"] = {
            "value": "Pain point",
            "reason": "platform_annotation",
        }
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn("excluded_annotations must be a list", result.errors)

    def test_analyst_generated_cues_must_be_a_list(self) -> None:
        self.packet["findings"][0]["next_research_step"]["analyst_generated_cues"] = {
            "cue": "serving count",
            "label": "analyst_generated",
        }
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].next_research_step.analyst_generated_cues must be a list",
            result.errors,
        )

    def test_evidence_requires_full_provenance(self) -> None:
        self.packet["findings"][0]["evidence"][0].pop("source_locator")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].evidence[0].source_locator must be non-empty text",
            result.errors,
        )

    def test_evidence_requires_text_representation_and_normalization_note(self) -> None:
        evidence = self.packet["findings"][0]["evidence"][0]
        evidence.pop("text_representation")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].evidence[0].text_representation must be non-empty text",
            result.errors,
        )
        evidence["text_representation"] = "normalized_verbatim"
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].evidence[0].normalization_note must be non-empty text",
            result.errors,
        )

    def test_single_session_requires_validation_priority_with_rationale(self) -> None:
        self.packet["findings"][0]["next_research_step"].pop("validation_priority")
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].next_research_step.validation_priority must be an object",
            result.errors,
        )

    def test_single_session_allows_research_implementation_language(self) -> None:
        self.packet["findings"][0]["next_research_step"]["text"] = (
            "Implement a follow-up interview probe about serving cues."
        )
        result = analysis_contract.validate_packet(self.packet)
        self.assertEqual([], result.errors)

    def test_single_session_allows_a_limitation_to_disclaim_recommendations(self) -> None:
        self.packet["limitations"].append(
            {
                "type": "claim_boundary",
                "text": "This n=1 memo is not a product recommendation.",
            }
        )
        result = analysis_contract.validate_packet(self.packet)
        self.assertEqual([], result.errors)

    def test_single_session_allows_limitations_to_name_forbidden_claim_types(self) -> None:
        self.packet["limitations"].append(
            {
                "type": "claim_boundary",
                "text": "This memo cannot establish themes or broader user patterns.",
            }
        )
        result = analysis_contract.validate_packet(self.packet)
        self.assertEqual([], result.errors)

    def test_single_session_allows_verbatim_evidence_to_use_pattern_language(self) -> None:
        self.packet["findings"][0]["evidence"][0]["evidence_text"] = (
            "I look for the pattern on the package."
        )
        result = analysis_contract.validate_packet(self.packet)
        self.assertEqual([], result.errors)

    def test_single_session_rejects_pattern_claim_language_in_analysis(self) -> None:
        self.packet["findings"][0]["analysis"] = "A pattern emerged across users."
        result = analysis_contract.validate_packet(self.packet)
        self.assertTrue(any("pattern language" in error for error in result.errors))

    def test_validation_priority_level_requires_text(self) -> None:
        priority = self.packet["findings"][0]["next_research_step"]["validation_priority"]
        priority["level"] = {"name": "High"}
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn(
            "findings[0].next_research_step.validation_priority.level must be High, Medium, or Low",
            result.errors,
        )

    def test_evidence_ids_must_be_unique(self) -> None:
        self.packet["findings"][0]["evidence"][0]["id"] = "E1"
        result = analysis_contract.validate_packet(self.packet)
        self.assertIn("evidence IDs must be unique", result.errors)

    def test_single_session_confidence_requires_n1_boundary_ratings(self) -> None:
        confidence = self.packet["findings"][0]["confidence"]
        confidence["cross_case_support"]["rating"] = "low"
        confidence["transferability"]["rating"] = "medium"
        result = analysis_contract.validate_packet(self.packet)
        self.assertTrue(any("cross_case_support rating must be N/A" in error for error in result.errors))
        self.assertTrue(
            any("transferability rating must be not_assessable" in error for error in result.errors)
        )

    def test_multi_session_shape_validates_without_single_session_context(self) -> None:
        packet = {
            "schema_version": 1,
            "mode": "multi_session",
            "title": "Cross-session synthesis",
            "test_artifact": False,
            "status_labels": [],
            "research_question": "How do shoppers assess portion fit?",
            "audience": ["Research"],
            "method": {"name": "General Affinity Synthesis", "scope": "Five sessions"},
            "links": [{"label": "Project", "url": "https://example.com/project"}],
            "findings": [
                {
                    "id": "F1",
                    "label": "Finding — corroborated across sessions",
                    "title": "Shoppers use category-specific cues.",
                    "analysis": "Two participants described different cues.",
                    "evidence": [
                        {
                            "id": "E1",
                            "task": "Task 4",
                            "participant_id": "P01",
                            "source": "transcript 1",
                            "source_locator": "Task 4",
                            "evidence_origin": "prompted",
                            "evidence_kind": "self_report",
                            "attribution_certainty": "certain",
                            "claim_status": "stated",
                            "scope_status": "included",
                            "text_representation": "verbatim",
                            "evidence_text": "I look at weight."
                        },
                        {
                            "id": "E2",
                            "task": "Task 4",
                            "participant_id": "P02",
                            "source": "transcript 2",
                            "source_locator": "Task 4",
                            "evidence_origin": "prompted",
                            "evidence_kind": "self_report",
                            "attribution_certainty": "certain",
                            "claim_status": "stated",
                            "scope_status": "included",
                            "text_representation": "verbatim",
                            "evidence_text": "I check the item count."
                        }
                    ],
                    "confidence": {
                        "source_integrity": {"rating": "high", "basis": "Clear transcripts."},
                        "attribution_certainty": {"rating": "high", "basis": "Speaker labels present."},
                        "evidence_directness": {"rating": "medium", "basis": "Self-report."},
                        "within_case_coherence": {"rating": "medium", "basis": "No contradictions found."},
                        "cross_case_support": {"rating": "medium", "basis": "Two participants."},
                        "transferability": {"rating": "low", "basis": "Small corpus."}
                    }
                }
            ],
            "priority_actions": [
                {"code": "P1", "action": "Test cue comprehension.", "confidence": "medium"}
            ],
            "limitations": [{"type": "scope", "text": "Small corpus."}]
        }
        result = analysis_contract.validate_packet(packet)
        self.assertEqual([], result.errors)


def _pilot_evidence(eid: str, participant: str, text: str) -> dict:
    return {
        "id": eid,
        "task": "Task 1",
        "participant_id": participant,
        "source": f"session {participant}",
        "source_locator": "00:06:20",
        "evidence_origin": "observed",
        "evidence_kind": "behavior",
        "attribution_certainty": "certain",
        "claim_status": "stated",
        "scope_status": "included",
        "text_representation": "observed_description",
        "evidence_text": text,
    }


def _pilot_confidence(cross: str = "medium") -> dict:
    return {
        "source_integrity": {"rating": "high", "basis": "Clear transcripts."},
        "attribution_certainty": {"rating": "high", "basis": "Speaker labels present."},
        "evidence_directness": {"rating": "high", "basis": "Observed."},
        "within_case_coherence": {"rating": "medium", "basis": "One hint given."},
        "cross_case_support": {"rating": cross, "basis": "2 of 3 sessions."},
        "transferability": {"rating": "low", "basis": "Three simulated sessions."},
    }


def pilot_packet() -> dict:
    shared = _pilot_evidence("E1", "P01", "Found Swap on first scan, unaided.")
    return {
        "schema_version": 1,
        "mode": "pilot_signals",
        "title": "Pilot signals",
        "test_artifact": False,
        "status_labels": [],
        "research_question": "Can shoppers find and trust swaps?",
        "audience": ["Research"],
        "method": {"name": "Pilot Signals", "scope": "Three sessions", "participant_ids": ["P01", "P02", "P03"]},
        "links": [{"label": "Coded Sheet", "url": "https://example.com/sheet"}],
        "findings": [
            {
                "id": "F1",
                "label": "Finding \u2014 signal",
                "title": "Swap was found without help in two sessions.",
                "analysis": "Two participants found the control unaided; one needed a hint.",
                "support": "2 of 3 participants",
                "evidence": [shared, _pilot_evidence("E2", "P03", "Found Swap after a short scan.")],
                "confidence": _pilot_confidence(),
                "next_research_step": {
                    "kind": "validation_hypothesis",
                    "label": "Validation question",
                    "text": "Does unaided discovery hold across more sessions?",
                },
            },
            {
                "id": "F2",
                "label": "Finding \u2014 signal",
                "title": "Finding Swap fast went with lower effort.",
                "analysis": "The participant who found it fastest described the task as easy.",
                "support": "1 of 3 participants",
                "evidence": [shared],
                "confidence": _pilot_confidence("low"),
                "next_research_step": {
                    "kind": "validation_hypothesis",
                    "label": "Validation question",
                    "text": "Is perceived effort tied to discovery speed?",
                },
            },
        ],
        "limitations": [{"type": "sample", "text": "Three sessions; signals, not themes."}],
    }


class PilotSignalsTests(unittest.TestCase):
    def test_pilot_packet_validates_and_reuses_identical_evidence(self) -> None:
        result = analysis_contract.validate_packet(pilot_packet())
        self.assertEqual([], result.errors)

    def test_reused_evidence_id_must_be_identical(self) -> None:
        packet = pilot_packet()
        packet["findings"][1]["evidence"][0] = dict(packet["findings"][1]["evidence"][0], evidence_text="Changed text.")
        result = analysis_contract.validate_packet(packet)
        self.assertIn("evidence IDs must be unique", result.errors)

    def test_pilot_rejects_percentages_themes_and_priorities(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["analysis"] = "67% found it; a clear theme. Ship this feature as P0."
        packet["priority_actions"] = [{"code": "P0", "action": "Ship it.", "confidence": "low"}]
        errors = analysis_contract.validate_packet(packet).errors
        for fragment in ("percentage", "theme language", "priority code", "priority_actions"):
            self.assertTrue(any(fragment in e for e in errors), (fragment, errors))

    def test_pilot_scans_every_authored_field(self) -> None:
        packet = pilot_packet()
        packet["executive_summary"] = "80% of users found it; Participant P09 and P10 agreed."
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("percentage" in e for e in errors), errors)
        self.assertTrue(any("not in method.participant_ids: P09" in e for e in errors), errors)

    def test_pilot_rejects_recommendation_field(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["recommendation"] = "Launch the swap button."
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("recommendation" in e for e in errors), errors)

    def test_pilot_support_must_match_declared_participants(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["support"] = "2 of 4 participants"
        packet["findings"][0]["evidence"][1]["participant_id"] = "P03"
        packet["findings"][1]["support"] = "most participants"
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("support base cannot exceed the 3" in e for e in errors), errors)
        self.assertTrue(any("support must read" in e for e in errors), errors)

    def test_pilot_support_base_may_exclude_participants_not_asked(self) -> None:
        packet = pilot_packet()
        packet["findings"][1]["support"] = "1 of 2 participants"
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)

    def test_pilot_labels_may_say_signal(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["label"] = "Signal — found unaided"
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)
        multi = pilot_packet()
        multi["findings"][0]["label"] = "Signal — found unaided"
        multi["mode"] = "multi_session"
        self.assertTrue(any("label must start with" in e for e in analysis_contract.validate_packet(multi).errors))

    def test_pilot_needs_two_to_four_participants(self) -> None:
        packet = pilot_packet()
        packet["method"]["participant_ids"] = ["P01"]
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("2 to 4 participants" in e for e in errors), errors)

    def test_pilot_cross_case_support_cannot_be_high(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["confidence"] = _pilot_confidence("high")
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("cannot be high for pilot signals" in e for e in errors), errors)

    def test_pilot_needs_validation_question(self) -> None:
        packet = pilot_packet()
        packet["findings"][0]["next_research_step"] = {"kind": "product_action", "label": "Do", "text": "Build it."}
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("validation_hypothesis" in e for e in errors), errors)


class GroupPriorityTests(unittest.TestCase):
    def _packet(self) -> dict:
        packet = pilot_packet()
        packet["mode"] = "multi_session"
        for finding in packet["findings"]:
            finding.pop("support", None)
            finding["confidence"]["transferability"]["rating"] = "low"
        packet["method"]["group_usable_n"] = {"Group 1": 4, "Group 2": 6}
        return packet

    def test_priority_on_small_group_is_refused(self) -> None:
        packet = self._packet()
        packet["priority_actions"] = [{"code": "P1", "action": "Test the sheet.", "confidence": "medium", "rests_on": ["Group 1"]}]
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("fewer than 5 usable cases" in e for e in errors), errors)

    def test_priority_on_large_group_is_allowed(self) -> None:
        packet = self._packet()
        packet["priority_actions"] = [{"code": "P1", "action": "Test the sheet.", "confidence": "medium", "rests_on": ["Group 2"]}]
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)

    def test_priority_needs_rests_on_when_groups_declared(self) -> None:
        packet = self._packet()
        packet["priority_actions"] = [{"code": "P0", "action": "Test the sheet.", "confidence": "medium"}]
        errors = analysis_contract.validate_packet(packet).errors
        self.assertTrue(any("rests_on must list" in e for e in errors), errors)


SHEET_FIXTURE = FIXTURE.parent / "coded_sheet_mock.json"
PILOT_FIXTURE = FIXTURE.parent / "findings_pilot_mock.json"


def _pair() -> tuple[dict, dict]:
    return (json.loads(PILOT_FIXTURE.read_text(encoding="utf-8")),
            json.loads(SHEET_FIXTURE.read_text(encoding="utf-8")))


class SheetCrosscheckTests(unittest.TestCase):
    def assertCross(self, packet: dict, sheet: dict, fragment: str) -> None:
        errors = analysis_contract.lint_sheet_crosscheck(packet, sheet)
        self.assertTrue(any(fragment in e for e in errors), f"expected {fragment!r} in {errors}")

    def test_matched_fixture_pair_passes(self) -> None:
        packet, sheet = _pair()
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def test_cli_runs_sheet_crosscheck(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "analysis_contract.py"), "validate", "--structure-only", str(PILOT_FIXTURE), "--sheet", str(SHEET_FIXTURE)],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_real_evidence_id_on_invented_participant_fails(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["evidence"][0]["participant_id"] = "P99"
        packet["method"]["participant_ids"] = ["P98", "P99"]
        self.assertCross(packet, sheet, "method.participant_ids must equal the usable Case Coding cases")
        self.assertCross(packet, sheet, "E01 belongs to S-P01 on the Sheet, not P99")

    def test_evidence_text_must_match_the_sheet_row(self) -> None:
        packet, sheet = _pair()
        packet["findings"][1]["evidence"][0]["evidence_text"] = '"I trust every swap completely."'
        self.assertCross(packet, sheet, "E04 text differs from the Sheet's Evidence row")

    def test_choice_finding_must_name_its_choice(self) -> None:
        packet, sheet = _pair()
        packet["findings"][2].pop("choice")
        self.assertCross(packet, sheet, "must name its choice")

    def test_no_comparable_support_is_an_error(self) -> None:
        packet, sheet = _pair()
        cc = next(t for t in sheet["tabs"] if t["role"] == "case_coding")
        col = cc["header"].index("TRUST_CONCERN")
        for row in cc["rows"]:
            row[col] = "Not coded for this group"
        book = next(t for t in sheet["tabs"] if t["role"] == "codebook")
        next(r for r in book["rows"] if r[0] == "TRUST_CONCERN")[5] = "n/a"
        self.assertCross(packet, sheet, "has no usable base")

    def test_wrong_support_fails_even_when_codebook_agrees(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["support"] = "2 of 2 participants"
        next(r for r in next(t for t in sheet["tabs"] if t["role"] == "codebook")["rows"] if r[0] == "SWAP_FOUND_UNAIDED")[5] = "2 of 2"
        self.assertCross(packet, sheet, "sheet: Codebook SWAP_FOUND_UNAIDED")
        self.assertCross(packet, sheet, "Case Coding gives 1 of 2")

    def test_mode_comes_from_usable_cases(self) -> None:
        packet, sheet = _pair()
        packet["mode"] = "multi_session"
        self.assertCross(packet, sheet, "mode must be pilot_signals")

    def test_group_sizes_come_from_the_sheet(self) -> None:
        packet, sheet = _pair()
        packet["method"]["group_usable_n"] = {"Sessions": 5}
        self.assertCross(packet, sheet, "group_usable_n must match the Sheet")
        packet["priority_actions"] = [{"code": "P1", "action": "Test it.", "confidence": "low", "rests_on": ["Sessions"]}]
        self.assertCross(packet, sheet, "fewer than 5 usable cases")

    def test_evidence_must_fit_the_findings_code(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["evidence"] = [dict(packet["findings"][1]["evidence"][0])]
        self.assertCross(packet, sheet, "E04 is not tagged with SWAP_FOUND_UNAIDED")

    def test_evidence_source_and_locator_must_match(self) -> None:
        packet, sheet = _pair()
        item = packet["findings"][1]["evidence"][0]
        item["source_locator"] = "00:01:00"
        item["source"] = "session-P09.txt"
        self.assertCross(packet, sheet, "E04 locator differs from the Sheet")
        self.assertCross(packet, sheet, "E04 source differs from the Sheet")

    def _counts_only_pair(self) -> tuple[dict, dict]:
        packet, sheet = _pair()
        sheet["lens"] = "unmoderated"
        sheet["tabs"] = [x for x in sheet["tabs"] if x["role"] != "evidence"]
        for row in next(x for x in sheet["tabs"] if x["role"] == "question_map")["rows"]:
            row[3] = "Prompted study task"
        cc = next(x for x in sheet["tabs"] if x["role"] == "case_coding")
        loc = cc["header"].index("Evidence locator")
        cc["rows"][0][loc], cc["rows"][1][loc] = "T1, Q1", "Q1"
        picks = [("S-P01", "T1", "Outcome: Completed"), ("S-P02", "Q1", "unsure a swap is safe"), ("S-P01", "Q1", "did not have to search")]
        for finding, (case, block, text) in zip(packet["findings"], picks):
            item = finding["evidence"][0]
            item.update({"id": f"SEL-{case}-{block}", "participant_id": case, "source_locator": block, "evidence_text": text,
                         "source": "Sessions", "text_representation": "selection", "evidence_kind": "selection"})
        return packet, sheet

    def test_counts_only_route_accepts_a_real_selection(self) -> None:
        packet, sheet = self._counts_only_pair()
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def test_counts_only_route_rejects_invented_evidence(self) -> None:
        packet, sheet = self._counts_only_pair()
        item = packet["findings"][0]["evidence"][0]
        item.update({"id": "E99", "evidence_text": '"Totally invented praise."', "source": "nowhere.txt", "text_representation": "verbatim"})
        self.assertCross(packet, sheet, "has no Evidence tab")
        packet, sheet = self._counts_only_pair()
        packet["findings"][0]["evidence"][0]["evidence_text"] = "Swapped every ingredient twice"
        self.assertCross(packet, sheet, "is not in S-P01's T1 cell")
        packet, sheet = self._counts_only_pair()
        packet["findings"][0]["evidence"][0]["source_locator"] = "Q1"
        self.assertCross(packet, sheet, "not one of SWAP_FOUND_UNAIDED's blocks")

    @staticmethod
    def _item(sheet: dict, eid: str) -> dict:
        ev = next(x for x in sheet["tabs"] if x["role"] == "evidence")
        h, row = ev["header"], next(r for r in ev["rows"] if r[0] == eid)
        return {"id": eid, "task": "Task 1", "participant_id": row[h.index("Case key")], "source": row[h.index("Source")],
                "source_locator": row[h.index("Locator")], "evidence_origin": row[h.index("Origin")], "evidence_kind": "observed_behavior",
                "attribution_certainty": "certain", "claim_status": "stated", "scope_status": "included",
                "text_representation": row[h.index("Representation")], "evidence_text": row[h.index("Evidence text")]}

    def test_secondary_code_evidence_alone_does_not_support(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["codes"] = ["SWAP_FOUND_UNAIDED", "TRUST_CONCERN"]
        packet["findings"][0]["evidence"] = [self._item(sheet, "E04")]
        self.assertCross(packet, sheet, "none of the cited evidence supports SWAP_FOUND_UNAIDED")

    def test_counterexample_alone_does_not_support(self) -> None:
        packet, sheet = _pair()
        ev = next(x for x in sheet["tabs"] if x["role"] == "evidence")
        next(r for r in ev["rows"] if r[0] == "E02")[9] = "counter:SWAP_FOUND_UNAIDED"
        packet["findings"][0]["evidence"] = [self._item(sheet, "E02")]
        self.assertCross(packet, sheet, "none of the cited evidence supports SWAP_FOUND_UNAIDED")
        packet["findings"][0]["evidence"] = [self._item(sheet, "E01"), self._item(sheet, "E02")]
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def test_choice_evidence_must_come_from_that_choice(self) -> None:
        packet, sheet = _pair()
        packet["findings"][2]["choice"] = "Same"
        self.assertCross(packet, sheet, "none of the cited evidence supports EFFORT_VS_EXPECTED = Same")

    def test_zero_count_finding_may_cite_only_counterexamples(self) -> None:
        packet, sheet = _pair()
        packet["findings"][2]["choice"] = "Harder"
        packet["findings"][2]["support"] = "0 of 2 participants"
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def _validate_cli(self, packet: dict, sheet: dict) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as directory:
            fp, sp = Path(directory) / "findings.json", Path(directory) / "sheet.json"
            fp.write_text(json.dumps(packet), encoding="utf-8")
            sp.write_text(json.dumps(sheet), encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT_DIR / "analysis_contract.py"),
                                     "validate", "--structure-only", str(fp), "--sheet", str(sp)], capture_output=True, text=True)
        self.assertEqual("", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_zero_of_positive_base_passes_full_validate_with_sheet(self) -> None:
        for pair in (_pair, self._counts_only_pair):
            with self.subTest(route=pair.__name__):
                packet, sheet = pair()
                finding = packet["findings"][2]
                finding.update(choice="Harder", support="0 of 2 participants",
                               title="0 of 2 participants rated the task harder than expected.")
                # E03 (or its selection) is from an eligible case that chose Easier.
                code, report = self._validate_cli(packet, sheet)
                self.assertEqual(code, 0, report)
                self.assertTrue(report["ok"])

    def test_cli_with_sheet_reports_malformed_roster_as_json(self) -> None:
        for pair in (_pair, self._counts_only_pair):
            with self.subTest(route=pair.__name__):
                packet, sheet = pair()
                packet["method"]["participant_ids"] = ["S-P01", ["S-P02"]]
                packet["findings"][1]["evidence"][0]["participant_id"] = ["S-P02"]
                code, report = self._validate_cli(packet, sheet)
                self.assertEqual(code, 1, report)
                self.assertFalse(report["ok"])
                self.assertTrue(any("participant_ids" in e for e in report["sheet_crosscheck"]))

    def test_single_group_cannot_be_relabelled(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["group"] = "Different cohort"
        self.assertCross(packet, sheet, "findings[0].group")

    def test_counts_only_evidence_must_include_answer_not_just_structure(self) -> None:
        for index, text in ((0, "Outcome"), (0, "Observed:"), (2, "E03"), (2, "(E03)")):
            with self.subTest(text=text):
                packet, sheet = self._counts_only_pair()
                packet["findings"][index]["evidence"][0]["evidence_text"] = text
                self.assertCross(packet, sheet, "cited text")

    def test_zero_of_zero_is_not_a_pilot_finding(self) -> None:
        packet, _ = _pair()
        packet["findings"][2]["support"] = "0 of 0 participants"
        self.assertFalse(analysis_contract.validate_packet(packet).ok)

    def test_simulated_sheet_cannot_back_an_unlabelled_real_study(self) -> None:
        packet, sheet = _pair()
        packet.update(title="Swap findings", test_artifact=False, status_labels=[],
                      links=[{"label": "Sheet", "url": "https://example.org/sheet"}])
        packet["method"]["input_provenance"] = "authorized_real_data"
        del packet["test_artifact_warning"]
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)
        self.assertCross(packet, sheet, "SIMULATED DATA")

    def test_evidence_labels_match_sheet_for_findings_and_context(self) -> None:
        for field, wrong in (("evidence_origin", "observed"), ("text_representation", "paraphrase"),
                             ("attribution_certainty", "uncertain"), ("claim_status", "inferred")):
            for location in ("findings", "context_items"):
                with self.subTest(field=field, location=location):
                    packet, sheet = _pair()
                    finding = packet["findings"][1]
                    finding["evidence"][0][field] = wrong  # Change one valid label; keep E04 and its text intact.
                    if location == "context_items":
                        packet["findings"].pop(1)
                        packet[location] = [{"id": "C1", "label": "Context — trust", "claim": finding["analysis"],
                                             "evidence": finding["evidence"], "confidence": finding["confidence"]}]
                    self.assertEqual([], analysis_contract.validate_packet(packet).errors)
                    self.assertCross(packet, sheet, f"E04 {field} differs")

    def test_excluded_case_is_not_support_on_either_route(self) -> None:
        for pair in (_pair, self._counts_only_pair):
            with self.subTest(route=pair.__name__):
                packet, sheet = pair()
                tabs = {t["role"]: t for t in sheet["tabs"]}
                # Duplicate an answered/coded case, but keep the copy out of every base.
                group, coding = (tabs[role]["rows"][0][:] for role in ("group", "case_coding"))
                group[0] = coding[0] = "S-P04"
                group[1] = coding[2] = "session-P04.txt"
                group[-2:] = coding[-2:] = ["EXCLUDE", "Ineligible session"]
                tabs["group"]["rows"].append(group)
                tabs["case_coding"]["rows"].append(coding)
                finding = packet["findings"][0]
                item = dict(finding["evidence"][0], participant_id="S-P04")
                if "evidence" in tabs:
                    row = tabs["evidence"]["rows"][0][:]
                    row[:3] = ["E05", "S-P04", "session-P04.txt"]
                    tabs["evidence"]["rows"].append(row)
                    coding[tabs["case_coding"]["header"].index("Evidence locator")] = "E05"
                    item.update(id="E05", source="session-P04.txt")
                else:
                    item["id"] = "SEL-S-P04-T1"
                finding["evidence"] = [item]
                self.assertCross(packet, sheet, "none of the cited evidence supports SWAP_FOUND_UNAIDED")

    def test_zero_support_needs_an_in_base_counterexample_for_the_primary_code(self) -> None:
        packet, sheet = _pair()
        finding = packet["findings"][2]
        finding.update(choice="Harder", support="0 of 2 participants",
                       codes=["EFFORT_VS_EXPECTED", "SWAP_FOUND_UNAIDED"],
                       evidence=packet["findings"][0]["evidence"])
        self.assertCross(packet, sheet, "counterexample")

    def test_explicit_support_in_finding_prose_is_not_a_second_source_of_counts(self) -> None:
        for field, text in (("title", "Swap was found in 2 of 2 usable sessions."),
                            ("analysis", "Only 1/3 participants found Swap."),
                            ("label", "Signal — 2 of 2 participants found Swap"),
                            ("analysis", "Support: 2 of 2."),
                            ("title", "2 of 2 found the control without help."),
                            ("headline", "Two of the two participants found Swap.")):
            with self.subTest(field=field):
                packet, sheet = _pair()
                packet["findings"][0][field] = text
                self.assertCross(packet, sheet, f"findings[0].{field}")

    def test_testers_and_people_counts_are_cross_checked(self) -> None:
        for text in ("4 of 4 testers found Swap.", "Swap was found by 2 of 2 people."):
            with self.subTest(text=text):
                packet, sheet = _pair()
                packet["findings"][0]["title"] = text
                self.assertCross(packet, sheet, "findings[0].title")

    def test_task_and_diary_counts_are_not_participant_support(self) -> None:
        packet, sheet = _pair()
        packet["findings"][0]["analysis"] = (
            "In 1 of 2 sessions the control was found; 2 of 3 tasks and 3/4 diary entries were completed. "
            "This happened on task 2 of 3, on day 3 of 4. They reviewed 2 of 3 selected diary entries. "
            "2 of 3 selected tasks were complete.")
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def _mixed_group_pair(self) -> tuple[dict, dict]:
        packet, sheet = self._counts_only_pair()
        tabs = {t["role"]: t for t in sheet["tabs"]}
        large = dict(tabs["group"], name="Repeat", rows=[])
        sheet["tabs"].insert(sheet["tabs"].index(tabs["group"]) + 1, large)
        for i in range(1, 6):
            case, source = f"R-P0{i}", f"repeat-P0{i}.txt"
            large["rows"].append([case, source, *tabs["group"]["rows"][0][2:]])
            tabs["case_coding"]["rows"].append([case, "Repeat", source, *tabs["case_coding"]["rows"][0][3:]])
            packet["method"]["participant_ids"].append(case)
        tabs["start_here"]["rows"].append(["Repeat source", "Additional simulated sessions"])
        qm = tabs["question_map"]["rows"]
        qm.extend([["Repeat", *r[1:]] for r in qm])
        tabs["codebook"]["header"].insert(-1, "Repeat support and base")
        for row, support in zip(tabs["codebook"]["rows"], ["5 of 5", "0 of 5", "base 5: Easier 5"]):
            row.insert(-1, support)
        packet["mode"] = "multi_session"  # Deliberately omit the optional group_usable_n.
        small = packet["findings"][0]
        small["group"] = "Sessions"
        big = copy.deepcopy(small)
        big.update(id="F4", group="Repeat", label="Finding — repeat users", title="All found the control",
                   analysis="100% found the control.", support="5 of 5 participants")
        big["evidence"][0].update(id="SEL-R-P01-T1", participant_id="R-P01", source="Repeat")
        packet["findings"] = [small, big]
        return packet, sheet

    def test_mixed_group_packet_accepts_pilot_signal_and_larger_group_language(self) -> None:
        packet, sheet = self._mixed_group_pair()
        self.assertEqual([], analysis_contract.validate_packet(packet).errors)
        self.assertEqual([], analysis_contract.lint_sheet_crosscheck(packet, sheet))

    def test_large_group_does_not_gain_the_pilot_label(self) -> None:
        packet, sheet = self._mixed_group_pair()
        packet["findings"][1]["label"] = "Signal — repeat users"
        self.assertCross(packet, sheet, "findings[1].label")

    def test_packet_only_uses_small_group_limits_when_sizes_are_declared(self) -> None:
        packet, _ = self._mixed_group_pair()
        packet["method"]["group_usable_n"] = {"Sessions": 2, "Repeat": 5}
        packet["findings"][0]["analysis"] = "50% found Swap."
        self.assertTrue(any("findings[0]" in e and "percentage" in e
                            for e in analysis_contract.validate_packet(packet).errors))

    def test_multi_session_small_group_findings_obey_pilot_limits_from_the_sheet(self) -> None:
        for changes, fragment in (({"title": "50% found Swap"}, "percentage"),
                                  ({"analysis": "This theme is saturated."}, "theme"),
                                  ({"recommendation": "Ship it"}, "recommendation"),
                                  ({"next_research_step": {"kind": "product_action"}}, "validation_hypothesis"),
                                  ({"confidence": _pilot_confidence("high")}, "cannot be high"),
                                  ({"support": "1 of 2 tasks"}, "n of N participants")):
            with self.subTest(fragment=fragment):
                packet, sheet = self._mixed_group_pair()
                packet["findings"][0].update(changes)
                self.assertCross(packet, sheet, fragment)

    def test_counts_only_prefixed_na_is_not_an_answer(self) -> None:
        packet, sheet = self._counts_only_pair()
        g = next(x for x in sheet["tabs"] if x["role"] == "group")
        g["rows"][1][g["header"].index("Q1 · What stands out most")] = "Said: n/a"
        self.assertCross(packet, sheet, "no usable answer")

    def test_counts_only_selection_matches_whole_words(self) -> None:
        packet, sheet = self._counts_only_pair()
        g = next(x for x in sheet["tabs"] if x["role"] == "group")
        g["rows"][1][g["header"].index("Q1 · What stands out most")] = "Said: this swap is unsafe for allergies"
        packet["findings"][1]["evidence"][0]["evidence_text"] = "swap is safe"
        self.assertCross(packet, sheet, "the cited text is not in S-P02's Q1 cell")

    def test_counts_only_selection_must_be_labelled_and_sourced(self) -> None:
        packet, sheet = self._counts_only_pair()
        item = packet["findings"][0]["evidence"][0]
        item["text_representation"], item["source"] = "verbatim", "nowhere.txt"
        self.assertCross(packet, sheet, "text_representation must be 'selection'")
        self.assertCross(packet, sheet, "source must be the group tab 'Sessions'")

    def test_multi_group_support_names_its_group(self) -> None:
        packet = {"findings": [{"codes": ["SWAP_FOUND"], "support": "3 of 7 participants", "evidence": []}]}
        sheet = {"tabs": [{"role": "codebook", "header": ["Code", "G1 support and base", "G2 support and base"],
                           "rows": [["SWAP_FOUND", "1 of 4", "2 of 3"]]}]}
        errors = analysis_contract.lint_sheet_crosscheck(packet, sheet, validate=False)
        self.assertTrue(any("pooled counts are context" in e for e in errors), errors)


class ManifestAndStyleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.packet = json.loads(FIXTURE.read_text(encoding="utf-8"))
        style.OPS.clear()

    def tearDown(self) -> None:
        style.OPS.clear()

    def test_priority_colors_match_house_style(self) -> None:
        expected = {
            "P0": "#BA0239",
            "P1": "#FF7009",
            "P2": "#666666",
            "GUARDRAIL": "#003D29",
        }
        self.assertEqual(expected, {key: style.priority_color(key) for key in expected})

    def test_op_builders_accept_a_nondefault_tab_id(self) -> None:
        style.band(1, 4, tab_id="custom-tab")
        style.priority(5, 7, "P2", tab_id="custom-tab")
        self.assertTrue(style.OPS)
        self.assertEqual({"custom-tab"}, {operation["tab_id"] for operation in style.OPS})

    def test_manifest_uses_backend_specific_single_spacing(self) -> None:
        custom = analysis_contract.build_manifest(
            self.packet, backend="custom_mcp", tab_id="custom-tab"
        )
        raw = analysis_contract.build_manifest(
            self.packet, backend="docs_api", tab_id="raw-tab"
        )
        self.assertEqual(1, custom["style"]["normal_line_spacing"])
        self.assertEqual(100, raw["style"]["normal_line_spacing"])
        self.assertEqual("custom-tab", custom["style"]["tab_id"])
        self.assertEqual("raw-tab", raw["style"]["tab_id"])
        self.assertEqual(["context", "finding"], [b["type"] for b in custom["content_blocks"]])
        self.assertEqual(["TEST RUN", "SIMULATED DATA"], custom["document"]["status_labels"])
        self.assertIn("analysis skill and workflow", custom["document"]["test_artifact_warning"])
        self.assertEqual(self.packet["links_note"], custom["document"]["links_note"])

    def test_single_session_manifest_does_not_emit_product_priority_colors(self) -> None:
        manifest = analysis_contract.build_manifest(self.packet)
        self.assertNotIn("priority_colors", manifest["style"])

    def test_multi_session_manifest_emits_product_priority_colors(self) -> None:
        self.packet["mode"] = "multi_session"
        self.packet["title"] = "Cross-session synthesis"
        self.packet["test_artifact"] = False
        self.packet["status_labels"] = []
        self.packet.pop("test_artifact_warning")
        self.packet["links"] = [
            {"label": "Project", "url": "https://example.com/project"}
        ]
        manifest = analysis_contract.build_manifest(self.packet)
        self.assertEqual(
            {"P0", "P1", "P2", "Guardrail"},
            set(manifest["style"]["priority_colors"]),
        )

    def test_cli_validates_and_emits_manifest_without_network(self) -> None:
        command = [
            sys.executable,
            str(SCRIPT_DIR / "analysis_contract.py"),
            "manifest",
            str(FIXTURE),
            "--backend",
            "docs_api",
            "--tab-id",
            "fixture-tab",
        ]
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
        self.assertEqual(0, completed.returncode, completed.stderr)
        manifest = json.loads(completed.stdout)
        self.assertEqual("fixture-tab", manifest["style"]["tab_id"])
        self.assertEqual(100, manifest["style"]["normal_line_spacing"])

    def test_cli_returns_nonzero_and_json_errors_for_invalid_packet(self) -> None:
        self.packet["findings"] = []
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid.json"
            path.write_text(json.dumps(self.packet), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "analysis_contract.py"),
                    "validate",
                    str(path),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(1, completed.returncode)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["ok"])
        self.assertIn("findings must contain at least one item", payload["errors"])

    def test_cli_reports_nested_participant_id_as_json_without_traceback(self) -> None:
        self.packet["method"]["participant_ids"] = [["P01"]]
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid-nested.json"
            path.write_text(json.dumps(self.packet), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "analysis_contract.py"),
                    "validate",
                    str(path),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(1, completed.returncode)
        self.assertNotIn("Traceback", completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertIn(
            "method.participant_ids must contain only participant ID text",
            payload["errors"],
        )

    def test_cli_reports_structured_priority_level_without_traceback(self) -> None:
        priority = self.packet["findings"][0]["next_research_step"]["validation_priority"]
        priority["level"] = ["High"]
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "invalid-priority.json"
            path.write_text(json.dumps(self.packet), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "analysis_contract.py"),
                    "validate",
                    str(path),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(1, completed.returncode)
        self.assertNotIn("Traceback", completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertIn(
            "findings[0].next_research_step.validation_priority.level must be High, Medium, or Low",
            payload["errors"],
        )


if __name__ == "__main__":
    unittest.main()
