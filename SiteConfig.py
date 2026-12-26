"""Site-specific locale settings for the preserved website routes."""

import json
from pathlib import Path

from nuwa_cms import LocaleConfig, SiteConfig


class NuwaSiteConfig(SiteConfig):
    def __init__(self, root: Path, *, preview=False):
        data = json.loads((root / 'data/site-locales.json').read_text(encoding='utf-8'))
        locales = [LocaleConfig(locale['key'], locale['prefix'], locale['language'],
                                locale['description']) for locale in data['locales']]
        self.defaultLocale = data['default_locale']
        self.languagePreferenceCookie = data['language_preference_cookie']
        self.localeLabels = {locale['key']: locale['label'] for locale in data['locales']}
        self.languageMenuLabels = {locale['key']: locale['menu_label']
                                   for locale in data['locales']}

        siteURL = data['preview_site_url'] if preview else data['site_url']
        super().__init__(data['site_name'], siteURL, locales)
        if self.defaultLocale not in self.locales:
            raise ValueError('Invalid default locale')

    def localeForPath(self, path):
        prefix = path.lstrip('/').split('/', 1)[0]
        return next((locale for locale in self.locales.values() if locale.prefix == prefix), None)

    def pathForLocale(self, path, localeKey):
        source = self.localeForPath(path)
        if source is None:
            return path

        suffix = path.lstrip('/').partition('/')[2]
        return self.locales[localeKey].path + suffix
