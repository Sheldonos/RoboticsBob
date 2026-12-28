"""Static accessibility checks for the four entry pages.

These cover markup and color values. They do not replace a browser scan or a review with
assistive technology.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("Start Here.html", "Workbook.html", "Study.html", "Guide.html")


def luminance(color):
    def channel(value):
        value = int(value, 16) / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(color[i : i + 2]) for i in (0, 2, 4))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


class EntryPages(unittest.TestCase):
    def test_language_and_title(self):
        for name in PAGES:
            with self.subTest(page=name):
                self.assertRegex(read(name), r'<html lang="en">')
                self.assertRegex(read(name), r"<title>[^<]+</title>")

    def test_side_regions_and_outputs_are_named(self):
        for name in PAGES:
            with self.subTest(page=name):
                for tag in re.findall(r"<(?:aside|nav|output)\b[^>]*>", read(name)):
                    self.assertIn("aria-label", tag)

    def test_handbook_tables_have_distinct_names(self):
        chapters = re.findall(r"<article .*?</article>", read("Guide.html"), re.S)
        self.assertTrue(chapters)
        for chapter in chapters:
            names = re.findall(r'role="region" aria-label="([^"]+)"', chapter)
            self.assertEqual(len(names), chapter.count("<table>"))
            self.assertEqual(len(names), len(set(names)), names)

    def test_long_navigation_can_be_skipped(self):
        for name in ("Workbook.html", "Guide.html"):
            with self.subTest(page=name):
                self.assertIn('<a class="skip" href="#', read(name))

    def test_case_links_keep_their_visible_number(self):
        self.assertIn("'0'+(i+1)+' '+item.name", read("Workbook.html"))

    def test_focus_rings_stand_out(self):
        # Page, card and header backgrounds the ring can appear on.
        light = {"Start Here.html": "e5f1ed", "Workbook.html": "eef2ed",
                 "Study.html": "edf5f2", "Guide.html": "f9f8f3"}
        dark = {"Start Here.html": "0e2c3c", "Workbook.html": "162d40",
                "Study.html": "0e2c3c", "Guide.html": "0e2c3c"}
        for name in PAGES:
            with self.subTest(page=name):
                ring = re.search(r":focus-visible\{outline:3px solid #([0-9a-f]{6})", read(name))[1]
                header = re.search(r"header :focus-visible\{outline-color:#([0-9a-f]{6})", read(name))
                self.assertGreaterEqual(contrast(ring, light[name]), 3)
                self.assertGreaterEqual(contrast(header[1] if header else ring, dark[name]), 3)

    def test_control_borders_stand_out(self):
        for name in ("Workbook.html", "Study.html", "Guide.html"):
            with self.subTest(page=name):
                self.assertIn("border:1px solid #708886", read(name))
        self.assertGreaterEqual(contrast("708886", "f6f5ef"), 3)


if __name__ == "__main__":
    unittest.main()
