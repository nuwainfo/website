"""Site-specific locale settings for the preserved website routes."""

from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from nuwa_cms import LocaleConfig, SiteConfig


class NuwaSiteConfig(SiteConfig):
    @staticmethod
    def currentYear():
        return datetime.now(ZoneInfo('Asia/Taipei')).year

    def __init__(self, root: Path, *, preview=False):
        data = json.loads((root / 'data/site-locales.json').read_text(encoding='utf-8'))
        locales = [LocaleConfig(locale['key'], locale['prefix'], locale['language'],
                                locale['description'], label=locale['label']) for locale in data['locales']]
        self.languagePreferenceCookie = data['language_preference_cookie']
        self.languageMenuLabels = {locale['key']: locale['menu_label']
                                   for locale in data['locales']}

        siteURL = data['preview_site_url'] if preview else data['site_url']
        super().__init__(data['site_name'], siteURL, locales, defaultLocale=data['default_locale'])

        mail = json.loads((root / 'data/contact-mail.json').read_text(encoding='utf-8'))
        labels = mail['labels']
        labels['submittedAt'] = labels.pop('submitted_at')
        self.contactMail = {'siteName': self.locales[self.defaultLocale].description,
                            'timeZone': mail['time_zone'], 'previewLabel': mail['preview_label'], 'labels': labels}

    def localeForPath(self, path):
        prefix = path.lstrip('/').split('/', 1)[0]
        return next((locale for locale in self.locales.values() if locale.prefix == prefix), None)

    def pathForLocale(self, path, localeKey):
        source = self.localeForPath(path)
        if source is None:
            return path

        suffix = path.lstrip('/').partition('/')[2]
        return self.locales[localeKey].path + suffix
