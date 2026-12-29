"""Static accessibility checks for the four entry pages and the saved arm replays.

These cover markup and color values. They do not replace a browser scan or a review with
assistive technology.
"""

import hashlib
import json
import re
import sys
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


class SavedArmReplays(unittest.TestCase):
    """The saved pages come from rb/sim_replay.py. Rebuild them when anything in rb/ changes."""

    def pages(self):
        modules = ROOT / "modules"
        found = [
            p
            for name in ("PicoSCARA", "Short-arm", "demonstrations/assembly")
            for p in sorted((modules / name).rglob("replay.html"))
        ]
        self.assertEqual(len(found), 22)
        return found

    def test_focus_ring_and_limit_line_contrast(self):
        for page in self.pages():
            with self.subTest(page=page.relative_to(ROOT).as_posix()):
                html = page.read_text(encoding="utf-8")
                ring = re.search(r":focus-visible\{outline:3px solid #([0-9a-f]{6})", html)
                line = re.search(r'stroke="#([0-9a-f]{6})" stroke-dasharray="4 4"', html)
                for color in (ring, line):
                    self.assertIsNotNone(color)
                    self.assertGreaterEqual(contrast(color.group(1), "ffffff"), 3)

    def test_slider_and_phases_are_described(self):
        for page in self.pages():
            with self.subTest(page=page.relative_to(ROOT).as_posix()):
                html = page.read_text(encoding="utf-8")
                self.assertIn('aria-label="Replay position"', html)
                self.assertIn("setAttribute('aria-valuetext'", html)
                self.assertIn('role="group" aria-label="Jump to phase"', html)

    def test_arm_projects_match_the_packaged_engine(self):
        source = ROOT / "modules/RoboticsBob"
        files = [source / "engine.py", source / "partner.py", *sorted((source / "rb").rglob("*"))]
        code = {
            p.relative_to(source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        sys.path.insert(0, str(source))
        try:
            from rb.common import canonical
        finally:
            sys.path.remove(str(source))
        engine = hashlib.sha256(canonical(code)).hexdigest()
        for name in ("PicoSCARA", "Short-arm"):
            state = json.loads((ROOT / "modules" / name / "state.json").read_text())
            self.assertEqual(state["software"]["engine_sha256"], engine, f"rebuild {name}")


if __name__ == "__main__":
    unittest.main()
