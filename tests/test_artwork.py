from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate
import violet_data
from terminal import pixel_coords, ROOT


class ArtworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = violet_data.read_stats()
        cls.files = generate.build(cls.data)

    def test_every_panel_is_reproducible_and_referenced(self):
        self.assertEqual(self.files, generate.build(self.data))
        sources = set(re.findall(r'(?:src|srcset)="([^"]+)"', self.files[ROOT / "README.md"]))
        self.assertEqual(sources, {p.relative_to(ROOT).as_posix() for p in self.files if p.suffix == ".svg"})
        for path, content in self.files.items():
            if path.suffix == ".svg":
                self.assertLess(len(content.encode()), 260_000)
                self.assertNotIn("data:image", content)
                self.assertNotIn("<script", content)

    def test_motion_pairs_and_both_themes(self):
        for theme in ("dark", "light"):
            for size in ("", "-mobile"):
                for slug in ("hero", "about", "milestones", "stack", "stats", "languages", "activity", "closing"):
                    base = ROOT / "assets" / theme / (slug + size)
                    moving = self.files[base.with_suffix(".svg")]
                    still = self.files[base.with_name(base.name + "-static.svg")]
                    self.assertIn("<animate ", moving)
                    self.assertNotIn("<animate ", still)
                    self.assertEqual(generate.ANIMATION.sub("", moving), still)

    def test_calendar_uses_every_real_day_once(self):
        expected = [f"{day} · {count}" for day, count, _ in self.data["days"]]
        for theme in ("dark", "light"):
            for size in ("", "-mobile"):
                content = self.files[ROOT / "assets" / theme / f"activity{size}.svg"]
                svg = ElementTree.fromstring(content)
                self.assertEqual([t.text for t in svg.findall(".//{*}rect/{*}title")], expected)

    def test_hero_is_individual_squares_and_escapes_text(self):
        for name in ("DATHAN", "DEVADATHAN"):
            coords = list(pixel_coords(name))
            self.assertEqual(len(coords), len(set(coords)))
            self.assertEqual(max(y for _, y in coords), 6)
            self.assertEqual(max(x for x, _ in coords), len(name) * 6 - 2)
        special = dict(generate.PROFILE, name="A & B <test>")
        for mobile in (True, False):
            value = generate.hero(special, mobile, generate.THEMES["dark"])
            generate.validate_svg(value)
            self.assertIn("A &amp; B &lt;test&gt;", value)

    def test_rolls_back_when_second_file_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = (Path(folder) / name for name in ("first", "second"))
            first.write_bytes(b"old")
            original_replace = generate.os.replace

            def replace(source, dest):
                if dest == second:
                    raise OSError("interrupted write")
                original_replace(source, dest)

            with patch.object(generate.os, "replace", replace):
                with self.assertRaisesRegex(OSError, "interrupted"):
                    generate.write_outputs({first: "new", second: "new"}, check=False)
            self.assertEqual(first.read_bytes(), b"old")
            self.assertFalse(second.exists())

    def test_failed_api_request_cannot_write_any_files(self):
        with patch.object(violet_data, "fetch_stats", side_effect=RuntimeError("rate limit")), \
             patch.object(generate, "write_outputs") as write, \
             patch.object(sys, "argv", ["generate.py", "--refresh"]):
            with self.assertRaisesRegex(RuntimeError, "rate limit"):
                generate.main()
            write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
