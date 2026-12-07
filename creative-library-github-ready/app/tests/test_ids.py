import unittest

from creative_library.ids import deterministic_id, new_id, safe_filename

class IdTests(unittest.TestCase):
    def test_new_id_format(self):
        value = new_id("MAT", randbelow=lambda upper: 42)
        self.assertRegex(value, r"^MAT-\d{8}-000042$")

    def test_deterministic_id(self):
        first = deterministic_id("ELE", "same")
        second = deterministic_id("ELE", "same")
        self.assertEqual(first, second)

    def test_safe_filename(self):
        self.assertEqual(safe_filename('a/b:c*?"d'), "a b c d")
        self.assertEqual(safe_filename("..."), "未命名")

if __name__ == "__main__":
    unittest.main()
