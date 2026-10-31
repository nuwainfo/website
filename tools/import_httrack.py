#!/usr/bin/env python3
"""Import a licensed HTTP capture into repeatable private static-site source packs."""
from __future__ import annotations
import argparse
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,io

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_PREFIX = 'HTTrack/Nuwa Homepage/'
ORIGIN = 'www.nuwainfo.com/'
SKIP_DOMAINS=('challenges.cloudflare.com/','d.line-scdn.net/')
SKIP_ENDPOINTS=('shop/','captcha/','cdn-cgi/')
SKIP_EXT=('.ttf','.eot','.woff','.woff2','.otf')
PART_BYTES=1400000


def import_capture(file:Path):
    output=ROOT/'.snapshot';output.mkdir(exist_ok=True)
    for f in output.glob('*.part'):f.unlink()
    selected={'html':[],'assets':[]};skipped=[]
    with ZipFile(file) as src:
        for item in src.infolist():
            if item.is_dir() or not item.filename.startswith(ARCHIVE_PREFIX):continue
            relative=item.filename.removeprefix(ARCHIVE_PREFIX)
            if relative.startswith(('hts-cache/','hts-log.txt','cookies.txt','index.html','backblue.gif','fade.gif')):continue
            if relative.startswith(ORIGIN):
                newpath=relative.removeprefix(ORIGIN)
                if newpath.startswith(SKIP_ENDPOINTS):skipped.append(newpath);continue
                if newpath.lower().endswith(SKIP_EXT):skipped.append(newpath);continue
            else:
                if '/' not in relative or relative.startswith(SKIP_DOMAINS):continue
                newpath=relative
            kind='html' if newpath.lower().endswith(('.htm','.html')) else 'assets'
            selected[kind].append((newpath,src.read(item.filename)))
    stats={}
    for kind,records in selected.items():
        buf=io.BytesIO()
        with ZipFile(buf,'w',ZIP_DEFLATED,compresslevel=6) as z:
            for rel,body in records:z.writestr(rel,body)
        packed=buf.getvalue()
        names=[]
        for i in range(0,len(packed),PART_BYTES):
            name=f'{kind}-{i//PART_BYTES:03d}.part'
            (output/name).write_bytes(packed[i:i+PART_BYTES]);names.append(name)
        stats[kind]={'count':len(records),'size':len(packed),'sha256':hashlib.sha256(packed).hexdigest(),'parts':names}
    (output/'manifest.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
    print('Imported:',{k:(v['count'],len(v['parts'])) for k,v in stats.items()},'skipped',len(skipped))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('zip',type=Path)
    args=parser.parse_args();import_capture(args.zip)
