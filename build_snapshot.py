"""Faithfully publish the HTTrack rendering, preserving its DOM, CSS, artwork and copy.

This baseline deliberately does NOT transform the old website into Markdown.
The HTML snapshots are the visual acceptance baseline. Markdown overlays can be
introduced one page at a time *after* the baseline is approved.
"""
from __future__ import annotations
from pathlib import Path
import re
import io, zipfile, shutil, hashlib, json

from nuwa_cms import Renderer, SiteBuilder
from LicensedAssets import LicensedAssets
from NuwaArticleCatalog import NuwaArticleCatalog
from SiteConfig import NuwaSiteConfig
from SitePublishing import SitePublishing
from markdown_overlay import MarkdownOverlay
from strip_blog_engagement import remove_engagement

ROOT = Path(__file__).resolve().parent


def extract_archive(root: Path, site: Path, category: str) -> int:
    base = root / '.snapshot'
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
            dest = (site / name).resolve()
            if not dest.is_relative_to(site.resolve()) or name.startswith('/'):
                raise ValueError(f'Invalid snapshot path {name}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(member))
            count += 1
    return count


def normalize_static_urls(site: Path):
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
    for page in site.rglob('*.html'):
        if not page.is_file():continue
        body=page.read_text(encoding='utf-8',errors='replace')
        new=body
        for pat,repl in expressions:new=pat.sub(repl,new)
        if new!=body:page.write_text(new,encoding='utf-8')
        checked+=1
    required=('css/vendors/Bootstrap/bootstrap.min.css','css/plugins/navigation.min.css','css/main.css','css/theme-font.min.css','css/MyStyle.css')
    missing=[p for p in required if not (site/'static'/p).is_file()]
    if missing:raise AssertionError('Required licensed stylesheets missing: '+', '.join(missing))
    home=(site/'zh-hant'/'index.html').read_text(encoding='utf8')
    for p in required:
        if '/static/'+p not in home:raise AssertionError('Wrong stylesheet URL /static/'+p)
    print(f'Normalized asset URLs on {checked} HTML documents; required stylesheets verified')

def disable_obsolete_cms_asset_rewriter(site: Path):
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
    script = site / 'static/js/FixTemplate.js'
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


class SnapshotRenderer(Renderer):
    def __init__(self, root: Path):
        self.root = root

    def prepare(self):
        NuwaArticleCatalog.validateSources(self.root, NuwaSiteConfig(self.root).locales)

        LicensedAssets(self.root).ensure()

    def render(self, output):
        site = output.directory
        static = self.root / 'static'
        if static.exists():
            output.copyAssets(static, Path('static'))

        pages = extract_archive(self.root, site, 'html')
        assets = extract_archive(self.root, site, 'assets')

        MarkdownOverlay(self.root, site).apply()
        normalize_static_urls(site)
        disable_obsolete_cms_asset_rewriter(site)

        remove_engagement(site)

        home = site / 'zh-hant' / 'index.html'
        if not home.is_file():
            raise AssertionError('Missing original Traditional Chinese homepage')
        if 'Search Engine Optimization!' not in home.read_text(encoding='utf8'):
            raise AssertionError('HTTrack original homepage changed: 1:1 baseline invalid')

        articleCount = len(list((site / 'zh-hant' / 'blog').rglob('index.html')))
        print(f'HTTrack snapshot ready: {pages} HTML, {assets} assets, {articleCount} blog-related routes')

    def publishMetadata(self, output):
        SitePublishing(self.root, output.directory).writeFeeds()

    def writeHostingFiles(self, output):
        site = output.directory

        # Keep current production domain intact, and refuse crawlers during review.
        # Avoid Cloudflare Pages SPA fallback serving HTML (200) for missing CSS/JS.
        # Unknown paths must return a genuine 404 instead of an index.html document.
        (site / '404.html').write_text(
            '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
            '<meta name="robots" content="noindex"><title>404 | Nuwa</title></head>'
            '<body><h1>404 - Page not found</h1><p><a href="/zh-hant/">Home</a></p></body></html>\n',
            encoding='utf-8',
        )
        (site / 'robots.txt').write_text('User-agent: *\nDisallow: /\n', encoding='utf8')
        (site / '_headers').write_text('/*\n  X-Robots-Tag: noindex, nofollow\n', encoding='utf8')

        # Preview-only: point dynamic shopping links to the still-live Django site.
        # REMOVE/REPLACE before production DNS cutover to avoid a redirect loop.
        (site / '_redirects').write_text('/shop/* https://www.nuwainfo.com/shop/:splat 302\n', encoding='utf8')

        # Shop is a separate dynamic service, not a usable part of a static snapshot.
        # An HTML link in the snapshot may still point to /shop; do not generate a fake checkout.
        for banned in ('shop', 'captcha', 'cdn-cgi'):
            target = site / banned
            if target.exists():
                shutil.rmtree(target)


def build():
    site = SiteBuilder(ROOT / 'site', SnapshotRenderer(ROOT)).build()
    print('Site output:', site)


if __name__ == '__main__':
    build()
