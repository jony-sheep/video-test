import base64
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import quote

import cv2
import numpy as np

from creative_library.config import ProjectConfig
from creative_library.server import UploadServer
from creative_library.worker import process_next

class UploadServerTests(unittest.TestCase):
    def test_upload_endpoint_ingests_image(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = ProjectConfig.discover(temporary)
            config.ensure_layout()
            token = "test-token"
            server = UploadServer(("127.0.0.1", 0), config, token)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                page_connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                page_connection.request("GET", "/upload")
                page_response = page_connection.getresponse()
                page_body = page_response.read().decode("utf-8")
                self.assertEqual(page_response.status, 200)
                self.assertIn("Creative Library 收件箱", page_body)

                image = np.zeros((240, 320, 3), dtype=np.uint8)
                image[:, :] = (40, 120, 220)
                ok, encoded = cv2.imencode(".jpg", image)
                self.assertTrue(ok)
                connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=30)
                connection.request(
                    "POST",
                    "/api/v1/ingest",
                    body=encoded.tobytes(),
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/octet-stream",
                        "Content-Length": str(encoded.nbytes),
                        "X-Filename": quote("手机上传.jpg"),
                        "X-Title": quote("手机上传测试"),
                        "X-Why": quote("测试统一上传接口"),
                        "X-Platform": quote("Android"),
                        "X-Segment-Start": "0",
                        "X-Segment-End": "1",
                    },
                )
                response = connection.getresponse()
                payload = json.loads(response.read().decode("utf-8"))
                self.assertEqual(response.status, 202)
                self.assertTrue(payload["ok"])
                self.assertEqual(payload["status"], "pending")
                record = process_next(config)
                self.assertIsNotNone(record)
                self.assertTrue((config.workbench_dir / "01-evidence" / record["ingest_id"]).exists())
                self.assertTrue((config.vault_dir / "00-inbox").exists())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

if __name__ == "__main__":
    unittest.main()
