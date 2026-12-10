"""Site-specific locale settings for the preserved website routes."""

import json
from pathlib import Path

from nuwa_cms import LocaleConfig, SiteConfig


class NuwaSiteConfig(SiteConfig):
    def __init__(self, root: Path, *, preview=False):
        data = json.loads((root / 'data/site-locales.json').read_text(encoding='utf-8'))
        locales = [LocaleConfig(**locale) for locale in data['locales']]

        siteURL = data['preview_site_url'] if preview else data['site_url']
        super().__init__(data['site_name'], siteURL, locales)
