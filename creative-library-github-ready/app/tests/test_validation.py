import unittest
from pathlib import Path

from creative_library.jsonio import load_json
from creative_library.validation import DocumentValidationError, validate_evidence_references, validate_pair

APP = Path(__file__).resolve().parents[1]
RESOURCES = APP / "resources"

class ValidationTests(unittest.TestCase):
    def test_examples_validate(self):
        facts_path = RESOURCES / "examples" / "coffee-fact-extraction.json"
        analysis_path = RESOURCES / "examples" / "coffee-aesthetic-analysis.json"
        facts, analysis = validate_pair(facts_path, analysis_path, RESOURCES)
        self.assertEqual(facts["material_id"], analysis["material_id"])
        self.assertIsNotNone(analysis["primary_element"])

    def test_unknown_frame_is_rejected(self):
        facts = load_json(RESOURCES / "examples" / "coffee-fact-extraction.json")
        evidence = {
            "segment": {"start_seconds": 3.2, "end_seconds": 8.4},
            "frames": [{"frame_id": "F001"}],
            "transcript": [],
            "ocr": [],
        }
        facts["facts"][0]["evidence"]["frame_refs"] = ["F999"]
        with self.assertRaises(DocumentValidationError):
            validate_evidence_references(facts, evidence)

if __name__ == "__main__":
    unittest.main()
