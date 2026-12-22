import unittest

import validate


class ChapterSizeTests(unittest.TestCase):
    def test_short_chapter_is_rejected(self):
        with self.assertRaises(AssertionError):
            validate.check_chapter_size("demo", "abc")

    def test_minimum_length_is_accepted(self):
        validate.check_chapter_size("demo", "a" * validate.MIN_CHAPTER_BYTES)


class ChapterContentTests(unittest.TestCase):
    def test_raw_markdown_backtick_is_rejected(self):
        with self.assertRaises(AssertionError):
            validate.check_content_rules("demo", "text `code`")

    def test_markdown_table_separator_is_rejected(self):
        with self.assertRaises(AssertionError):
            validate.check_content_rules("demo", "a\n|---|\nb")

    def test_placeholder_is_rejected(self):
        with self.assertRaises(AssertionError):
            validate.check_content_rules("demo", "TODO: fill this")


if __name__ == "__main__":
    unittest.main()
