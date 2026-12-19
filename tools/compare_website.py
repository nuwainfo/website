"""Compare every byte of two independently built website outputs."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

@dataclass(frozen=True)
class OutputManifest:
    files: dict[str, str]

    @classmethod
    def read(cls, root):
        if not (root / 'zh-hant/index.html').is_file():
            raise ValueError(f'Not a Nuwa website output: {root}')

        return cls({
            name.relative_to(root).as_posix(): sha256(name.read_bytes()).hexdigest()
            for name in sorted(root.rglob('*')) if name.is_file()
        })

    def differences(self, candidate):
        ours, theirs = self.files.keys(), candidate.files.keys()
        return {
            'removed': sorted(ours - theirs),
            'added': sorted(theirs - ours),
            'changed': [name for name in sorted(ours & theirs) if self.files[name] != candidate.files[name]],
        }

class OutputComparison:
    @staticmethod
    def main():
        args = argparse.ArgumentParser(description=__doc__)
        args.add_argument('baseline', type=Path)
        args.add_argument('candidate', type=Path)
        parsed = args.parse_args()

        original = OutputManifest.read(parsed.baseline)
        candidate = OutputManifest.read(parsed.candidate)
        changes = original.differences(candidate)
        print(f'{len(original.files)} baseline files; {len(candidate.files)} candidate files')

        for kind, paths in changes.items():
            print(f'{kind}: {len(paths)}')
            for path in paths:
                print(f'  {path}')

        return int(any(changes.values()))

if __name__ == '__main__':
    raise SystemExit(OutputComparison.main())
