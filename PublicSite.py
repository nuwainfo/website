"""Apply corporate-site presentation policies to the generated pages."""

import re
from urllib.parse import unquote, urljoin, urlsplit

from HTMLDocument import HTMLDocument
from LegacyRoutes import LegacyRoutes
from strip_blog_engagement import BlogEngagement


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
                section = anchor.find_parent('section')
                if section:
                    section['id'] = 'pricing'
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


class HeaderPresentation:
    _NAVIGATION_LABELS = {
        'zh-hant': {'about': '關於我們', 'blog': '部落格', 'contact-line': 'LINE 聯絡小媧'},
        'zh-hans': {'about': '关于我们', 'blog': '博客', 'contact-line': 'LINE 联系小娲'},
        'en': {'about': 'About', 'blog': 'Blog', 'contact-line': 'Contact Xiaowa on LINE'},
    }

    @classmethod
    def localize(cls, document, locale):
        for selector in ('.navigation-header a.site-logo', '.navigation-body-header a.site-logo'):
            logo = document.select_one(selector)
            if logo is not None:
                logo['href'] = locale.path

        labels = cls._NAVIGATION_LABELS.get(locale.key, {})
        for link in document.select('#site-header a[data-nav-label]'):
            label = labels.get(link['data-nav-label'])
            if label is not None:
                link.string = label

    @classmethod
    def apply(cls, document, locale):
        desktop = document.select_one('.navigation-body-header .navigation-logo')
        mobile = document.select_one('.navigation-header .navigation-logo')
        if desktop is None or mobile is None:
            return

        brand = desktop.select_one('img')
        image = mobile.select_one('img')
        image['src'] = brand['src']
        image['alt'] = desktop.select_one('.logo-title').get_text(' ', strip=True)
        for field in ('.logo-title', '.logo-sub-title'):
            mobile.select_one(field).string = desktop.select_one(field).get_text(' ', strip=True)

        cls.localize(document, locale)

        toolbar = document.select_one('#top-bar-js')
        if toolbar:
            toolbar['title'] = 'Language and contact information'
            toolbar['aria-label'] = toolbar['title']


class ReaderForms:
    @staticmethod
    def localize(document, locale):
        for form in document.select('form'):
            if form.get('action', '').endswith('/blog/search/'):
                form['action'] = locale.path + 'blog/search/'

        for link in document.select('a[href]'):
            href = link['href']
            if href.startswith('/') and href.endswith('/feed.xml'):
                link['href'] = locale.path + 'feed.xml'

    @classmethod
    def _configureSearch(cls, form, locale):
        form['action'] = locale.path + 'blog/search/'
        form['method'] = 'get'

        field = form.select_one('input[type="text"], input[type="search"]')
        if field:
            field['name'] = 'q'

        for hidden in form.select('input[type="hidden"]'):
            hidden.decompose()

    @classmethod
    def _replaceNewsletter(cls, document, form, locale):
        widget = form.find_parent(class_='w-newsletter')
        if widget:
            heading = widget.select_one('.heading-title')
            if heading:
                heading.string = 'RSS'

        replacement = document.new_tag('p')
        link = document.new_tag('a', href=locale.path + 'feed.xml')
        link.string = 'RSS 文章訂閱'
        replacement.append(link)
        form.replace_with(replacement)

    @classmethod
    def apply(cls, document, locale):
        for form in document.select('form'):
            action = form.get('action', '')
            if '/i18n/setlang/' in action:
                form.decompose()
            elif '/blog/search/' in action or 'search-popup-form' in form.get('class', []):
                cls._configureSearch(form, locale)
            elif '/landing/email' in action:
                cls._replaceNewsletter(document, form, locale)

        for node in document.select('input[name="csrfmiddlewaretoken"]'):
            node.decompose()


class PublicSite:
    _IMAGE_LINK_OVERRIDE = re.sub(r'\s+', '', """
        document.addEventListener("DOMContentLoaded", function () {
            document.querySelectorAll("a").forEach(function (link) {
                if (link.querySelector("img")) {
                    link.setAttribute("href", "#");
                }
            });
        });
    """)

    @classmethod
    def _restoreImageNavigation(cls, document):
        for script in document.select('script:not([src])'):
            source = re.sub(r'\s+', '', script.get_text())
            if source == cls._IMAGE_LINK_OVERRIDE:
                script.decompose()

    def __init__(self, site, routes):
        self.site = site
        self.routes = routes

    def _repairImages(self, document):
        for image in document.select('img[src]'):
            source = image['src'].strip()
            hasDeferredSource = any(image.get(key) for key in ('srcset', 'data-src', 'data-srcset'))
            if source in self.routes.policy.unavailableImages or (source in ('', '#') and not hasDeferredSource):
                image.decompose()

    def apply(self, pages):
        for page in pages:
            if not page.is_file():
                continue

            relative = page.relative_to(self.site).as_posix()
            locale = self.routes.config.localeForPath('/' + relative)
            if locale is None:
                continue

            document = HTMLDocument.read(page)
            if HTMLDocument.isRefreshRedirect(document):
                continue

            BlogEngagement.applyDocument(document, relative)
            CommercePresentation.apply(document, relative)
            ReaderForms.apply(document, locale)
            HeaderPresentation.apply(document, locale)
            self.routes.rewriteLinks(document, relative)
            self._restoreImageNavigation(document)
            self._repairImages(document)

            HTMLDocument.write(page, document)
