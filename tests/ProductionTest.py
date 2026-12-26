"""An approved production build advertises public routes and keeps previews isolated."""

from pathlib import Path
import hashlib
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from nuwa_cms import SiteBuilder, Sitemap

from CorporateRenderer import CorporateRenderer
from PublicAnalytics import PublicAnalytics
from SiteConfig import NuwaSiteConfig
from tests.PublishingFixture import PublishingFixture


class ProductionTest(TestCase):
    def testProductionBuildProvidesCanonicalDiscovery(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix='nuwa-production-') as directory:
            fixture = Path(directory) / 'fixture'
            PublishingFixture(root, fixture).prepare()
            site = Path(directory) / 'site'
            renderer = CorporateRenderer(fixture, production=True)
            SiteBuilder(site, renderer).build()

            home = BeautifulSoup((site / 'zh-hant/index.html').read_text(encoding='utf-8'),
                                 'html.parser')
            self.assertEqual('https://www.nuwainfo.com/zh-hant/',
                             home.select_one('link[rel="canonical"]')['href'])
            stylesheet = site / 'static/css/MyStyle.css'
            version = hashlib.sha256(stylesheet.read_bytes()).hexdigest()[:12]
            self.assertTrue(home.select_one(f'link[href="/static/css/MyStyle.css?v={version}"]'),
                            'Readers must receive the current stylesheet after a deployment')

            homepageStylesheet = site / 'static/css/ai-homepage.css'
            homepageVersion = hashlib.sha256(homepageStylesheet.read_bytes()).hexdigest()[:12]
            switcher = site / 'static/js/locale-switcher.js'
            switcherVersion = hashlib.sha256(switcher.read_bytes()).hexdigest()[:12]
            for locale in ('zh-hant', 'en', 'zh-hans'):
                page = BeautifulSoup((site / locale / 'index.html').read_text(encoding='utf-8'), 'html.parser')
                self.assertTrue(page.select_one(f'link[href="/static/css/ai-homepage.css?v={homepageVersion}"]'),
                                f'{locale} returning readers must receive the current homepage stylesheet')
                script = page.select_one(f'script[src="/static/js/locale-switcher.js?v={switcherVersion}"]')
                self.assertIsNotNone(script, 'Returning readers must receive the current language switcher')
                self.assertEqual('nuwa-language', script['data-language-cookie'])

                meta = {tag['property']: tag['content'] for tag in page.select('meta[property^="og:"]')}
                self.assertEqual(page.title.text, meta['og:title'])
                self.assertEqual(page.select_one('meta[name="description"]')['content'], meta['og:description'])
                self.assertEqual(page.select_one('link[rel="canonical"]')['href'], meta['og:url'])
                self.assertEqual('website', meta['og:type'])

                download = page.select_one('#contact a[download]')
                self.assertEqual('https://www.nuwainfo.com' + download['href'], meta['og:image'])
                brochure = site / download['href'].lstrip('/')
                self.assertEqual((root / 'content/assets' / brochure.name).read_bytes(), brochure.read_bytes())
                self.assertNotIn('rtl.min.css', str(page.head))

            analytics = PublicAnalytics.read(fixture, NuwaSiteConfig(fixture))
            for locale in ('zh-hant', 'en', 'zh-hans'):
                for route in ('index.html', 'service/implementation-case/index.html', 'blog/index.html',
                              'blog/search/index.html'):
                    document = BeautifulSoup((site / locale / route).read_text(encoding='utf-8'),
                                             'html.parser')
                    scripts = document.head.select(f'script[src="{analytics.LOADER}"]')
                    self.assertEqual(1, len(scripts), f'{locale}/{route}')
                    self.assertEqual(analytics.domain, scripts[0]['data-domain'])
                    self.assertEqual(analytics.websiteID, scripts[0]['data-website-id'])
                    self.assertEqual(analytics.endpoint, scripts[0]['data-endpoint'])

            self.assertTrue((site / analytics.LOADER.lstrip('/')).is_file())

            search = BeautifulSoup((site / 'zh-hant/blog/search/index.html').read_text(encoding='utf-8'),
                                   'html.parser')
            self.assertIn('noindex', search.select_one('meta[name="robots"]')['content'])

            sitemap = ElementTree.parse(site / 'sitemap.xml')
            locations = {entry.text for entry in sitemap.findall(f'.//{{{Sitemap.NAMESPACE}}}loc')}
            self.assertIn('https://www.nuwainfo.com/zh-hant/', locations)
            self.assertIn('https://www.nuwainfo.com/zh-hant/blog/', locations)
            self.assertNotIn('https://www.nuwainfo.com/zh-hant/blog/search/', locations)
            self.assertNotIn('https://www.nuwainfo.com/zh-hant/14_blog/', locations)
            corporate = ('', 'about_us/', 'service/', 'service/ai-work-applications/',
                         'service/it-infrastructure/', 'service/enterprise-ai-assistant/',
                         'service/ai-team-automation/', 'service/implementation-case/')
            editions = {'zh-hant': 'zh-Hant', 'en': 'en', 'zh-hans': 'zh-Hans'}
            for route in corporate:
                expected = {language: f'https://www.nuwainfo.com/{locale}/{route}'
                            for locale, language in editions.items()}
                expected['x-default'] = expected['zh-Hant']
                for locale, language in editions.items():
                    page = (site / locale / route / 'index.html').read_text(encoding='utf-8')
                    edition = BeautifulSoup(page, 'html.parser')
                    canonical = edition.select_one('link[rel="canonical"]')['href']
                    alternates = {link['hreflang']: link['href']
                                  for link in edition.select('link[rel="alternate"][hreflang]')}

                    self.assertEqual(language, edition.html['lang'])
                    self.assertEqual(expected[language], canonical)
                    self.assertEqual(expected, alternates)
                    self.assertIsNone(edition.select_one('meta[name="robots"]'))
                    self.assertIn(canonical, locations)

                    dialogs = edition.select('dialog#consultation-dialog')
                    self.assertEqual(1, len(dialogs))
                    self.assertFalse(dialogs[0].has_attr('open'))
                    self.assertTrue(edition.select('a[href="#contact"][aria-haspopup="dialog"]'))
                    self.assertFalse(edition.select('a[href$="/#contact"]'))

            fallback = BeautifulSoup((site / 'en/blog/fixture-article-1/index.html').read_text(encoding='utf-8'),
                                     'html.parser')
            self.assertEqual('https://www.nuwainfo.com/zh-hant/blog/fixture-article-1/',
                             fallback.select_one('link[rel="canonical"]')['href'])
            self.assertEqual('noindex, follow', fallback.select_one('meta[name="robots"]')['content'])
            self.assertEqual('/en/blog/', BeautifulSoup(
                (site / 'zh-hant/blog/fixture-article-1/index.html').read_text(encoding='utf-8'),
                'html.parser').select_one('a[data-locale-link="en"]')['href'])
            self.assertNotIn('https://www.nuwainfo.com/en/blog/fixture-article-1/', locations)

            for oldService in ('email-marketing/', 'local-seo/', 'ppc-management/',
                               'seo/', 'social-media-marketing/'):
                self.assertNotIn(f'https://www.nuwainfo.com/zh-hant/service/{oldService}', locations)

            self.assertTrue(all(url.startswith('https://www.nuwainfo.com/') for url in locations))

            for locale in ('zh-hant', 'en', 'zh-hans'):
                key = f'/{locale}/blog/?page=2'
                self.assertIn(key, renderer.routes.listingPages)
                target = unquote(renderer.routes.listingPages[key]).lstrip('/')
                asset = site / target
                if asset.is_dir():
                    asset /= 'index.html'
                elif not asset.is_file():
                    asset = asset.with_suffix('.html')

                second = BeautifulSoup(asset.read_text(encoding='utf-8'), 'html.parser')
                self.assertEqual(1, len(second.head.select(f'script[src="{analytics.LOADER}"]')))
                first = BeautifulSoup((site / locale / 'blog/index.html').read_text(encoding='utf-8'),
                                      'html.parser')
                firstTitles = {item.get_text(strip=True) for item in first.select('article.entry h2.post-title')}
                secondTitles = {item.get_text(strip=True) for item in second.select('article.entry h2.post-title')}

                self.assertEqual(5, len(firstTitles))
                self.assertTrue(secondTitles, 'Page two must contain the remaining fixture articles')
                self.assertTrue(firstTitles.isdisjoint(secondTitles), 'Pagination must not repeat articles')

                canonical = second.select_one('link[rel="canonical"]')['href']
                self.assertEqual(f'https://www.nuwainfo.com/{locale}/blog/?page=2', canonical)

            self.assertIn('https://www.nuwainfo.com/zh-hant/blog/?page=2', locations)
            self.assertFalse(any('.html' in urlsplit(url).path for url in locations),
                             'Public sitemap must not expose capture filenames')

            robots = (site / 'robots.txt').read_text(encoding='utf-8')
            self.assertIn('Sitemap: https://www.nuwainfo.com/sitemap.xml', robots)
            self.assertNotIn('Disallow: /', robots)
            self.assertNotIn('noindex', (site / '_headers').read_text(encoding='utf-8'))

            self.assertIn('https://www.nuwainfo.com/', (site / 'zh-hant/feed.xml').read_text(encoding='utf-8'))

            (fixture / 'content/zh-hant/blog/archive/fixture-article-1.md').unlink()
            SiteBuilder(site, CorporateRenderer(fixture, production=True)).build()
            for locale in ('zh-hant', 'en', 'zh-hans'):
                route = f'{locale}/blog/fixture-article-1/'
                self.assertFalse((site / route / 'index.html').exists(), route)

                feed = (site / locale / 'feed.xml').read_text(encoding='utf-8')
                self.assertNotIn('fixture-article-1', feed)

                listing = (site / locale / 'blog/index.html').read_text(encoding='utf-8')
                self.assertNotIn('fixture-article-1', listing)

            archive = fixture / 'content/zh-hant/blog/archive'
            for article in archive.glob('*.md'):
                article.unlink()

            SiteBuilder(site, CorporateRenderer(fixture, production=True)).build()
            for locale in ('zh-hant', 'en', 'zh-hans'):
                listing = BeautifulSoup((site / locale / 'blog/index.html').read_text(encoding='utf-8'),
                                        'html.parser')
                self.assertFalse(listing.select('.posts-wrapper article.entry'))

            posts = fixture / 'content/zh-hant/blog/posts'
            posts.mkdir(parents=True, exist_ok=True)
            cover = PublishingFixture.writeCover(fixture)
            (posts / 'new-article.md').write_text(
                '---\ntitle: New article\nslug: new-article\ndate: 2026-01-01\n'
                'description: Test article\nstatus: published\n'
                'featured_image: /assets/publishing-test.png\n'
                '---\n\nNew article body.\n', encoding='utf-8')
            english = fixture / 'content/en/blog/posts'
            english.mkdir(parents=True, exist_ok=True)
            (english / 'new-article.md').write_text(
                '---\ntitle: English edition\nslug: new-article\ndate: 2026-01-01\n'
                'description: A real translation\nstatus: published\n'
                '---\n\nApproved English article body.\n', encoding='utf-8')

            SiteBuilder(site, CorporateRenderer(fixture, production=True)).build()
            page = site / 'zh-hant/blog/new-article/index.html'
            article = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
            self.assertIn('New article body.', article.get_text())
            self.assertEqual('/en/blog/new-article/', article.select_one('a[data-locale-link="en"]')['href'])
            self.assertEqual('/zh-hans/blog/', article.select_one('a[data-locale-link="zh-hans"]')['href'])
            translated = BeautifulSoup((site / 'en/blog/new-article/index.html').read_text(encoding='utf-8'),
                                       'html.parser')
            self.assertIn('Approved English article body.', translated.get_text())
            self.assertEqual('/assets/publishing-test.png', article.select_one('.post-details-content img')['src'])
            self.assertEqual(cover.read_bytes(), (site / 'assets/publishing-test.png').read_bytes())
            self.assertIsNone(article.select_one('.post-details-content > .post-details-updated'),
                              'A new article must not inherit the template update date')
            self.assertIsNone(article.select_one('.post-details-content > .tags-list'),
                              'A new article must not inherit the template tags')
