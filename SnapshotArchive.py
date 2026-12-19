"""Restore verified corporate baseline packs."""

import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile


class SnapshotArchive:
    def __init__(self, root: Path):
        self.directory = root / '.snapshot'

    def _readPack(self, category):
        manifest = json.loads((self.directory / 'manifest.json').read_text(encoding='utf-8'))
        details = manifest[category]
        packed = b''.join((self.directory / name).read_bytes() for name in details['parts'])

        if details['sha256'] != hashlib.sha256(packed).hexdigest():
            raise ValueError(f'Corrupted {category} snapshot source parts')

        return packed

    def extract(self, site: Path, category: str, *, transform=None) -> int:
        packed = self._readPack(category)
        count = 0

        with ZipFile(io.BytesIO(packed)) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue

                name = member.filename.replace('\\', '/')
                destination = (site / name).resolve()
                if not destination.is_relative_to(site.resolve()) or name.startswith('/'):
                    raise ValueError(f'Invalid snapshot path {name}')

                destination.parent.mkdir(parents=True, exist_ok=True)
                payload = archive.read(member)
                destination.write_bytes(transform(payload) if transform is not None else payload)
                count += 1

        return count
