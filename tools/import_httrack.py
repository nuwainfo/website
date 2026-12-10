#!/usr/bin/env python3
"""Import a licensed HTTP capture into repeatable private static-site source packs."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from nuwa_cms import BuildDirectory


class CaptureImporter:
    ARCHIVE_PREFIX = 'HTTrack/Nuwa Homepage/'
    ORIGIN = 'www.nuwainfo.com/'
    SKIP_DOMAINS = ('challenges.cloudflare.com/', 'd.line-scdn.net/')
    SKIP_ENDPOINTS = ('shop/', 'captcha/', 'cdn-cgi/')
    SKIP_EXT = ('.ttf', '.eot', '.woff', '.woff2', '.otf')
    PART_BYTES = 1400000

    @classmethod
    def _collect(cls, file: Path):
        selected = {'html': [], 'assets': []}
        skipped = []
        with ZipFile(file) as source:
            for item in source.infolist():
                if item.is_dir() or not item.filename.startswith(cls.ARCHIVE_PREFIX):
                    continue

                relative = item.filename.removeprefix(cls.ARCHIVE_PREFIX)
                if relative.startswith(('hts-cache/', 'hts-log.txt', 'cookies.txt', 'index.html', 'backblue.gif', 'fade.gif')):
                    continue

                if relative.startswith(cls.ORIGIN):
                    newPath = relative.removeprefix(cls.ORIGIN)
                    if newPath.startswith(cls.SKIP_ENDPOINTS) or newPath.lower().endswith(cls.SKIP_EXT):
                        skipped.append(newPath)
                        continue
                else:
                    if '/' not in relative or relative.startswith(cls.SKIP_DOMAINS):
                        continue

                    newPath = relative

                kind = 'html' if newPath.lower().endswith(('.htm', '.html')) else 'assets'
                selected[kind].append((newPath, source.read(item.filename)))

        if not all(selected.values()):
            raise ValueError('Capture must contain both HTML and assets')

        return selected, skipped

    @classmethod
    def _writePack(cls, output, kind, records):
        buffer = io.BytesIO()
        with ZipFile(buffer, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
            for relative, body in records:
                archive.writestr(relative, body)

        packed = buffer.getvalue()
        names = []
        for offset in range(0, len(packed), cls.PART_BYTES):
            name = f'{kind}-{offset // cls.PART_BYTES:03d}.part'
            (output / name).write_bytes(packed[offset:offset + cls.PART_BYTES])
            names.append(name)

        return {'count': len(records), 'size': len(packed),
                'sha256': hashlib.sha256(packed).hexdigest(), 'parts': names}

    def __init__(self, root: Path):
        self.root = root

    def importCapture(self, file: Path):
        selected, skipped = self._collect(file)

        output = BuildDirectory(self.root / '.snapshot')
        with TemporaryDirectory(prefix='.snapshot-import-', dir=self.root) as workspace:
            staged = BuildDirectory(Path(workspace) / '.snapshot')
            staged.reset()
            stats = {kind: self._writePack(staged.directory, kind, records)
                     for kind, records in selected.items()}

            (staged.directory / 'manifest.json').write_text(json.dumps(stats, indent=2) + '\n', encoding='utf8')
            output.replaceWith(staged)

        print('Imported:', {key: (value['count'], len(value['parts'])) for key, value in stats.items()},
              'skipped', len(skipped))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('zip', type=Path)
    args = parser.parse_args()

    CaptureImporter(Path(__file__).resolve().parents[1]).importCapture(args.zip)
