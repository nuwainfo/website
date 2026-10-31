"""Snapshot parity and output-safety tests (run after python build.py)."""
from __future__ import annotations
from pathlib import Path
import unittest,zipfile,io
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'site'

class SnapshotTests(unittest.TestCase):
    def test_critical_routes_exist(self):
        for rel in ['index.html','zh-hant/index.html','zh-hant/blog/index.html','static/css/main.css','static/css/MyStyle.css','_headers','robots.txt','_redirects']:
            self.assertTrue((OUT/rel).is_file(),rel)
    def test_original_homepage_html_unchanged(self):
        payload=b''.join(p.read_bytes() for p in sorted((ROOT/'.snapshot').glob('html-*.part')))
        with zipfile.ZipFile(io.BytesIO(payload)) as z: original=z.read('zh-hant/index.html')
        self.assertEqual(original,(OUT/'zh-hant/index.html').read_bytes())
        self.assertIn(b'Search Engine Optimization!',original)
    def test_no_fake_dynamic_pages(self):
        self.assertFalse((OUT/'shop').exists())
        self.assertFalse((OUT/'captcha').exists())
        self.assertIn('noindex',(OUT/'_headers').read_text())
    def test_archive_has_detail_pages(self):
        pages=list((OUT/'zh-hant/blog').rglob('index.html'))
        self.assertGreater(len(pages),70)

if __name__=='__main__':unittest.main()
