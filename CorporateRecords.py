"""Read the ordered, version-controlled corporate content records."""

import json


class CorporateRecords:
    def __init__(self, root):
        self.directory = root / 'content/corporate'

    def read(self, kind):
        directory = self.directory / kind
        paths = sorted(directory.glob('*.jsonl'))
        if not paths:
            raise FileNotFoundError(f'Missing corporate records: {directory}')

        for path in paths:
            with path.open(encoding='utf8') as stream:
                for number, line in enumerate(stream, 1):
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as reason:
                        raise ValueError(f'Invalid corporate source: {path}:{number}') from reason

                    yield record

    def settings(self, name):
        return json.loads((self.directory / name).read_text(encoding='utf8'))
