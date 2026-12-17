"""Verify the legacy shell and local assets; tests run after python build.py."""
from __future__ import annotations
from pathlib import Path
import unittest
import zipfile
import io
import re
import json
import hashlib

from bs4 import BeautifulSoup
from markdown_overlay import MarkdownOverlay
from nuwa_cms import MarkdownDocument
from urllib.parse import urlsplit, unquote
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'site'

class SnapshotTest(unittest.TestCase):
    def testCriticalRoutesExist(self):
        for rel in ['index.html','zh-hant/index.html','zh-hant/about_us/index.html','zh-hant/service/index.html','zh-hant/blog/index.html','static/css/main.css','static/css/MyStyle.css','_headers','robots.txt','_redirects']:
            self.assertTrue((OUT/rel).is_file(),rel)

    @staticmethod
    def _corporateContent(html):
        document = BeautifulSoup(html, 'html.parser')
        for node in document.select('form, .login-block, .navigation-shop-cart-wrapper, .w-login'):
            node.decompose()

        for node in document.select('a[href="/zh-hant/feed.xml"]'):
            node.decompose()

        return [section.get_text(' ', strip=True)
                for section in document.select('section.large-padding, section.large-padding-top')]

    def testOriginalHomepageCopyAndDom(self):
        payload=b''.join(p.read_bytes() for p in sorted((ROOT/'.snapshot').glob('html-*.part')))
        with zipfile.ZipFile(io.BytesIO(payload)) as z:original=z.read('zh-hant/index.html').decode('utf-8')
        built=(OUT/'zh-hant/index.html').read_text()

        # Only the root-relative asset URL repair is allowed in the baseline.
        norm=original
        for base in ('static','media'):
            norm=re.sub(r'(["\'])(?:\.\./)+'+base+r'/',r'\1/'+base+'/',norm)
        norm=re.sub(r'(["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/',r'\1/\2/',norm)
        self.assertEqual(self._corporateContent(norm), self._corporateContent(built),
                         'The original homepage content and plans must remain')
        self.assertIn('Search Engine Optimization!', built, 'Original homepage copy must remain visible')

    def testAssetsHaveAbsoluteUrls(self):
        html=(OUT/'zh-hant/index.html').read_text()
        for asset in ['css/vendors/Bootstrap/bootstrap.min.css','css/plugins/navigation.min.css','css/main.css','css/theme-font.min.css','css/MyStyle.css']:
            self.assertIn('href="/static/'+asset+'"', html, f'Asset must have an absolute URL: {asset}')
            self.assertGreater((OUT/'static'/asset).stat().st_size, 100, f'Asset must not be empty: {asset}')

    def testCMSShimDoesNotRewriteWorkingCSSAfterLoad(self):
        """CSS must not flash away when the legacy CMS DOM-ready code executes."""
        script=(OUT/'static/js/FixTemplate.js').read_text(encoding='utf-8')
        self.assertIn('FixCMS:cmsboilerplatetagstart=', script, 'Required legacy CMS placeholder must remain')
        self.assertNotIn("var allLink = $j('link, script').each", script, 'The obsolete link rewrite must be removed')
        self.assertNotIn("tag.attr('href', newHref)", script, 'The shim must not replace stylesheet URLs')
        self.assertNotIn("CMS_STATIC + href", script, 'The shim must not prepend the obsolete static prefix')

        soup=BeautifulSoup((OUT/'zh-hant/index.html').read_text(encoding='utf-8'),'html.parser')
        css=soup.select('link[rel="stylesheet"][href^="/static/"]')
        self.assertGreaterEqual(len(css), 5, 'The original theme stylesheets must remain linked')
        for tag in css:
            self.assertTrue((OUT/tag['href'].lstrip('/')).is_file(),tag['href'])

    def testMissingAssetRequestsCannotBeServedAsHtmlSpaFallback(self):
        self.assertTrue((OUT/'404.html').is_file(), 'A missing route must have a dedicated error page')
        body=(OUT/'404.html').read_text(encoding='utf-8')
        self.assertIn('404', body, 'The error page must identify a missing route')
        self.assertIn('noindex', body, 'The error page must not be indexed')

    def testNoFakeDynamicPages(self):
        for prefix in ('', 'zh', 'zh-hant', 'zh-hans', 'en'):
            self.assertFalse((OUT / prefix / 'shop').exists(), 'Retired shop must be absent')
        self.assertFalse((OUT/'captcha').exists(), 'The preview must not expose a fake captcha')
        self.assertIn('noindex', (OUT/'_headers').read_text(), 'Preview hosting must prohibit indexing')

    def testBlogHasNoLegacyCommentsLikesOrPublicViews(self):
        """None of the captured posts should expose nonfunctional counters/forms."""
        pages=list(OUT.rglob('blog/**/*.html'))
        self.assertGreater(len(pages), 70, 'The historical blog archive must remain available')
        checked=0
        for path in pages:
            soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
            self.assertFalse(
                soup.select('.comments, .comment-respond, .leave-reply, '
                    '.post-additional-info, form.leave-comment-form, '
                    'form[action*="/comments/add"]'),
                str(path),
            )
            for li in soup.select('.article-info li'):
                self.assertFalse(
                    re.fullmatch(
                        r'\s*(?:瀏覽|浏览|觀看|观看|留言|評論|评论|'
                        r'按讚|点赞|瀏覽數|浏览量|views?|likes?|comments?)'
                        r'\s*[:：]?\s*\d*\s*',
                        li.get_text(' ',strip=True), re.I,
                    ),
                    str(path),
                )
            checked+=1

        self.assertGreater(checked, 70, 'The audit must inspect the historical blog archive')

        # The article's useful metadata is not removed.
        index=BeautifulSoup((OUT/'zh-hant/blog/index.html').read_text(encoding='utf-8'),'html.parser')
        info=index.select_one('.article-info')
        self.assertIsNotNone(info, 'The article listing must retain its metadata')
        self.assertIn('作者', info.get_text(' ', strip=True), 'The article listing must show the author')
        self.assertIn('日期', info.get_text(' ', strip=True), 'The article listing must show the date')

    def testCompanyPagesEqualOriginalHTTrackWhenUnedited(self):
        """Captured About/Services must not be replaced with invented or historical copy."""
        hashes=json.loads((ROOT/'data/markdown-baseline.json').read_text(encoding='utf-8'))
        packed=b''.join(p.read_bytes() for p in sorted((ROOT/'.snapshot').glob('html-*.part')))
        with zipfile.ZipFile(io.BytesIO(packed)) as original:
            for name,route in (('about','about_us'),('services','service')):
                md=ROOT/'content'/'zh-hant'/'pages'/f'{name}.md'
                key=md.relative_to(ROOT).as_posix()
                # A later *intentional* change in Markdown is allowed after migration acceptance.
                if hashlib.sha256(md.read_bytes()).hexdigest()!=hashes[key]:
                    continue
                html=original.read(f'zh-hant/{route}/index.html').decode('utf-8')
                for folder in ('static','media'):
                    html=re.sub(r'(["\'])(?:\.\./)+'+folder+r'/',r'\1/'+folder+'/',html)
                html=re.sub(
                    r'(["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/',
                    r'\1/\2/',html)
                built=(OUT/'zh-hant'/route/'index.html').read_text(encoding='utf-8')
                self.assertEqual(self._corporateContent(html), self._corporateContent(built),
                                 f'HTTrack {route} content was replaced')

    @staticmethod
    def _historicalBody(document):
        body = document.select_one('article.entry .post-details-content')
        if body is None:
            raise AssertionError('Original article body missing')

        for node in body.select('.comments, .comment-respond, .leave-reply, .post-additional-info, '
                                'form.leave-comment-form, form[action*="/comments/add"], .socials, script, style'):
            node.decompose()

        for item in body.select('.article-info li'):
            if re.fullmatch(r'\s*(?:瀏覽|浏览|觀看|观看|留言|評論|评论|按讚|点赞|'
                            r'瀏覽數|浏览量|views?|likes?|comments?)\s*[:：]?\s*\d*\s*',
                            item.get_text(' ', strip=True), re.I):
                item.decompose()

        return ' '.join(body.get_text(' ', strip=True).split())

    def testReaderCanReadEveryHistoricalArticle(self):
        sources = [MarkdownDocument.read(path) for path in
                   sorted((ROOT / 'content/zh-hant/blog/archive').glob('*.md'))]
        self.assertEqual(101, len(sources))
        hashes = json.loads((ROOT / 'data/markdown-baseline.json').read_text(encoding='utf-8'))
        payload = b''.join(path.read_bytes() for path in sorted((ROOT / '.snapshot').glob('html-*.part')))

        with zipfile.ZipFile(io.BytesIO(payload)) as original:
            for source in sources:
                route = 'blog/' + source.metadata['slug'] + '/index.html'
                baseline = hashes[source.path.relative_to(ROOT).as_posix()]
                unchanged = hashlib.sha256(source.path.read_bytes()).hexdigest() == baseline
                expected = self._historicalBody(BeautifulSoup(
                    original.read('zh-hant/' + route).decode('utf-8'), 'html.parser'))
                for locale in ('zh-hant', 'en', 'zh-hans'):
                    with self.subTest(locale=locale, route=route):
                        page = OUT / locale / route
                        document = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
                        if unchanged:
                            self.assertEqual(expected, self._historicalBody(document))

                        for image in document.select('article.entry .post-details-content img[src]'):
                            src = image['src']
                            self.assertNotEqual('#', src)
                            parsed = urlsplit(src)
                            if not parsed.netloc and parsed.path.startswith('/'):
                                self.assertTrue((OUT / unquote(parsed.path).lstrip('/')).is_file(), src)

    def testArchiveHasDetailPages(self):
        pages=list((OUT/'zh-hant/blog').rglob('index.html'))
        self.assertGreater(len(pages), 70, 'The historical blog archive must remain available')

    def testNewBlogCardNeverInheritsOldArticleMetrics(self):
        template=BeautifulSoup((OUT/'zh-hant/blog/index.html').read_text(),'html.parser')
        data={'title':'測試新文章','slug':'a-new-post','date':'2026-10-31','author':'作者甲',
              'categories':['AI'],'tags':['MCP'],
              'featured_image':'/static/blog-covers/3247535d449f53ad.webp'}
        card=MarkdownOverlay(ROOT, OUT).newArticleCard(template,data,'/zh-hant/blog/a-new-post/')
        content=card.get_text(' ',strip=True)
        for fragment in ('測試新文章','作者甲','2026-10-31','AI','MCP'):
            self.assertIn(fragment, content, f'The new article card must include {fragment}')

        self.assertNotIn('瀏覽：', content, 'The new article must not inherit view counts')
        self.assertNotIn('按讚：', content, 'The new article must not inherit like counts')
        self.assertNotIn('How', content, 'The new article must not inherit the old title')

        self.assertEqual(card.select_one('h2.post-title a')['href'], '/zh-hant/blog/a-new-post/',
                         'The new card must link to the new article')

    def testEditorialBaselineAndSources(self):
        hashes=json.loads((ROOT/'data/markdown-baseline.json').read_text())
        self.assertEqual(len(hashes), 103, 'The reference capture must retain all baseline fingerprints')

        self.assertTrue((ROOT/'content/zh-hant/pages/about.md').is_file(), 'About source must exist')
        self.assertTrue((ROOT/'content/zh-hant/pages/services.md').is_file(), 'Services source must exist')

if __name__=='__main__':unittest.main()
