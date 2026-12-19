"""Rebuild the Phase 1.2 corporate baseline from the pinned pre-freeze checkout."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from FontAssets import FontAssets
from LegacyRoutes import LegacyRoutes
from LicensedAssets import LicensedAssets
from PublicPolicy import PublicPolicy
from PublicSite import PublicSite
from SiteConfig import NuwaSiteConfig
from SnapshotArchive import SnapshotArchive
from build_snapshot import SnapshotRenderer


class CorporateBaselineFreeze:
    _STYLE_MARKER = b'__NUWA_STYLESHEET_VERSION__'
    _PATCHED_ASSETS = ('css/theme-font.css', 'css/theme-font.min.css', 'js/FixTemplate.js')
    _PART_SIZE = 524288

    @staticmethod
    def _writeJSON(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n',
                        encoding='utf-8')

    def __init__(self, source, target):
        self.source = source
        self.target = target

    def _prepare(self, scratch):
        licensed = scratch / 'licensed'
        licensed.mkdir()
        (licensed / '.assets').symlink_to(self.source / '.assets', target_is_directory=True)
        LicensedAssets(licensed).ensure()

        site = scratch / 'site'
        shutil.copytree(licensed / 'static', site / 'static')
        shutil.copytree(self.source / 'static', site / 'static', dirs_exist_ok=True)
        archive = SnapshotArchive(self.source)
        archive.extract(site, 'html')
        archive.extract(site, 'assets')

        stylesheet = site / 'static/css/MyStyle.css'
        with stylesheet.open('a', encoding='utf-8') as stream:
            stream.write('\n' + (self.source / 'templates/blog-articles.css').read_text(encoding='utf-8'))
        version = hashlib.sha256(stylesheet.read_bytes()).hexdigest()[:12].encode('ascii')

        routes = LegacyRoutes(site, NuwaSiteConfig(self.source), PublicPolicy(self.source))
        routes.collect()
        SnapshotRenderer._normalizeStaticURLs(site)
        SnapshotRenderer._disableObsoleteCMSAssetRewriter(site)
        FontAssets(self.source, site).apply()
        PublicSite(site, routes).apply()

        return site, routes, version

    def _packPages(self, site, version):
        output = io.BytesIO()
        stylesheet = b'/static/css/MyStyle.css?v='
        count = 0

        with ZipFile(output, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
            for page in sorted(site.rglob('*.html')):
                if page.is_file():
                    payload = page.read_bytes().replace(stylesheet + version, stylesheet + self._STYLE_MARKER)
                    member = ZipInfo(page.relative_to(site).as_posix())
                    archive.writestr(member, payload, ZIP_DEFLATED, compresslevel=6)
                    count += 1

        return output.getvalue(), count

    def _writePages(self, payload, count):
        directory = self.target / '.snapshot'
        manifestPath = directory / 'manifest.json'
        manifest = json.loads(manifestPath.read_text(encoding='utf-8'))
        parts = []

        for path in directory.glob('html-*.part'):
            path.unlink()

        for offset in range(0, len(payload), self._PART_SIZE):
            name = f'html-{len(parts):03d}.part'
            (directory / name).write_bytes(payload[offset:offset + self._PART_SIZE])
            parts.append(name)

        manifest['html'] = {'sha256': hashlib.sha256(payload).hexdigest(),
                            'size': len(payload), 'count': count, 'parts': parts}
        self._writeJSON(manifestPath, manifest)

    def run(self):
        with TemporaryDirectory(prefix='nuwa-freeze-') as directory:
            site, routes, version = self._prepare(Path(directory))
            payload, count = self._packPages(site, version)

            self._writePages(payload, count)
            self._writeJSON(self.target / 'data/legacy-routes.json', {
                'aliases': routes.aliases, 'capture_links': routes.captureLinks, 'pages': routes.pages,
            })

            for name in self._PATCHED_ASSETS:
                target = self.target / 'baseline-assets' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(site / 'static' / name, target)

        print(f'Froze {count} cleaned HTML pages ({len(payload):,} ZIP bytes) and legacy routes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='Phase 1.2 checkout whose baseline files will be written')
    arguments = parser.parse_args()
    CorporateBaselineFreeze(Path.cwd(), arguments.target.resolve()).run()
