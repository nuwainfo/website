"""Supply the licensed Roboto faces referenced by the corporate theme."""

from pathlib import Path
import re
import shutil


class FontAssets:
    FONT_FACE = re.compile(r'@font-face\s*\{[^}]+\}', re.S)
    TTF = re.compile(r"""url\(["']?([^)"']+\.ttf)["']?\)""")
    SOURCE = re.compile(r'\bsrc\s*:[^;]+;')

    def __init__(self, root, site):
        self.source = root / 'vendor/roboto'
        self.site = site

    def _useTrueType(self, match):
        face = match.group(0)
        font = self.TTF.search(face)
        if not font or '/Roboto/' not in font.group(1):
            return face

        filename = Path(font.group(1)).name
        if not (self.source / filename).is_file():
            raise FileNotFoundError(f'Missing Roboto face: {filename}')

        face = self.SOURCE.sub('', face)
        return face.replace('}', f'  src: url("{font.group(1)}") format("truetype"); }}')

    def apply(self):
        target = self.site / 'static/fonts/Roboto'
        shutil.copytree(self.source, target, dirs_exist_ok=True)

        for name in ('theme-font.css', 'theme-font.min.css'):
            path = self.site / 'static/css' / name
            source = path.read_text(encoding='utf-8')
            path.write_text(self.FONT_FACE.sub(self._useTrueType, source), encoding='utf-8')
