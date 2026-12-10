"""Read the original captured website source packs."""

import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile


class SnapshotArchive:
    def __init__(self, root: Path):
        self.directory = root / '.snapshot'

    def _readPack(self, category):
        pieces = sorted(self.directory.glob(f'{category}-[0-9][0-9][0-9].part'))
        if not pieces:
            raise FileNotFoundError(f'Missing .snapshot/{category}-NNN.part; see docs/source-import.md')

        packed = b''.join(part.read_bytes() for part in pieces)
        manifestPath = self.directory / 'manifest.json'
        if manifestPath.is_file():
            details = json.loads(manifestPath.read_text(encoding='utf8')).get(category, {})
            if details.get('sha256') != hashlib.sha256(packed).hexdigest():
                raise ValueError(f'Corrupted {category} snapshot source parts')

        return packed

    def extract(self, site: Path, category: str) -> int:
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
                destination.write_bytes(archive.read(member))
                count += 1

        return count
