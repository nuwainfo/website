"""Load the approved legacy route and resource disposition."""

import json


class PublicPolicy:
    def __init__(self, root):
        data = json.loads((root / 'data/public-route-policy.json').read_text(encoding='utf-8'))
        self.redirects = data['redirects']
        self.rootAliases = tuple(data['root_aliases'])
        self.retired = frozenset(data['retired'])
        self.categoryParents = data['category_parents']
        self.unavailableImages = frozenset(data['unavailable_images'])
