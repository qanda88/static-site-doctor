"""Tests for site_doctor.py — run with: python3 -m unittest discover -s tests"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "site_doctor.py"
PAD = "<!-- padding -->" * 80  # push pages past the non-trivial size checks


def page(title, body="", extra_head=""):
    return (f'<!DOCTYPE html><html><head><meta name="viewport" '
            f'content="width=device-width, initial-scale=1">'
            f"<title>{title}</title>{extra_head}</head>"
            f"<body>{body}{PAD}</body></html>")


class SiteDoctorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = pathlib.Path(self.tmp.name) / "site"
        (self.site / "guide").mkdir(parents=True)
        (self.site / "index.html").write_text(
            page("Home", '<a href="/guide/">Guide</a>'), encoding="utf-8")
        (self.site / "guide" / "index.html").write_text(
            page("Guide", "<h1>Guide</h1>",
                 '<meta property="og:image" '
                 'content="https://example.com/guide/cover.png">'),
            encoding="utf-8")
        (self.site / "guide" / "cover.png").write_bytes(b"\x89PNG" + b"\0" * 2000)
        (self.site / "site-doctor.json").write_text(
            json.dumps({"base_url": "https://example.com"}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_doctor(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(self.site)],
            capture_output=True, text=True)

    def test_healthy_site_passes(self):
        result = self.run_doctor()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("All checks passed", result.stdout)

    def test_missing_cover_fails(self):
        (self.site / "guide" / "cover.png").unlink()
        result = self.run_doctor()
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL /guide/cover.png", result.stdout)

    def test_placeholder_fails(self):
        guide = self.site / "guide" / "index.html"
        guide.write_text(guide.read_text(encoding="utf-8") + "TODO",
                         encoding="utf-8")
        result = self.run_doctor()
        self.assertEqual(result.returncode, 1)
        self.assertIn("placeholder", result.stdout)

    def test_home_must_link_every_subdirectory(self):
        (self.site / "index.html").write_text(page("Home"), encoding="utf-8")
        result = self.run_doctor()
        self.assertEqual(result.returncode, 1)
        self.assertIn("home directory links to /guide/", result.stdout)

    def test_manifest_mismatch_fails(self):
        (self.site / "site-doctor.json").write_text(
            json.dumps({"base_url": "https://example.com",
                        "manifest": "manifest.json"}), encoding="utf-8")
        (self.site / "manifest.json").write_text(
            json.dumps([{"slug": "other"}]), encoding="utf-8")
        result = self.run_doctor()
        self.assertEqual(result.returncode, 1)
        self.assertIn("manifest entries match subdirectories 1:1",
                      result.stdout)


if __name__ == "__main__":
    unittest.main()
