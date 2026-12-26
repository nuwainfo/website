"""Add the first-party analytics loader to production presentation pages."""

import json
from urllib.parse import urlsplit

from nuwa_cms import Analytics


class PublicAnalytics(Analytics):
    LOADER = '/static/js/umami-loader.js'

    @classmethod
    def read(cls, root, config):
        settings = json.loads((root / 'data/analytics.json').read_text(encoding='utf-8'))

        return cls(settings['endpoint'], settings['website_id'], urlsplit(config.siteURL).hostname,
                   recordsSessions=True, excludesQuery=True)

    def install(self, site):
        (site / self.LOADER.lstrip('/')).write_text(self.source, encoding='utf-8')

    def apply(self, document):
        for script in document.head.select(f'script[src="{self.LOADER}"]'):
            script.decompose()

        document.head.append(document.new_tag('script', attrs={'src': self.LOADER, 'defer': '', **self.attributes}))
