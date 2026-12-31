"""Install corporate assets and render route sources before publishing content."""

import hashlib
import json
from pathlib import Path
import re

from nuwa_cms import ContactForm

from LegacyRoutes import LegacyRoutes
from CorporateMedia import CorporateMedia
from CorporatePages import CorporatePages


class CorporateSources:
    _STYLE_URL = re.compile(r"""(/static/css/MyStyle\.css)(?=["'])""")
    _OLD_ASSET_URL = re.compile(
        r"""(?P<quote>["'])(?:\.\./)+(?P<directory>static|media|ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/"""
    )

    def __init__(self, root, output, config):
        self.root = root
        self.output = output
        self.site = output.directory
        self.media = CorporateMedia(root)
        self.pages = CorporatePages(root, config)
        self.styleVersion = None
        self.homepageStyleVersion = None

    def _installAssets(self):
        self.output.copyAssets(self.root / 'static', Path('static'))
        count = self.media.install(self.site)
        self.output.copyAssets(self.root / 'baseline-assets', Path('static'))
        self.output.copyAssets(self.root / 'vendor/roboto', Path('static/fonts/Roboto'))
        self.output.copyAssets(self.root / 'content/assets', Path('assets'))
        (self.site / 'static/js/nuwa-contact-form.js').write_text(ContactForm().clientSource, encoding='utf-8')

        stylesheet = self.site / 'static/css/MyStyle.css'
        with stylesheet.open('a', encoding='utf-8') as stream:
            for name in ('blog-articles.css', 'contact-dialog.css', 'header-navigation.css'):
                css = (self.root / 'templates' / name).read_text(encoding='utf-8')
                stream.write('\n' + css)

        self.styleVersion = self._stylesheetVersion(stylesheet)
        self.homepageStyleVersion = self._stylesheetVersion(self.site / 'static/css/ai-homepage.css')

        return count

    @staticmethod
    def _stylesheetVersion(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]

    def write(self, config, policy):
        assets = self._installAssets()
        pages = self.pages.write(self.site, self.styleVersion, self.homepageStyleVersion)

        capture = json.loads((self.root / 'data/legacy-routes.json').read_text(encoding='utf-8'))
        print(f'Corporate sources: {pages} rendered pages, {assets} retained media files')
        return LegacyRoutes(self.site, config, policy, capture)

    def normalizeEditedPages(self, pages):
        for page in pages:
            body = page.read_text(encoding='utf-8')
            updated = self._OLD_ASSET_URL.sub(r'\g<quote>/\g<directory>/', body)
            updated = self._STYLE_URL.sub(rf'\1?v={self.styleVersion}', updated)

            if updated != body:
                page.write_text(updated, encoding='utf-8')
