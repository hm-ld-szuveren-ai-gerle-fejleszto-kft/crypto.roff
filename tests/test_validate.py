import unittest

import validate


class ChapterSizeTests(unittest.TestCase):
    def test_short_chapter_is_rejected(self):
        with self.assertRaises(AssertionError):
            validate.check_chapter_size("demo", "abc")

    def test_minimum_length_is_accepted(self):
        validate.check_chapter_size("demo", "a" * validate.MIN_CHAPTER_BYTES)


if __name__ == "__main__":
    unittest.main()
