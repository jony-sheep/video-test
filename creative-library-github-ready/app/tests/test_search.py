import tempfile
import unittest

from creative_library.config import ProjectConfig
from creative_library.jsonio import write_text
from creative_library.project import create_reference_pack
from creative_library.search import search_published


class SearchTests(unittest.TestCase):
    def test_search_and_reference_pack(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = ProjectConfig.discover(temporary)
            config.ensure_layout()
            write_text(
                config.vault_dir / "20-materials" / "MAT-20261206-000001 粉末测试.md",
                """---
id: MAT-20261206-000001
type: material
status: approved
title: "白色粉末点撒特写"
---
# 白色粉末点撒特写

使用俯视机位记录手部将白色粉末撒到红棕色颗粒表面。
""",
            )
            write_text(
                config.vault_dir / "30-elements" / "ELE-20261206-000002 俯视操作.md",
                """---
id: ELE-20261206-000002
type: element
status: canonical
title: "固定俯视手工操作"
definition: "保持固定俯视机位记录手部工具操作。"
visual_effect: "动作连续、过程清晰。"
---
# 固定俯视手工操作

适合工艺过程与材料细节展示。
""",
            )

            results = search_published(config, "俯视白色粉末手部操作")
            self.assertGreaterEqual(len(results), 2)
            self.assertEqual(results[0]["type"], "material")

            project = create_reference_pack(config, "制作一个白色粉末点撒的工艺视频")
            self.assertGreaterEqual(project["materials"], 1)
            self.assertTrue(Path(project["path"]).exists())


from pathlib import Path


if __name__ == "__main__":
    unittest.main()
