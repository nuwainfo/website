#!/usr/bin/env python3
"""Import the current, *unchanged* legacy About/Services page sections into Markdown.

Run only when updating the reference capture. This never publishes new marketing copy.
Markdown supports raw HTML, so the purchased TopTen section markup remains intact.
"""
from __future__ import annotations
from pathlib import Path
import hashlib, json, yaml, sys
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
PAGES={'about':'about_us','services':'service'}

def seed():
    from build_snapshot import extract_archive, OUT
    OUT.mkdir(exist_ok=True)
    if not (OUT/'zh-hant'/'about_us'/'index.html').is_file():
        extract_archive('html')
    baseline={}
    for key,route in PAGES.items():
        path=OUT/'zh-hant'/route/'index.html'
        source=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
        sections=[s for s in source.select('section') if ('large-padding' in ' '.join(s.get('class',[])) or 'large-padding-top' in ' '.join(s.get('class',[])))]
        assert sections, f'Missing content sections in {path}'
        # Retain original page sections, including their Bootstrap/TopTen classes.
        body='\n\n'.join(str(s) for s in sections)
        meta={'title':source.title.get_text(strip=True) if source.title else key,
              'legacy_route':f'/zh-hant/{route}/',
              'layout':'topten-snapshot', 'status':'published'}
        result='---\n'+yaml.safe_dump(meta,allow_unicode=True,sort_keys=False)+'---\n\n'+body+'\n'
        dest=ROOT/'content'/'zh-hant'/'pages'/f'{key}.md'
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(result,encoding='utf-8')
        baseline[str(dest.relative_to(ROOT))]=hashlib.sha256(result.encode('utf-8')).hexdigest()
    # Archived Markdown already exists from the CMS JSON import. Keep the originals;
    # unchanged files retain the HTTrack DOM for pixel-exact migration comparison.
    for p in (ROOT/'content'/'zh-hant'/'blog'/'archive').glob('*.md'):
        baseline[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    (ROOT/'data'/'markdown-baseline.json').write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Seeded {len(PAGES)} legacy page sources and {len(baseline)-len(PAGES)} archived post fingerprints.')

if __name__=='__main__':seed()
