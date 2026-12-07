
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from creative_library.config import ProjectConfig
from creative_library.ingest import ingest_media

class VideoPipelineTests(unittest.TestCase):
    def test_video_frames_are_extracted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            video = root / "测试视频.avi"
            writer = cv2.VideoWriter(
                str(video),
                cv2.VideoWriter_fourcc(*"MJPG"),
                10,
                (320, 180),
            )
            self.assertTrue(writer.isOpened())
            for index in range(20):
                frame = np.zeros((180, 320, 3), dtype=np.uint8)
                frame[:, :] = (30, 80 + index, 160)
                writer.write(frame)
            writer.release()

            config = ProjectConfig.discover(root)
            record = ingest_media(
                config,
                video,
                title="视频测试",
                user_why="测试视频抽帧",
                segment_start=0,
                segment_end=2,
                max_frames=5,
            )
            evidence = (Path(record["evidence_dir"]) / "evidence.json").read_text(encoding="utf-8")
            self.assertIn('"F005"', evidence)
            self.assertTrue((Path(record["evidence_dir"]) / "contact-sheet.jpg").exists())

if __name__ == "__main__":
    unittest.main()
