"""Generate locale-specific routes from the shared migration baseline."""

import re
import shutil
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup


class LocalePages:
    def __init__(self, root, site, routes):
        self.root = root
        self.site = site
        self.routes = routes
        self.config = routes.config
        self.fallbackPaths = set()

    def copyBaseline(self):
        default = self.config.locales[self.config.defaultLocale]
        source = self.site / default.prefix
        pages = sorted(page for page in source.rglob('*.html') if page.is_file())

        for locale in self.config.locales.values():
            if locale.key == default.key:
                continue

            for page in pages:
                target = self.site / locale.prefix / page.relative_to(source)
                if target.exists():
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(page, target)
                self.fallbackPaths.add(target.relative_to(self.site).as_posix())

    def _exists(self, path):
        target = self.site / unquote(path).lstrip('/')
        if path.endswith('/'):
            return (target / 'index.html').is_file()

        return target.is_file() or (target / 'index.html').is_file() or target.with_suffix('.html').is_file()

    def _localizeLinks(self, document, relative, locale):
        base = self.routes.ORIGIN + '/' + relative
        baseTag = document.select_one('base[href]')
        if baseTag:
            base = urljoin(base, baseTag['href'])

        for anchor in document.select('a[href]'):
            href = anchor['href']
            if not href or href.startswith('#'):
                continue

            resolved = urlsplit(urljoin(base, href))
            if resolved.netloc != urlsplit(self.routes.ORIGIN).netloc:
                continue

            path = unquote(resolved.path)
            if path.startswith('/zh/'):
                path = self.config.locales[self.config.defaultLocale].path + path[len('/zh/'):]

            if path in ('/', '/index.html'):
                localized = locale.path
            else:
                localized = self.config.pathForLocale(path, locale.key)

            sourceLocale = self.config.localeForPath(localized)
            if sourceLocale is None:
                continue

            route = localized[len(sourceLocale.path):]
            target = self.routes.policy.redirects.get(route)
            if target and '#' not in target:
                localized = locale.path + target

            if not self._exists(localized):
                continue

            anchor['href'] = urlunsplit(('', '', quote(localized, safe='/'),
                                       resolved.query, resolved.fragment))

    def _switcher(self, document, relative, locale):
        switcher = document.select_one('.crumina-language-switcher')
        if switcher is None:
            return

        switcher.clear()
        toggle = document.new_tag('a', attrs={
            'class': 'btn dropdown-toggle', 'href': '#', 'id': 'dropdownMenuLink',
            'data-toggle': 'dropdown', 'role': 'button', 'data-locale-menu': '',
            'aria-haspopup': 'true', 'aria-expanded': 'false'})
        toggle.string = self.config.languageMenuLabels[locale.key]
        switcher.append(toggle)

        menu = document.new_tag('div', attrs={'class': 'dropdown-menu',
                                               'aria-labelledby': toggle['id']})
        current = urlsplit(self.routes.publicURL(relative))

        for choice in self.config.locales.values():
            path = self.config.pathForLocale(current.path, choice.key)
            samePage = self._exists(path)
            if not samePage:
                path = choice.path + 'blog/' if '/blog/' in current.path else choice.path

            query = current.query if samePage else ''
            link = document.new_tag('a', attrs={
                'class': 'dropdown-item', 'href': urlunsplit(('', '', path, query, '')),
                'data-locale-link': choice.key, 'lang': choice.language})
            if samePage:
                link['data-preserve-location'] = ''
            if choice.key == locale.key:
                link['aria-current'] = 'true'

            link.string = self.config.localeLabels[choice.key]
            menu.append(link)

        switcher.append(menu)
        script = document.new_tag('script', src='/static/js/locale-switcher.js', defer=True)
        document.body.append(script)

    def applyNavigation(self, sidebar, social):
        script = self.site / 'static/js/locale-switcher.js'
        shutil.copyfile(self.root / 'hosting/locale-switcher.js', script)

        for locale in self.config.locales.values():
            for page in (self.site / locale.prefix).rglob('*.html'):
                if not page.is_file():
                    continue

                relative = page.relative_to(self.site).as_posix()
                document = BeautifulSoup(page.read_text(encoding='utf-8'), 'html.parser')
                if not document.html or document.find('meta', attrs={'http-equiv': re.compile('^refresh$', re.I)}):
                    continue

                document.html['data-site-locale'] = locale.key
                self._localizeLinks(document, relative, locale)
                sidebar.applyDocument(document, locale)
                social.applyDocument(document, relative, locale)
                self._switcher(document, relative, locale)
                page.write_text(str(document), encoding='utf-8')
