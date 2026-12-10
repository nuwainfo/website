#!/usr/bin/env python
# -*- coding: utf-8 -*-
# $Id$
#
# Copyright (c) 2026 Nuwa Information Co., Ltd, All Rights Reserved.
#
# Licensed under the Proprietary License,
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at our web site.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# $Author$
# $Date$
# $Revision$

"""An administrator re-seeds page sources from the captured reference, not a built site."""

import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from bs4 import BeautifulSoup
from nuwa_cms import MarkdownDocument


class MaintenanceTest(TestCase):
    def testReseedOriginalPagesWithoutRebasingEditedArchive(self):
        source = Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix='nuwa-maintenance-') as directory:
            root = Path(directory)
            for name in ('.snapshot', 'content', 'data', 'tools'):
                shutil.copytree(source / name, root / name)
            for path in source.glob('*.py'):
                shutil.copy2(path, root / path.name)

            baselinePath = root / 'data/markdown-baseline.json'
            originalBaseline = json.loads(baselinePath.read_text(encoding='utf-8'))
            article = next(iter(sorted((root / 'content/zh-hant/blog/archive').glob('*.md'))))
            articleKey = article.relative_to(root).as_posix()
            article.write_text(article.read_text(encoding='utf-8') + '\nEdited archive article.\n',
                               encoding='utf-8')

            oldSite = root / 'site/zh-hant/about_us/index.html'
            oldSite.parent.mkdir(parents=True)
            oldSite.write_text('<html><body><section class="large-padding">Stale build</section></body></html>',
                               encoding='utf-8')
            oldBytes = oldSite.read_bytes()

            result = subprocess.run([sys.executable, 'tools/seed_markdown.py'], cwd=root,
                                    capture_output=True, text=True, timeout=120)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(oldSite.read_bytes(), oldBytes, 'Seeding must not modify the built site')
            baseline = json.loads(baselinePath.read_text(encoding='utf-8'))
            self.assertEqual(baseline[articleKey], originalBaseline[articleKey],
                             'Re-seeding pages must not hide existing archive article edits')
            self.assertIn('Edited archive article.', article.read_text(encoding='utf-8'),
                          'The existing archive article must not be overwritten')

            packed = b''.join(part.read_bytes() for part in sorted((root / '.snapshot').glob('html-*.part')))
            with ZipFile(io.BytesIO(packed)) as archive:
                for name, route in (('about', 'about_us'), ('services', 'service')):
                    with self.subTest(page=name):
                        path = root / 'content/zh-hant/pages' / f'{name}.md'
                        metadata, body = MarkdownDocument.readParts(path)
                        document = BeautifulSoup(archive.read(f'zh-hant/{route}/index.html'), 'html.parser')
                        sections = [section for section in document.select('section')
                                    if 'large-padding' in ' '.join(section.get('class', []))]
                        self.assertEqual(body.strip(), '\n\n'.join(str(section) for section in sections).strip(),
                                         'Page content must come from the original capture')
                        self.assertEqual(metadata['legacy_route'], f'/zh-hant/{route}/',
                                         'The original route must be retained')
                        self.assertEqual(baseline[path.relative_to(root).as_posix()],
                                         hashlib.sha256(path.read_bytes()).hexdigest(),
                                         'The baseline must identify the imported page')

    def testRejectDamagedCaptureWithoutRemovingPreviousSource(self):
        source = Path(__file__).resolve().parents[1]
        with TemporaryDirectory(prefix='nuwa-capture-import-') as directory:
            root = Path(directory)
            shutil.copytree(source / 'tools', root / 'tools')
            shutil.copytree(source / '.snapshot', root / '.snapshot')
            for path in source.glob('*.py'):
                shutil.copy2(path, root / path.name)

            previous = {path.name: path.read_bytes()
                        for path in (root / '.snapshot').iterdir() if path.is_file()}
            damaged = root / 'damaged.zip'
            damaged.write_bytes(b'Incomplete HTTrack download')
            result = subprocess.run([sys.executable, 'tools/import_httrack.py', str(damaged)],
                                    cwd=root, capture_output=True, text=True, timeout=120)

            self.assertNotEqual(result.returncode, 0, 'A damaged capture must fail the import')
            remaining = {path.name: path.read_bytes()
                         for path in (root / '.snapshot').iterdir() if path.is_file()}
            self.assertEqual(remaining, previous, 'A failed import must preserve the last complete capture')

            capture = root / 'capture.zip'
            prefix = 'HTTrack/Nuwa Homepage/www.nuwainfo.com/'
            packed = b''.join(part.read_bytes() for part in sorted((root / '.snapshot').glob('html-*.part')))
            with ZipFile(io.BytesIO(packed)) as original, ZipFile(capture, 'w') as archive:
                html = original.read('zh-hant/about_us/index.html')
                archive.writestr(prefix + 'zh-hant/about_us/index.html', html)
                archive.writestr(prefix + 'static/example.css', b'body { margin: 0; }')
                archive.writestr(prefix + 'shop/index.html', b'Excluded dynamic service')
                archive.writestr(prefix + 'static/font.woff', b'Excluded captured font')

            result = subprocess.run([sys.executable, 'tools/import_httrack.py', str(capture)],
                                    cwd=root, capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            manifest = json.loads((root / '.snapshot/manifest.json').read_text(encoding='utf-8'))
            for category, expected in (('html', {'zh-hant/about_us/index.html': html}),
                                       ('assets', {'static/example.css': b'body { margin: 0; }'})):
                packed = b''.join((root / '.snapshot' / name).read_bytes()
                                  for name in manifest[category]['parts'])
                self.assertEqual(hashlib.sha256(packed).hexdigest(), manifest[category]['sha256'],
                                 'The source pack must match its manifest')
                with ZipFile(io.BytesIO(packed)) as archive:
                    self.assertEqual({name: archive.read(name) for name in archive.namelist()}, expected,
                                     'Only the selected captured files may be imported')
