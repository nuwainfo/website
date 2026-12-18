"""Exercise the generated edge router against the real generated static pages."""

from pathlib import Path
import subprocess
from unittest import TestCase


class LegacyNavigationTest(TestCase):
    def testReaderCanNavigateOriginalURLs(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(['node', '--test', 'tests/LegacyNavigation.mjs'],
                                cwd=root, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
