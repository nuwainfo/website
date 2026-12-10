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

"""Follow the optional editorial archive's actual pagination links."""

from pathlib import Path
from urllib.parse import urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from nuwa_cms.testing import BrowserTestBase


class ArchivePage:
    CARDS = (By.CSS_SELECTOR, '.nuwa-post-list article h3 a')
    NEXT = (By.CSS_SELECTOR, '.nuwa-post-list + p a')

    def __init__(self, browser, wait):
        self.browser = browser
        self.wait = wait

    @property
    def articleURLs(self):
        links = self.wait.until(EC.presence_of_all_elements_located(self.CARDS))
        return [link.get_attribute('href') for link in links]

    @property
    def hasNext(self):
        return bool(self.browser.find_elements(*self.NEXT))

    def openNext(self):
        link = self.wait.until(EC.element_to_be_clickable(self.NEXT))
        link.click()
        self.wait.until(EC.staleness_of(link))


class EditorialPaginationTest(BrowserTestBase):
    siteDirectory = Path(__file__).resolve().parents[1] / 'site'
    pageLoadStrategy = 'eager'

    def testBrowseArchiveToFinalPage(self):
        """A reader can follow each archive page without repeated articles."""
        self.browser.get(self.baseURL + '/blog/')
        page = ArchivePage(self.browser, self.wait)
        seen = set()
        pageNumber = 1

        while True:
            urls = page.articleURLs
            self.assertTrue(urls, 'Each archive page must contain articles')
            self.assertEqual(len(urls), len(set(urls)), 'An article must appear only once on a page')
            self.assertFalse(seen.intersection(urls), 'Articles must not repeat across pages')
            seen.update(urls)

            if not page.hasNext:
                break

            self.assertEqual(len(urls), 12, 'Every non-final archive page contains twelve articles')
            pageNumber += 1
            page.openNext()
            self.assertEqual(urlparse(self.browser.current_url).path, f'/blog/page/{pageNumber}/',
                             'Next must open the following archive page')

        expectedCount = len(list((self.siteDirectory.parent / 'content/zh-hant/blog/archive').glob('*.md')))
        self.assertGreater(pageNumber, 1, 'The archived site should span multiple pages')
        self.assertGreaterEqual(len(seen), expectedCount, 'Every archived article must be reachable')
