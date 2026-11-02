#!/usr/bin/env python3
"""Audit static Nuwa public-facing content for unreplaced TopTen demo copy.

Run after python build.py. This audit is intentionally conservative: known
unmigrated pages are WARNs, while regressions on migrated pages are errors.
No Django database dump is required or copied into this repository.
"""
from pathlib import Path
import argparse
import sys
from bs4 import BeautifulSoup

SITE = Path(__file__).resolve().parents[1] / 'site'
ROUTES = {
    '/zh-hant/': ('homepage', ['Search Engine Optimization!', 'Our Pricing Packages']),
    '/zh-hant/about_us/': ('snapshot-source', ['Our Vision', 'Short Story About Our Company', 'To be continue', 'We Work for Your Profit']),
    '/zh-hant/service/': ('snapshot-source', ['FULL SERVICES OF OUR DIGITAL AGENCY', 'Our Product Based Services', 'FREE SEO ANALYSIS']),
    '/zh-hant/service/seo/': ('legacy-demo', ['Search Engine Optimization']),
    '/zh-hant/service/local-seo/': ('legacy-demo', ['Quality Skills']),
    '/zh-hant/service/email-marketing/': ('legacy-demo', ['The Best Email Marketing Strategy']),
    '/zh-hant/service/social-media-marketing/': ('legacy-demo', ['Social Media Marketing']),
    '/zh-hant/service/ppc-management/': ('legacy-demo', ['Pay Per Click']),
}

def scan(site=SITE):
    errors = []
    for route,(label,phrases) in ROUTES.items():
        page=site / route.lstrip('/') / 'index.html'
        if not page.exists():
            errors.append(f'MISSING {route}')
            print(f'[ERROR] {route}: missing HTML')
            continue
        doc=BeautifulSoup(page.read_text(encoding='utf8'),'html.parser')
        # Inspect the page content rather than the global nav, which may
        # legitimately link to old service names during this preview phase.
        body=' '.join(s.get_text(' ',strip=True) for s in doc.select('section.large-padding, section.large-padding-top, .crumina-stunning-header'))
        matches=[word for word in phrases if word.casefold() in body.casefold()]
        if label=='snapshot-source':
            # When source Markdown is unchanged, require the exact captured editorial text,
            # including demo text which was actually displayed by the source website.
            from hashlib import sha256
            import json
            repo=Path(__file__).resolve().parents[1]
            name='about' if '/about_us/' in route else 'services'
            md=repo/'content'/'zh-hant'/'pages'/f'{name}.md'
            hashes=json.loads((repo/'data/markdown-baseline.json').read_text(encoding='utf-8'))
            unchanged=sha256(md.read_bytes()).hexdigest()==hashes[md.relative_to(repo).as_posix()]
            if unchanged and len(matches)!=len(phrases):
                errors.append(f'SNAPSHOT CONTENT MISMATCH {route}')
                print(f'[ERROR] {route}: captured original passages are missing')
            elif unchanged:
                print(f'[OK]    {route}: captured original text is present')
            else:
                print(f'[INFO]  {route}: deliberately edited Markdown page; snapshot comparison skipped')
        else:
            print(f'[WARN]  {route}: {label}; detected legacy template material: {", ".join(matches) if matches else "requires manual review"}')
    # Mechanical sweep of every captured HTML page, beyond the manually
    # inventoried core pages. This warns about obsolete shared theme chrome.
    from collections import Counter
    counts = Counter()
    samples = {}
    for page in site.rglob('*.html'):
        if not page.is_file():
            continue  # HTTrack may create directories literally named index.html
        rel = page.relative_to(site).as_posix()
        raw = page.read_text(encoding='utf8', errors='replace')
        counts['all_html'] += 1
        if '/blog/' in '/' + rel:
            counts['blog_html'] += 1
        for label, token in (
            ('TopTen demo subtitle', 'Cool HTML Template'),
            ('TopTen contact email', 'info@topten.com'),
            ('Demo street address', '795 South Park Avenue'),
        ):
            if token in raw:
                counts[label] += 1
                samples.setdefault(label, rel)
    print(f"[INFO] Broad sweep: {counts['all_html']} HTML files, {counts['blog_html']} Blog-related HTML files")
    for label in ('TopTen demo subtitle', 'TopTen contact email', 'Demo street address'):
        if counts[label]:
            print(f"[WARN]  {label}: present in {counts[label]} HTML files; example {samples[label]} — global chrome needs a separate cleanup")
    return errors

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',type=Path,default=SITE)
    args=parser.parse_args()
    failures=scan(args.site)
    if failures:
        for issue in failures:print('  '+issue,file=sys.stderr)
        sys.exit(1)
    print('Content audit passed: original HTTrack copy retained on unchanged pages.')
