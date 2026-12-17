"""Apply corporate-site presentation policies to the generated pages."""

import re
import shutil
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

from LegacyRoutes import LegacyRoutes


class CommercePresentation:
    RETIRED = {'shop', 'accounts', 'basket', 'checkout', 'captcha', 'cdn-cgi'}
    LOCALES = {'zh', 'zh-hant', 'zh-hans', 'en'}
    ORIGIN = LegacyRoutes.ORIGIN
    PURCHASE_PLANS = {'starter_4': 'starter', 'growth_3': 'growth',
                      'enterprise_5': 'enterprise'}
    WIDGETS = '.login-block, .navigation-shop-cart-wrapper, .w-login'

    @classmethod
    def _localParts(cls, value, relative):
        url = urlsplit(urljoin(cls.ORIGIN + '/' + relative, value))
        if url.netloc != 'www.nuwainfo.com':
            return []

        parts = unquote(url.path).strip('/').split('/')
        if parts and parts[0] in cls.LOCALES:
            return parts[1:]

        return parts

    @classmethod
    def isRetired(cls, value, relative):
        parts = cls._localParts(value, relative)
        return bool(parts and parts[0] in cls.RETIRED)

    @classmethod
    def _purchasePlan(cls, anchor, relative):
        if 'crumina-button' not in anchor.get('class', []):
            return None

        parts = cls._localParts(anchor['href'], relative)
        if len(parts) >= 3 and parts[:2] == ['shop', 'catalogue']:
            return cls.PURCHASE_PLANS.get(parts[2])

        return None

    @classmethod
    def _removeLinks(cls, document, relative):
        for anchor in document.select('a[href]'):
            if not cls.isRetired(anchor['href'], relative):
                continue

            plan = cls._purchasePlan(anchor, relative)
            if plan:
                del anchor['href']
                anchor['data-purchase-plan'] = plan
                anchor['aria-disabled'] = 'true'
                anchor['role'] = 'link'
                continue

            parent = anchor.find_parent('li') if 'navigation-link' in anchor.get('class', []) else None
            (parent or anchor).decompose()

    @classmethod
    def apply(cls, document, relative):
        for node in document.select(cls.WIDGETS):
            node.decompose()

        cls._removeLinks(document, relative)

        for form in document.select('form'):
            if cls.isRetired(form.get('action', ''), relative) or form.select_one('input[type="password"]'):
                form.decompose()

        for node in document.select('script[src], link[href]'):
            value = node.get('src', node.get('href', ''))
            if '/static/oscar/' in value or '/cdn-cgi/' in value or 'd.line-scdn.net/' in value:
                node.decompose()

    @classmethod
    def removePages(cls, site):
        for folder in ('', *sorted(cls.LOCALES)):
            for name in cls.RETIRED:
                path = site / folder / name
                if path.is_dir():
                    shutil.rmtree(path)


class ReaderForms:
    SEARCH_PATH = '/zh-hant/blog/search/'

    @classmethod
    def _configureSearch(cls, form):
        form['action'] = cls.SEARCH_PATH
        form['method'] = 'get'

        field = form.select_one('input[type="text"], input[type="search"]')
        if field:
            field['name'] = 'q'

        for hidden in form.select('input[type="hidden"]'):
            hidden.decompose()

    @classmethod
    def _replaceNewsletter(cls, document, form):
        replacement = document.new_tag('p')
        link = document.new_tag('a', href='/zh-hant/feed.xml')
        link.string = 'RSS 文章訂閱'
        replacement.append(link)
        form.replace_with(replacement)

    @classmethod
    def apply(cls, document):
        for node in document.select('.crumina-language-switcher'):
            node.decompose()

        for form in document.select('form'):
            action = form.get('action', '')
            if '/i18n/setlang/' in action:
                form.decompose()
            elif '/blog/search/' in action or 'search-popup-form' in form.get('class', []):
                cls._configureSearch(form)
            elif '/landing/email' in action:
                cls._replaceNewsletter(document, form)

        for node in document.select('input[name="csrfmiddlewaretoken"]'):
            node.decompose()


class PublicSite:
    def __init__(self, site, routes):
        self.site = site
        self.routes = routes

    def apply(self):
        CommercePresentation.removePages(self.site)

        for page in self.site.rglob('*.html'):
            if not page.is_file():
                continue

            relative = page.relative_to(self.site).as_posix()
            if not relative.startswith(('zh-hant/', 'en/', 'zh-hans/')):
                continue

            document = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
            if document.find('meta', attrs={'http-equiv': re.compile('^refresh$', re.I)}):
                continue

            CommercePresentation.apply(document, relative)
            ReaderForms.apply(document)
            self.routes.rewriteLinks(document, relative)
            page.write_text(str(document), encoding='utf-8')
