"""Bind edited Markdown sources to authored slots in corporate page templates."""

from dataclasses import dataclass
from hashlib import sha256
import json

import mistune
from nuwa_cms import MarkdownDocument

from HTMLDocument import HTMLDocument


@dataclass(frozen=True)
class ContentRevision:
    title: str
    body: str
    cover: str
    alt: str
    isArticle: bool

    @property
    def browserTitle(self):
        return f'{self.title} | Nuwa Information' if self.title or self.isArticle else None


class ContentRevisions:
    COMPANY = {
        'about': 'zh-hant/about_us/index.html',
        'services': 'zh-hant/service/index.html',
    }

    def __init__(self, root, records, templates):
        self.root = root
        self.templates = templates
        self.markdown = mistune.create_markdown(escape=False, plugins=['table', 'strikethrough'])
        self.layouts = {record['path']: record for record in records.read('edits')}

        baseline = root / 'data/markdown-baseline.json'
        self.baseline = json.loads(baseline.read_text(encoding='utf8')) if baseline.is_file() else {}
        self.revisions = self._readRevisions()

    def _changed(self, source):
        key = source.relative_to(self.root).as_posix()
        return self.baseline.get(key) != sha256(source.read_bytes()).hexdigest()

    def _revision(self, path, *, article):
        metadata, prose = MarkdownDocument.readParts(path)
        fragment = HTMLDocument.parseFragment(self.markdown(prose))

        if article:
            title = str(metadata.get('title', 'Untitled'))
            cover = metadata.get('featured_image')
            return metadata, ContentRevision(title, str(fragment), str(cover) if cover else '',
                                             str(metadata.get('featured_image_alt', title)), True)

        sections = [section for section in fragment.select('section')
                    if section.parent and section.parent.name != 'section']
        if sections:
            body = ''.join(str(section.extract()) for section in sections)
        else:
            body = self.templates.get_template('markdown-section.html').render(body=str(fragment))

        return metadata, ContentRevision(str(metadata.get('title') or '').strip(), body, '', '', False)

    def _readRevisions(self):
        found = {}
        content = self.root / 'content/zh-hant'

        for name, relative in self.COMPANY.items():
            path = content / 'pages' / f'{name}.md'
            if path.is_file() and self._changed(path):
                _, found[relative] = self._revision(path, article=False)

        for path in sorted((content / 'blog/archive').glob('*.md')):
            if not self._changed(path):
                continue

            metadata, revision = self._revision(path, article=True)
            slug = str(metadata['slug']).strip('/')
            found[f'zh-hant/blog/{slug}/index.html'] = revision

        return found

    def forPage(self, page):
        revision = self.revisions.get(page['path'])
        if revision is None:
            return None

        key = page.get('edit_source', page['path'])
        layout = self.layouts[key]

        if 'unsupported' in layout:
            raise ValueError(f'Cannot render authored source {page["path"]}: {layout["unsupported"]}')

        if revision.isArticle and not revision.cover:
            parts = layout['without_cover']
        elif not revision.isArticle and not revision.title:
            parts = layout['without_title']
        else:
            parts = layout['main']

        return revision, parts, layout['omit_footer']
