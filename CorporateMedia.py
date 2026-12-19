"""Install the verified, asset-only retained TopTen media bundle."""

import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile


class CorporateMedia:
    def __init__(self, root: Path):
        self.directory = root / 'resources/legacy-media'

    def _readBundle(self):
        details = json.loads((self.directory / 'manifest.json').read_text(encoding='utf8'))
        packed = b''.join((self.directory / name).read_bytes() for name in details['parts'])

        if details['sha256'] != hashlib.sha256(packed).hexdigest():
            raise ValueError('Corrupted corporate media bundle')

        return packed

    def install(self, site: Path) -> int:
        packed = self._readBundle()
        count = 0

        with ZipFile(io.BytesIO(packed)) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue

                name = member.filename.replace('\\', '/')
                destination = (site / name).resolve()
                if not destination.is_relative_to(site.resolve()) or name.startswith('/'):
                    raise ValueError(f'Invalid corporate media path {name}')

                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.suffix.lower() in ('.html', '.htm'):
                    raise ValueError(f'Unexpected page in corporate media bundle: {name}')

                destination.write_bytes(archive.read(member))
                count += 1

        return count
