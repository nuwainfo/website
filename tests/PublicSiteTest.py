"""Exercise the public homepage and legacy article navigation."""

from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from nuwa_cms.testing import BrowserTestBase

from tests.Pages import BlogPage


class PublicSiteTest(BrowserTestBase):
    siteDirectory = Path(__file__).resolve().parents[1] / 'site'
    pageLoadStrategy = 'eager'

    def testPreviewReaderDoesNotLoadProductionAnalytics(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            self.browser.get(self.baseURL + f'/{locale}/')
            self.wait.until(lambda browser: browser.execute_script(
                'return document.readyState') == 'complete')
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR,
                             'script[src*="umami-loader.js"], script[src*="traffic.nuwainfo.com"]'))

    def testReaderCanSeePlansWithoutLegacyCommerce(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        self.wait.until(lambda browser: browser.execute_script(
            'return document.readyState') == 'complete')

        pricing = self.wait.until(EC.presence_of_element_located((By.ID, 'pricing')))
        self.browser.execute_script('arguments[0].scrollIntoView({block: "start"})', pricing)
        self.wait.until(EC.visibility_of(pricing))

        plans = self.browser.find_elements(By.CSS_SELECTOR, '[data-purchase-plan]')
        self.assertEqual({'starter', 'growth', 'enterprise'},
                         {plan.get_attribute('data-purchase-plan') for plan in plans})

        labels = set()
        for plan in plans:
            self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', plan)
            self.wait.until(EC.visibility_of(plan), f'Plan {plan.get_attribute("data-purchase-plan")} must be visible')
            self.wait.until(lambda browser: bool(plan.text.strip()))
            labels.add(plan.text)

        self.assertEqual({'GET STARTED', 'UPGRADE NOW', 'ORDER NOW'}, labels)

        for plan in plans:
            self.assertIsNone(plan.get_dom_attribute('href'),
                              'A plan without a configured shop must be inactive')
            self.assertEqual('true', plan.get_attribute('aria-disabled'))

        for selector in ('.login-block', '.navigation-shop-cart-wrapper', '.w-login'):
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, selector), selector)

        for link in self.browser.find_elements(By.CSS_SELECTOR, 'a[href]'):
            path = urlsplit(link.get_attribute('href')).path
            self.assertNotIn('/shop/', path, 'The old shop must have no live links')

    def _switchLocale(self, locale):
        toggle = self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '[data-locale-menu]')))
        toggle.click()

        link = self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, f'[data-locale-link="{locale}"]')))
        link.click()
        self.wait.until(EC.url_contains('/' + locale + '/'))

    def testReaderCanChooseLanguageWithoutLosingThePage(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        self._switchLocale('en')
        self.assertEqual('/en/', urlsplit(self.browser.current_url).path)
        self.assertIn('Search Engine Optimization!', self.browser.page_source)
        self.assertEqual(3, len(self.browser.find_elements(By.CSS_SELECTOR, '[data-purchase-plan]')))

        self.browser.get(self.baseURL + '/en/service/seo/?ref=locale#details')
        self._switchLocale('zh-hans')
        location = urlsplit(self.browser.current_url)
        self.assertEqual('/zh-hans/service/seo/', location.path)
        self.assertEqual('ref=locale', location.query)
        self.assertEqual('details', location.fragment)
        self.assertIn('Search Engine Optimization', self.browser.title)

        self.browser.get(self.baseURL + '/zh-hans/blog/search/?q=Trista')
        self.wait.until(EC.text_to_be_present_in_element((By.ID, 'search-status'), '找到'))
        self._switchLocale('zh-hant')
        self.assertEqual('/zh-hant/blog/search/', urlsplit(self.browser.current_url).path)
        self.assertEqual('q=Trista', urlsplit(self.browser.current_url).query)
        self.wait.until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, 'Trista'))).click()

        self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
        self.assertIn('Trista', self.browser.find_element(*BlogPage.TITLE).text)
        self._switchLocale('en')
        self.assertTrue(urlsplit(self.browser.current_url).path.startswith('/en/blog/'))
        self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
        self.assertIn('Trista', self.browser.find_element(*BlogPage.TITLE).text)

    def testMobileReaderCanRecognizeNuwaAndChooseLanguage(self):
        self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
            'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True})
        try:
            self.browser.get(self.baseURL + '/zh-hant/')
            mobile = self.wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, '.navigation-header .navigation-logo')))
            desktop = self.browser.find_element(By.CSS_SELECTOR, '.navigation-body-header .navigation-logo')
            self.assertIn('女媧資訊', mobile.text)
            self.assertEqual(desktop.find_element(By.TAG_NAME, 'img').get_attribute('src'),
                             mobile.find_element(By.TAG_NAME, 'img').get_attribute('src'))

            self.wait.until(EC.element_to_be_clickable((By.ID, 'top-bar-js'))).click()
            self.wait.until(lambda browser: browser.execute_script(
                "return document.querySelector('[data-locale-menu]').getBoundingClientRect().top >= 0"))
            self._switchLocale('en')
            self.assertEqual('/en/', urlsplit(self.browser.current_url).path)

            self.browser.get(self.baseURL + '/en/service/seo/')
            logo = self.wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '.navigation-header a.site-logo')))
            self.assertEqual('/en/', urlsplit(logo.get_attribute('href')).path)
            logo.click()
            self.wait.until(EC.url_to_be(self.baseURL + '/en/'))
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testReaderCanFollowHistoricalRelatedArticlesInTheSelectedLanguage(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            route = f'/{locale}/blog/新時代的行銷潮流-演化行銷是什麼/'
            self.browser.get(self.baseURL + quote(route, safe='/'))
            self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))

            related = [anchor.get_attribute('href') for anchor in self.browser.find_elements(
                By.CSS_SELECTOR, 'article.entry a[href]') if anchor.text.strip() == '點這裡看更多']
            self.assertEqual(12, len(related))

            for href in related:
                path = urlsplit(href).path
                self.assertTrue(path.startswith(f'/{locale}/blog/'), href)
                self.assertNotIn('.html', path, href)

            page = BlogPage(self.browser, self.wait, self.baseURL, locale)
            with page.followLink((By.CSS_SELECTOR, f'article.entry a[href="/{locale}/blog/tag/Landing/"]')):
                self.wait.until(EC.url_contains(f'/{locale}/blog/tag/Landing/'))
                listing = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '.posts-wrapper')))
                self.assertIn('CP值超高行銷法', listing.text)

            route = f'/{locale}/blog/什麼是集客式行銷4-個階段告訴你/'
            self.browser.get(self.baseURL + quote(route, safe='/'))
            with page.followLink((By.LINK_TEXT, '吸引')):
                target = quote(f'/{locale}/blog/CP值超高行銷法-集客式行銷的第一步-吸引你的顧客/', safe='/')
                self.wait.until(EC.url_contains(target))
                title = self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
                self.assertIn('第一步', title.text)
                self.assertTrue(urlsplit(self.browser.current_url).path.startswith(f'/{locale}/blog/'))

    def testReaderCanShareTheCurrentArticleAndFollowNuwa(self):
        page = BlogPage(self.browser, self.wait, self.baseURL)
        page.openList()
        page.openPost('女媧資訊實習心得_How')

        path = urlsplit(self.browser.current_url).path
        for label, parameter in (('Share on Facebook', 'u'), ('Share on LINE', 'url')):
            link = self.wait.until(EC.presence_of_element_located((By.LINK_TEXT, label)))
            shared = parse_qs(urlsplit(link.get_attribute('href')).query)[parameter][0]
            self.assertEqual(path, urlsplit(shared).path, 'Share must identify the current article')

        follow = self.wait.until(EC.presence_of_element_located((By.LINK_TEXT, 'Follow on LINE')))
        self.assertEqual('line.me', urlsplit(follow.get_attribute('href')).hostname)
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, '.socials iframe'))

    def testReaderCanViewSEOServiceWithoutBrokenImages(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            self.browser.get(self.baseURL + f'/{locale}/service/seo/')
            self.wait.until(lambda browser: browser.execute_script(
                'return document.readyState') == 'complete')
            self.assertIn('Search Engine Optimization', self.browser.title)
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, 'img[src="#"], img[src=""]'),
                             'A service page must not display an image without a source')

            images = self.browser.find_elements(By.CSS_SELECTOR, 'section img[src]')
            self.assertTrue(images, 'The original service artwork must remain')

            for image in images:
                if not image.is_displayed():
                    continue

                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', image)
                self.wait.until(lambda browser: browser.execute_script(
                    'return arguments[0].complete && arguments[0].naturalWidth > 0', image),
                    image.get_attribute('src'))

    def testReaderCanReadTheOriginalThemeFont(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        loaded = self.browser.execute_async_script(
            "const done = arguments[0]; document.fonts.load('400 16px Roboto', 'Nuwa')"
            '.then(faces => done(faces.length > 0 && faces.every(face => face.status === "loaded")))'
            '.catch(() => done(false));')
        self.assertTrue(loaded, 'The original theme font must load in the reader browser')

    def testReaderCanSearchForAnArchivedArticle(self):
        page = BlogPage(self.browser, self.wait, self.baseURL)
        page.openList()

        self.browser.get(self.baseURL + '/zh-hant/blog/search/?q=Trista')
        result = self.wait.until(EC.element_to_be_clickable(
            (By.PARTIAL_LINK_TEXT, 'Trista')))
        result.click()

        self.wait.until(EC.visibility_of_element_located(page.TITLE))
        self.assertIn('Trista', self.browser.find_element(*page.TITLE).text)
        self.assertTrue(page.articleText, 'The search result must open the actual article')

        self.browser.get(self.baseURL + '/zh-hant/blog/search/?q=unlikely-no-result-763591')
        self.wait.until(EC.text_to_be_present_in_element(
            (By.ID, 'search-status'), '找不到'))
