import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from creative_library.config import ProjectConfig
from creative_library.ingest import ingest_media
from creative_library.media import write_image_unicode
from creative_library.jsonio import load_json, write_json
from creative_library.rendering import render_from_paths

APP = Path(__file__).resolve().parents[1]
RESOURCES = APP / "resources"

class PipelineTests(unittest.TestCase):
    def test_image_to_obsidian_drafts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = ProjectConfig.discover(root)
            image_path = root / "sample.jpg"
            image = np.zeros((480, 720, 3), dtype=np.uint8)
            image[:, :] = (30, 160, 230)
            cv2.putText(image, "DEMO", (80, 260), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 5)
            self.assertTrue(write_image_unicode(image_path, image))

            record = ingest_media(
                config,
                image_path,
                title="测试素材",
                user_why="喜欢这种清晰的中心结构",
                platform="测试",
                segment_start=0,
                segment_end=1,
            )
            evidence_dir = Path(record["evidence_dir"])
            facts = load_json(RESOURCES / "examples" / "coffee-fact-extraction.json")
            analysis = load_json(RESOURCES / "examples" / "coffee-aesthetic-analysis.json")
            facts["material_id"] = record["material_id"]
            analysis["material_id"] = record["material_id"]
            for item in facts["facts"]:
                item["evidence"]["frame_refs"] = ["F001"]
                item["evidence"]["time_ranges"] = [{"start_seconds": 0, "end_seconds": 1}]
            for item in facts["changes"]:
                item["evidence"]["frame_refs"] = ["F001"]
                item["evidence"]["time_ranges"] = [{"start_seconds": 0, "end_seconds": 1}]
            write_json(evidence_dir / "fact-extraction.json", facts)
            write_json(evidence_dir / "aesthetic-analysis.json", analysis)

            result = render_from_paths(config, evidence_dir, evidence_dir / "aesthetic-analysis.json")
            self.assertTrue(Path(result["material"]).exists())
            self.assertTrue(Path(result["element"]).exists())
            self.assertTrue((config.vault_dir / "00-inbox").exists())
            self.assertTrue((evidence_dir / "trae-request.md").exists())

if __name__ == "__main__":
    unittest.main()
