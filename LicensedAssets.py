"""Rehydrate private licensed assets for either Nuwa renderer."""

import io
from pathlib import Path
import tarfile


class LicensedAssets:
    def __init__(self, root: Path):
        self.root = root

    def ensure(self):
        if (self.root / 'static/css/main.css').is_file():
            return

        self.extract(self.root)

    def extract(self, destination):
        parts = sorted((self.root / '.assets').glob('part-*'))
        if not parts:
            raise FileNotFoundError('Missing licensed static assets; see README')

        compressed = b''.join(part.read_bytes() for part in parts)

        with tarfile.open(fileobj=io.BytesIO(compressed), mode='r:gz') as archive:
            for member in archive.getmembers():
                target = (destination / member.name).resolve()
                if (not target.is_relative_to(destination.resolve())
                        or not member.name.startswith('static/')
                        or not (member.isfile() or member.isdir())):
                    raise ValueError('Unsafe asset archive member: ' + member.name)

            archive.extractall(destination, filter='data')
