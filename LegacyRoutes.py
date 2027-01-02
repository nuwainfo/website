"""Combine historical routes and current listings for Cloudflare Pages."""

import json
from urllib.parse import quote, unquote, urljoin, urlsplit

from nuwa_cms import ContactForm, LanguagePreference


class LegacyRoutes:
    ORIGIN = 'https://www.nuwainfo.com'

    @staticmethod
    def _cleanAssetPath(relative):
        if relative == 'index.html':
            return '/'

        if relative.endswith('/index.html'):
            return '/' + relative.removesuffix('index.html')

        return '/' + relative.removesuffix('.html')

    def __init__(self, site, config, policy, capture):
        self.site = site
        self.config = config
        self.policy = policy

        self.pages = capture['pages']
        self.aliases = capture['aliases']
        self.captureLinks = capture['capture_links']

        self.listingPages = {}
        self.listingPaths = set()
        self.generatedFiles = set()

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
        redirects.update({'/' + source: default.path + self.policy.redirects.get(source, source)
                          for source in self.policy.rootAliases})

        languages = LanguagePreference(self.config)
        data = json.dumps({'pages': self.listingPages, 'listingPaths': sorted(self.listingPaths),
                           'retired': retired, 'redirects': redirects,
                           'canonicalHost': urlsplit(self.config.siteURL).hostname,
                           'contactMail': self.config.contactMail,
                           'aliases': self.aliases,
                           'localePrefixes': [locale.prefix for locale in self.config.locales.values()],
                           'localePaths': {locale.key: locale.path for locale in self.config.locales.values()},
                           'languagePreference': languages.settings,
                           'languageCookie': self.config.languagePreferenceCookie},
                          ensure_ascii=True, sort_keys=True)

        (self.site / '_worker.js').write_text(
            template.replace('/* LANGUAGE_PREFERENCE */', languages.source)
            .replace('/* CONTACT_FORM */', ContactForm().workerSource)
            .replace('/* ROUTE_TABLE */ null', data)
            .replace('/* PRODUCTION */ false', json.dumps(production)), encoding='utf-8')
