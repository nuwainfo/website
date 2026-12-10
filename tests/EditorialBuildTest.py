#!/usr/bin/env python
# -*- coding: utf-8 -*-
# $Id$
#
# Copyright (c) 2026 Nuwa Information Co., Ltd, All Rights Reserved.
#
# Licensed under the Proprietary License,
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at our web site.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# $Author$
# $Date$
# $Revision$

"""Build the original archive using the optional editorial renderer."""

from pathlib import Path
import subprocess
import sys
from unittest import TestCase


class EditorialBuildTest(TestCase):
    def testBuildImportedArticlesWithoutSummary(self):
        """Regression: imported articles without a summary crashed the editorial build."""
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, 'build.py', '--mode', 'editorial'],
            cwd=root, capture_output=True, text=True, timeout=180)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((root / 'site/blog/index.html').is_file(),
                        'The built archive listing must be available')
