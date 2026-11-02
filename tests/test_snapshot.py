"""Verify the legacy shell and local assets; tests run after python build.py."""
from __future__ import annotations
from pathlib import Path
import unittest,zipfile,io,re
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'site'

class SnapshotTests(unittest.TestCase):
    def test_critical_routes_exist(self):
        for rel in ['index.html','zh-hant/index.html','zh-hant/about_us/index.html','zh-hant/service/index.html','zh-hant/blog/index.html','static/css/main.css','static/css/MyStyle.css','_headers','robots.txt','_redirects']:
            self.assertTrue((OUT/rel).is_file(),rel)
    def test_original_homepage_copy_and_dom(self):
        payload=b''.join(p.read_bytes() for p in sorted((ROOT/'.snapshot').glob('html-*.part')))
        with zipfile.ZipFile(io.BytesIO(payload)) as z:original=z.read('zh-hant/index.html').decode('utf-8')
        built=(OUT/'zh-hant/index.html').read_text()
        # Only the root-relative asset URL repair is allowed in the baseline.
        norm=original
        for base in ('static','media'):
            norm=re.sub(r'(["\'])(?:\.\./)+'+base+r'/',r'\1/'+base+'/',norm)
        norm=re.sub(r'(["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/',r'\1/\2/',norm)
        self.assertEqual(norm,built)
        self.assertIn('Search Engine Optimization!',built)
    def test_assets_have_absolute_urls(self):
        html=(OUT/'zh-hant/index.html').read_text()
        for asset in ['css/vendors/Bootstrap/bootstrap.min.css','css/plugins/navigation.min.css','css/main.css','css/theme-font.min.css','css/MyStyle.css']:
            self.assertIn('href="/static/'+asset+'"',html)
            self.assertGreater((OUT/'static'/asset).stat().st_size,100)
    def test_cms_shim_does_not_rewrite_working_css_after_load(self):
        """CSS must not flash away when the legacy CMS DOM-ready code executes."""
        script=(OUT/'static/js/FixTemplate.js').read_text(encoding='utf-8')
        self.assertIn('FixCMS:cmsboilerplatetagstart=',script)
        self.assertNotIn("var allLink = $j('link, script').each",script)
        self.assertNotIn("tag.attr('href', newHref)",script)
        self.assertNotIn("CMS_STATIC + href",script)
        from bs4 import BeautifulSoup
        soup=BeautifulSoup((OUT/'zh-hant/index.html').read_text(encoding='utf-8'),'html.parser')
        css=soup.select('link[rel="stylesheet"][href^="/static/"]')
        self.assertGreaterEqual(len(css),5)
        for tag in css:
            self.assertTrue((OUT/tag['href'].lstrip('/')).is_file(),tag['href'])

    def test_missing_asset_requests_cannot_be_served_as_html_spa_fallback(self):
        self.assertTrue((OUT/'404.html').is_file())
        body=(OUT/'404.html').read_text(encoding='utf-8')
        self.assertIn('404',body)
        self.assertIn('noindex',body)

    def test_no_fake_dynamic_pages(self):
        self.assertFalse((OUT/'shop').exists())
        self.assertFalse((OUT/'captcha').exists())
        self.assertIn('noindex',(OUT/'_headers').read_text())
    def test_blog_has_no_legacy_comments_likes_or_public_views(self):
        """None of the captured posts should expose nonfunctional counters/forms."""
        from bs4 import BeautifulSoup
        pages=list(OUT.rglob('blog/**/*.html'))
        self.assertGreater(len(pages),70)
        checked=0
        for path in pages:
            soup=BeautifulSoup(path.read_text(encoding='utf-8'),'html.parser')
            self.assertFalse(
                soup.select('.comments, .comment-respond, .leave-reply, '
                    '.post-additional-info, form.leave-comment-form, '
                    'form[action*="/comments/add"]'),
                str(path),
            )
            for li in soup.select('.article-info li'):
                self.assertFalse(
                    re.fullmatch(
                        r'\s*(?:瀏覽|浏览|觀看|观看|留言|評論|评论|'
                        r'按讚|点赞|瀏覽數|浏览量|views?|likes?|comments?)'
                        r'\s*[:：]?\s*\d*\s*',
                        li.get_text(' ',strip=True), re.I,
                    ),
                    str(path),
                )
            checked+=1
        self.assertGreater(checked,70)
        # The article's useful metadata is not removed.
        index=BeautifulSoup((OUT/'zh-hant/blog/index.html').read_text(encoding='utf-8'),'html.parser')
        info=index.select_one('.article-info')
        self.assertIsNotNone(info)
        self.assertIn('作者',info.get_text(' ',strip=True))
        self.assertIn('日期',info.get_text(' ',strip=True))


    def test_company_pages_equal_original_httrack_when_unedited(self):
        """Captured About/Services must not be replaced with invented or historical copy."""
        import json,hashlib
        hashes=json.loads((ROOT/'data/markdown-baseline.json').read_text(encoding='utf-8'))
        packed=b''.join(p.read_bytes() for p in sorted((ROOT/'.snapshot').glob('html-*.part')))
        with zipfile.ZipFile(io.BytesIO(packed)) as original:
            for name,route in (('about','about_us'),('services','service')):
                md=ROOT/'content'/'zh-hant'/'pages'/f'{name}.md'
                key=md.relative_to(ROOT).as_posix()
                # A later *intentional* change in Markdown is allowed after migration acceptance.
                if hashlib.sha256(md.read_bytes()).hexdigest()!=hashes[key]:
                    continue
                html=original.read(f'zh-hant/{route}/index.html').decode('utf-8')
                for folder in ('static','media'):
                    html=re.sub(r'(["\'])(?:\.\./)+'+folder+r'/',r'\1/'+folder+'/',html)
                html=re.sub(
                    r'(["\'])(?:\.\./)+(ajax\.googleapis\.com|www\.prismglobalmarketing\.com)/',
                    r'\1/\2/',html)
                built=(OUT/'zh-hant'/route/'index.html').read_text(encoding='utf-8')
                self.assertEqual(html,built,f'HTTrack {route} page was replaced')

    def test_archive_has_detail_pages(self):
        pages=list((OUT/'zh-hant/blog').rglob('index.html'))
        self.assertGreater(len(pages),70)
    def test_new_blog_card_never_inherits_old_article_metrics(self):
        from bs4 import BeautifulSoup
        from markdown_overlay import new_article_card
        template=BeautifulSoup((OUT/'zh-hant/blog/index.html').read_text(),'html.parser')
        data={'title':'測試新文章','slug':'a-new-post','date':'2026-10-31','author':'作者甲',
              'categories':['AI'],'tags':['MCP'],
              'featured_image':'/static/blog-covers/3247535d449f53ad.webp'}
        card=new_article_card(template,data,'/zh-hant/blog/a-new-post/')
        content=card.get_text(' ',strip=True)
        for fragment in ('測試新文章','作者甲','2026-10-31','AI','MCP'):
            self.assertIn(fragment,content)
        self.assertNotIn('瀏覽：',content)
        self.assertNotIn('按讚：',content)
        self.assertNotIn('How',content)
        self.assertEqual(card.select_one('h2.post-title a')['href'],'/zh-hant/blog/a-new-post/')
    def test_editorial_baseline_and_sources(self):
        import json
        hashes=json.loads((ROOT/'data/markdown-baseline.json').read_text())
        self.assertEqual(len(hashes),103)
        self.assertTrue((ROOT/'content/zh-hant/pages/about.md').is_file())
        self.assertTrue((ROOT/'content/zh-hant/pages/services.md').is_file())

if __name__=='__main__':unittest.main()
