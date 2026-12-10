#!/usr/bin/env python3
"""Import the original About/Services page sections into Markdown."""

import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from SnapshotArchive import SnapshotArchive


class MarkdownSeeder:
    PAGES = {'about': 'about_us', 'services': 'service'}

    @classmethod
    def _pageSource(cls, path, key, route):
        source = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        sections = [section for section in source.select('section')
                    if 'large-padding' in ' '.join(section.get('class', []))]
        if not sections:
            raise ValueError(f'Missing content sections in {path}')

        body = '\n\n'.join(str(section) for section in sections)
        metadata = {'title': source.title.get_text(strip=True) if source.title else key,
                    'legacy_route': f'/zh-hant/{route}/',
                    'layout': 'topten-snapshot', 'status': 'published'}

        return '---\n' + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + '---\n\n' + body + '\n'

    def __init__(self, root: Path):
        self.root = root

    def seed(self):
        baselinePath = self.root / 'data/markdown-baseline.json'
        baseline = json.loads(baselinePath.read_text(encoding='utf-8')) if baselinePath.is_file() else {}
        with TemporaryDirectory(prefix='nuwa-reference-') as directory:
            captured = Path(directory)
            SnapshotArchive(self.root).extract(captured, 'html')
            pages = {self.root / 'content/zh-hant/pages' / f'{key}.md':
                     self._pageSource(captured / 'zh-hant' / route / 'index.html', key, route)
                     for key, route in self.PAGES.items()}

        # Preserve existing fingerprints so edited archive articles remain overlays.
        for path in (self.root / 'content/zh-hant/blog/archive').glob('*.md'):
            baseline.setdefault(path.relative_to(self.root).as_posix(), hashlib.sha256(path.read_bytes()).hexdigest())

        for path, content in pages.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8')
            baseline[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()

        baselinePath.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'Seeded {len(pages)} legacy page sources; existing archive fingerprints retained.')


if __name__ == '__main__':
    MarkdownSeeder(ROOT).seed()
