"""Expose direct public sharing and LINE follow links without engagement widgets."""

from urllib.parse import quote, unquote, urlencode, urljoin


class SocialLinks:
    def __init__(self, catalog, routes):
        self.catalog = catalog
        self.routes = routes
        self.published = {locale.key: {article.route for article in catalog.forLocale(locale.key).readArticles()
                                      if article.isPublished}
                          for locale in catalog.config.locales.values()}

    @staticmethod
    def _link(document, label, href):
        link = document.new_tag('a', href=href, attrs={
            'class': 'crumina-button button--dark button--s',
            'target': '_blank', 'rel': 'noopener noreferrer'})
        link.string = label
        return link

    def _sharing(self, document, relative, locale):
        if not document.select_one('article.entry .post-details-content'):
            return

        route = self.routes.publicURL(relative)
        published = unquote(route[len(locale.path):]) in self.published[locale.key]
        hosts = document.select('.socials')
        if published and not hosts:
            host = document.new_tag('div', attrs={'class': 'socials'})
            document.select_one('article.entry .post-details-content').append(host)
            hosts = [host]

        for host in hosts:
            host.clear()
            if not published:
                continue

            canonical = urljoin(self.catalog.config.siteURL, route)
            facebook = 'https://www.facebook.com/sharer/sharer.php?' + urlencode({'u': canonical})
            line = 'https://social-plugins.line.me/lineit/share?' + urlencode({'url': canonical})

            host.append(self._link(document, 'Share on Facebook', facebook))
            host.append(' ')
            host.append(self._link(document, 'Share on LINE', line))

    def _follow(self, document):
        for widget in document.select('.line-it-button[data-type="friend"][data-lineid]'):
            account = widget['data-lineid']
            href = 'https://line.me/R/ti/p/' + quote('@' + account.lstrip('@'), safe='@')
            widget.replace_with(self._link(document, 'Follow on LINE', href))

    def applyDocument(self, document, relative, locale):
        self._sharing(document, relative, locale)
        self._follow(document)

        for link in document.select('.add-to-pocket'):
            link.decompose()
