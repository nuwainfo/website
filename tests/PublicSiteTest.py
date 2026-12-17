"""Exercise the public homepage and legacy article navigation."""

from pathlib import Path
from urllib.parse import urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from nuwa_cms.testing import BrowserTestBase

from tests.Pages import BlogPage


class PublicSiteTest(BrowserTestBase):
    siteDirectory = Path(__file__).resolve().parents[1] / 'site'
    pageLoadStrategy = 'eager'

    def testReaderCanSeePlansWithoutLegacyCommerce(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '.navigation')))

        plans = self.browser.find_elements(By.CSS_SELECTOR, '[data-purchase-plan]')
        self.assertEqual({'starter', 'growth', 'enterprise'},
                         {plan.get_attribute('data-purchase-plan') for plan in plans})
        self.assertEqual({'GET STARTED', 'UPGRADE NOW', 'ORDER NOW'},
                         {plan.text for plan in plans})
        for plan in plans:
            self.assertIsNone(plan.get_dom_attribute('href'),
                              'A plan without a configured shop must be inactive')
            self.assertEqual('true', plan.get_attribute('aria-disabled'))

        for selector in ('.login-block', '.navigation-shop-cart-wrapper', '.w-login'):
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, selector), selector)

        for link in self.browser.find_elements(By.CSS_SELECTOR, 'a[href]'):
            path = urlsplit(link.get_attribute('href')).path
            self.assertNotIn('/shop/', path, 'The old shop must have no live links')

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
