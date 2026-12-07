
import tempfile
import unittest
from pathlib import Path

import numpy as np

from creative_library.config import ProjectConfig
from creative_library.enrich import enrich_evidence
from creative_library.ingest import ingest_media
from creative_library.jsonio import load_json
from creative_library.media import write_image_unicode

class EnrichTests(unittest.TestCase):
    def test_ocr_result_is_persisted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image = root / "image.jpg"
            self.assertTrue(write_image_unicode(image, np.zeros((120, 160, 3), dtype=np.uint8)))
            config = ProjectConfig.discover(root)
            record = ingest_media(config, image, title="OCR 测试", user_why="测试", segment_start=0, segment_end=1)
            evidence_dir = Path(record["evidence_dir"])

            def fake_ocr(frames, language="ch"):
                return [{"ocr_id": "OCR-001", "frame_id": frames[0]["frame_id"], "text": "示例文字", "confidence": 0.99, "bbox": [0, 0, 10, 10]}]

            evidence = enrich_evidence(config, evidence_dir, run_asr=False, run_ocr=True, ocr_runner=fake_ocr)
            self.assertEqual(evidence["ocr"][0]["text"], "示例文字")
            self.assertEqual(load_json(evidence_dir / "ocr.json")[0]["ocr_id"], "OCR-001")

if __name__ == "__main__":
    unittest.main()
