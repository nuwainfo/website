"""Compile the captured public URLs into a Pages edge routing table."""

import json
import re
from urllib.parse import quote, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup


class LegacyRoutes:
    ORIGIN = 'https://www.nuwainfo.com'
    MIRROR = re.compile(r'<!-- Mirrored from (.*?) by HTTrack')
    PAGE_QUERY = re.compile(r'page=[1-9][0-9]*')

    @staticmethod
    def _cleanAssetPath(relative):
        if relative == 'index.html':
            return '/'

        if relative.endswith('/index.html'):
            return '/' + relative.removesuffix('index.html')

        return '/' + relative.removesuffix('.html')

    @classmethod
    def _capturedURL(cls, html):
        match = cls.MIRROR.search(html)
        if match:
            return urlsplit(match.group(1))

        return None

    @classmethod
    def _pageKey(cls, url):
        return unquote(url.path) + '?' + url.query

    def __init__(self, site, config, policy):
        self.site = site
        self.config = config
        self.policy = policy
        self.pages = {}
        self.aliases = {}
        self.captureLinks = {}
        self.listingPages = {}
        self.listingPaths = set()
        self.generatedFiles = set()

    def _addPage(self, relative, url):
        if not url or not self.PAGE_QUERY.fullmatch(url.query):
            return

        key = self._pageKey(url)
        if key in self.pages:
            raise ValueError(f'Duplicate captured page URL: {key}')

        self.pages[key] = quote(self._cleanAssetPath(relative), safe='/')
        self.captureLinks['/' + relative] = quote(unquote(url.path), safe='/') + '?' + url.query

    def _recordOldCaptureLink(self, relative, url):
        if not url or not self.PAGE_QUERY.fullmatch(url.query):
            return

        default = self.config.locales[self.config.defaultLocale]
        path = default.path + unquote(url.path).removeprefix('/zh/')
        self.captureLinks['/' + relative] = quote(path, safe='/') + '?' + url.query

    def _addAlias(self, relative, html, url):
        if not url or url.query:
            return

        document = BeautifulSoup(html, 'html.parser')
        refresh = document.find('meta', attrs={'http-equiv': re.compile('^refresh$', re.I)})
        if not refresh:
            return

        target = re.search(r'URL=(.+)', refresh['content'], re.I)
        if not target:
            raise ValueError(f'Invalid captured redirect: {relative}')

        resolved = urlsplit(urljoin(self.ORIGIN + '/' + relative, target.group(1)))
        if resolved.netloc != url.netloc:
            raise ValueError(f'Unexpected external redirect: {relative}')

        path = self._cleanAssetPath(unquote(resolved.path).lstrip('/'))
        query = '?' + resolved.query if resolved.query else ''
        self.aliases[unquote(url.path)] = quote(path, safe='/') + query

    def collect(self):
        for page in sorted(self.site.rglob('*.html')):
            if not page.is_file():
                continue

            relative = page.relative_to(self.site).as_posix()
            html = page.read_text(encoding='utf-8')
            url = self._capturedURL(html)

            if relative.startswith(('static/', 'media/')):
                page.unlink()
                continue

            if relative.startswith(self.config.locales[self.config.defaultLocale].prefix + '/blog/'):
                self._addPage(relative, url)
                # Captured Blog error documents contain no original-URL annotation.
                if not url and relative.endswith('/index.html'):
                    page.unlink()
                    continue

            if relative.startswith('zh/blog/'):
                self._recordOldCaptureLink(relative, url)

            if relative == 'index.html' or relative.startswith(('zh/', 'service/')):
                self._addAlias(relative, html, url)

    def rewriteLinks(self, document, relative):
        for anchor in document.select('a[href]'):
            value = anchor['href']
            if not value or value.startswith('#'):
                continue

            resolved = urlsplit(urljoin(self.ORIGIN + '/' + relative, value))
            if resolved.netloc != 'www.nuwainfo.com':
                continue

            sourcePath = self.config.pathForLocale(unquote(resolved.path), self.config.defaultLocale)
            target = self.captureLinks.get(sourcePath)
            if target:
                locale = self.config.localeForPath('/' + relative)
                anchor['href'] = self.config.pathForLocale(target, locale.key)
                if resolved.fragment:
                    anchor['href'] += '#' + resolved.fragment

                continue

            # Root-absolute canonical paths also work when a query page is served
            # at its original URL instead of its capture-specific filename.
            if resolved.path.endswith('/index.html'):
                path = resolved.path.removesuffix('index.html')
                anchor['href'] = path + ('?' + resolved.query if resolved.query else '')
                if resolved.fragment:
                    anchor['href'] += '#' + resolved.fragment

    def registerListing(self, locale, group, number):
        route = locale.path + group
        self.listingPaths.add(route)
        defaultPath = self.config.pathForLocale(route, self.config.defaultLocale)
        key = route + f'?page={number}'

        if number == 1:
            path = self.site / locale.prefix / group / 'index.html'
        else:
            target = self.pages.get(defaultPath + f'?page={number}')
            if target:
                relative = unquote(self.config.pathForLocale(target, locale.key)).lstrip('/')
                path = self.site / relative
                if path.is_dir():
                    path /= 'index.html'
                elif not path.is_file():
                    path = path.with_suffix('.html')
            else:
                path = self.site / locale.prefix / group / f'index-page-{number}.html'

        relative = path.relative_to(self.site).as_posix()
        self.generatedFiles.add(relative)
        self.listingPages[key] = quote(self._cleanAssetPath(relative), safe='/')
        if number != 1:
            self.captureLinks['/' + relative] = quote(route, safe='/') + f'?page={number}'

        return path

    def finishListings(self):
        for target in self.pages.values():
            for locale in self.config.locales.values():
                path = self.site / unquote(self.config.pathForLocale(target, locale.key)).lstrip('/')
                if path.is_dir():
                    path /= 'index.html'
                elif not path.is_file():
                    path = path.with_suffix('.html')

                if path.is_file() and path.relative_to(self.site).as_posix() not in self.generatedFiles:
                    path.unlink()

    def publicURL(self, relative):
        direct = self.captureLinks.get('/' + relative)
        if direct:
            return direct

        sourcePath = self.config.pathForLocale('/' + relative, self.config.defaultLocale)
        target = self.captureLinks.get(sourcePath)
        if target:
            locale = self.config.localeForPath('/' + relative)
            return self.config.pathForLocale(target, locale.key)

        return quote(self._cleanAssetPath(relative), safe='/')

    def writeWorker(self, root, *, production=False):
        template = (root / 'hosting/worker.js').read_text(encoding='utf-8')
        retired = [locale.path + route for locale in self.config.locales.values()
                   for route in sorted(self.policy.retired)]
        redirects = {locale.path + source: locale.path + target
                     for locale in self.config.locales.values()
                     for source, target in self.policy.redirects.items()}

        default = self.config.locales[self.config.defaultLocale]
        redirects.update({'/' + source: default.path + self.policy.redirects[source]
                          for source in self.policy.rootAliases})

        data = json.dumps({'pages': self.listingPages, 'listingPaths': sorted(self.listingPaths),
                           'retired': retired, 'redirects': redirects,
                           'canonicalHost': urlsplit(self.config.siteURL).hostname,
                           'aliases': self.aliases,
                           'localePrefixes': [locale.prefix for locale in self.config.locales.values()]},
                          ensure_ascii=True, sort_keys=True)

        (self.site / '_worker.js').write_text(
            template.replace('/* ROUTE_TABLE */ null', data)
            .replace('/* PRODUCTION */ false', json.dumps(production)), encoding='utf-8')
