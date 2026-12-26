"""One-time, read-only migration assessment; remove before merging.

Runs only in an isolated CI workspace; never exports archive contents.
"""

from hashlib import sha256
from html import unescape
from pathlib import Path
import re
import io
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import unquote

from LicensedAssets import LicensedAssets


class StaticAssetAssessment:
    _MODES = ((), ('--production',), ('--mode', 'editorial'))
    _TEXT = frozenset(('.css', '.html', '.j2', '.js', '.json', '.jsonl', '.md',
                       '.py', '.svg', '.txt', '.webmanifest', '.xml'))

    def __init__(self, root):
        self.root = root

    def _cleanSource(self, destination):
        destination.mkdir()
        archive = subprocess.check_output(['git', 'archive', 'HEAD'], cwd=self.root)
        with tarfile.open(fileobj=io.BytesIO(archive), mode='r:') as stream:
            stream.extractall(destination, filter='data')

    @staticmethod
    def _build(root, mode):
        started = perf_counter()
        result = subprocess.run([sys.executable, 'build.py', *mode], cwd=root,
                                capture_output=True, text=True, timeout=240)

        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)

        output = root / 'site'
        manifest = {path.relative_to(output).as_posix(): sha256(path.read_bytes()).hexdigest()
                    for path in output.rglob('*') if path.is_file()}

        return manifest, perf_counter() - started

    def _text(self, paths):
        for path in paths:
            if not path.is_file() or path.suffix.lower() not in self._TEXT:
                continue

            yield unquote(unescape(path.read_text(encoding='utf-8', errors='replace')))

    @staticmethod
    def _sourcePaths(root):
        for directory in ('content', 'templates', 'data', 'baseline-assets', 'static', 'vendor'):
            yield from (root / directory).rglob('*')

        yield from root.glob('*.py')

    @staticmethod
    def _referenceExists(relative, corpus):
        name = Path(relative).name
        return name in corpus or relative in corpus

    @staticmethod
    def _dynamicDirectory(relative, corpus):
        directory = str(Path(relative).parent).replace('static/', '', 1) + '/'
        return re.search(re.escape(directory) + r"""['"]\s*(?:\+|\.concat)""", corpus) is not None

    def _discover(self, extracted, baselineRoots):
        members = {path.relative_to(extracted).as_posix(): path
                   for path in (extracted / 'static').rglob('*') if path.is_file()}
        sourceCorpus = '\n'.join(self._text(self._sourcePaths(self.root)))
        outputTexts = []

        for baseline in baselineRoots:
            output = baseline / 'site'
            paths = (path for path in output.rglob('*') if path.relative_to(output).as_posix() not in members
                     or (self.root / 'baseline-assets' / path.relative_to(output).as_posix().removeprefix('static/')).is_file())
            outputTexts.extend(self._text(paths))

        corpus = '\n'.join((sourceCorpus, *outputTexts))
        kept = {'static/css/MyStyle.css'}

        while True:
            found = {relative for relative in members if relative not in kept
                     and (self._referenceExists(relative, corpus) or self._dynamicDirectory(relative, corpus))}
            if not found:
                break

            kept.update(found)
            corpus += '\n' + '\n'.join(self._text(members[path] for path in found))

        # Include all archive files for a given existing source URL if the source refers
        # to that basename; dependencies in all locales, historic content and both
        # renderers are considered. Deliberately retain no unrelated demo tree.
        return members, kept

    @staticmethod
    def _candidateSources(root, members, kept):
        for relative in sorted(kept):
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)

            if not destination.exists():
                shutil.copy2(members[relative], destination)

        shutil.rmtree(root / '.assets')
        (root / 'LicensedAssets.py').unlink()

        for file, line in (('CorporateSources.py', '        LicensedAssets(self.root).extract(self.site)\n'),
                           ('EditorialPreview.py', '        LicensedAssets(self.root).ensure()\n')):
            path = root / file
            content = path.read_text(encoding='utf-8')
            assert line in content
            content = content.replace('from LicensedAssets import LicensedAssets\n', '').replace(line, '')
            path.write_text(content, encoding='utf-8')

    def run(self):
        with TemporaryDirectory(prefix='nuwa-asset-assessment-') as workspace:
            workspace = Path(workspace)
            extracted = workspace / 'extracted'
            extracted.mkdir()
            LicensedAssets(self.root).extract(extracted)
            originals, baselineRoots = [], []

            for index, mode in enumerate(self._MODES):
                baseline = workspace / f'baseline-{index}'
                self._cleanSource(baseline)
                baselineRoots.append(baseline)
                originals.append(self._build(baseline, mode))

            members, kept = self._discover(extracted, baselineRoots)
            excluded = set(members) - kept
            print(f'ASSET_TOTAL: {len(members)} KEEP={len(kept)} REMOVE={len(excluded)}', flush=True)

            for relative in sorted(kept):
                path = members[relative]
                print(f'ASSET_KEEP: {relative}\t{path.stat().st_size}\t{sha256(path.read_bytes()).hexdigest()}', flush=True)

            for relative in sorted(excluded):
                print(f'ASSET_UNUSED: {relative}', flush=True)

            for index, mode in enumerate(self._MODES):
                candidate = workspace / f'candidate-{index}'
                self._cleanSource(candidate)
                self._candidateSources(candidate, members, kept)
                modified, elapsed = self._build(candidate, mode)
                original, baselineElapsed = originals[index]
                removed = set(original) - set(modified)
                added = set(modified) - set(original)
                changed = {name for name in set(original) & set(modified) if original[name] != modified[name]}
                print(f'ASSET_PARITY: {mode} baseline={len(original)} candidate={len(modified)} '
                      f'identical={len(set(original) & set(modified)) - len(changed)} '
                      f'removed={len(removed)} added={len(added)} changed={len(changed)} '
                      f'baselineSeconds={baselineElapsed:.3f} candidateSeconds={elapsed:.3f}', flush=True)

                if added or changed or not removed <= excluded:
                    raise AssertionError(f'Unexpected difference: added={sorted(added)} changed={sorted(changed)} '
                                         f'unexpectedRemoved={sorted(removed - excluded)}')


if __name__ == '__main__':
    StaticAssetAssessment(Path(__file__).resolve().parents[1]).run()
