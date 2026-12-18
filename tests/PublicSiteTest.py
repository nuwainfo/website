"""Exercise the public homepage and legacy article navigation."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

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
        for plan in plans:
            self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', plan)
            self.wait.until(EC.visibility_of(plan), f'Plan {plan.get_attribute("data-purchase-plan")} must be visible')
            self.wait.until(lambda browser: bool(plan.text.strip()))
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

        self.browser.get(self.baseURL + '/en/service/seo/?ref=locale#details')
        self._switchLocale('zh-hans')
        location = urlsplit(self.browser.current_url)
        self.assertEqual('/zh-hans/service/seo/', location.path)
        self.assertEqual('ref=locale', location.query)
        self.assertEqual('details', location.fragment)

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


    def testReaderCanShareTheCurrentArticleAndFollowNuwa(self):
        self.browser.get(self.baseURL + '/zh-hant/blog/')
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '.posts-wrapper')))
        posts = self.browser.find_elements(By.CSS_SELECTOR, 'article.entry .post-title a')
        if not posts:
            self.skipTest('The published site has no articles')

        posts[0].click()
        self.wait.until(EC.visibility_of_element_located(BlogPage.TITLE))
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
