"""Write the company's declarative corporate, blog and compatibility routes."""

from enum import Enum
import hashlib
from urllib.parse import urljoin

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from nuwa_cms import ContactForm

from ContentRevisions import ContentRevisions
from CorporateCopies import CorporateCopies
from CorporateRecords import CorporateRecords


class CorporatePageKind(Enum):
    COMPANY = ('company', 'page.html')
    BLOG = ('blog', 'blog.html')
    REDIRECTS = ('redirects', 'redirect.html')

    @property
    def directory(self):
        return self.value[0]

    @property
    def template(self):
        return self.value[1]


class CorporatePages:
    _STYLE_MARKER = '__NUWA_STYLESHEET_VERSION__'
    _HOMEPAGE_STYLE_MARKER = '__NUWA_HOMEPAGE_STYLESHEET_VERSION__'
    _ABOUT = 'about_us/index.html'

    def __init__(self, root, config):
        self.config = config
        self.records = CorporateRecords(root)
        self.copy = CorporateCopies(root, config, self.records)
        self.templates = Environment(
            loader=FileSystemLoader(root / 'templates/corporate'),
            autoescape=False,
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

        self.companyPages = tuple(self.records.read(CorporatePageKind.COMPANY.directory))
        serviceLinks = {page['service']: '/' + page['path'].removesuffix('index.html')
                        for page in self.companyPages if 'service' in page}
        if self.copy.data(config.defaultLocale)['services'].keys() != serviceLinks.keys():
            raise ValueError('Service content and public routes must match')

        contact = ContactForm()
        contactVersion = hashlib.sha256(contact.clientSource.encode('utf-8')).hexdigest()[:12]
        self.templates.globals.update(service_links=serviceLinks, contact_fields=contact.fields,
                                      copyright_year=config.currentYear(),
                                      contact_script=f'/static/js/nuwa-contact-form.js?v={contactVersion}')
        self.fragments = {kind: {record['id']: record['html'] for record in self.records.read(kind)}
                          for kind in ('entry', 'sidebar')}
        self.revisions = ContentRevisions(root, self.records, self.templates)
        self.editedPages = []
        self.fallbackPages = set()
        self.translatedCorporateRoutes = set()

    def render(self, template, *, site_locale=None, **context):
        route = context.get('page', {}).get('path', '')
        locale = self.config.localeForPath('/' + route)
        key = site_locale or (locale.key if locale else self.config.defaultLocale)
        data = self.copy.data(key)

        return self.templates.get_template(template).render(
            fragments=self.fragments, site_brand=data['site_brand'], services=data['services'],
            site_locale=key, tr=self.copy.forLocale(key).text, **context,
        )

    @classmethod
    def applyStylesheetVersion(cls, html, version):
        return html.replace(cls._STYLE_MARKER, version)

    def _variants(self, kind, source, translated):
        original = self.config.localeForPath('/' + source['path'])
        if original is None:
            yield source, self.config.defaultLocale
            return

        yield ({**source, 'lang': original.language} if translated else source), original.key
        if not translated and kind is not CorporatePageKind.BLOG:
            return

        for locale in self.config.locales.values():
            if locale.key == original.key:
                continue

            path = self.config.pathForLocale('/' + source['path'], locale.key).lstrip('/')
            language = locale.language if translated else original.language
            if not translated:
                self.fallbackPages.add(path)

            yield {**source, 'path': path, 'lang': language}, locale.key

    def _renderPage(self, kind, source, page, key, destination):
        if kind is CorporatePageKind.REDIRECTS:
            return self.templates.get_template(kind.template).render(**page).replace('\n', '\r\n')

        data = self.copy.data(key)
        edit = self.revisions.forPage(source)
        about = kind is CorporatePageKind.COMPANY and self._suffix(source) == self._ABOUT
        if edit:
            revision, parts, omitFooter = edit
            if about:
                revision = self.copy.forLocale(key).about(revision)

            editedLayout = {**page, 'omit_footer': omitFooter}
            description = data['site_brand']['company']['body'] if about else ''
            self.editedPages.append(destination)
            return self.render('page-edited.html', page=editedLayout, revision=revision,
                               parts=parts, page_title=revision.browserTitle, page_description=description)

        if 'service' in page:
            service = data['services'][page['service']]
            self.editedPages.append(destination)
            return self.render('service-page.html', page=page, service=service,
                               page_title=f'{service["title"]} | Nuwa Information')

        if page.get('homepage'):
            home = data['home']
            self.editedPages.append(destination)
            homeURL = urljoin(self.config.siteURL, '/' + page['path'].removesuffix('index.html'))
            shareImage = urljoin(self.config.siteURL, data['site_brand']['brochure']['url'])

            return self.render('homepage.html', page=page, home=home, page_title=home['page_title'],
                               home_url=homeURL, home_share_image=shareImage)

        return self.render(kind.template, page=page, site_locale=key)

    @staticmethod
    def _suffix(page):
        return page['path'].partition('/')[2]

    def write(self, site, styleVersion, homepageStyleVersion):
        seen = set()

        for kind in CorporatePageKind:
            pages = self.companyPages if kind is CorporatePageKind.COMPANY else self.records.read(kind.directory)
            for source in pages:
                translated = kind is CorporatePageKind.COMPANY and (
                    'service' in source or source.get('homepage') or
                    (self._suffix(source) == self._ABOUT and source['path'] in self.revisions.revisions)
                )
                if translated:
                    public = self._suffix(source).removesuffix('index.html')
                    self.translatedCorporateRoutes.add(public)

                for page, key in self._variants(kind, source, translated):
                    relative = page['path']
                    destination = (site / relative).resolve()
                    if not destination.is_relative_to(site.resolve()) or relative in seen or destination.suffix != '.html':
                        raise ValueError(f'Invalid corporate page path: {relative}')

                    html = self._renderPage(kind, source, page, key, destination)
                    html = self.applyStylesheetVersion(html, styleVersion)
                    html = html.replace(self._HOMEPAGE_STYLE_MARKER, homepageStyleVersion)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(html.encode('utf8'))
                    seen.add(relative)

        missing = self.revisions.revisions.keys() - seen
        if missing:
            raise ValueError(f'Edited sources have no matching page: {sorted(missing)}')

        return len(seen)
