"""Restore the corporate page shells and assets before publishing content."""

import hashlib
import json
from pathlib import Path
import re

from LegacyRoutes import LegacyRoutes
from LicensedAssets import LicensedAssets
from SnapshotArchive import SnapshotArchive


class CorporateBaseline:
    _STYLE_MARKER = b'__NUWA_STYLESHEET_VERSION__'
    _STYLE_URL = re.compile(r"""(/static/css/MyStyle\.css)(?=["'])""")
    _OLD_ASSET_URL = re.compile(
        r"""(?P<quote>["'])(?:\.\./)+(?P<directory>static|media|ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/"""
    )

    def __init__(self, root, output):
        self.root = root
        self.output = output
        self.site = output.directory
        self.archive = SnapshotArchive(root)
        self.styleVersion = None

    def _installAssets(self):
        LicensedAssets(self.root).extract(self.site)
        self.output.copyAssets(self.root / 'static', Path('static'))
        count = self.archive.extract(self.site, 'assets')
        self.output.copyAssets(self.root / 'baseline-assets', Path('static'))
        self.output.copyAssets(self.root / 'vendor/roboto', Path('static/fonts/Roboto'))
        self.output.copyAssets(self.root / 'content/assets', Path('assets'))

        stylesheet = self.site / 'static/css/MyStyle.css'
        with stylesheet.open('a', encoding='utf-8') as stream:
            css = (self.root / 'templates/blog-articles.css').read_text(encoding='utf-8')
            stream.write('\n' + css)

        self.styleVersion = hashlib.sha256(stylesheet.read_bytes()).hexdigest()[:12]

        return count

    def _versionPage(self, payload):
        return payload.replace(self._STYLE_MARKER, self.styleVersion.encode('ascii'))

    def restore(self, config, policy):
        assets = self._installAssets()
        pages = self.archive.extract(self.site, 'html', transform=self._versionPage)

        capture = json.loads((self.root / 'data/legacy-routes.json').read_text(encoding='utf-8'))
        print(f'Corporate baseline: {pages} HTML pages, {assets} archived assets')
        return LegacyRoutes(self.site, config, policy, capture)

    def normalizeEditedPages(self, pages):
        for page in pages:
            body = page.read_text(encoding='utf-8')
            updated = self._OLD_ASSET_URL.sub(r'\g<quote>/\g<directory>/', body)
            updated = self._STYLE_URL.sub(rf'\1?v={self.styleVersion}', updated)

            if updated != body:
                page.write_text(updated, encoding='utf-8')
