"""Expose direct public sharing and LINE contact links without engagement widgets."""

from urllib.parse import unquote, urlencode, urljoin


class SocialLinks:
    def __init__(self, catalog, routes, copies):
        self.catalog = catalog
        self.routes = routes
        self.copies = copies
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

    def _contact(self, document, locale):
        copy = self.copies.forLocale(locale.key)
        brand = self.copies.data(locale.key)['site_brand']

        for widget in document.select('[data-blog-line-contact]'):
            heading = widget.find_parent(class_='w-follow').select_one('.title-text-wrap p')
            heading.string = copy.text('聯絡我們')
            widget.replace_with(self._link(document, copy.text('LINE 聯絡小媧'), brand['contact']['line_url']))

    def applyDocument(self, document, relative, locale):
        self._sharing(document, relative, locale)
        self._contact(document, locale)

        for link in document.select('.add-to-pocket'):
            link.decompose()
