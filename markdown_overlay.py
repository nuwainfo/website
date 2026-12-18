"""Markdown content overrides placed inside the captured TopTen HTML shell.

Unchanged legacy source is retained verbatim for snapshot parity. When an editor
commits a modified .md, only that page's original content sections are replaced.
New posts reuse the legacy blog-detail/card DOM with existing theme classes.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json,re,html
import mistune
from nuwa_cms import MarkdownDocument
from bs4 import BeautifulSoup


class MarkdownOverlay:
    def __init__(self, root: Path, site: Path):
        self.root = root
        self.site = site
        self.markdown = mistune.create_markdown(escape=False, plugins=['table', 'strikethrough'])
        self.articleTemplate = None
        self.navigationTemplate = None

    def _changed(self, p:Path, hashes:dict)->bool:
        return hashlib.sha256(p.read_bytes()).hexdigest()!=hashes.get(p.relative_to(self.root).as_posix())

    def _readDocument(self, p:Path):return BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')

    def _writeDocument(self, p:Path,soup):p.write_text(str(soup),encoding='utf-8')

    def _bodyFragment(self, body:str):return BeautifulSoup(self.markdown(body),'html.parser')

    def _replaceSections(self, doc,body):
        old=[s for s in doc.select('section') if ('large-padding' in ' '.join(s.get('class',[])) or 'large-padding-top' in ' '.join(s.get('class',[])))]
        if not old:raise ValueError('TopTen content sections missing')

        fragment=self._bodyFragment(body)
        sections=[s for s in fragment.select('section') if s.parent and s.parent.name!='section']
        if sections:
            for s in sections:s.extract()
            for s in sections:old[0].insert_before(s)
        else:
            # Plain Markdown works too. Keep the original layout's container/grid classes.
            wrap=BeautifulSoup('<section class="large-padding"><div class="container"><div class="row"><div class="col-lg-12 col-md-12 col-sm-12 col-xs-12 nuwa-md-content"></div></div></div></section>','html.parser')
            block=wrap.select_one('.nuwa-md-content')
            for child in list(fragment.contents):block.append(child.extract())
            old[0].insert_before(wrap.section)

        for section in old:section.decompose()

    def _overlayPages(self, hashes):
        touched=[]
        for name,route in [('about','about_us'),('services','service')]:
            md=self.root/'content'/'zh-hant'/'pages'/f'{name}.md'
            if not md.exists():continue
            if not self._changed(md, hashes):continue

            meta,body=MarkdownDocument.readParts(md)
            dest=self.site/'zh-hant'/route/'index.html'
            if not dest.is_file():raise ValueError(f'Original page missing: {dest}')
            doc=self._readDocument(dest);self._replaceSections(doc,body)

            # The original TopTen page chrome remains, but the Markdown title
            # must replace demo headings in the page banner and breadcrumb.
            title=str(meta.get('title') or '').strip()
            if title:
                if doc.title: doc.title.string=f'{title} | Nuwa Information'
                heading=doc.select_one('.crumina-stunning-header h1.page-title')
                if heading: heading.string=title
                crumb=doc.select_one('.crumina-stunning-header .breadcrumbs-item.trail-end > span:last-child')
                if crumb: crumb.string=title

            self._writeDocument(dest,doc);touched.append(str(dest.relative_to(self.site)))

        return touched

    def _blogDetailTemplate(self):
        candidates=sorted((self.site/'zh-hant'/'blog').glob('*/index.html'))
        for p in candidates:
            d=self._readDocument(p)
            if d.select_one('article.entry .post-details-content') and d.select_one('h2.post-title'):
                return d

        raise RuntimeError('No captured blog detail template found')

    def captureArticleTemplate(self):
        self.articleTemplate = self._blogDetailTemplate()

        for path in sorted((self.site / 'zh-hant/blog').glob('*/index.html')):
            document = self._readDocument(path)
            if (document.select_one('article.entry .post-details-content') and
                    document.select_one('h2.post-title') and
                    document.select_one('.post-pagination .btn-prev-wrap') and
                    document.select_one('.post-pagination .btn-next-wrap')):
                self.navigationTemplate = document
                return

        raise RuntimeError('No captured article template with navigation found')

    def _articleMetadataLines(self, meta):
        categories=meta.get('categories') or []
        if isinstance(categories,str):categories=[categories]
        tags=meta.get('tags') or []
        if isinstance(tags,str):tags=[tags]
        return [f"作者：{meta.get('author','Nuwa Information')}",
                f"日期：{meta.get('date','')}",
                "分類："+'、'.join(str(t) for t in categories),
                "標籤："+'、'.join(str(t) for t in tags)]

    def _changeArticle(self, doc,meta,body,*,newPost=False):
        target=doc.select_one('.post-details-content > div')
        if target is None:raise ValueError('Original Blog body container missing')

        title=meta.get('title','Untitled')
        titleElement=target.select_one('h2.post-title')
        if titleElement:titleElement.string=str(title)
        cover=meta.get('featured_image','')
        firstImage=target.select_one('img')
        if cover and firstImage:
            firstImage['src']=str(cover)
            firstImage['alt']=str(meta.get('featured_image_alt',title))

        # Original entry hero, image, heading, metadata and sidebar stay in place.
        # Only *article prose* after its metadata block is replaced.
        heading=target.select_one('h2.post-title')
        if heading is None:raise ValueError('Blog post title not found')
        after=heading.find_next_sibling('div')
        if after is None:raise ValueError('Blog post byline not found')

        if newPost:
            after.clear()
            ul=doc.new_tag('ul',attrs={'class':'article-info'})
            for text in self._articleMetadataLines(meta):
                li=doc.new_tag('li');li.string=text;ul.append(li)
            after.append(ul)

        for child in list(after.next_siblings):child.extract()
        bodyTarget=target
        if newPost:
            bodyTarget=doc.new_tag('div',attrs={'class':'nuwa-article-body'})
            target.append(bodyTarget)
        for node in list(self._bodyFragment(body).contents):bodyTarget.append(node.extract())

        if doc.title:doc.title.string=str(title)+' | Nuwa Information'
        pageHeading=doc.select_one('.crumina-stunning-header h1')
        if pageHeading:pageHeading.string=str(title)
        if newPost:
            for element in doc.select('.post-details-content > .post-details-updated, .post-details-content > .tags-list'):
                element.decompose()
            if doc.html:doc.html['lang']=str(meta.get('language','zh-Hant'))
            head=doc.head
            if head:
                for tag in head.select('link[rel=canonical]'):tag.decompose()
                desc=head.find('meta',attrs={'name':'description'})
                if desc:desc['content']=str(meta.get('description',''))

    def _overlayArchive(self, hashes):
        touched=[]
        for md in sorted((self.root/'content/zh-hant/blog/archive').glob('*.md')):
            if not self._changed(md, hashes):continue
            meta,body=MarkdownDocument.readParts(md)
            slug=str(meta['slug']).strip('/')
            dest=self.site/'zh-hant'/'blog'/slug/'index.html'
            if not dest.is_file():raise ValueError(f'Captured archive route absent: {slug}')
            doc=self._readDocument(dest)
            self._changeArticle(doc,meta,body)
            self._writeDocument(dest,doc)
            touched.append(slug)

        return touched

    def newArticleCard(self, templateDocument,post,uri):
        old=templateDocument.select_one('article.entry.post-standard')
        if old is None:raise ValueError('Original Blog listing card missing')
        card=BeautifulSoup(str(old),'html.parser').select_one('article')
        if card is None:raise ValueError('Card clone failed')

        # Reuse TopTen card styles, replace only semantic contents.
        anchor=card.select_one('h2 a, h3 a, .post-title a')
        if anchor:
            anchor.string=str(post['title']);anchor['href']=uri
        else:
            title=card.find(['h2','h3'])
            if title:
                title.clear();a=BeautifulSoup('<a></a>','html.parser').a;a['href']=uri;a.string=str(post['title']);title.append(a)
        for a in card.select('a[href]'):
            if a.get_text(' ',strip=True)==str(post['title']):a['href']=uri

        # Discard the *old* article's metrics, author, category and sidebar widgets.
        for node in card.select('.post-additional-info,.author-pocket-post,.post-category-wrap'):
            node.decompose()
        data=card.select_one('.article-info')
        if data:
            data.clear()
            for text in self._articleMetadataLines(post):
                li=BeautifulSoup('<li></li>','html.parser').li;li.string=text;data.append(li)

        thumb=card.select_one('.post-thumb')
        if thumb and thumb.select_one('a'):
            thumb.a['href']=uri
        cover=str(post.get('featured_image',''))
        pic=card.select_one('img')
        if pic and cover:pic['src']=cover;pic['alt']=str(post['title'])

        return card

    def applyFreshPosts(self, catalog):
        total = 0
        sample = self.articleTemplate or self._blogDetailTemplate()
        for locale in catalog.config.locales.values():
            available = [entry.article for entry in catalog.forLocale(locale.key).ordered
                         if not entry.historical]

            for article in available:
                meta, body = article.metadata, article.body
                doc = BeautifulSoup(str(sample), 'html.parser')
                meta = dict(meta, language=locale.language)
                self._changeArticle(doc, meta, body, newPost=True)

                dst = self.site / locale.prefix / article.route / 'index.html'
                if dst.exists():
                    raise ValueError(f'Slug conflicts with existing legacy route: {dst}')

                dst.parent.mkdir(parents=True, exist_ok=True)
                self._writeDocument(dst, doc)
                total += 1

        return total

    def applyLegacy(self):
        baseline = self.root / 'data/markdown-baseline.json'
        hashes = json.loads(baseline.read_text(encoding='utf-8')) if baseline.exists() else {}

        pages = self._overlayPages(hashes)
        posts = self._overlayArchive(hashes)
        print(f'Markdown overlays: {len(pages)} pages, {len(posts)} legacy articles edited')
