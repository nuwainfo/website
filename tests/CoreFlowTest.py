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

"""Publish, revise and withdraw an article through the real static-site build."""

from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import urlopen
import shutil
import subprocess
import sys

import yaml

from nuwa_cms.testing import BrowserTestBase
from tests.Pages import BlogPage


class CoreFlowTest(BrowserTestBase):
    SLUG = 'cms-publish-flow-test'
    TITLE = 'CMS publishing acceptance article'
    BODY = 'Original publication body for the CMS acceptance flow.'
    ROUTE = f'/zh-hant/blog/{SLUG}/'
    pageLoadStrategy = 'eager'

    @classmethod
    def setUpClass(cls):
        workspace = TemporaryDirectory(prefix='nuwa-cms-flow-')
        cls.addClassCleanup(workspace.cleanup)
        cls.root = Path(workspace.name) / 'website'
        source = Path(__file__).resolve().parents[1]
        shutil.copytree(source, cls.root, ignore=shutil.ignore_patterns(
            '.git', 'site', 'static', '__pycache__', '.venv', 'test-reports'))
        cls.siteDirectory = cls.root / 'site'

        cls._writeArticle(cls.TITLE, cls.BODY)
        cls._build()
        super().setUpClass()

    def testPublishReviseWithdrawArticle(self):
        """A reader opens a new article, reads its revision, then no longer finds a draft."""
        page = BlogPage(self.browser, self.wait, self.baseURL)
        page.openList()
        page.openPost(self.TITLE)
        self.assertEqual(urlparse(self.browser.current_url).path, self.ROUTE,
                         'The listing must link to the permanent article route')
        self.assertIn(self.BODY, page.articleText, 'The original article body must be visible')

        revisedTitle = 'CMS revised acceptance article'
        revisedBody = 'Revised publication body for the CMS acceptance flow.'
        self._writeArticle(revisedTitle, revisedBody)
        self._build()

        page.openList()
        page.openPost(revisedTitle)
        self.assertEqual(urlparse(self.browser.current_url).path, self.ROUTE,
                         'A title revision must preserve the article route')
        self.assertIn(revisedBody, page.articleText, 'The revised body must be visible')
        self.assertNotIn(self.BODY, page.articleText, 'The old article body must be replaced')

        self._writeArticle(revisedTitle, revisedBody, draft=True)
        self._build()

        page.openList()
        self.assertFalse(page.containsPost(revisedTitle), 'Drafts must not appear in the listing')
        with self.assertRaises(HTTPError) as error:
            urlopen(self.baseURL + self.ROUTE, timeout=10)
        self.assertEqual(error.exception.code, 404, 'The withdrawn draft route must be removed')

    @classmethod
    def _writeArticle(cls, title, body, *, draft=False):
        directory = cls.root / 'content/zh-hant/blog/posts'
        directory.mkdir(parents=True, exist_ok=True)
        metadata = {
            'title': title, 'slug': cls.SLUG, 'date': '2026-12-10',
            'author': 'Nuwa test author', 'description': 'CMS publication acceptance fixture',
            'categories': ['AI'], 'tags': ['CMS'], 'status': 'published', 'draft': draft,
            'featured_image': '/static/blog-covers/3247535d449f53ad.webp'
        }
        path = directory / f'2026-12-10-{cls.SLUG}.md'
        path.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True) +
                        '---\n\n' + body + '\n', encoding='utf-8')

    @classmethod
    def _build(cls):
        subprocess.run([sys.executable, 'build.py'], cwd=cls.root, check=True)
