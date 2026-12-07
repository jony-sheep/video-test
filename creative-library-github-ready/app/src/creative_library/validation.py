from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from creative_library.jsonio import load_json

SCHEMAS = {
    "fact": "fact-extraction.schema.json",
    "aesthetic": "aesthetic-analysis.schema.json",
}
TIME_TOLERANCE_SECONDS = 0.01

class DocumentValidationError(ValueError):
    pass

def validate_document(document: dict[str, Any], kind: str, resources_dir: str | Path) -> None:
    if kind not in SCHEMAS:
        raise ValueError(f"Unknown schema kind: {kind}")
    schema_path = Path(resources_dir) / "schemas" / SCHEMAS[kind]
    schema = load_json(schema_path)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(document), key=lambda item: list(item.absolute_path))
    if errors:
        messages = []
        for error in errors:
            location = ".".join(str(part) for part in error.absolute_path) or "<root>"
            messages.append(f"{location}: {error.message}")
        raise DocumentValidationError("\n".join(messages))

def validate_path(path: str | Path, kind: str, resources_dir: str | Path) -> dict[str, Any]:
    document = load_json(path)
    validate_document(document, kind, resources_dir)
    return document

def cross_validate(facts: dict[str, Any], analysis: dict[str, Any]) -> None:
    if facts.get("material_id") != analysis.get("material_id"):
        raise DocumentValidationError("material_id does not match between fact and analysis documents")

    fact_ids: list[str] = []
    for fact in facts.get("facts", []):
        fact_ids.append(fact["id"])
    if len(fact_ids) != len(set(fact_ids)):
        raise DocumentValidationError("fact IDs must be unique")
    known = set(fact_ids)

    def require_fact_refs(values: list[str], location: str) -> None:
        missing = sorted(set(values) - known)
        if missing:
            raise DocumentValidationError(f"{location} references unknown facts: {', '.join(missing)}")

    for index, interpretation in enumerate(analysis.get("interpretations", [])):
        require_fact_refs(interpretation["based_on_fact_ids"], f"interpretations[{index}]")

    for key in ("primary_element",):
        element = analysis.get(key)
        if element:
            require_fact_refs(element["evidence_fact_ids"], key)

    for index, element in enumerate(analysis.get("secondary_elements", [])):
        require_fact_refs(element["evidence_fact_ids"], f"secondary_elements[{index}]")

    for index, related in enumerate(analysis.get("related_element_candidates", [])):
        require_fact_refs(related["based_on_fact_ids"], f"related_element_candidates[{index}]")

def validate_evidence_references(facts: dict[str, Any], evidence: dict[str, Any]) -> None:
    frame_ids = {item["frame_id"] for item in evidence.get("frames", [])}
    transcript_ids = {item["transcript_id"] for item in evidence.get("transcript", [])}
    ocr_ids = {item["ocr_id"] for item in evidence.get("ocr", [])}
    segment_start = float(evidence.get("segment", {}).get("start_seconds", 0))
    segment_end = float(evidence.get("segment", {}).get("end_seconds", 0))

    def check_evidence(item: dict[str, Any], location: str) -> None:
        evidence_ref = item.get("evidence", {})
        missing_frames = sorted(set(evidence_ref.get("frame_refs", [])) - frame_ids)
        missing_transcripts = sorted(set(evidence_ref.get("transcript_refs", [])) - transcript_ids)
        missing_ocr = sorted(set(evidence_ref.get("ocr_refs", [])) - ocr_ids)
        if missing_frames or missing_transcripts or missing_ocr:
            missing = missing_frames + missing_transcripts + missing_ocr
            raise DocumentValidationError(f"{location} references unavailable evidence: {', '.join(missing)}")
        for time_range in evidence_ref.get("time_ranges", []):
            start = float(time_range["start_seconds"])
            end = float(time_range["end_seconds"])
            if start < segment_start - TIME_TOLERANCE_SECONDS or end > segment_end + TIME_TOLERANCE_SECONDS:
                raise DocumentValidationError(
                    f"{location} time range {start}-{end}s falls outside segment {segment_start}-{segment_end}s"
                )

    for index, fact in enumerate(facts.get("facts", [])):
        check_evidence(fact, f"facts[{index}]")
    for index, change in enumerate(facts.get("changes", [])):
        check_evidence(change, f"changes[{index}]")

def validate_pair(
    facts_path: str | Path,
    analysis_path: str | Path,
    resources_dir: str | Path,
    evidence_path: str | Path | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    facts = validate_path(facts_path, "fact", resources_dir)
    analysis = validate_path(analysis_path, "aesthetic", resources_dir)
    cross_validate(facts, analysis)
    if evidence_path:
        evidence = load_json(evidence_path)
        validate_evidence_references(facts, evidence)
    return facts, analysis
