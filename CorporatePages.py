"""Write the company's declarative corporate, blog and compatibility routes."""

from enum import Enum

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from ContentRevisions import ContentRevisions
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

    def __init__(self, root):
        self.records = CorporateRecords(root)
        self.templates = Environment(
            loader=FileSystemLoader(root / 'templates/corporate'),
            autoescape=False,
            undefined=StrictUndefined,
            keep_trailing_newline=True,
        )

        self.companyPages = tuple(self.records.read(CorporatePageKind.COMPANY.directory))
        self.services = self.records.settings('services.json')
        serviceLinks = {page['service']: '/' + page['path'].removesuffix('index.html')
                        for page in self.companyPages if 'service' in page}

        if self.services.keys() != serviceLinks.keys():
            raise ValueError('Service content and public routes must match')

        self.templates.globals.update(site_brand=self.records.settings('site-brand.json'),
                                      services=self.services, service_links=serviceLinks)

        self.fragments = {kind: {record['id']: record['html'] for record in self.records.read(kind)}
                          for kind in ('entry', 'sidebar')}
        self.revisions = ContentRevisions(root, self.records, self.templates)
        self.editedPages = []

    def render(self, template, **context):
        return self.templates.get_template(template).render(fragments=self.fragments, **context)

    @classmethod
    def applyStylesheetVersion(cls, html, version):
        return html.replace(cls._STYLE_MARKER, version)

    def write(self, site, styleVersion):
        count = 0
        seen = set()

        for kind in CorporatePageKind:
            template = self.templates.get_template(kind.template)

            pages = self.companyPages if kind is CorporatePageKind.COMPANY else self.records.read(kind.directory)
            for page in pages:
                relative = page['path']
                destination = (site / relative).resolve()

                if not destination.is_relative_to(site.resolve()) or relative in seen or destination.suffix != '.html':
                    raise ValueError(f'Invalid corporate page path: {relative}')

                if kind is CorporatePageKind.REDIRECTS:
                    html = template.render(**page).replace('\n', '\r\n')
                else:
                    edit = self.revisions.forPage(page)

                    if edit:
                        revision, parts, omitFooter = edit
                        editedLayout = {**page, 'omit_footer': omitFooter}
                        html = self.render('page-edited.html', page=editedLayout, revision=revision,
                                           parts=parts, page_title=revision.browserTitle)
                        self.editedPages.append(destination)
                    elif 'service' in page:
                        service = self.services[page['service']]
                        html = self.render('service-page.html', page=page, service=service,
                                           page_title=f'{service["title"]} | Nuwa Information')
                        self.editedPages.append(destination)
                    elif kind is CorporatePageKind.COMPANY and page.get('homepage'):
                        home = self.records.settings('homepage.json')
                        html = self.render('homepage.html', page=page, home=home, page_title=home['page_title'])
                        self.editedPages.append(destination)
                    else:
                        html = template.render(page=page, fragments=self.fragments)

                    html = self.applyStylesheetVersion(html, styleVersion)

                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(html.encode('utf8'))
                seen.add(relative)
                count += 1

        missing = self.revisions.revisions.keys() - seen
        if missing:
            raise ValueError(f'Edited sources have no matching page: {sorted(missing)}')

        return count
