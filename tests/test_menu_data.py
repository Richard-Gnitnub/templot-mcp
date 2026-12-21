"""Exercise Lazarus property types, damaged menu data and search boundaries."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import templot_menus as menus

HEADER = b"TPF0\x05TDemo\x04Demo\0\x09TMainMenu\x04Main\0"
ITEM = b"\x09TMenuItem\x03one"


class MenuDataTest(unittest.TestCase):
    def test_properties_and_literal_menu_marker_preserve_next_caption(self):
        properties = (
            b"\x03Tag\x02\x01\x08ShortCut\x03\x0a\x01"
            b"\x07Enabled\x09\x07Checked\x08"
            b"\x04Hint\x06\x09TMainMenu\x07Caption\x06\x09A && B &C"
        )
        result = menus.search(HEADER + ITEM + properties + b"\0\0\0", "a c")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["matches"][0]["path"], ["A & B C"])

    def test_invalid_data_fails_with_a_specific_message(self):
        for content, message in (
            (b"\x09TM", "Truncated Templot menu string"),
            (b"\x05TForm", "Unexpected Templot menu component"),
            (ITEM + b"\x03Tag\xff", "Unsupported Templot menu property"),
            ((ITEM + b"\0") * 33, "Too many menu levels"),
        ):
            with (
                self.subTest(content=content),
                self.assertRaisesRegex(ValueError, message),
            ):
                menus.search(HEADER + content, "")

    def test_invalid_page_is_rejected_before_reading_menu(self):
        for offset, limit in ((-1, 1), (0, 0)):
            with (
                self.subTest(offset=offset, limit=limit),
                self.assertRaisesRegex(ValueError, "offset and positive limit"),
            ):
                menus.search(b"", "gauge", offset=offset, limit=limit)
