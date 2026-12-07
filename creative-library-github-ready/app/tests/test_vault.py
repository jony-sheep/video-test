import tempfile
import unittest
from pathlib import Path

from creative_library.config import ProjectConfig
from creative_library.jsonio import write_text
from creative_library.vault import build_index, publish_approved

class VaultTests(unittest.TestCase):
    def test_approved_card_is_moved_and_indexed(self):
        with tempfile.TemporaryDirectory() as temporary:
            config = ProjectConfig.discover(temporary)
            config.ensure_layout()
            card = config.vault_dir / "00-inbox" / "ELE-20261206-000001 测试元素.md"
            write_text(card, """---
id: ELE-20261206-000001
type: element
title: "测试元素"
status: canonical
---
# 测试元素
""")
            pending = config.vault_dir / "00-inbox" / "MAT-20261206-000002 待审核.md"
            write_text(pending, """---
id: MAT-20261206-000002
type: material
title: "待审核"
status: needs_review
---
# 待审核
""")
            result = publish_approved(config)
            self.assertEqual(len(result["moved"]), 1)
            self.assertTrue((config.vault_dir / "30-elements" / card.name).exists())
            self.assertTrue(pending.exists())
            index = build_index(config)
            self.assertEqual(index["counts"].get("element"), 1)
            self.assertTrue((config.vault_dir / "60-maps" / "素材总索引.md").exists())

if __name__ == "__main__":
    unittest.main()
