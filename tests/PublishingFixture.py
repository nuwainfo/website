"""Create a small, isolated site for real publishing lifecycle tests."""

import hashlib
import io
import json
from copy import deepcopy
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

from bs4 import BeautifulSoup
import yaml


class PublishingFixture:
    def __init__(self, source, root):
        self.source = Path(source)
        self.root = Path(root)

    def prepare(self):
        ignored = ['.git', '.deps', 'site', 'static', '__pycache__', '.venv', 'test-reports']
        if self.root.resolve().is_relative_to(self.source.resolve()):
            ignored.append(self.root.resolve().relative_to(self.source.resolve()).parts[0])

        shutil.copytree(self.source, self.root, ignore=shutil.ignore_patterns(*ignored))
        loader = self.source / 'static/js/umami-loader.js'
        target = self.root / 'static/js/umami-loader.js'
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(loader, target)
        snapshot = self.root / '.snapshot'
        packed = b''.join(path.read_bytes() for path in sorted(snapshot.glob('html-*.part')))
        archiveDirectory = self.root / 'content/zh-hant/blog/archive'

        with ZipFile(io.BytesIO(packed)) as original:
            listing = BeautifulSoup(original.read('zh-hant/blog/index.html'), 'html.parser')
            cards = listing.select('.posts-wrapper article.entry.post-standard h2.post-title a[href]')
            if not cards:
                raise ValueError('The captured listing must provide an article template')

            detail = None
            for card in cards:
                slug = unquote(urlsplit(card['href']).path).removesuffix('index.html').rstrip('/').split('/')[-1]
                candidate = original.read(f'zh-hant/blog/{slug}/index.html')
                document = BeautifulSoup(candidate, 'html.parser')
                if document.select_one('.post-pagination .btn-prev-wrap') and document.select_one(
                        '.post-pagination .btn-next-wrap'):
                    detail = candidate
                    break
            if detail is None:
                raise ValueError('The captured listing must provide an article navigation template')
            template = deepcopy(cards[0].find_parent('article'))
            container = cards[0].find_parent('article').parent
            for card in cards:
                card.find_parent('article').decompose()

            for path in archiveDirectory.glob('*.md'):
                path.unlink()

            templates = {}
            for index in range(1, 7):
                slug = f'fixture-article-{index}'
                metadata = {'slug': slug, 'title': f'Fixture article {index}', 'date': '2020-01-01',
                            'description': 'A synthetic test article', 'author': 'Fixture author',
                            'categories': ['Fixture'], 'tags': ['Fixture']}
                path = archiveDirectory / f'{slug}.md'
                path.write_text('---\n' + yaml.safe_dump(metadata, allow_unicode=True) +
                                '---\n\nFixture article body.\n', encoding='utf-8')
                entry = deepcopy(template)
                card = entry.select_one('h2.post-title a[href]')
                card['href'] = f'{slug}/index.html'
                card.string = metadata['title']
                container.append(entry)
                templates[f'zh-hant/blog/{slug}/index.html'] = detail

            output = io.BytesIO()
            with ZipFile(output, 'w', ZIP_DEFLATED) as reduced:
                for name in original.namelist():
                    if name.startswith('zh/blog/'):
                        continue
                    if name == 'zh-hant/blog/index.html':
                        reduced.writestr(name, str(listing))
                    elif not name.startswith('zh-hant/blog/'):
                        reduced.writestr(name, original.read(name))
                for name, body in templates.items():
                    reduced.writestr(name, body)

        for path in snapshot.glob('html-*.part'):
            path.unlink()
        payload = output.getvalue()
        (snapshot / 'html-000.part').write_bytes(payload)
        manifestPath = snapshot / 'manifest.json'
        manifest = json.loads(manifestPath.read_text(encoding='utf-8'))
        manifest['html'].update({'sha256': hashlib.sha256(payload).hexdigest(),
                                 'size': len(payload), 'parts': ['html-000.part']})
        manifestPath.write_text(json.dumps(manifest), encoding='utf-8')
