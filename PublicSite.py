"""Prepare the captured public website for standalone static hosting."""

from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


class PublicSite:
    RETIRED = {'shop', 'accounts', 'basket', 'checkout', 'captcha', 'cdn-cgi'}
    LOCALES = {'zh', 'zh-hant', 'zh-hans', 'en'}
    ORIGIN = 'https://www.nuwainfo.com'
    PURCHASE_PLANS = {'starter_4': 'starter', 'growth_3': 'growth', 'enterprise_5': 'enterprise'}

    @classmethod
    def purchasePlan(cls, anchor, relative):
        if 'crumina-button' not in anchor.get('class', []):
            return None
        url = urlsplit(urljoin(cls.ORIGIN + '/' + relative, anchor.get('href', '')))
        if url.netloc != 'www.nuwainfo.com':
            return None
        parts = unquote(url.path).strip('/').split('/')
        if parts and parts[0] in cls.LOCALES:
            parts = parts[1:]
        if len(parts) in (3, 4) and parts[:2] == ['shop', 'catalogue']:
            return cls.PURCHASE_PLANS.get(parts[2])
        return None

    @classmethod
    def isRetired(cls, value, relative='zh-hant/index.html'):
        url = urlsplit(urljoin(cls.ORIGIN + '/' + relative, value))
        if url.netloc != 'www.nuwainfo.com':
            return False
        parts = unquote(url.path).strip('/').split('/')
        if parts and parts[0] in cls.LOCALES:
            parts = parts[1:]
        return bool(parts and parts[0] in cls.RETIRED)

    @classmethod
    def cleanPage(cls, html, relative):
        document = BeautifulSoup(html, 'html.parser')
        for node in document.select('.login-block, .navigation-shop-cart-wrapper, .w-login, .crumina-language-switcher'):
            node.decompose()
        for anchor in document.select('a[href]'):
            if cls.isRetired(anchor['href'], relative):
                plan = cls.purchasePlan(anchor, relative)
                if plan:
                    # Preserve the plan CTA until its independent shop URL is configured.
                    del anchor['href']
                    anchor['data-purchase-plan'] = plan
                    anchor['aria-disabled'] = 'true'
                    anchor['role'] = 'link'
                    continue
                parent = anchor.find_parent('li') if 'navigation-link' in anchor.get('class', []) else None
                (parent or anchor).decompose()
        for form in document.select('form'):
            action = form.get('action', '')
            if cls.isRetired(action, relative) or form.select_one('input[type="password"]'):
                form.decompose()
                continue
            if '/i18n/setlang/' in action:
                form.decompose()
                continue
            if '/blog/search/' in action or 'search-popup-form' in form.get('class', []):
                form['action'] = '/zh-hant/blog/search/'
                form['method'] = 'get'
                field = form.select_one('input[type="text"], input[type="search"]')
                if field:
                    field['name'] = 'q'
                for hidden in form.select('input[type="hidden"]'):
                    hidden.decompose()
            elif '/landing/email' in action:
                # A static publication can expose its subscription feed directly.
                widget = form.find_parent(class_='w-newsletter')
                target = widget or form
                replacement = document.new_tag('p')
                link = document.new_tag('a', href='/zh-hant/feed.xml')
                link.string = 'RSS 文章訂閱'
                replacement.append(link)
                target.replace_with(replacement)
        for node in document.select('input[name="csrfmiddlewaretoken"]'):
            node.decompose()
        for node in document.select('script[src], link[href]'):
            value = node.get('src', node.get('href', ''))
            if '/static/oscar/' in value or '/cdn-cgi/' in value:
                node.decompose()
        return str(document)

    @classmethod
    def apply(cls, site):
        for folder in ('', *sorted(cls.LOCALES)):
            for name in cls.RETIRED:
                path = site / folder / name
                if path.is_dir():
                    shutil.rmtree(path)
        for path in site.rglob('*.html'):
            if not path.is_file():
                continue
            relative = path.relative_to(site).as_posix()
            if not relative.startswith(('zh-hant/', 'en/', 'zh-hans/')):
                continue
            original = path.read_text(encoding='utf-8')
            if re.search(r'<(?:meta|META)[^>]+http-equiv=["\']?refresh', original, re.I):
                continue
            path.write_text(cls.cleanPage(original, relative), encoding='utf-8')
