#!/usr/bin/env python3
# :3 nested includes must work, and cycles must fail loudly.
# Nested includes are expanded recursively; cycles are rejected.
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import combine_roff


class CombineRoffTests(unittest.TestCase):
    def test_nested_includes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "parts").mkdir()
            master = root / "master.roff"
            master.write_text(".so parts/one.roff\n", encoding="utf-8")
            (root / "parts" / "one.roff").write_text(
                "one\n.so two.roff\n", encoding="utf-8"
            )
            (root / "parts" / "two.roff").write_text("two\n", encoding="utf-8")
            self.assertEqual(combine_roff.expand(master), "one\ntwo\n")

    def test_cycle_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "a.roff"
            second = root / "b.roff"
            first.write_text(".so b.roff\n", encoding="utf-8")
            second.write_text(".so a.roff\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                combine_roff.expand(first)


if __name__ == "__main__":
    unittest.main()
