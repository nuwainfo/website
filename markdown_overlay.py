"""Markdown content overrides placed inside the captured TopTen HTML shell.

Unchanged legacy source is retained verbatim for snapshot parity. When an editor
commits a modified .md, only that page's original content sections are replaced.
New posts reuse the legacy blog-detail/card DOM with existing theme classes.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json,re,html
import yaml,mistune
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'site'
MD=mistune.create_markdown(escape=False,plugins=['table','strikethrough'])
BASELINE=ROOT/'data'/'markdown-baseline.json'
VALID_SLUG=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
LANGS={'zh-hant':'zh-hant','en':'en','zh-hans':'zh-hans'}

def frontmatter(p:Path):
    raw=p.read_text(encoding='utf-8')
    if not raw.startswith('---\n'):
        raise ValueError(f'{p}: YAML frontmatter required')
    m=re.match(r'\A---\n(.*?)\n---\n(.*)',raw,re.S)
    if not m:raise ValueError(f'{p}: invalid frontmatter delimiter')
    data=yaml.safe_load(m.group(1)) or {}
    if not isinstance(data,dict):raise ValueError(f'{p}: frontmatter must be mapping')
    return data,m.group(2)

def changed(p:Path,hashes:dict)->bool:
    return hashlib.sha256(p.read_bytes()).hexdigest()!=hashes.get(p.relative_to(ROOT).as_posix())

def soup_doc(p:Path):return BeautifulSoup(p.read_text(encoding='utf-8'),'html.parser')
def write_doc(p:Path,soup):p.write_text(str(soup),encoding='utf-8')
def body_fragment(body:str):return BeautifulSoup(MD(body),'html.parser')

def replace_sections(doc,body):
    old=[s for s in doc.select('section') if ('large-padding' in ' '.join(s.get('class',[])) or 'large-padding-top' in ' '.join(s.get('class',[])))]
    if not old:raise ValueError('TopTen content sections missing')
    fragment=body_fragment(body)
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

def overlay_pages(hashes):
    touched=[]
    for name,route in [('about','about_us'),('services','service')]:
        md=ROOT/'content'/'zh-hant'/'pages'/f'{name}.md'
        if not md.exists():continue
        if not changed(md,hashes):continue
        meta,body=frontmatter(md)
        dest=OUT/'zh-hant'/route/'index.html'
        if not dest.is_file():raise ValueError(f'Original page missing: {dest}')
        doc=soup_doc(dest);replace_sections(doc,body)
        # The original TopTen page chrome remains, but the Markdown title
        # must replace demo headings in the page banner and breadcrumb.
        title=str(meta.get('title') or '').strip()
        if title:
            if doc.title: doc.title.string=f'{title} | Nuwa Information'
            heading=doc.select_one('.crumina-stunning-header h1.page-title')
            if heading: heading.string=title
            crumb=doc.select_one('.crumina-stunning-header .breadcrumbs-item.trail-end > span:last-child')
            if crumb: crumb.string=title
        write_doc(dest,doc);touched.append(str(dest.relative_to(OUT)))
    return touched

def blog_detail_template():
    candidates=sorted((OUT/'zh-hant'/'blog').glob('*/index.html'))
    for p in candidates:
        d=soup_doc(p)
        if d.select_one('article.entry .post-details-content') and d.select_one('h2.post-title'):
            return d
    raise RuntimeError('No captured blog detail template found')

def text_list(meta):
    categories=meta.get('categories') or []
    if isinstance(categories,str):categories=[categories]
    tags=meta.get('tags') or []
    if isinstance(tags,str):tags=[tags]
    return [f"作者：{meta.get('author','Nuwa Information')}",
            f"日期：{meta.get('date','')}",
            "分類："+'、'.join(str(t) for t in categories),
            "標籤："+'、'.join(str(t) for t in tags)]

def change_article(doc,meta,body,*,new_post=False):
    target=doc.select_one('.post-details-content > div')
    if target is None:raise ValueError('Original Blog body container missing')
    title=meta.get('title','Untitled')
    title_element=target.select_one('h2.post-title')
    if title_element:title_element.string=str(title)
    cover=meta.get('featured_image','')
    first_image=target.select_one('img')
    if cover and first_image:
        first_image['src']=str(cover)
        first_image['alt']=str(meta.get('featured_image_alt',title))
    # Original entry hero, image, heading, metadata and sidebar stay in place.
    # Only *article prose* after its metadata block is replaced.
    heading=target.select_one('h2.post-title')
    if heading is None:raise ValueError('Blog post title not found')
    after=heading.find_next_sibling('div')
    if after is None:raise ValueError('Blog post byline not found')
    if new_post:
        after.clear()
        ul=doc.new_tag('ul',attrs={'class':'article-info'})
        for text in text_list(meta):
            li=doc.new_tag('li');li.string=text;ul.append(li)
        after.append(ul)
    for child in list(after.next_siblings):child.extract()
    for node in list(body_fragment(body).contents):target.append(node.extract())
    if doc.title:doc.title.string=str(title)+' | Nuwa Information'
    page_h1=doc.select_one('.crumina-stunning-header h1')
    if page_h1:page_h1.string=str(title)
    if new_post:
        if doc.html:doc.html['lang']=str(meta.get('language','zh-Hant'))
        head=doc.head
        if head:
            for tag in head.select('link[rel=canonical]'):tag.decompose()
            desc=head.find('meta',attrs={'name':'description'})
            if desc:desc['content']=str(meta.get('description',''))

def overlay_archive(hashes):
    touched=[]
    for md in sorted((ROOT/'content/zh-hant/blog/archive').glob('*.md')):
        if not changed(md,hashes):continue
        meta,body=frontmatter(md)
        slug=str(meta['slug']).strip('/')
        dest=OUT/'zh-hant'/'blog'/slug/'index.html'
        if not dest.is_file():raise ValueError(f'Captured archive route absent: {slug}')
        doc=soup_doc(dest)
        change_article(doc,meta,body)
        write_doc(dest,doc)
        touched.append(slug)
    return touched

def new_article_card(template_doc,post,uri):
    old=template_doc.select_one('article.entry.post-standard')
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
        for text in text_list(post):
            li=BeautifulSoup('<li></li>','html.parser').li;li.string=text;data.append(li)
    thumb=card.select_one('.post-thumb')
    if thumb and thumb.select_one('a'):
        thumb.a['href']=uri
    cover=str(post.get('featured_image',''))
    pic=card.select_one('img')
    if pic and cover:pic['src']=cover;pic['alt']=str(post['title'])
    return card

def overlay_fresh_posts():
    total=0
    # Use a captured article as the template; no new modernized layout.
    sample=blog_detail_template()
    listing=OUT/'zh-hant'/'blog'/'index.html'
    listing_doc=soup_doc(listing)
    card_host=listing_doc.select_one('article.entry.post-standard')
    if card_host is None:raise ValueError('No captured Blog listing cards')
    for locale in LANGS:
        folder=ROOT/'content'/locale/'blog'/'posts'
        if not folder.exists():continue
        available=[]
        for src in folder.glob('*.md'):
            meta,body=frontmatter(src)
            if meta.get('draft') is not True:
                available.append((src,meta,body))
        available.sort(key=lambda x:(int(bool(x[1].get('featured',False))),str(x[1].get('date',''))),reverse=True)
        for src,meta,body in available:
            if meta.get('draft') is True:continue
            slug=str(meta.get('slug',''))
            if not VALID_SLUG.fullmatch(slug):raise ValueError(f'Invalid slug {slug} in {src}')
            doc=BeautifulSoup(str(sample),'html.parser')
            meta=dict(meta,language={'zh-hant':'zh-Hant','en':'en','zh-hans':'zh-Hans'}[locale])
            change_article(doc,meta,body,new_post=True)
            dst=OUT/locale/'blog'/slug/'index.html'
            if dst.exists():raise ValueError(f'Slug conflicts with existing legacy route: {dst}')
            dst.parent.mkdir(parents=True,exist_ok=True)
            write_doc(dst,doc)
            if locale=='zh-hant':
                card=new_article_card(listing_doc,meta,f'/zh-hant/blog/{slug}/')
                card_host.insert_before(card)
            total+=1
    if total:write_doc(listing,listing_doc)
    return total

def apply():
    hashes=json.loads(BASELINE.read_text(encoding='utf-8')) if BASELINE.exists() else {}
    pages=overlay_pages(hashes)
    posts=overlay_archive(hashes)
    fresh=overlay_fresh_posts()
    print(f'Markdown overlays: {len(pages)} pages, {len(posts)} legacy articles edited, {fresh} new locale posts')
