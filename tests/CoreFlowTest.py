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
from urllib.parse import quote_plus, urlparse
from urllib.request import urlopen
from xml.etree import ElementTree
import subprocess
import sys

import yaml

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from nuwa_cms.testing import BrowserTestBase
from tests.Pages import BlogPage
from tests.PublishingFixture import PublishingFixture


class CoreFlowTest(BrowserTestBase):
    SLUG = 'cms-publish-flow-test'
    TITLE = 'CMS publishing acceptance article'
    BODY = 'Original publication body for the CMS acceptance flow.'
    ROUTE = f'/zh-hant/blog/{SLUG}/'
    REVIEW_SLUG = 'cms-review-flow-test'
    TRANSLATIONS = {'en': 'English', 'zh-hans': '简体中文'}
    PREVIEW_URL = 'https://website-1w3.pages.dev'
    pageLoadStrategy = 'eager'

    @classmethod
    def setUpClass(cls):
        workspace = TemporaryDirectory(prefix='nuwa-cms-flow-')
        cls.addClassCleanup(workspace.cleanup)
        cls.root = Path(workspace.name) / 'website'
        source = Path(__file__).resolve().parents[1]
        PublishingFixture(source, cls.root).prepare()
        cls.siteDirectory = cls.root / 'site'
        PublishingFixture.writeCover(cls.root)

        about = cls.root / 'content/zh-hant/pages/about.md'
        about.write_text('---\ntitle: Updated company profile\n---\n\nA revised company page.\n\n'
                         '[Theme stylesheet](../../static/css/main.css)\n\n'
                         '[Legacy checkout](/zh-hant/shop/)\n', encoding='utf-8')

        cls._writeTranslations(cls.TITLE, cls.BODY)
        cls._writeArticle('Review pending article', 'Pending editorial review.',
                          slug=cls.REVIEW_SLUG, status='review', featured=True)
        cls._build()
        super().setUpClass()

    def testPublishReviseWithdrawArticle(self):
        """A reader opens a new article, reads its revision, then no longer finds a draft."""
        page = BlogPage(self.browser, self.wait, self.baseURL)
        page.openList()
        self.assertLess(page.postPosition('Review pending article'), page.postPosition(self.TITLE),
                        'A featured review article must precede an ordinary article')
        self._assertDiscovery(self.TITLE)

        firstFeed = self._readFeed(page)
        articleURL = self.PREVIEW_URL + self.ROUTE
        reviewURL = self.PREVIEW_URL + f'/zh-hant/blog/{self.REVIEW_SLUG}/'

        self.assertNotIn(reviewURL, firstFeed, 'Review articles must not appear in RSS')
        self.assertEqual(firstFeed.get(articleURL), self.TITLE,
                         'The feed must advertise the published article title')

        page.openPost(self.TITLE)
        self.assertEqual(urlparse(self.browser.current_url).path, self.ROUTE,
                         'The listing must link to the permanent article route')
        self.assertIn(self.BODY, page.articleText, 'The original article body must be visible')
        self._assertReadableArticle()
        cover = self.browser.find_element(By.CSS_SELECTOR, 'article.entry .post-details-content img')
        self.assertTrue(self.browser.execute_script('return arguments[0].complete && arguments[0].naturalWidth > 0',
                                                    cover), 'The uploaded cover must load for readers')

        self._assertTranslations(self.TITLE, self.BODY)
        self._assertMobileArticle()

        page.openList()
        page.openPost(self.TITLE)
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-locale-menu]'))).click()
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-locale-link="en"]'))).click()
        self.wait.until(EC.url_contains('/en/blog/' + self.SLUG + '/'))
        self.assertIn(self.BODY, page.articleText)

        revisedTitle = 'CMS revised acceptance article'
        revisedBody = 'Revised publication body for the CMS acceptance flow.'
        self._writeTranslations(revisedTitle, revisedBody)
        self._build()

        page.openList()
        self._assertDiscovery(revisedTitle)

        revisedFeed = self._readFeed(page)
        self.assertEqual(revisedFeed, firstFeed | {articleURL: revisedTitle},
                         'A feed revision must preserve its GUID and update the title')

        page.openPost(revisedTitle)
        self.assertEqual(urlparse(self.browser.current_url).path, self.ROUTE,
                         'A title revision must preserve the article route')
        self.assertIn(revisedBody, page.articleText, 'The revised body must be visible')
        self.assertNotIn(self.BODY, page.articleText, 'The old article body must be replaced')

        self._assertTranslations(revisedTitle, revisedBody)

        # An editor's invalid source must not erase the last successfully built page.
        broken = self.root / 'content/zh-hant/blog/posts/000-invalid.md'
        broken.write_text('No frontmatter', encoding='utf-8')
        try:
            result = subprocess.run([sys.executable, 'build.py'], cwd=self.root,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, 'Invalid source must fail the build')
            self.assertIn('frontmatter', result.stderr, 'Failure must identify the invalid source')
            previous = self.siteDirectory / self.ROUTE.lstrip('/') / 'index.html'
            self.assertTrue(previous.is_file(), 'The last good article must remain available')
            self.assertIn(revisedBody, previous.read_text(encoding='utf-8'),
                          'The last good article must retain its contents')
        finally:
            broken.unlink()

        # A damaged baseline must not replace the reader's last complete site.
        archive = next(iter(sorted((self.root / '.snapshot').glob('html-*.part'))))
        originalSize = archive.stat().st_size
        with archive.open('ab') as stream:
            stream.write(b'corrupted snapshot source')

        try:
            result = subprocess.run([sys.executable, 'build.py'], cwd=self.root,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, 'Corrupted snapshot sources must fail rendering')
            self.assertIn('Corrupted html snapshot', result.stderr, 'Failure must report the corrupted source')

            page.openList()
            page.openPost(revisedTitle)
            self.assertIn(revisedBody, page.articleText, 'A render failure must retain the last good article')

            page.openList()
            self.assertEqual(self._readFeed(page), revisedFeed, 'A render failure must retain the last good feed')
        finally:
            with archive.open('r+b') as stream:
                stream.truncate(originalSize)

        self._writeTranslations(revisedTitle, revisedBody, draft=True)
        self._build()

        page.openList()
        self.assertFalse(page.containsPost(revisedTitle), 'Drafts must not appear in the listing')
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, '.w-latest-news a[href*="cms-publish-flow-test"]'))

        firstFeed.pop(articleURL)
        self.assertEqual(self._readFeed(page), firstFeed, 'The withdrawn draft must disappear from RSS')

        for locale in ('zh-hant', *self.TRANSLATIONS):
            route = f'/{locale}/blog/{self.SLUG}/'
            localized = BlogPage(self.browser, self.wait, self.baseURL, locale)
            localized.openList()
            self.assertNotIn(self.PREVIEW_URL + route, self._readFeed(localized))

            with self.assertRaises(HTTPError) as error:
                urlopen(self.baseURL + route, timeout=10)
            self.assertEqual(error.exception.code, 404, 'The withdrawn draft route must be removed')

    def testReaderSeesEditedLegacyContentInAllLocales(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            self.browser.get(self.baseURL + f'/{locale}/about_us/')
            heading = self.wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, '.crumina-stunning-header h1.page-title')))
            self.assertEqual('Updated company profile', heading.text)
            self.assertIn('A revised company page.', self.browser.find_element(By.TAG_NAME, 'body').text)

            link = self.browser.find_element(By.LINK_TEXT, 'Theme stylesheet')
            self.assertEqual('/static/css/main.css', link.get_dom_attribute('href'))
            self.assertFalse(self.browser.find_elements(By.LINK_TEXT, 'Legacy checkout'),
                             'Edited Markdown must not restore links to retired commerce')

    def _assertMobileArticle(self):
        self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
            'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True})

        try:
            self.browser.get(self.baseURL + self.ROUTE)
            self.assertIn(self.BODY, BlogPage(self.browser, self.wait, self.baseURL).articleText)

            cover = self.wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, 'article.entry .post-details-content img')))
            self.wait.until(lambda browser: browser.execute_script(
                'return arguments[0].complete && arguments[0].naturalWidth > 0', cover))
            self.assertLessEqual(cover.size['width'], 390, 'The uploaded cover must fit on mobile')
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def _assertReadableArticle(self):
        info = self.browser.find_elements(By.CSS_SELECTOR, 'article.entry .article-info > li')
        self.assertEqual(4, len(info), 'Readers must see all article metadata')
        for item in info:
            self.assertLess(item.size['height'], 60, 'Each metadata field must remain on one line')

        links = self.browser.find_elements(By.CSS_SELECTOR, 'article.entry .article-info a')
        self.assertTrue(links, 'Readers must be able to follow article metadata')
        for link in links:
            self.assertIn(link.value_of_css_property('display'), ('inline', 'inline-block'))

        category = self.browser.find_element(By.CSS_SELECTOR, 'article.entry .article-info .postCategory')
        tag = self.browser.find_element(By.CSS_SELECTOR, 'article.entry .article-info .postTag')
        self.assertNotEqual(category.value_of_css_property('background-color'), 'rgba(0, 0, 0, 0)')
        self.assertNotEqual(tag.value_of_css_property('background-color'), 'rgba(0, 0, 0, 0)')

        paragraphs = self.browser.find_elements(By.CSS_SELECTOR, 'article.entry .nuwa-article-body > p')
        self.assertGreaterEqual(len(paragraphs), 2)
        fontSize = float(paragraphs[0].value_of_css_property('font-size').removesuffix('px'))
        marginBottom = float(paragraphs[0].value_of_css_property('margin-bottom').removesuffix('px'))
        self.assertGreaterEqual(marginBottom, fontSize * 2,
                                'Paragraphs must have an extra blank line of visual separation')

    def _assertDiscovery(self, title):
        cards = self.browser.find_elements(By.CSS_SELECTOR, '.posts-wrapper article.entry')
        self.assertEqual(5, len(cards), 'A published article must shift the five-article page boundary')

        latest = self.wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, '.w-latest-news a[href*="cms-publish-flow-test"]')))
        self.assertEqual(title, latest.text)

        for group in ('category/AI/', 'tag/CMS/', 'author/Nuwa%20test%20author/'):
            self.browser.get(self.baseURL + '/zh-hant/blog/' + group)
            link = self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, title)))
            link.click()
            self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
            self.assertEqual(self.ROUTE, urlparse(self.browser.current_url).path)

        self.browser.get(self.baseURL + '/zh-hant/blog/category/AI/')
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-locale-menu]'))).click()
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-locale-link="en"]'))).click()
        self.wait.until(EC.url_contains('/en/blog/category/AI/'))

        self.browser.get(self.baseURL + '/zh-hant/blog/search/?q=' + quote_plus(title))
        self.assertEqual(1, len(self.browser.find_elements(By.CSS_SELECTOR, 'script[src="/static/js/locale-switcher.js"]')),
                         'The search page must load the locale switcher script once')

        with urlopen(self.baseURL + '/zh-hant/blog/search/index.json', timeout=10) as response:
            searchPayload = response.read().decode('utf-8')
        self.assertNotIn('Share on Facebook', searchPayload,
                         'Search excerpts must exclude injected social share links')

        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, title))).click()
        self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
        self.assertEqual(self.ROUTE, urlparse(self.browser.current_url).path)

        BlogPage(self.browser, self.wait, self.baseURL).openList()

    def _assertTranslations(self, title, body):
        for locale, label in self.TRANSLATIONS.items():
            translatedTitle = f'{title} — {label}'
            translatedBody = f'{body} — {label}'
            page = BlogPage(self.browser, self.wait, self.baseURL, locale)
            page.openList()
            self.assertEqual(5, len(self.browser.find_elements(
                By.CSS_SELECTOR, '.posts-wrapper article.entry')))

            route = f'/{locale}/blog/{self.SLUG}/'
            feed = self._readFeed(page)
            self.assertEqual(translatedTitle, feed[self.PREVIEW_URL + route])

            searchForms = self.browser.find_elements(By.CSS_SELECTOR, f'form[action="/{locale}/blog/search/"]')
            self.assertTrue(searchForms, f'Search form on /{locale}/blog/ must submit to /{locale}/blog/search/')
            feedLinks = self.browser.find_elements(By.CSS_SELECTOR, f'a[href="/{locale}/feed.xml"]')
            self.assertTrue(feedLinks, f'RSS link on /{locale}/blog/ must point to /{locale}/feed.xml')

            page.openPost(translatedTitle)
            self.assertEqual(route, urlparse(self.browser.current_url).path)
            self.assertIn(translatedBody, page.articleText)
            self.assertTrue(self.browser.find_elements(By.CSS_SELECTOR, f'.w-latest-news a[href="{route}"]'),
                            'Cached sidebar must advertise the current article on detail pages')

    def _readFeed(self, page):
        feedURL = page.feedURL
        self.assertEqual(feedURL, self.PREVIEW_URL + f'/{page.locale}/feed.xml',
                         'Feed discovery must stay on the preview domain')

        with urlopen(self.baseURL + urlparse(feedURL).path, timeout=10) as response:
            self.assertEqual(response.status, 200, 'The reader must be able to retrieve the feed')
            channel = ElementTree.parse(response).find('channel')

        return {item.findtext('guid'): item.findtext('title') for item in channel.findall('item')}

    @classmethod
    def _writeTranslations(cls, title, body, *, draft=False):
        cls._writeArticle(title, body, draft=draft)
        for locale, label in cls.TRANSLATIONS.items():
            cls._writeArticle(f'{title} — {label}', f'{body} — {label}', draft=draft, locale=locale)

    @classmethod
    def _writeArticle(cls, title, body, *, draft=False, slug=None, status='published',
                      featured=False, locale='zh-hant'):
        slug = slug or cls.SLUG
        directory = cls.root / 'content' / locale / 'blog/posts'
        directory.mkdir(parents=True, exist_ok=True)

        metadata = {
            'title': title, 'slug': slug, 'date': '2026-12-10',
            'author': 'Nuwa test author', 'description': 'CMS publication acceptance fixture',
            'categories': ['AI'], 'tags': ['CMS'], 'status': status, 'draft': draft,
            'featured': featured,
            'featured_image': '/assets/publishing-test.png'
        }

        path = directory / f'2026-12-10-{slug}.md'
        path.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True) +
                        '---\n\n' + body + '\n\nAnother paragraph for the reader.\n', encoding='utf-8')

    @classmethod
    def _build(cls):
        subprocess.run([sys.executable, 'build.py'], cwd=cls.root, check=True)
