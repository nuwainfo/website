"""Faithfully publish the HTTrack rendering, preserving its DOM, CSS, artwork and copy.

This baseline deliberately does NOT transform the old website into Markdown.
The HTML snapshots are the visual acceptance baseline. Markdown overlays can be
introduced one page at a time *after* the baseline is approved.
"""
from __future__ import annotations
from pathlib import Path
import re
import io, zipfile, shutil, hashlib, json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'site'


def extract_archive(category: str) -> int:
    base = ROOT / '.snapshot'
    pieces = sorted(base.glob(f'{category}-[0-9][0-9][0-9].part'))
    if not pieces:
        raise FileNotFoundError(f'Missing .snapshot/{category}-NNN.part; see docs/source-import.md')
    packed = b''.join(p.read_bytes() for p in pieces)
    manifest_path = base / 'manifest.json'
    if manifest_path.is_file():
        details = json.loads(manifest_path.read_text(encoding='utf8')).get(category,{})
        if details.get('sha256') != hashlib.sha256(packed).hexdigest():
            raise ValueError(f'Corrupted {category} snapshot source parts')
    count = 0
    with zipfile.ZipFile(io.BytesIO(packed)) as z:
        for member in z.infolist():
            if member.is_dir(): continue
            name = member.filename.replace('\\', '/')
            dest = (OUT / name).resolve()
            if not dest.is_relative_to(OUT.resolve()) or name.startswith('/'):
                raise ValueError(f'Invalid snapshot path {name}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(member))
            count += 1
    return count


def normalize_static_urls():
    """Use absolute local asset URLs across all snapshot path depths.

    HTTrack generated ../static and ../../static links relative to each crawled
    URL. A CDN's slash-canonicalization can otherwise break every stylesheet.
    """
    expressions=[
        (re.compile(r'(?P<q>["\'])(?:\.\./)+static/'),r'\g<q>/static/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+media/'),r'\g<q>/media/'),
        (re.compile(r'(?P<q>["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/'),r'\g<q>/\2/'),
    ]
    checked=0
    for page in OUT.rglob('*.html'):
        if not page.is_file():continue
        body=page.read_text(encoding='utf-8',errors='replace')
        new=body
        for pat,repl in expressions:new=pat.sub(repl,new)
        if new!=body:page.write_text(new,encoding='utf-8')
        checked+=1
    required=('css/vendors/Bootstrap/bootstrap.min.css','css/plugins/navigation.min.css','css/main.css','css/theme-font.min.css','css/MyStyle.css')
    missing=[p for p in required if not (OUT/'static'/p).is_file()]
    if missing:raise AssertionError('Required licensed stylesheets missing: '+', '.join(missing))
    home=(OUT/'zh-hant'/'index.html').read_text(encoding='utf8')
    for p in required:
        if '/static/'+p not in home:raise AssertionError('Wrong stylesheet URL /static/'+p)
    print(f'Normalized asset URLs on {checked} HTML documents; required stylesheets verified')

def disable_obsolete_cms_asset_rewriter():
    """Disable the old Django-CMS workaround that dynamically changes CSS/JS URLs.

    The static snapshot has already normalized all CSS/JS links to /static/.
    FixTemplate.js still tries to prefix them with CMS_STATIC (an HTTrack
    /static/index.html placeholder). On Cloudflare Pages, missing paths can
    resolve to the HTML fallback with HTTP 200, which makes the legacy jQuery
    success callback replace valid CSS hrefs *after* first paint. The page
    then flashes from correctly styled to completely unstyled.

    Keep the earlier CMS placeholder DOM fixes; remove ONLY the last handler
    which rewrites <link> and <script> URLs.
    """
    script = OUT / 'static/js/FixTemplate.js'
    if not script.is_file():
        raise FileNotFoundError(f'Expected legacy workaround script: {script}')
    source = script.read_text(encoding='utf-8')
    marker = '// Fix template use js to render link #2982.'
    unsafe = "var allLink = $j('link, script').each"
    if source.count(marker) != 1 or source.count(unsafe) != 1:
        raise ValueError('Legacy FixTemplate.js has changed; inspect it before publishing')
    safe = source[:source.index(marker)].rstrip()
    safe += '\n\n// Static-site migration: removed CMS-only asset-link rewriting (#2982).\n'
    script.write_text(safe, encoding='utf-8')
    if unsafe in script.read_text(encoding='utf-8'):
        raise AssertionError('CMS asset URL mutation is still present')
    print('Disabled obsolete Django-CMS CSS/JS URL mutation (FixTemplate.js)')


def remove_legacy_blog_engagement():
    """Remove obsolete engagement UI from generated Blog HTML only.

    This deliberately operates on site/ after Markdown overlays have rendered.
    Historical snapshots, licensed theme assets and author/date/category/tags
    are left unchanged. No comments, ratings or pageview backend is migrated.
    """
    from bs4 import BeautifulSoup
    metric = re.compile(
        r'^\s*(?:瀏覽|浏览|觀看|观看|留言|評論|评论|按讚|点赞|'
        r'瀏覽數|浏览量|views?|likes?|comments?)\s*[:：]?\s*\d*\s*    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    # Base licensed TopTen assets are also used by the optional editorial mode.
    from build_editorial import ensure_assets
    ensure_assets()
    static = ROOT / 'static'
    if static.exists():
        shutil.copytree(static, OUT / 'static', dirs_exist_ok=True)
    pages = extract_archive('html')
    assets = extract_archive('assets')
    from markdown_overlay import apply
    apply()
    normalize_static_urls()
    disable_obsolete_cms_asset_rewriter()
    remove_legacy_blog_engagement()
    # Keep current production domain intact, and refuse crawlers during review.
    # Avoid Cloudflare Pages SPA fallback serving HTML (200) for missing CSS/JS.
    # Unknown paths must return a genuine 404 instead of an index.html document.
    (OUT / '404.html').write_text(
        '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
        '<meta name="robots" content="noindex"><title>404 | Nuwa</title></head>'
        '<body><h1>404 - Page not found</h1><p><a href="/zh-hant/">Home</a></p></body></html>\n',
        encoding='utf-8',
    )
    (OUT / 'robots.txt').write_text('User-agent: *\nDisallow: /\n', encoding='utf8')
    (OUT / '_headers').write_text('/*\n  X-Robots-Tag: noindex, nofollow\n', encoding='utf8')
    # Preview-only: point dynamic shopping links to the still-live Django site.
    # REMOVE/REPLACE before production DNS cutover to avoid a redirect loop.
    (OUT / '_redirects').write_text('/shop/* https://www.nuwainfo.com/shop/:splat 302\n', encoding='utf8')
    # Shop is a separate dynamic service, not a usable part of a static snapshot.
    # An HTML link in the snapshot may still point to /shop; do not generate a fake checkout.
    for banned in ('shop', 'captcha', 'cdn-cgi'):
        target = OUT / banned
        if target.exists():shutil.rmtree(target)
    # This is an offline snapshot, not an HTTP reverse proxy for /shop.
    home = OUT / 'zh-hant' / 'index.html'
    if not home.is_file():raise AssertionError('Missing original Traditional Chinese homepage')
    if 'Search Engine Optimization!' not in home.read_text(encoding='utf8'):
        raise AssertionError('HTTrack original homepage changed: 1:1 baseline invalid')
    article_count = len(list((OUT / 'zh-hant' / 'blog').rglob('index.html')))
    print(f'HTTrack snapshot ready: {pages} HTML, {assets} assets, {article_count} blog-related routes')
    print('Site output:',OUT)

if __name__ == '__main__':build()
,
        re.IGNORECASE,
    )
    modified = 0
    for page in OUT.rglob('*.html'):
        # Exclude non-Blog pages. Both /zh-hant/blog and /zh/blog are included.
        if 'blog' not in page.relative_to(OUT).parts:
            continue
        source = page.read_text(encoding='utf-8', errors='replace')
        if not any(token in source for token in (
            'article-info', 'post-additional-info', 'comment-respond',
            'leave-comment-form', 'leave-reply', 'class="comments"',
        )):
            continue
        doc = BeautifulSoup(source, 'html.parser')
        removed = False
        # Remove complete legacy comment list, comment form/CTA and
        # view/comment counters. The regular Blog article/card shell remains.
        for node in list(doc.select(
            '.comments, .comment-respond, .leave-reply, '
            '.post-additional-info, form.leave-comment-form, '
            'form[action*="/comments/add"]'
        )):
            if node.parent is not None:
                node.decompose()
                removed = True
        for li in list(doc.select('.article-info li')):
            if metric.fullmatch(li.get_text(' ', strip=True)):
                li.decompose()
                removed = True
        if removed:
            page.write_text(str(doc), encoding='utf-8')
            modified += 1
    print(f'Removed legacy comments, view and like counters from {modified} Blog pages')


def build():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    # Base licensed TopTen assets are also used by the optional editorial mode.
    from build_editorial import ensure_assets
    ensure_assets()
    static = ROOT / 'static'
    if static.exists():
        shutil.copytree(static, OUT / 'static', dirs_exist_ok=True)
    pages = extract_archive('html')
    assets = extract_archive('assets')
    from markdown_overlay import apply
    apply()
    normalize_static_urls()
    disable_obsolete_cms_asset_rewriter()
    # Keep current production domain intact, and refuse crawlers during review.
    # Avoid Cloudflare Pages SPA fallback serving HTML (200) for missing CSS/JS.
    # Unknown paths must return a genuine 404 instead of an index.html document.
    (OUT / '404.html').write_text(
        '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
        '<meta name="robots" content="noindex"><title>404 | Nuwa</title></head>'
        '<body><h1>404 - Page not found</h1><p><a href="/zh-hant/">Home</a></p></body></html>\n',
        encoding='utf-8',
    )
    (OUT / 'robots.txt').write_text('User-agent: *\nDisallow: /\n', encoding='utf8')
    (OUT / '_headers').write_text('/*\n  X-Robots-Tag: noindex, nofollow\n', encoding='utf8')
    # Preview-only: point dynamic shopping links to the still-live Django site.
    # REMOVE/REPLACE before production DNS cutover to avoid a redirect loop.
    (OUT / '_redirects').write_text('/shop/* https://www.nuwainfo.com/shop/:splat 302\n', encoding='utf8')
    # Shop is a separate dynamic service, not a usable part of a static snapshot.
    # An HTML link in the snapshot may still point to /shop; do not generate a fake checkout.
    for banned in ('shop', 'captcha', 'cdn-cgi'):
        target = OUT / banned
        if target.exists():shutil.rmtree(target)
    # This is an offline snapshot, not an HTTP reverse proxy for /shop.
    home = OUT / 'zh-hant' / 'index.html'
    if not home.is_file():raise AssertionError('Missing original Traditional Chinese homepage')
    if 'Search Engine Optimization!' not in home.read_text(encoding='utf8'):
        raise AssertionError('HTTrack original homepage changed: 1:1 baseline invalid')
    article_count = len(list((OUT / 'zh-hant' / 'blog').rglob('index.html')))
    print(f'HTTrack snapshot ready: {pages} HTML, {assets} assets, {article_count} blog-related routes')
    print('Site output:',OUT)

if __name__ == '__main__':build()
