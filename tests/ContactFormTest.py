"""A person can send an inquiry from the published site without leaving the page."""

from email import message_from_string, policy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from nuwa_cms.ContactFormFixture import ContactFormFixture
from nuwa_cms.testing import BrowserTestBase
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC


class ContactWorkerServer:
    def __init__(self, root):
        self.root = root
        self.directory = TemporaryDirectory()
        self.process = None

    def start(self):
        fixture = Path(self.directory.name) / 'fixture.js'
        fixture.write_text(ContactFormFixture().source, encoding='utf-8')
        self.process = subprocess.Popen(['node', 'tests/ContactWorkerServer.mjs', str(fixture)],
                                        cwd=self.root, stdout=subprocess.PIPE, text=True)
        try:
            self.url = f'http://127.0.0.1:{int(self.process.stdout.readline().strip())}'
        except ValueError:
            self.stop()
            raise

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process.wait(timeout=5)
            self.process.stdout.close()

        self.directory.cleanup()


class ContactFormTest(BrowserTestBase):
    siteDirectory = Path(__file__).resolve().parents[1] / 'site'
    pageLoadStrategy = 'eager'

    @classmethod
    def createServer(cls):
        return ContactWorkerServer(cls.siteDirectory.parent)

    def _openForm(self, locale):
        self.browser.get(self.baseURL + f'/{locale}/service/ai-work-applications/')
        # This is the external widget boundary; the generated site's form controller and Worker remain real.
        self.browser.execute_script("""
            window.turnstile = {
                render(container, options) {
                    const button = document.createElement('button');
                    button.type = 'button';
                    button.textContent = 'Verify (test)';
                    button.id = 'fixture-verification';
                    button.dataset.size = options.size;
                    button.style.width = options.size === 'compact' ? '150px' : '300px';
                    button.onclick = () => options.callback(crypto.randomUUID());
                    container.append(button);
                    return 'fixture-widget';
                },
                reset() {},
            };
        """)
        opener = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'main a[href="#contact"]')))
        self.browser.execute_script('arguments[0].scrollIntoView({block: "center", behavior: "instant"})', opener)
        self.wait.until(EC.element_to_be_clickable(opener)).click()
        panel = self.wait.until(EC.visibility_of_element_located((By.ID, 'contact-form-panel')))
        panel.find_element(By.TAG_NAME, 'summary').click()
        self.wait.until(EC.visibility_of_element_located((By.ID, 'fixture-verification')))

        return panel.find_element(By.TAG_NAME, 'form')

    def _mailbox(self):
        with urlopen(self.baseURL + '/__test/mailbox', timeout=5) as response:
            return json.load(response)

    def testReaderContactsNuwaInTheirLanguageAndStaffReceivesMessage(self):
        for locale, width, name, message, success in (
            ('zh-hant', 1280, '王小明', '請問如何導入 AI？', '訊息已送出'),
            ('en', 390, 'Alex Reader', 'Can AI help our team?', 'Your message has been sent'),
            ('zh-hans', 390, '李明', '咨询企业自动化', '消息已提交'),
        ):
            with self.subTest(locale=locale):
                self.browser.set_window_size(width, 900)
                form = self._openForm(locale)
                url = self.browser.current_url
                before = len(self._mailbox())
                submit = form.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
                self.assertFalse(submit.is_enabled())

                for field, value in (('name', name), ('email', 'reader@example.net'), ('message', message)):
                    form.find_element(By.NAME, field).send_keys(value)

                verify = form.find_element(By.ID, 'fixture-verification')
                expectedSize = self.browser.execute_script(
                    'return arguments[0].parentElement.clientWidth >= 300 ? "flexible" : "compact";', verify)
                self.assertEqual(expectedSize, verify.get_dom_attribute('data-size'))
                verify.click()
                self.assertTrue(submit.is_enabled())
                submit.click()
                self.wait.until(lambda _browser: success in form.find_element(By.CSS_SELECTOR, '[role="status"]').text)
                self.assertEqual(url, self.browser.current_url)
                self.assertEqual('', form.find_element(By.NAME, 'message').get_property('value'))

                mailbox = self._mailbox()
                self.assertEqual(before + 1, len(mailbox))
                self.assertIn('Reply-To: <reader@example.net>', mailbox[-1]['headers'])
                self.assertIn(message, mailbox[-1]['body'])
                subject = message_from_string(mailbox[-1]['headers'], policy=policy.default)['Subject']
                self.assertEqual('[女媧資訊 · 預覽站] 官網聯絡表單', str(subject))
                self.assertIn('來源頁面: ' + url, mailbox[-1]['body'])
                self.assertIn('來源網站: 女媧資訊 · 預覽站', mailbox[-1]['body'])
                self.assertRegex(mailbox[-1]['body'], r'提交時間: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \(Asia/Taipei, GMT\+8\)')

                self.assertTrue(self.browser.execute_script(
                    'return document.documentElement.scrollWidth <= innerWidth && '
                    'arguments[0].scrollWidth <= arguments[0].clientWidth;', form))

    def testDeliveryFailureRetainsInquiryForRetryAndOtherContactOptions(self):
        self.browser.set_window_size(1280, 900)
        form = self._openForm('en')
        for field, value in (('name', 'Alex Reader'), ('email', 'reader@example.net'), ('message', 'A test inquiry')):
            form.find_element(By.NAME, field).send_keys(value)

        with urlopen(self.baseURL + '/__test/reject', timeout=5) as response:
            self.assertEqual(204, response.status)

        before = len(self._mailbox())
        form.find_element(By.ID, 'fixture-verification').click()
        form.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
        self.wait.until(lambda _browser: 'SMTP_DATA_550' in form.find_element(By.CSS_SELECTOR, '[role="status"]').text)
        self.assertIn('could not be sent', form.find_element(By.CSS_SELECTOR, '[role="status"]').text)

        self.assertEqual(before, len(self._mailbox()))
        self.assertEqual('A test inquiry', form.find_element(By.NAME, 'message').get_property('value'))
        self.assertTrue(self.browser.find_element(By.CSS_SELECTOR, '#consultation-dialog a[href^="mailto:"]').is_displayed())
