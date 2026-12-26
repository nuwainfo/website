"""Generate locale-specific routes and finalize page navigation."""

import hashlib
import shutil
from urllib.parse import quote, unquote, urljoin, urlsplit, urlunsplit

from BlogChrome import BlogChrome
from HTMLDocument import HTMLDocument
from PublicSite import HeaderPresentation, ReaderForms


class BusinessHoursPresentation:
    _WEEKDAYS = {'zh-hant': '週一至週五', 'zh-hans': '周一至周五'}

    @classmethod
    def localize(cls, document, locale):
        weekdays = cls._WEEKDAYS.get(locale.key)
        if weekdays is None:
            return

        for label in document.select('[data-business-days]'):
            label.string = weekdays


class PageNavigation:
    """Applies locale links, forms, sidebar, social actions and language switcher to a document."""

    SCRIPT_SRC = '/static/js/locale-switcher.js'

    def __init__(self, site, routes, sidebar, social, *, switcherScript, plannedRoutes=(), articleRoutes=None):
        self.site = site
        self.routes = routes
        self.config = routes.config
        self.sidebar = sidebar
        self.social = social
        self.switcherScript = switcherScript
        self.plannedRoutes = frozenset(unquote(route) for route in plannedRoutes)
        self.articleRoutes = {key: frozenset(unquote(route) for route in routes)
                              for key, routes in (articleRoutes or {}).items()}
        self.knownArticles = frozenset().union(*self.articleRoutes.values())

    def _exists(self, path):
        decoded = unquote(path)
        if decoded in self.plannedRoutes:
            return True

        target = self.site / decoded.lstrip('/')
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

    def _applySwitcher(self, document, relative, locale):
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

        route = unquote(current.path[len(locale.path):])
        for choice in self.config.locales.values():
            path = self.config.pathForLocale(current.path, choice.key)
            samePage = self._exists(path)
            if route in self.knownArticles and choice.key != locale.key:
                samePage = samePage and route in self.articleRoutes.get(choice.key, ())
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

        if document.select_one(f'script[src="{self.switcherScript}"]') is None:
            script = document.new_tag('script', src=self.switcherScript, defer=True, attrs={
                'data-language-cookie': self.config.languagePreferenceCookie})
            document.body.append(script)

    def applyDocument(self, document, relative, locale):
        if not document.html or HTMLDocument.isRefreshRedirect(document):
            return False

        document.html['data-site-locale'] = locale.key
        HeaderPresentation.localize(document, locale)
        BusinessHoursPresentation.localize(document, locale)
        ReaderForms.localize(document, locale)
        self._localizeLinks(document, relative, locale)
        self.sidebar.applyDocument(document, locale)
        self.social.applyDocument(document, relative, locale)
        if relative.startswith(locale.prefix + '/blog/'):
            BlogChrome.localize(document, locale)

        self._applySwitcher(document, relative, locale)

        return True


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

    def installSwitcher(self):
        source = (self.root / 'hosting/locale-switcher.js').read_bytes()
        script = self.site / PageNavigation.SCRIPT_SRC.lstrip('/')
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_bytes(source)

        version = hashlib.sha256(source).hexdigest()[:12]
        return f'{PageNavigation.SCRIPT_SRC}?v={version}'

    def applyNavigation(self, navigation, *, skipPaths=frozenset()):
        for locale in self.config.locales.values():
            for page in (self.site / locale.prefix).rglob('*.html'):
                if not page.is_file():
                    continue

                relative = page.relative_to(self.site).as_posix()
                if relative in skipPaths:
                    continue

                document = HTMLDocument.read(page)
                if navigation.applyDocument(document, relative, locale):
                    HTMLDocument.write(page, document)
