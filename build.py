"""Build the authoritative corporate site or the isolated editorial preview."""

import argparse
from enum import Enum
from pathlib import Path

from nuwa_cms import SiteBuilder

from CorporateRenderer import CorporateRenderer
from EditorialPreview import EditorialRenderer


class WebsiteProfile(Enum):
    CORPORATE = 'snapshot'
    EDITORIAL = 'editorial'


class WebsiteBuild:
    def __init__(self, root):
        self.root = root

    def run(self, profile=WebsiteProfile.CORPORATE, *, production=False):
        if profile is WebsiteProfile.EDITORIAL:
            if production:
                raise ValueError('The editorial preview cannot be published as the corporate site')
            renderer = EditorialRenderer(self.root)
        else:
            renderer = CorporateRenderer(self.root, production=production)

        site = SiteBuilder(self.root / 'site', renderer).build()
        print('Site output:', site)
        return site

    @classmethod
    def main(cls):
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--mode', choices=[profile.value for profile in WebsiteProfile],
                            default=WebsiteProfile.CORPORATE.value,
                            help='Use the corporate site (default) or isolated editorial preview')
        parser.add_argument('--production', action='store_true',
                            help='Prepare production metadata; deployment remains separate')
        options = parser.parse_args()
        profile = WebsiteProfile(options.mode)
        if options.production and profile is WebsiteProfile.EDITORIAL:
            parser.error('Production metadata is supported for the corporate site only')

        cls(Path(__file__).resolve().parent).run(profile, production=options.production)


if __name__ == '__main__':
    WebsiteBuild.main()
