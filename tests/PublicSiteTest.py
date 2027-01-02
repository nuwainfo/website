"""Exercise the public homepage and legacy article navigation."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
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

    def testHomepageReaderCanReviewEngagementOptionsWithoutLegacyCommerce(self):
        self.browser.get(self.baseURL + '/zh-hant/#pricing')
        pricing = self.wait.until(EC.visibility_of_element_located((By.ID, 'pricing')))
        cards = pricing.find_elements(By.CSS_SELECTOR, '.crumina-pricing-tables-item')
        offers = (
            ('免費', ('了解日常工作與困難', '發掘 AI 應用機會', '提供初步改善建議')),
            ('NT$29,800 起', ('盤點需求與規劃方案', '建置必要的資訊環境', '完成第一項 AI 應用與教學')),
            ('NT$12,800／月', ('AI 與資訊專業諮詢', '系統維運與使用支援', '持續改善與導入新應用')),
        )
        self.assertEqual(len(offers), len(cards))
        self.assertEqual('專屬資訊專家與 AI 團隊', cards[2].find_element(By.CSS_SELECTOR, '.pricing-title').get_attribute('textContent').strip())
        self.assertIn('專人持續維運，讓更多工作由 AI 自動完成。', cards[2].get_attribute('textContent'))

        for card, (price, features) in zip(cards, offers, strict=True):
            self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', card)
            action = card.find_element(By.CSS_SELECTOR, 'a[href="#contact"]')
            self.wait.until(EC.visibility_of(action))
            self.assertTrue(action.text.strip())
            self.assertEqual(price, card.find_element(By.CSS_SELECTOR, '.rate').text)
            details = card.find_element(By.CSS_SELECTOR, '.rate + p').text.splitlines()
            self.assertEqual(features, tuple(line.removeprefix('✓ ') for line in details[1:]))

        self.wait.until(lambda browser: browser.execute_script(
            'return [...document.querySelectorAll("#pricing .pricing-thumb img")].every(img => '
            'img.complete && img.naturalWidth > 0 && img.getBoundingClientRect().width > 0);'))
        self.wait.until(lambda browser: browser.execute_script(
            'if (innerWidth < 992) return true;'
            'const buttons = [...document.querySelectorAll("#pricing .main-pricing-content .crumina-button")];'
            'const tops = buttons.map(button => button.getBoundingClientRect().top);'
            'return Math.max(...tops) - Math.min(...tops) <= 1;'),
            'The plan buttons should align on desktop despite different description lengths.')

        self.assertIn('每年有機會省下數萬元', cards[1].text)
        self.assertIn('每月費用約為聘僱成本的 1/6', cards[2].text)
        self.assertIn('以月薪 NT$50,000、整體人事成本 NT$83,500 估算', cards[2].text)
        self.assertEqual('有機會省下數萬元', cards[1].find_element(By.CSS_SELECTOR, '.pricing-benefit strong').text)
        self.assertEqual('每月費用約為聘僱成本的 1/6', cards[2].find_element(By.CSS_SELECTOR, '.pricing-benefit strong').text)

        notes = pricing.find_element(By.CSS_SELECTOR, '.pricing-notes')
        self.assertEqual('初始導入會事先約定成果與費用，分階段付款，驗收後再付尾款。',
                         notes.find_element(By.CSS_SELECTOR, '.pricing-payment').text)
        self.assertIn('第三方軟體及訂閱費另計', notes.find_element(By.CSS_SELECTOR, '.pricing-terms').text)

        self.assertFalse(pricing.find_elements(By.CSS_SELECTOR, '.pricing-price, [data-purchase-plan]'))
        for selector in ('.login-block', '.navigation-shop-cart-wrapper', '.w-login'):
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, selector), selector)

        for link in self.browser.find_elements(By.CSS_SELECTOR, 'a[href]'):
            path = urlsplit(link.get_attribute('href')).path
            self.assertNotIn('/shop/', path, 'The old shop must have no live links')

    def testReaderCanUnderstandTheMonthlyEmploymentCostComparisonInEachLanguage(self):
        editions = (
            ('zh-hant', '每月費用約為聘僱成本的 1/6'),
            ('en', 'monthly fees are about 1/6 of hiring costs'),
            ('zh-hans', '每月费用约为雇用成本的 1/6'),
        )
        for locale, label in editions:
            with self.subTest(locale=locale):
                self.browser.get(self.baseURL + f'/{locale}/#pricing')
                cards = self.wait.until(EC.visibility_of_all_elements_located(
                    (By.CSS_SELECTOR, '#pricing .crumina-pricing-tables-item')))
                card = cards[-1]
                benefit = card.find_element(By.CSS_SELECTOR, '.pricing-benefit')
                self.assertEqual(label, benefit.find_element(By.TAG_NAME, 'strong').text)
                self.assertIn('NT$50,000', benefit.text)
                self.assertIn('NT$83,500', benefit.text)
                self.assertIn('NT$12,800', card.find_element(By.CSS_SELECTOR, '.rate').text)

    def testHomepageReaderCanChooseAllFiveIllustratedServices(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        self.wait.until(lambda browser: browser.execute_script(
            'return Boolean(document.querySelector(".ai-home-slider .swiper-container").swiper)'))
        tabs = self.browser.find_elements(By.CSS_SELECTOR, '.main-slider-slides-wrap .slides-item')
        self.assertEqual(5, len(tabs))
        headline = '.swiper-slide-active .slider-content-title'
        subtitle = '.swiper-slide-active .ai-hero-subtitle strong'
        self.assertEqual('一直想做的事，AI 幫您做到了！',
                         self.browser.find_element(By.CSS_SELECTOR, headline).text)
        self.assertEqual('讓 AI 接手小團隊忙不完的工作',
                         self.browser.find_element(By.CSS_SELECTOR, subtitle).text)
        self.assertEqual('以遠低於聘請專業人才的成本，擁有自己的資訊專家與 AI 團隊。',
                         self.browser.find_element(By.CSS_SELECTOR, '.swiper-slide-active .ai-hero-copy').text)

        slides = (
            ('nuwa-ai-team-hero.svg', '一直想做的事，AI 幫您做到了！', '#contact'),
            ('02-slide.svg', 'AI 可以幫我的公司做什麼？', '/zh-hant/service/ai-work-applications/'),
            ('03-slide.svg', '為您的企業打好 AI 時代的資訊基礎', '/zh-hant/service/it-infrastructure/'),
            ('18-smm-details.svg', '小公司也能用更少的人力，成就更多的事', '/zh-hant/service/ai-work-applications/'),
            ('05-slide.svg', '您專心經營公司，我們讓 AI 為您工作', '#pricing'),
        )
        for tab, (art, title, destination) in zip(tabs, slides, strict=True):
            self.assertTrue(tab.text.strip())
            tab.click()
            selector = f'.swiper-slide-active img[src="/static/img/demo-content/icons/{art}"]'
            image = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, selector)))
            self.wait.until(lambda browser: image.get_property('naturalWidth') > 0)

            self.assertEqual(title, self.browser.find_element(By.CSS_SELECTOR, headline).text)
            benefits = self.browser.find_elements(By.CSS_SELECTOR, '.swiper-slide-active .ai-hero-benefit')
            self.assertEqual(0 if destination == '#contact' else 1, len(benefits))
            if destination == '#pricing':
                self.assertIn('以更低的人事成本', benefits[0].text)
            action = self.browser.find_element(By.CSS_SELECTOR, '.swiper-slide-active a.crumina-button')
            self.assertEqual(destination, action.get_dom_attribute('href'))

    def _openConsultation(self, contact):
        self.browser.execute_script('arguments[0].scrollIntoView({block: "center", behavior: "instant"})', contact)
        url = self.browser.current_url
        self.browser.execute_script(
            'arguments[0].addEventListener("click", event => '
            'event.currentTarget.dataset.scrollBeforeDialog = String(Math.round(window.scrollY)), '
            '{capture: true, once: true});', contact)

        self.wait.until(EC.element_to_be_clickable(contact)).click()
        dialog = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '#consultation-dialog[open]')))
        self.assertEqual(url, self.browser.current_url)

        brochure = dialog.find_element(By.CSS_SELECTOR, 'a[download]')
        self.assertTrue(brochure.is_displayed())
        self.assertEqual('/assets/nuwa-ai-services-dm-zh-hant.png', brochure.get_dom_attribute('href'))

        position = int(contact.get_dom_attribute('data-scroll-before-dialog'))
        return dialog, position

    def _closeConsultation(self, dialog, opener, position, *, escape=False):
        url = self.browser.current_url
        if escape:
            ActionChains(self.browser).send_keys(Keys.ESCAPE).perform()
        else:
            dialog.find_element(By.CSS_SELECTOR, '[data-close-contact-dialog]').click()

        self.wait.until(EC.invisibility_of_element(dialog))
        self.wait.until(lambda browser: browser.execute_script(
            'return !document.documentElement.classList.contains("nuwa-contact-open");'))
        self.assertEqual(url, self.browser.current_url)
        # Layout rounding and scroll anchoring can vary by a few CSS pixels across browsers.
        # The reader must remain at the same visible control, within less than a line of text.
        self.assertLessEqual(abs(self.browser.execute_script('return Math.round(window.scrollY)') - position), 12)
        self.assertEqual(opener, self.browser.switch_to.active_element)
        self.assertTrue(self.browser.execute_script(
            'const box = arguments[0].getBoundingClientRect();'
            'return box.bottom > 0 && box.top < innerHeight;', opener))

    def testServiceReaderCanConsultWithoutLeavingTheirPage(self):
        routes = ('service/', 'service/ai-work-applications/', 'service/it-infrastructure/',
                  'service/enterprise-ai-assistant/', 'service/ai-team-automation/',
                  'service/implementation-case/')
        for locale, route in zip(('zh-hant', 'en', 'zh-hans', 'zh-hant', 'en', 'zh-hans'), routes, strict=True):
            with self.subTest(locale=locale, route=route):
                self.browser.get(self.baseURL + f'/{locale}/{route}')
                actions = self.browser.find_elements(By.CSS_SELECTOR, 'main a[href="#contact"]')
                self.assertTrue(actions, route)

                # Readers near the bottom should get exactly the same response as readers near the top.
                opener = actions[-1]
                dialog, position = self._openConsultation(opener)
                self.assertTrue(dialog.find_element(By.CSS_SELECTOR,
                                'a[href="mailto:service@nuwainfo.com"]').is_displayed())
                self.assertTrue(dialog.find_element(By.CSS_SELECTOR,
                                'a[href="tel:+886229031069"]').is_displayed())
                self.assertTrue(dialog.find_element(By.CSS_SELECTOR,
                                'a[href^="https://line.me/"]').is_displayed())
                self._closeConsultation(dialog, opener, position, escape=True)

    def testHomepageExplainsAssistantAndLinksDirectlyToPublication(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        card = self.browser.find_element(By.XPATH, '//h3[text()="企業 AI 助理"]/..')
        subtitle = card.find_element(By.CSS_SELECTOR, '.ai-card-subtitle')
        self.assertEqual('讓一個人，也能發揮一個團隊的力量。', subtitle.get_attribute('textContent'))
        self.assertEqual('400', subtitle.value_of_css_property('font-weight'))
        self.assertEqual('inline', subtitle.value_of_css_property('display'))
        paragraph = card.find_element(By.CSS_SELECTOR, 'p.info-box-text')
        self.assertIn('讓一個人，也能發揮一個團隊的力量。 為您的公司建立', paragraph.get_attribute('textContent'))

        publication = self.browser.find_element(By.CSS_SELECTOR, '#company-notes a.ai-notes-link')
        self.assertEqual('獨立技術刊物 一人公司 × AI 團隊', publication.get_attribute('textContent'))
        self.assertEqual('https://company-notes.com/', publication.get_dom_attribute('href'))

    def testHomepageReaderCanExploreTheIllustrativeWorkflowAndConsultation(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            with self.subTest(locale=locale):
                home = self.baseURL + f'/{locale}/'
                self.browser.get(home)
                projects = self.browser.find_element(By.CSS_SELECTOR, '#company-notes a[href$="#company-projects"]')
                self.assertEqual(home + 'about_us/#company-projects', projects.get_attribute('href'))
                paragraph = projects.find_element(By.XPATH, './ancestor::p')
                self.assertIn('2009', paragraph.get_attribute('textContent'))
                self.assertIn('AI', paragraph.get_attribute('textContent'))
                workflow = self.browser.find_element(By.ID, 'workflow')
                self.assertFalse(workflow.find_element(By.TAG_NAME, 'h2').get_attribute('textContent').strip().endswith(('。', '.')))
                self.assertEqual(4, len(workflow.find_elements(By.CSS_SELECTOR, 'ol li')))
                summary = workflow.find_element(By.CSS_SELECTOR, 'p strong')
                self.assertTrue(summary.get_attribute('textContent').strip())

                action = workflow.find_element(By.CSS_SELECTOR, 'a.crumina-button')
                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', action)
                self.wait.until(EC.element_to_be_clickable(action)).click()
                self.wait.until(EC.url_to_be(home + 'service/implementation-case/'))
                self.wait.until(EC.visibility_of_element_located((By.CLASS_NAME, 'service-example-label')))

                self.browser.get(home)
                contact = self.browser.find_element(By.CSS_SELECTOR, '#consultation a[href="#contact"]')
                dialog, position = self._openConsultation(contact)
                self.assertTrue(dialog.find_element(By.CSS_SELECTOR,
                                'a[href="mailto:service@nuwainfo.com"]').is_displayed())
                self._closeConsultation(dialog, contact, position)

                brochure = self.browser.find_element(By.CSS_SELECTOR, '#contact a[download]')
                self.assertEqual('/assets/nuwa-ai-services-dm-zh-hant.png',
                                 brochure.get_dom_attribute('href'))

    def testHomepageReaderCanExploreWaysToReduceITSpending(self):
        editions = (
            ('zh-hant', '降低營運成本', '資訊基礎建設與成本優化', '主機及維護費',
             '讓資訊預算發揮更大的價值', '降低主機、資料庫及系統維護費用'),
            ('en', 'lower operating costs', 'IT infrastructure and cost optimization', 'hosting and maintenance costs',
             'Get more value from your IT budget', 'reduce hosting, database and system maintenance costs'),
            ('zh-hans', '降低运营成本', '信息化基础设施与成本优化', '主机及维护费用',
             '让信息化预算发挥更大的价值', '降低主机、数据库和系统维护费用'),
        )
        for locale, operating, serviceTitle, recurring, budget, hosting in editions:
            with self.subTest(locale=locale):
                home = self.baseURL + f'/{locale}/'
                self.browser.get(home)
                info = self.browser.find_element(By.ID, 'ai-services')
                self.assertIn(serviceTitle, info.get_attribute('textContent'))
                pricing = self.browser.find_element(By.ID, 'pricing')
                self.assertIn(recurring, pricing.get_attribute('textContent'))

                tabs = self.wait.until(EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, '.main-slider-slides-wrap .slides-item')))
                tabs[1].click()
                slide = self.wait.until(EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, '.swiper-slide.swiper-slide-active .slider-content-text')))
                self.assertIn(operating, slide.text)

                tabs[2].click()
                action = self.wait.until(EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '.swiper-slide-active a[href$="/it-infrastructure/"]')))
                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', action)
                action.click()
                self.wait.until(EC.url_to_be(home + 'service/it-infrastructure/'))

                cost = self.wait.until(EC.presence_of_element_located((By.ID, 'cost-optimization')))
                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', cost)
                self.assertEqual(budget, cost.find_element(By.TAG_NAME, 'h2').text)
                self.assertIn(hosting, cost.text)

    def testReturningDesktopReaderSeesTheHeroWithoutExcessSpace(self):
        self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
            'width': 1726, 'height': 892, 'deviceScaleFactor': 1, 'mobile': False})
        try:
            for locale in ('zh-hant', 'en', 'zh-hans'):
                with self.subTest(locale=locale):
                    self.browser.get(self.baseURL + f'/{locale}/')
                    self.wait.until(lambda browser: browser.execute_script(
                        'return Boolean(document.querySelector(".ai-home-slider .swiper-container").swiper)'))
                    nav = self.browser.find_element(By.CSS_SELECTOR, '.main-slider-slides')
                    self.wait.until(lambda browser: browser.execute_script(
                        'return arguments[0].getBoundingClientRect().bottom <= innerHeight;', nav),
                        'All five carousel tabs should fit in the initial desktop viewport')
                    hero = self.browser.find_element(By.CSS_SELECTOR,
                        '.ai-home-slider .bg-grey-theme.swiper-slide:not(.swiper-slide-duplicate)')
                    art = self.browser.find_element(By.CSS_SELECTOR,
                        '.ai-home-slider .bg-yellow-themes.swiper-slide:not(.swiper-slide-duplicate) .slider-thumb img')
                    self.wait.until(lambda browser: art.get_property('complete') and art.get_property('naturalWidth') > 0)

                    self.assertTrue(self.browser.execute_script(
                        'const hero = arguments[0], art = arguments[1], '
                        'title = hero.querySelector(".slider-content-title");'
                        'return art.getBoundingClientRect().width <= 550.5 && '
                        'title.getBoundingClientRect().top - hero.getBoundingClientRect().top < 150;',
                        hero, art), 'A tall inactive illustration must not push the first headline down')
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testHomepageMobileReaderCanReachInquiryAndCompanyNotes(self):
        self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
            'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True})
        try:
            self.browser.get(self.baseURL + '/zh-hant/')
            image = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,
                '.ai-home-slider .swiper-slide-active img[src$="/nuwa-ai-team-hero.svg"]')))
            self.wait.until(lambda browser: image.get_property('complete') and image.get_property('naturalWidth') > 0)

            contact = self.wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '.ai-home-slider .swiper-slide-active a[href="#contact"]')))
            dialog, position = self._openConsultation(contact)
            self.assertTrue(dialog.find_element(
                By.CSS_SELECTOR, 'a[href="mailto:service@nuwainfo.com"]').is_displayed())
            line = dialog.find_element(By.CSS_SELECTOR, 'a[href^="https://line.me/"]')
            self.assertEqual('LINE 聯絡小媧', line.text)
            self.assertEqual('https://line.me/ti/p/dQdCsw9Tz5', line.get_dom_attribute('href'))
            self.assertTrue(dialog.find_element(
                By.CSS_SELECTOR, 'a[href="tel:+886229031069"]').is_displayed())
            self._closeConsultation(dialog, contact, position)
            notesLink = self.wait.until(EC.element_to_be_clickable(
                (By.LINK_TEXT, 'Company Notes ↗')))
            self.assertEqual('https://company-notes.com/', notesLink.get_dom_attribute('href'))
            self.assertTrue(self.browser.find_elements(
                By.CSS_SELECTOR, 'main #company-notes + #pricing'),
                'Readers should see the practical evidence before the engagement prices')
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testReaderCanFollowHomepageFooterToCompanyStory(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        about = self.wait.until(EC.element_to_be_clickable(
            (By.LINK_TEXT, '品牌故事')))
        self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', about)
        self.wait.until(lambda browser: browser.execute_script(
            'const link = arguments[0], box = link.getBoundingClientRect();'
            'return link.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));', about))
        about.click()
        self.wait.until(EC.url_contains('/zh-hant/about_us/#company-name'))
        self.wait.until(EC.visibility_of_element_located((By.ID, 'company-name')))
        title = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'h1.page-title')))
        self.assertEqual('關於女媧資訊', title.text)
        self.wait.until(EC.presence_of_element_located((By.ID, 'site-footer')))
        self.wait.until(lambda browser: browser.execute_script(
            "return Boolean(document.querySelector('.gallery-top').swiper)"))
        milestones = self.browser.find_elements(By.CSS_SELECTOR, '.swiper-time-line .swiper-slide')
        self.assertEqual(['2009', '2013', '2015', '2019', '2024', '2027'],
                         [milestone.get_property('textContent').strip() for milestone in milestones])

        currentYear = (By.CSS_SELECTOR, '.gallery-top .swiper-slide-active .time')
        for year, topic in (('2019', '從台灣走向海外專案'), ('2027', '讓中小企業擁有自己的資訊專家與 AI 團隊')):
            self.wait.until(lambda browser: browser.execute_script(
                "return !document.querySelector('.gallery-top').swiper.animating"))
            self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, year))).click()
            self.wait.until(EC.text_to_be_present_in_element(currentYear, year))
            yearLabel = self.browser.find_element(*currentYear)
            self.assertGreaterEqual(float(yearLabel.value_of_css_property('font-size').removesuffix('px')), 40)
            heading = self.browser.find_element(By.CSS_SELECTOR, '.gallery-top .swiper-slide-active h3')
            self.assertEqual(topic, heading.text)

        headings = self.browser.find_elements(By.CSS_SELECTOR, '.main-content-wrapper h2')
        self.assertEqual(['始於 2009 年的技術探索', '歷年服務客戶與合作機構', '跨越產業與國界的專案經驗',
                          '為什麼叫女媧？', '從技術研發到企業應用',
                          'AI 讓小公司擁有更多可能', '認識創辦人', '我們自己也用 AI 經營公司'],
                         [heading.get_property('textContent').strip() for heading in headings])
        stones = self.browser.find_elements(By.CSS_SELECTOR, '.company-stones li h4')
        self.assertEqual(['資訊基礎建設', '系統整合', 'AI 與自動化', '知識與專業', '維運與演進'],
                         [stone.get_property('textContent').strip() for stone in stones])

        for label, expected in (
            ('FastFileLink（快檔連結）', 'https://fastfilelink.com/'),
            ('MailTrigger', 'https://www.mailtrigger.app/'),
            ('獨立技術刊物 一人公司 × AI 團隊', 'https://company-notes.com/'),
        ):
            link = self.browser.find_element(By.LINK_TEXT, label)
            self.assertEqual(expected, link.get_dom_attribute('href'))

    def testReaderCanSeeDistinctMilestoneIllustrationsOnDesktopAndMobile(self):
        illustrations = (
            ('2009', '/static/img/demo-content/icons/09-story-company.svg'),
            ('2013', '/assets/company/timeline-2013.svg'),
            ('2015', '/assets/company/timeline-2015.svg'),
            ('2019', '/assets/company/timeline-2019.svg'),
            ('2024', '/assets/company/timeline-2024.svg'),
            ('2027', '/assets/company/timeline-2027.svg'),
        )
        for width in (1373, 390):
            self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
                'width': width, 'height': 844, 'deviceScaleFactor': 1, 'mobile': width == 390})
            try:
                for locale in ('zh-hant', 'en', 'zh-hans'):
                    with self.subTest(locale=locale, width=width):
                        self.browser.get(self.baseURL + f'/{locale}/about_us/')
                        self.wait.until(lambda browser: browser.execute_script(
                            "return Boolean(document.querySelector('.gallery-top').swiper "
                            "&& document.querySelector('.gallery-thumbs').swiper)"))
                        rail = self.browser.find_element(By.CSS_SELECTOR, '.company-timeline .gallery-thumbs')

                        for index, (year, path) in enumerate(illustrations):
                            self.wait.until(lambda browser: browser.execute_script(
                                "return !document.querySelector('.gallery-top').swiper.animating"))
                            if width == 390:
                                self.browser.execute_script('arguments[0].swiper.slideTo(arguments[1], 0)', rail, index)

                            button = rail.find_element(By.LINK_TEXT, year)
                            self.browser.execute_script('arguments[0].scrollIntoView({block: "center", inline: "nearest"})', button)
                            self.wait.until(EC.element_to_be_clickable(button)).click()
                            self.wait.until(EC.text_to_be_present_in_element(
                                (By.CSS_SELECTOR, '.gallery-top .swiper-slide-active .company-timeline-year'), year))
                            self.wait.until(lambda browser: browser.execute_script(
                                "return !document.querySelector('.gallery-top').swiper.animating"))

                            image = self.browser.find_element(By.CSS_SELECTOR, '.gallery-top .swiper-slide-active img')
                            self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', image)
                            self.wait.until(lambda browser: image.get_property('complete')
                                            and image.get_property('naturalWidth') > 0)
                            self.assertEqual(path, urlsplit(image.get_attribute('src')).path)
                            self.assertTrue(image.get_attribute('alt').strip())
                            self.assertEqual(path, urlsplit(image.find_element(By.XPATH, '..').get_attribute('href')).path)

                            self.assertTrue(self.browser.execute_script(
                                'const box = arguments[0].getBoundingClientRect();'
                                'return box.width > 0 && box.height > 0 && box.left >= -1 && box.right <= innerWidth + 1;',
                                image))
            finally:
                self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testAboutReaderCanScanTheAlignedBrandStoryAndReachTheProducts(self):
        self.browser.get(self.baseURL + '/zh-hant/about_us/#company-name')
        story = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '.company-brand')))
        headings = story.find_elements(By.CSS_SELECTOR, '.company-brand-heading .heading-title')
        self.assertEqual(['為什麼叫女媧？', '從補天到造人'], [heading.text for heading in headings])
        left, right = self.browser.execute_script(
            'return Array.from(arguments, heading => heading.getBoundingClientRect().top)', *headings)
        self.assertAlmostEqual(left, right, delta=2)

        product = self.browser.find_element(By.CSS_SELECTOR, '.company-products')
        mailTrigger = product.find_element(By.LINK_TEXT, 'MailTrigger')
        action = product.find_element(By.LINK_TEXT, '聯絡女媧資訊')
        previous = mailTrigger.find_element(By.XPATH, 'ancestor::p[1]')
        self.assertGreaterEqual(action.rect['y'] - previous.rect['y'] - previous.rect['height'], 16)
        self.assertEqual('mailto:service@nuwainfo.com', action.get_dom_attribute('href'))

    def testAboutReaderCanDistinguishTheProductAndLighthouseParagraphs(self):
        for width in (1229, 745, 390):
            self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
                'width': width, 'height': 844, 'deviceScaleFactor': 1, 'mobile': width == 390})
            try:
                for locale in ('zh-hant', 'en', 'zh-hans'):
                    with self.subTest(locale=locale, width=width):
                        self.browser.get(self.baseURL + f'/{locale}/about_us/')
                        self.wait.until(lambda browser: browser.execute_script(
                            'return document.readyState === "complete" && document.fonts.status === "loaded"'))
                        spacing = self._aboutProductSpacing()
                        self.assertGreaterEqual(spacing['product'], 22)
                        self.assertGreaterEqual(spacing['button'], 35)
                        self.assertTrue(spacing['contentUnclipped'])
                        self.assertTrue(spacing['imageClear'])

                        self.assertEqual(3, len(spacing['vision']))
                        for gap in spacing['vision']:
                            self.assertGreaterEqual(gap, 22)

                        action = self.browser.find_element(By.CSS_SELECTOR, '.company-products-action a')
                        self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', action)
                        self.wait.until(lambda browser: browser.execute_script(
                            'const box = arguments[0].getBoundingClientRect();'
                            'return arguments[0].contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));', action))
                        self.assertEqual('mailto:service@nuwainfo.com', action.get_dom_attribute('href'))
            finally:
                self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def _aboutProductSpacing(self):
        return self.browser.execute_script("""
            const bounds = paragraph => {
                const range = document.createRange();
                range.selectNodeContents(paragraph);
                const rows = [...range.getClientRects()].filter(rect => rect.width && rect.height);
                return {
                    top: Math.min(...rows.map(rect => rect.top)),
                    bottom: Math.max(...rows.map(rect => rect.bottom)),
                };
            };
            const product = document.querySelector('.company-products');
            const first = bounds(product.querySelector('a[href="https://fastfilelink.com/"]').closest('p'));
            const second = bounds(product.querySelector('a[href="https://www.mailtrigger.app/"]').closest('p'));
            const action = product.querySelector('.company-products-action a');
            const button = action.getBoundingClientRect();
            const image = product.querySelector('img').getBoundingClientRect();
            const vision = [...document.querySelectorAll('section.section-image-bg-yellow .heading-text > p')];
            const prose = vision.map(bounds);

            const content = [first, second, button];
            let contentUnclipped = true;
            for (let box = action.parentElement; box !== product; box = box.parentElement) {
                if (!['hidden', 'clip'].includes(getComputedStyle(box).overflowY)) continue;
                const area = box.getBoundingClientRect();
                contentUnclipped &&= content.every(row => row.top >= area.top - 1 && row.bottom <= area.bottom + 1);
            }

            return {
                product: second.top - first.bottom,
                button: button.top - second.bottom,
                contentUnclipped,
                imageClear: image.left >= button.right || image.top >= button.bottom,
                vision: prose.slice(1).map((row, index) => row.top - prose[index].bottom),
            };
        """)

    def testAboutReaderSeesOnlyNuwaContactInformation(self):
        for locale in ('zh-hant', 'en', 'zh-hans'):
            self.browser.get(self.baseURL + f'/{locale}/about_us/')
            self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'h1.page-title')))
            self.assertEqual(1, len(self.browser.find_elements(By.ID, 'right-menu')))

            self.assertGreaterEqual(len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-logos img')), 21)
            self.assertGreaterEqual(len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-logos li')), 24)
            self.assertEqual(5, len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-project-head > img')))
            self.assertEqual(8, len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-flags img')))
            self.assertEqual(6, len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-credentials li')))
            self.assertEqual(6, len(self.browser.find_elements(By.CSS_SELECTOR, '.nuwa-projects article')))
            self.assertEqual('Bear Huang', self.browser.find_element(By.CSS_SELECTOR, '.nuwa-profile a').text)
            self.assertNotRegex(self.browser.page_source, '專利|专利|patented')
            product = self.browser.find_element(By.CSS_SELECTOR, '.company-products a[href="https://fastfilelink.com/"]')
            names = {'zh-hant': 'FastFileLink（快檔連結）', 'en': 'FastFileLink',
                     'zh-hans': 'FastFileLink（快文链接）'}
            self.assertEqual(names[locale], product.text)

            for placeholder in ('8 800 567.890.11', 'info@topten.com', '795 South Park Avenue'):
                self.assertNotIn(placeholder, self.browser.page_source)

            copyright = self.browser.find_element(By.CSS_SELECTOR, '#site-footer .sub-footer p')
            self.assertRegex(' '.join(copyright.get_property('textContent').split()), r'^© \d{4} Nuwa Information$')

        self.browser.get(self.baseURL + '/zh-hant/about_us/')
        trigger = (By.CSS_SELECTOR, '#site-header [data-target="#right-menu"]')
        self.wait.until(EC.element_to_be_clickable(trigger)).click()
        drawer = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '#right-menu.show')))

        phone = drawer.find_element(By.CSS_SELECTOR, 'a[href="tel:+886229031069"]')
        email = drawer.find_element(By.CSS_SELECTOR, 'a[href="mailto:service@nuwainfo.com"]')
        self.assertTrue(phone.is_displayed())
        self.assertTrue(email.is_displayed())
        self.assertIn('新北市新莊區福營路163號2樓', drawer.text)

    def testReaderCanFollowTheSharedFooterFromDifferentPages(self):
        for locale, route in (
            ('zh-hant', ''), ('zh-hant', 'about_us/'), ('en', 'service/implementation-case/'),
            ('zh-hans', 'blog/'), ('en', 'blog/search/'),
        ):
            self.browser.get(self.baseURL + f'/{locale}/{route}')
            footer = self.wait.until(EC.presence_of_element_located((By.ID, 'site-footer')))
            self.assertEqual(1, len(self.browser.find_elements(By.ID, 'site-footer')))
            headings = {'zh-hant': '預約免費諮詢', 'en': 'Book a free consultation', 'zh-hans': '预约免费咨询'}
            self.assertEqual(headings[locale], footer.find_element(By.CSS_SELECTOR, '#contact h2').text)

            routes = ('about_us/', 'about_us/#company-name', 'blog/', 'service/',
                      'service/ai-work-applications/', 'service/it-infrastructure/',
                      'service/enterprise-ai-assistant/', 'service/ai-team-automation/',
                      'service/implementation-case/', '#pricing')
            contact = ('/assets/nuwa-ai-services-dm-zh-hant.png', 'https://company-notes.com/', 'mailto:service@nuwainfo.com',
                       'tel:+886229031069', 'https://line.me/ti/p/dQdCsw9Tz5')
            anchors = footer.find_elements(By.CSS_SELECTOR, 'a[href]')
            hrefs = {link.get_dom_attribute('href') for link in anchors}
            self.assertTrue({f'/{locale}/{route}' for route in routes}.union(contact).issubset(hrefs))
            self.assertTrue(footer.find_element(By.CSS_SELECTOR, 'a[download][href$="nuwa-ai-services-dm-zh-hant.png"]'))

        service = self.browser.find_element(By.CSS_SELECTOR, '#site-footer a[href="/en/service/ai-work-applications/"]')
        self.browser.execute_script('window.scrollTo(0, document.documentElement.scrollHeight)')
        service.click()
        self.wait.until(EC.url_to_be(self.baseURL + '/en/service/ai-work-applications/'))
        self.wait.until(EC.visibility_of_element_located((By.ID, 'marketing-applications')))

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
        self.browser.delete_cookie('nuwa-language')
        try:
            self._switchLocale('en')
            self.assertEqual('/en/', urlsplit(self.browser.current_url).path)
            self.assertEqual('en', self.browser.get_cookie('nuwa-language')['value'])

            self.browser.get(self.baseURL + '/zh-hant/')
            self.assertEqual('/zh-hant/', urlsplit(self.browser.current_url).path)
            self.assertEqual('en', self.browser.get_cookie('nuwa-language')['value'])

            self.browser.get(self.baseURL + '/en/service/implementation-case/?ref=locale#details')
            self._switchLocale('zh-hans')
            location = urlsplit(self.browser.current_url)
            self.assertEqual('/zh-hans/service/implementation-case/', location.path)
            self.assertEqual('ref=locale', location.query)
            self.assertEqual('details', location.fragment)
            self.assertEqual('zh-hans', self.browser.get_cookie('nuwa-language')['value'])
        finally:
            self.browser.delete_cookie('nuwa-language')

    def testReaderCanFindTheLocalizedLineLinkInTheSharedContactBar(self):
        for route, label in (
            ('/zh-hant/', 'LINE 聯絡小媧'),
            ('/zh-hant/about_us/', 'LINE 聯絡小媧'),
            ('/zh-hans/blog/', 'LINE 联系小娲'),
            ('/en/service/implementation-case/', 'Contact Xiaowa on LINE'),
        ):
            self.browser.get(self.baseURL + route)
            link = self.wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#site-header .top-bar a[data-nav-label="contact-line"]')))
            self.assertEqual(label, link.text)
            self.assertEqual('https://line.me/ti/p/dQdCsw9Tz5', link.get_dom_attribute('href'))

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
            line = self.wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '#site-header .top-bar a[data-nav-label="contact-line"]')))
            self.assertEqual('LINE 聯絡小媧', line.text)
            self.assertEqual('https://line.me/ti/p/dQdCsw9Tz5', line.get_dom_attribute('href'))

            self._switchLocale('en')
            self.assertEqual('/en/', urlsplit(self.browser.current_url).path)

            self.browser.get(self.baseURL + '/en/service/implementation-case/')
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

        contact = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '.follow-wrap a[href]')))
        header = self.browser.find_element(By.CSS_SELECTOR, '#site-header a[data-nav-label="contact-line"]')
        self.assertEqual(header.get_attribute('href'), contact.get_attribute('href'))
        self.assertEqual('LINE 聯絡小媧', contact.get_property('textContent').strip())
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, '.socials iframe'))

    def testPrimaryNavigationUsesTheLanguageOfThePage(self):
        for locale, labels in (
            ('zh-hant', ['關於我們', '部落格']),
            ('zh-hans', ['关于我们', '博客']),
            ('en', ['About', 'Blog']),
        ):
            for route in ('', 'about_us/', 'service/enterprise-ai-assistant/', 'blog/'):
                with self.subTest(locale=locale, route=route):
                    self.browser.get(self.baseURL + f'/{locale}/{route}')
                    links = self.wait.until(EC.presence_of_all_elements_located(
                        (By.CSS_SELECTOR, '#site-header .navigation-menu a[data-nav-label]')))
                    self.assertEqual(labels, [link.get_property('textContent').strip() for link in links])
                    if route == 'service/enterprise-ai-assistant/':
                        days = self.browser.find_element(By.CSS_SELECTOR, '.top-bar-item [data-business-days]')
                        self.assertEqual({'zh-hant': '週一至週五', 'zh-hans': '周一至周五',
                                          'en': 'Mon. - Fri.'}[locale], days.get_property('textContent').strip())

    def testDesktopReadersCanScanEveryPrimaryDestinationWithoutOverflow(self):
        expected = ('service/', 'service/ai-work-applications/', 'service/it-infrastructure/',
                    'service/enterprise-ai-assistant/', 'service/implementation-case/', '#pricing',
                    'about_us/', 'blog/')
        try:
            for width in (993, 1024, 1321):
                self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
                    'width': width, 'height': 850, 'deviceScaleFactor': 1, 'mobile': False})
                for locale in ('zh-hant', 'en', 'zh-hans'):
                    with self.subTest(width=width, locale=locale):
                        home = self.baseURL + f'/{locale}/'
                        self.browser.get(home)
                        self.wait.until(lambda browser: browser.execute_script(
                            'return document.fonts.status === "loaded";'))
                        links = self.wait.until(EC.visibility_of_all_elements_located(
                            (By.CSS_SELECTOR, '.nuwa-primary-menu > li > a')))
                        self.assertEqual([home + path for path in expected],
                                         [link.get_attribute('href') for link in links])
                        self.assertTrue(self.browser.execute_script(
                            'const body=document.querySelector(".navigation-body");'
                            'const menu=body.querySelector(".nuwa-primary-menu");'
                            'const logo=body.querySelector(".navigation-logo");'
                            'const search=body.querySelector(".navigation-search");'
                            'const bar=document.querySelector(".top-bar-content");'
                            'const bounds=body.getBoundingClientRect();'
                            'const items=[...menu.querySelectorAll(":scope > li > a")];'
                            'return items.every(link => link.scrollWidth <= link.clientWidth + 1) &&'
                            ' logo.getBoundingClientRect().right <= menu.getBoundingClientRect().left + 1 &&'
                            ' menu.getBoundingClientRect().right <= search.getBoundingClientRect().left + 1 &&'
                            ' search.getBoundingClientRect().right <= bounds.right + 1 &&'
                            ' bounds.right <= innerWidth + 1 &&'
                            ' [...bar.children].every(item => item.getBoundingClientRect().right <= innerWidth + 1);'),
                            'Desktop navigation, logo, search and contact bar must fit in the same row.')
                        self.assertFalse(self.browser.find_element(
                            By.CSS_SELECTOR, '.nuwa-primary-menu .nav-full-label').is_displayed())

            self.browser.get(self.baseURL + '/zh-hant/about_us/')
            header = self.browser.find_element(By.ID, 'site-header')
            brochure = header.find_element(By.CSS_SELECTOR, '.top-bar a[download]')
            self.assertEqual('/assets/nuwa-ai-services-dm-zh-hant.png', brochure.get_dom_attribute('href'))
            opener = header.find_element(By.CSS_SELECTOR, '.top-bar a[href="#contact"]')
            dialog, position = self._openConsultation(opener)
            self._closeConsultation(dialog, opener, position)
            pricing = header.find_element(By.CSS_SELECTOR, '.nuwa-primary-menu a[href="/zh-hant/#pricing"]')
            pricing.click()
            self.wait.until(EC.url_to_be(self.baseURL + '/zh-hant/#pricing'))
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testMobileReadersSeeFullServiceNamesAndCanChooseTeamAutomation(self):
        editions = (
            ('zh-hant', 'AI 可以幫我做什麼？', '資訊基礎建設與系統整合'),
            ('en', 'What can AI do for me?', 'IT infrastructure and systems integration'),
            ('zh-hans', 'AI 能帮我做什么？', '信息基础设施建设与系统集成'),
        )
        self.browser.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
            'width': 390, 'height': 844, 'deviceScaleFactor': 1, 'mobile': True})
        try:
            for locale, applications, infrastructure in editions:
                with self.subTest(locale=locale):
                    home = self.baseURL + f'/{locale}/'
                    self.browser.get(home)
                    self.wait.until(EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, '.navigation-button-toggler'))).click()
                    self.wait.until(lambda browser: browser.execute_script(
                        'return document.querySelector(".navigation-body").getBoundingClientRect().left >= -1;'))
                    menu = self.browser.find_element(By.CSS_SELECTOR, '.nuwa-primary-menu')
                    labels = menu.find_elements(By.CSS_SELECTOR, ':scope > li > a .nav-full-label')
                    self.assertEqual(applications, labels[1].text)
                    self.assertEqual(infrastructure, labels[2].text)
                    self.assertFalse(menu.find_element(By.CSS_SELECTOR, '.nav-short-label').is_displayed())
                    toggle = menu.find_element(By.CSS_SELECTOR, '[data-services-menu] > a .submenu-indicator')
                    toggle.click()
                    team = self.wait.until(EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, f'[data-services-menu] a[href="/{locale}/service/ai-team-automation/"]')))
                    team.click()
                    self.wait.until(EC.url_to_be(home + 'service/ai-team-automation/'))
        finally:
            self.browser.execute_cdp_cmd('Emulation.clearDeviceMetricsOverride', {})

    def testReaderCanChooseServicePagesFromTheMenuAndOverview(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        menu = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '[data-services-menu]')))
        ActionChains(self.browser).move_to_element(menu).perform()
        icons = menu.find_elements(By.CSS_SELECTOR, '.navigation-dropdown a > svg > use')
        self.assertEqual(['#icon-local-seo', '#icon-social-media'],
                         [icon.get_dom_attribute('href') for icon in icons])

        overview = self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '.nuwa-primary-menu > li > a[href="/zh-hant/service/"]')))
        overview.click()
        self.wait.until(EC.url_to_be(self.baseURL + '/zh-hant/service/'))

        details = self.wait.until(EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, '#service-details .info-box-content a')))
        self.assertEqual(6, len(details))
        destinations = (
            ('ai-work-applications/#staff-training', 'AI 可以幫我的公司做什麼？'),
            ('it-infrastructure/', '企業資訊基礎建設與系統整合'),
            ('enterprise-ai-assistant/', '打造專屬於企業的 AI 助理'),
            ('ai-team-automation/', 'AI 工作團隊與企業流程自動化'),
            ('implementation-case/', '企業 AI 導入案例'),
        )
        for route, expected in destinations:
            path = f'/zh-hant/service/{route}'
            self.browser.get(self.baseURL + '/zh-hant/service/')
            link = self.wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, f'main a[href="{path}"]')))
            link.click()
            self.wait.until(EC.url_to_be(self.baseURL + path))
            title = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'h1.page-title')))
            self.assertEqual(expected, title.text)
            self.assertEqual(1, len(self.browser.find_elements(By.ID, 'site-footer')))

            if route.endswith('#staff-training'):
                section = self.wait.until(EC.visibility_of_element_located((By.ID, 'staff-training')))
                self.assertEqual('讓每一位同事都能用得上 AI', section.find_element(By.CSS_SELECTOR, 'h2').text)
                self.assertIn('透過操作示範與實際演練', section.text)
                self.assertIn('即使沒有資訊背景', section.text)

        caseLabel = self.browser.find_element(By.CSS_SELECTOR, '.service-example-label')
        self.assertEqual('情境示意，非正式客戶案例', caseLabel.text)
        outcomes = self.browser.find_elements(By.CSS_SELECTOR, '#evidence .info-box-title')
        self.assertEqual(['Instagram', 'Facebook', 'Threads'],
                         [outcome.text for outcome in outcomes])
        flowHeading = self.browser.find_element(By.ID, 'case-workflow-heading')
        self.assertEqual('每個人都有一位 AI 秘書', flowHeading.text)
        steps = self.browser.find_elements(By.CSS_SELECTOR, '#case-workflow ol li')
        self.assertEqual(4, len(steps))
        self.assertIn('點頭後秘書才派工', steps[1].text)
        self.assertIn('核准後才發布', steps[3].text)
        self.assertEqual(6, len(self.browser.find_elements(By.CSS_SELECTOR, '#case-team .service-info-card')))

        brief, results = self.browser.find_elements(By.CSS_SELECTOR, '#case-review article')
        self.assertIn('工作卡就是專案管理系統裡的工單', self.browser.find_element(By.ID, 'case-workflow').text)
        self.assertIn('我們也會幫您導入', self.browser.find_element(By.ID, 'case-workflow').text)
        self.assertIn('今天下午交給您看，可以開始嗎', brief.text)
        self.assertIn('當天下午收到成果', results.text)
        self.assertIn('三篇社群貼文', results.text)
        cards = self.browser.find_elements(By.CSS_SELECTOR, '#case-board details')
        self.assertEqual(3, len(cards))
        cards[-1].find_element(By.TAG_NAME, 'summary').click()
        self.assertIn('去年合作', cards[-1].text)

        order = self.browser.find_element(By.ID, 'case-order')
        self.assertIn('簽下了這場尾牙', order.text)
        self.assertIn('交片提醒', order.text)
        self.assertIn('下一場春酒', order.text)
        order.find_element(By.TAG_NAME, 'summary').click()
        self.assertIn('最後報價', order.text)
        self.assertEqual(['客戶來源：', '發布紀錄：', '接案紀錄：'],
                         [e.text for e in order.find_elements(By.CSS_SELECTOR, 'details p strong')])
        self.assertEqual('FastFileLink（快檔連結）', order.find_element(
            By.CSS_SELECTOR, 'a[href="https://fastfilelink.com/"]').text)
        self.assertEqual(4, len(self.browser.find_elements(By.CSS_SELECTOR, '#case-method li p + p')))
        self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, 'main .counter-value, main [data-percent]'))

    def testOverviewReaderCanExploreTheAutomationArchitectureAndNextSteps(self):
        editions = (
            ('zh-hant', '雲端工作環境', '人力精簡、大量自動化', '完整 AI 自動化架構'),
            ('en', 'cloud workspace', 'lean, highly automated', 'Complete AI Automation Architecture'),
            ('zh-hans', '云端办公环境', '人员精简、高度自动化', '完整 AI 自动化架构'),
        )
        for locale, cloud, automation, architecture in editions:
            with self.subTest(locale=locale):
                overview = self.baseURL + f'/{locale}/service/'
                self.browser.get(overview)
                stones = self.wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, 'main .service-stone')))
                self.assertEqual(5, len(stones))
                self.assertIn(cloud, stones[0].text)
                self.assertIn('MCP', stones[1].text)
                self.assertIn(automation, stones[4].text)

                collaboration = self.browser.find_element(By.ID, 'collaboration')
                products = collaboration.find_elements(By.CSS_SELECTOR, '.service-info-card h3')
                self.assertEqual([architecture, 'FastFileLink', 'MailTrigger'], [product.text for product in products])
                steps = collaboration.find_elements(By.CSS_SELECTOR, '.service-more a.crumina-button')
                self.assertEqual(2, len(steps))

                destinations = (
                    ('.service-more a[href$="/implementation-case/"]', f'/{locale}/service/implementation-case/'),
                    ('.service-more a[href$="/#pricing"]', f'/{locale}/#pricing'),
                    ('.service-info-card a[href$="/ai-team-automation/"]', f'/{locale}/service/ai-team-automation/'),
                )
                for selector, route in destinations:
                    self.browser.get(overview)
                    link = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f'#collaboration {selector}')))
                    self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', link)
                    self.wait.until(lambda browser: browser.execute_script(
                        'const box = arguments[0].getBoundingClientRect();'
                        'return arguments[0].contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));', link))
                    self.assertEqual(route, link.get_dom_attribute('href'))
                    link.click()
                    self.wait.until(EC.url_to_be(self.baseURL + route))

    def testTeamReaderCanOpenTheMarketingWorkflow(self):
        self.browser.get(self.baseURL + '/zh-hant/service/ai-team-automation/')
        stages = self.wait.until(EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, '#team-operations h3')))
        self.assertEqual(['您說明目標', '您確認分工', 'AI 團隊分頭執行', '您驗收成果'],
                         [stage.text for stage in stages])

        workflow = self.browser.find_element(By.ID, 'team-operations').text
        examples = self.browser.find_elements(By.CSS_SELECTOR, '#team-operations small.service-example')
        self.assertEqual(4, len(examples))
        self.assertIn('攝影工作室', examples[0].text)
        self.assertIn('雙機拍攝', examples[2].text)
        for example in examples:
            workflow = workflow.replace(example.text, '')
        self.assertNotRegex(workflow, '尾牙|攝影|拍攝')
        self.assertNotIn('詢價', workflow)

        assist = self.browser.find_element(By.LINK_TEXT, '認識企業 AI 助理')
        self.assertEqual('/zh-hant/service/enterprise-ai-assistant/', assist.get_dom_attribute('href'))
        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, '查看 AI 行銷流程'))).click()
        self.wait.until(EC.url_to_be(self.baseURL + '/zh-hant/service/implementation-case/'))
        self.wait.until(EC.visibility_of_element_located((By.ID, 'case-workflow-heading')))

    def testHomepageReadMoreOpensTheWorkApplicationsPage(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        action = self.wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, '.ai-home-slider .swiper-slide-active .ai-hero-secondary')))
        action.click()
        self.wait.until(EC.url_to_be(self.baseURL + '/zh-hant/service/ai-work-applications/'))
        self.assertEqual(4, len(self.browser.find_elements(By.CSS_SELECTOR, '#applications .info-box-title')))

    def testServiceReaderCanEvaluateAIApplicationsAndPlatformOptions(self):
        editions = (
            ('zh-hant', '節省大量時間', '創造更多業務機會', '知識管理', 'AI 自動化團隊', '讓一個人，也能發揮一個團隊的力量。'),
            ('en', 'Save time', 'Create more business opportunities', 'knowledge management', 'AI-powered automation teams',
             'Give one person the power of a whole team.'),
            ('zh-hans', '节省大量时间', '创造更多业务机会', '知识管理', 'AI 自动化团队', '让一个人，也能发挥一个团队的力量。'),
        )
        for locale, savings, marketing, knowledge, foundation, headline in editions:
            with self.subTest(locale=locale):
                service = self.baseURL + f'/{locale}/service/'
                self.browser.get(service + 'ai-work-applications/')
                points = self.wait.until(EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, 'main section .crumina-list')))
                items = points.find_elements(By.TAG_NAME, 'li')
                self.assertEqual(5, len(items))
                self.assertIn('AI', items[0].text)
                highlights = [item.text for item in points.find_elements(By.TAG_NAME, 'strong')]
                self.assertEqual([savings, marketing], highlights)
                for item in points.find_elements(By.TAG_NAME, 'strong'):
                    copy = item.find_element(By.XPATH, '..')
                    self.assertEqual('span', copy.tag_name)
                    self.assertTrue(copy.text.startswith(item.text))
                    self.assertEqual('inline', item.value_of_css_property('display'))

                self.browser.get(service + 'it-infrastructure/')
                cards = self.wait.until(EC.visibility_of_element_located((By.ID, 'infrastructure')))
                self.assertIn(knowledge, cards.text)
                self.assertIn('ERP', cards.text)
                self.assertIn(foundation, cards.text)
                self.assertRegex(cards.text, r'[（(]MCP[）)]')

                self.browser.get(service + 'enterprise-ai-assistant/')
                main = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'main.service-page')))
                self.assertIn(headline, main.text)
                for platform, url in (('Rakazo', 'https://rakazo.com/'), ('Grok Bot', 'https://grok.com/product/bot')):
                    link = main.find_element(By.LINK_TEXT, platform)
                    self.assertEqual(url, link.get_dom_attribute('href'))
                    self.assertEqual(platform, link.find_element(By.TAG_NAME, 'strong').text)
                research = main.find_element(By.CSS_SELECTOR, 'a[href="https://company-notes.com/blog/ai-team-platform-selection/"]')
                self.assertTrue(research.is_displayed())

                sections = main.find_elements(By.CSS_SELECTOR, 'section')
                self.assertEqual('assistant-managed', sections[-1].get_dom_attribute('id'))
                action = sections[-1].find_element(By.CSS_SELECTOR, 'a[aria-haspopup="dialog"]')
                action.click()
                self.wait.until(EC.visibility_of_element_located((By.ID, 'consultation-dialog')))
                self.assertEqual(service + 'enterprise-ai-assistant/', self.browser.current_url)
                action = self.browser.find_element(By.CSS_SELECTOR, '#consultation-dialog button')
                action.click()

    def testReaderCanOpenLocalizedServicesWithoutBrokenImages(self):
        for locale, expected in (('zh-hant', '打造專屬於企業的 AI 助理'),
                                 ('en', 'Build an AI assistant for your business'),
                                 ('zh-hans', '打造企业专属 AI 助手')):
            self.browser.get(self.baseURL + f'/{locale}/service/enterprise-ai-assistant/')
            title = self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'h1.page-title')))
            self.assertEqual(expected, title.text)
            self.assertFalse(self.browser.find_elements(By.CSS_SELECTOR, 'main img[src="#"], main img[src=""]'))
            images = self.browser.find_elements(By.CSS_SELECTOR, 'main img[src]')
            self.assertTrue(images, 'The original TopTen illustrations must remain')

            for image in images:
                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', image)
                self.wait.until(lambda browser: image.get_property('complete') and
                                image.get_property('naturalWidth') > 0, image.get_attribute('src'))

    def testReaderSeesTheLocalizedHomeOfferAndIllustrativeCase(self):
        editions = (
            ('en', 'en', 'AI brings your plans to life!',
             'Illustrative scenario, not a customer case study'),
            ('zh-hans', 'zh-Hans', '一直想做的事，AI 帮您做到了！',
             '场景示意，非正式客户案例'),
        )
        for locale, language, headline, notice in editions:
            self.browser.get(self.baseURL + f'/{locale}/')
            title = self.wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, '.swiper-slide-active .slider-content-title')))
            self.assertEqual(headline, title.text)
            self.assertEqual(language, self.browser.find_element(By.TAG_NAME, 'html').get_dom_attribute('lang'))

            image = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,
                '.ai-home-slider .swiper-slide-active img[src$="/nuwa-ai-team-hero.svg"]')))
            self.wait.until(lambda browser: image.get_property('complete') and image.get_property('naturalWidth') > 0)

            nav = self.browser.find_element(By.CSS_SELECTOR, '.main-slider-slides')
            if nav.is_displayed():
                self.wait.until(lambda browser: browser.execute_script(
                    'const image = document.querySelector(".ai-home-slider .swiper-slide-active .slider-thumb img");'
                    'return image.complete && image.naturalWidth > 0 && '
                    'image.getBoundingClientRect().bottom <= arguments[0].getBoundingClientRect().top;', nav))

            pricing = self.browser.find_element(By.ID, 'pricing')
            cards = pricing.find_elements(By.CSS_SELECTOR, '.crumina-pricing-tables-item')
            self.assertEqual(3, len(cards))

            for card, price in zip(cards[1:], ('NT$29,800', 'NT$12,800'), strict=True):
                self.browser.execute_script('arguments[0].scrollIntoView({block: "center"})', card)
                rate = card.find_element(By.CSS_SELECTOR, '.rate')
                self.wait.until(lambda browser: rate.is_displayed() and price in rate.text)
                self.assertIn(price, rate.text)

            self.browser.get(self.baseURL + f'/{locale}/service/implementation-case/')
            example = self.wait.until(EC.visibility_of_element_located(
                (By.CSS_SELECTOR, '.service-example-label')))
            self.assertEqual(notice, example.text)

    def testReaderCanReadTheOriginalThemeFont(self):
        self.browser.get(self.baseURL + '/zh-hant/')
        loaded = self.browser.execute_async_script(
            "const done = arguments[0]; document.fonts.load('400 16px Roboto', 'Nuwa')"
            '.then(faces => done(faces.length > 0 && faces.every(face => face.status === "loaded")))'
            '.catch(() => done(false));')
        self.assertTrue(loaded, 'The original theme font must load in the reader browser')
