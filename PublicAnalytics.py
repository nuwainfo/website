"""Add the first-party analytics loader to production presentation pages."""

import json
from urllib.parse import urlsplit


class PublicAnalytics:
    LOADER = '/static/js/umami-loader.js'

    def __init__(self, root, config):
        settings = json.loads((root / 'data/analytics.json').read_text(encoding='utf-8'))
        self.endpoint = settings['endpoint']
        self.websiteID = settings['website_id']
        self.domain = urlsplit(config.siteURL).hostname

    def apply(self, document):
        for script in document.head.select(f'script[src="{self.LOADER}"]'):
            script.decompose()

        document.head.append(document.new_tag('script', attrs={
            'src': self.LOADER, 'defer': '',
            'data-domain': self.domain, 'data-endpoint': self.endpoint,
            'data-website-id': self.websiteID,
        }))
