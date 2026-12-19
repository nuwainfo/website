"""One-time import of licensed page content from the Phase 1.2 Git revision."""
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
from io import BytesIO
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

from jinja2 import Environment, FileSystemLoader, StrictUndefined


class TemplateFamily:
    def __init__(self, values):
        self.variants = tuple(Counter(values).most_common())
        self.index = {value: i for i, (value, _) in enumerate(self.variants)}

    @staticmethod
    def _writeVariant(values):
        if len(set(values)) == 1:
            return values[0]

        base = values[0]
        alternatives = {}
        for index, value in enumerate(values[1:], 1):
            if value != base:
                alternatives.setdefault(value, []).append(str(index))

        html = []
        for value, indices in alternatives.items():
            rule = 'if' if not html else 'elif'
            html.extend(('{% ' + rule + ' variant in (' + ', '.join(indices) + ',) %}', value))

        html.extend(('{% else %}', base, '{% endif %}'))
        return ''.join(html)

    @staticmethod
    def _changes(base, alternative):
        matcher = SequenceMatcher(None, base, alternative, autojunk=False)
        return [(start, end, alternative[newStart:newEnd])
                for op, start, end, newStart, newEnd in matcher.get_opcodes()
                if op != 'equal']

    @staticmethod
    def _blocks(edits):
        intervals = sorted((start, end) for variant in edits for start, end, _ in variant)
        result = []
        for start, end in intervals:
            if result and start <= result[-1][1]:
                result[-1] = result[-1][0], max(result[-1][1], end)
            else:
                result.append((start, end))
        return result

    @staticmethod
    def _range(base, variant, start, end):
        result = []
        cursor = start
        for oldStart, oldEnd, replacement in variant:
            if oldStart < start or oldEnd > end:
                continue
            result.extend(base[cursor:oldStart])
            result.extend(replacement)
            cursor = oldEnd
        result.extend(base[cursor:end])
        return ''.join(result)

    def render(self):
        base = self.variants[0][0].splitlines(keepends=True)
        edits = [self._changes(base, value.splitlines(keepends=True))
                 for value, _ in self.variants]
        parts = []
        cursor = 0
        for start, end in self._blocks(edits):
            parts.append(''.join(base[cursor:start]))
            parts.append(self._writeVariant([self._range(base, editsForVariant, start, end)
                                             for editsForVariant in edits]))
            cursor = end

        parts.append(''.join(base[cursor:]))
        return ''.join(parts)


class CorporateSourceExport:
    REGIONS = ('head', 'header', 'footer', 'scripts', 'body_open')
    DOCUMENT = re.compile(
        r'(?P<preamble>.*?)<html lang="en">(?P<head_note>.*?)<head>(?P<head>.*?)'
        r'</head>(?P<head_tail>.*?)<body>(?P<body_open>.*?)(?P<header><header\b.*?</header>)'
        r'(?P<main>.*?)(?P<footer><footer\b.*?</footer>)(?P<scripts>.*?)'
        r'</body>(?P<body_note>.*?)</html>\n', re.S,
    )
    BLOG_REGIONS = re.compile(r'<(?P<element>article|aside)\b.*?</(?P=element)>', re.S)
    NOTE = re.compile(r'<!-- Mirrored from .*? -->')
    LINK = re.compile(r'(?<=URL=)[^"]+|(?<=HREF=")[^"]+')
    EXTRA_META = '<!-- Added by HTTrack --><meta http-equiv="content-type" content="text/html;charset=utf-8" /><!-- /Added by HTTrack -->'
    MAX_SOURCE_BYTES = 310_000

    def __init__(self, source, target):
        self.archive = source / '.snapshot'
        self.target = target
        self.templates = target / 'templates/corporate'
        self.sources = target / 'content/corporate'

    @staticmethod
    def _json(value):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))

    def _writeRecords(self, kind, records):
        directory = self.sources / kind
        directory.mkdir(parents=True, exist_ok=True)
        batch = []
        size = 0
        index = 0

        for record in records:
            line = self._json(record)
            length = len(line.encode()) + 1
            if length + size > self.MAX_SOURCE_BYTES and batch:
                (directory / f'{index:02}.jsonl').write_text('\n'.join(batch) + '\n', encoding='utf8')
                index += 1
                batch = []
                size = 0

            batch.append(line)
            size += length

        if batch:
            (directory / f'{index:02}.jsonl').write_text('\n'.join(batch) + '\n', encoding='utf8')

    def _read(self):
        details = json.loads((self.archive / 'manifest.json').read_text(encoding='utf8'))['html']
        packed = b''.join((self.archive / name).read_bytes() for name in details['parts'])
        if sha256(packed).hexdigest() != details['sha256']:
            raise ValueError('Phase 1.2 source archive integrity check failed')

        with ZipFile(BytesIO(packed)) as archive:
            return {name: archive.read(name).decode('utf8') for name in sorted(archive.namelist())}

    def _splitBlog(self, markup, fragments):
        output = []
        cursor = 0
        for match in self.BLOG_REGIONS.finditer(markup):
            html = match.group(0)
            kind = 'entry' if match['element'] == 'article' else 'sidebar'
            index = fragments[kind].setdefault(html, len(fragments[kind]))
            output.extend((markup[cursor:match.start()], {'kind': kind, 'index': index}))
            cursor = match.end()

        output.append(markup[cursor:])
        return output

    def _redirects(self, pages):
        records = []
        template = None
        for path, original in pages:
            source = original.replace('\r\n', '\n')
            notes = self.NOTE.findall(source)
            targets = self.LINK.findall(source)
            if len(notes) != 2 or len(targets) != 2:
                raise ValueError(f'Unexpected redirect markup: {path}')

            form = source.replace(notes[0], '{{ head_note }}', 1)
            form = form.replace(notes[1], '{{ body_note }}', 1)
            form = form.replace(targets[0], '{{ refresh_target }}', 1)
            form = form.replace(targets[1], '{{ link_target }}', 1)
            extraMeta = self.EXTRA_META in form
            if extraMeta:
                form = form.replace(self.EXTRA_META + '\n', '')

            if template is not None and template != form:
                raise ValueError(f'Unexpected redirect layout: {path}')
            template = form
            records.append({'path': path, 'head_note': notes[0], 'body_note': notes[1],
                            'refresh_target': targets[0], 'link_target': targets[1], 'has_meta': extraMeta})

        marker = '\n<HEAD>'
        condition = '{% if has_meta %}\n' + self.EXTRA_META + '{% endif %}'
        return records, template.replace(marker, condition + marker, 1)

    def run(self):
        documents = self._read()
        ordinary, redirects = {}, []
        for path, source in documents.items():
            match = self.DOCUMENT.fullmatch(source)
            if match:
                ordinary[path] = match.groupdict()
            else:
                redirects.append((path, source))

        preambles = {values.pop('preamble') for values in ordinary.values()}
        if len(preambles) != 1:
            raise ValueError('TopTen source preamble varies across pages')

        self.templates.mkdir(parents=True, exist_ok=True)
        (self.templates / 'license.html').write_text(preambles.pop(), encoding='utf8')
        regions = {key: TemplateFamily(values[key] for values in ordinary.values()) for key in self.REGIONS}
        for key, family in regions.items():
            (self.templates / (key + '.html')).write_text(family.render(), encoding='utf8')

        blogRecords, companyRecords = [], []
        fragments = {'entry': {}, 'sidebar': {}}
        for path, values in ordinary.items():
            record = {'path': path, **values}
            for key, family in regions.items():
                record[key] = family.index[record[key]]

            if path.startswith('zh-hant/blog/'):
                record['main'] = self._splitBlog(record['main'], fragments)
                blogRecords.append(record)
            else:
                companyRecords.append(record)

        redirectRecords, redirectTemplate = self._redirects(redirects)
        (self.templates / 'redirect.html').write_text(redirectTemplate, encoding='utf8')

        self._writeRecords('company', companyRecords)
        self._writeRecords('blog', blogRecords)
        self._writeRecords('redirects', redirectRecords)
        for kind, entries in fragments.items():
            self._writeRecords(kind, ({'id': index, 'html': html} for html, index in entries.items()))

        environment = Environment(loader=FileSystemLoader(self.templates), undefined=StrictUndefined,
                                  keep_trailing_newline=True)
        for key, family in regions.items():
            template = environment.get_template(key + '.html')
            for index, (expected, _) in enumerate(family.variants):
                if template.render(variant=index) != expected:
                    raise ValueError(f'{key} template changes legacy layout {index}: {template.render(variant=index)[:60]!r}')

        print(f'Exported {len(companyRecords)} company pages, {len(blogRecords)} blog records, '
              f'{len(redirectRecords)} old redirects, and shared templates')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    CorporateSourceExport(args.source, args.target).run()
