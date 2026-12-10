"""Build the Nuwa static-preview site with the licensed TopTen front end.

This is a PREVIEW build. It does not modify DNS or Django, and all preview
pages are noindex until the site is deliberately switched to PUBLIC_LAUNCH=1.
"""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
import os,re,shutil,yaml,html,tarfile,io
from jinja2 import Environment, FileSystemLoader, select_autoescape
import mistune
from nuwa_cms import ArticleCatalog, MarkdownDocument, Pagination, Renderer, SiteBuilder
ROOT=Path(__file__).resolve().parent
ENV=Environment(loader=FileSystemLoader(str(ROOT/'templates')),autoescape=select_autoescape(['html','j2']))
MD=mistune.create_markdown(plugins=['table','strikethrough'])
LOCALES={'zh-hant':'','en':'en','zh-hans':'zh-hans'}
NAV={
 'zh-hant':dict(home='首頁',services='服務項目',products='產品',about='關於女媧',blog='技術文章',contact='聯絡',details='了解更多',footer='企業 AI 導入、資訊系統整合與自動化技術服務。'),
 'en':dict(home='Home',services='Services',products='Products',about='About',blog='Articles',contact='Contact',details='Learn more',footer='Enterprise AI implementation and information systems integration.'),
 'zh-hans':dict(home='首页',services='服务项目',products='产品',about='关于女娲',blog='技术文章',contact='联系',details='了解更多',footer='企业 AI 导入、信息系统集成与自动化技术服务。')
}
HOME={
'zh-hant':dict(hero_aria='女媧資訊服務',slides=[
 dict(title='讓 AI 真正參與公司的日常工作',body='從 AI 組織與工作流程，到企業現有資訊系統串接。導入後，讓 AI 助理透過受控的工具執行工作，而不是一直手動操作網頁。',color='bg-grey-theme',image='/static/img/demo-content/icons/01-slide.svg'),
 dict(title='Grok Bot 與企業系統整合',body='Mail、ERPNext、任務看板、知識庫與 MCP 工具整合；依客戶實際系統範圍進行盤點、設計、驗收。',color='bg-primary-themes',image='/static/img/demo-content/icons/02-slide.svg'),
 dict(title='權限、交接與可持續的自動化',body='設計帳號授權、人工批准點、例外處理與文件，讓 AI 能工作，也讓企業掌握控制權。',color='bg-red-themes',image='/static/img/demo-content/icons/03-slide.svg')],
 services_heading='女媧資訊提供什麼服務？',services_intro='從可驗收的一條工作流程開始，不把工具安裝誤當成完成企業導入。',services=[dict(symbol='01',title='企業 AI 工作流程導入',body='規劃 AI 助理的角色、任務、流程與人工核准點，完成測試和交接。'),dict(symbol='02',title='MCP 與系統整合',body='評估既有 API、設計受限工具、與企業郵件、ERP 及任務系統整合。'),dict(symbol='03',title='MIS 與權限架構',body='規劃帳號身分、最小權限、審核流程與跨系統安全邊界。')],
 work_heading='不是另一套要員工學習操作的軟體',work_body='我們希望讓企業原有的系統由 AI 助理在正確的權限下操作。女媧提供資訊系統設計與整合能力，客戶保有自己的帳號及資料。',ffl='AI 工作成果、大檔案與專業交件的傳輸工具。',mailtrigger='郵件路由、規則、收發與自動化基礎設施。',blog_heading='技術經驗與歷史文章',blog_body='新服務的技術實戰會陸續整理發表；舊站行銷文章保留為歷史封存，不再作為目前主要服務。'),
'en':dict(hero_aria='Nuwa services',slides=[
 dict(title='Make AI part of everyday operations',body='From team workflows to connecting existing business systems. Let assistants perform authorized work through controlled tools.',color='bg-grey-theme',image='/static/img/demo-content/icons/01-slide.svg'),
 dict(title='Grok Bot and enterprise integrations',body='Mail, ERPNext, project boards, knowledge tools, and MCP integrations—scoped, designed and tested for the client.',color='bg-primary-themes',image='/static/img/demo-content/icons/02-slide.svg'),
 dict(title='Permissions, handovers, reliable workflows',body='Identity, approvals, exception handling and documentation—real control over AI-driven operations.',color='bg-red-themes',image='/static/img/demo-content/icons/03-slide.svg')],
 services_heading='How Nuwa can help',services_intro='Start with one defined and testable workflow.',services=[dict(symbol='01',title='AI workflow implementation',body='Scope agent roles, tasks, approvals, testing and handover.'),dict(symbol='02',title='MCP and system integration',body='Design restricted integrations with APIs, email, ERP and task management systems.'),dict(symbol='03',title='MIS and access architecture',body='Design identities, minimum permissions, review processes and secure system boundaries.')],
 work_heading='Work with your existing systems',work_body='Nuwa focuses on integration and operational architecture. Client-owned accounts and data remain under client control.',ffl='Large artifact delivery and file transfers for AI workflows.',mailtrigger='Company email routing and automated mail workflows.',blog_heading='Field notes and the archive',blog_body='New technical writing will follow. Older marketing articles are preserved as a historical archive, not represented as current services.'),
'zh-hans':dict(hero_aria='女娲信息服务',slides=[
 dict(title='让 AI 真正参与公司的日常工作',body='从 AI 组织与工作流程，到企业现有信息系统的连接，让 AI 助理通过受控工具完成工作。',color='bg-grey-theme',image='/static/img/demo-content/icons/01-slide.svg'),
 dict(title='Grok Bot 与企业系统集成',body='Mail、ERPNext、任务看板、知识库与 MCP 工具集成，根据实际需求规划与验收。',color='bg-primary-themes',image='/static/img/demo-content/icons/02-slide.svg'),
 dict(title='权限、交接与持续运行',body='账号授权、人工审批、异常处理与文件，让企业保持控制权。',color='bg-red-themes',image='/static/img/demo-content/icons/03-slide.svg')],
 services_heading='女娲信息提供什么服务？',services_intro='从一条可以验收的工作流程开始。',services=[dict(symbol='01',title='企业 AI 工作流程导入',body='规划 AI 助理角色、任务、工作流程与人工审批。'),dict(symbol='02',title='MCP 与系统集成',body='连接现有 API、企业邮件、ERP 和任务系统，设计受限工具。'),dict(symbol='03',title='MIS 与权限架构',body='规划身份、最小权限、审批机制与系统边界。')],
 work_heading='让 AI 使用企业现有系统',work_body='我们提供系统设计与集成能力，企业保留自己的账号、凭证和数据。',ffl='AI 成果与大型文件交付工具。',mailtrigger='企业邮件路由与自动化基础服务。',blog_heading='技术文章与历史归档',blog_body='新的实际案例将逐步发布；旧站营销文章保留为历史记录。')
}
PAGES={
 'zh-hant':{
  'services':('企業 AI 導入與 MCP 系統整合', '''## 企業 AI 工作流程導入\n\n我們協助台灣企業盤點現有的工作流程，建立 AI 助理角色、工具、人工核准點與測試案例。以一條可以驗收的流程為起點，不預設每個客戶都需要建置一整個 AI 部門。\n\n## MCP 與現有資訊系統整合\n\n不只讓 Bot 操作網站。可視實際系統及授權條件，評估郵件、Wekan、Memos、ERPNext、MIS 系統或其他 API 的連接方式。客製 MCP 開發與現有系統改造均須另行評估及報價。\n\n## 帳號、權限與安全控制\n\n設計最小權限、系統身分、審核機制及稽核紀錄。管理員、付款、刪除及對外承諾等敏感操作不應只用提示詞約束。\n\n## 導入範圍與交接\n\n每案依現況盤點、可行性與預期驗收標準報價。企業使用自己的平台帳號；女媧交付設定、文件及必要的操作說明。\n\n**請透過既有女媧聯絡管道詢問服務；新版表單尚未啟用。**'''),
  'products':('產品與工具', '''## [FastFileLink](https://fastfilelink.com/)\n\n跨平台檔案傳輸與 AI 工作成果交付工具。可依實際需求使用 P2P、雲端交付與相關功能。\n\n## [MailTrigger](https://www.mailtrigger.net/)\n\n郵件收發、規則與工作流程自動化基礎設施，可經由 API／工具整合到 AI 助理流程中。\n\n## [Company Notes](https://company-notes.com/)\n\n女媧 AI 公司實作過程的獨立發表平台，分享組織設計、工作流程、技術實驗與可公開工具。'''),
  'about':('關於女媧資訊', '''女媧資訊成立於 2009 年，長期從事資訊系統開發與企業資訊服務。\n\n目前聚焦於讓 AI 助理實際使用企業既有系統的導入與整合：包含流程設計、MCP 工具、權限治理與驗收交接。\n\n我們不以大量堆疊 Bots 作為成果，而以企業能否在正確的權限下完成實際工作、出錯時能追查與恢復為標準。\n\n相關產品包括 [FastFileLink](https://fastfilelink.com/) 與 [MailTrigger](https://www.mailtrigger.net/)。技術實作筆記發表於 [Company Notes](https://company-notes.com/)。'''),
  'contact':('聯絡女媧資訊', '''## 企業 AI 導入與整合洽詢\n\n我們可以先討論貴公司的現有系統、工作流程與權限需求，再確認可行性、交付範圍及報價。\n\n**預覽站尚未啟用新的聯絡表單；正式上線前會接回經確認的女媧聯絡管道或 MailTrigger。**\n\n目前請使用 [女媧正式網站](https://www.nuwainfo.com/) 已公布的聯絡方式。''')
 },
 'en':{
  'services':('AI Implementation and MCP Integration','''## Enterprise AI workflows\n\nWe help teams scope practical AI-assisted workflows, approvals, testing, and handover.\n\n## MCP and existing systems\n\nWe assess APIs and controlled integrations with email, task management, knowledge and ERP systems. Bespoke work is separately scoped and quoted.\n\n## MIS and permissions\n\nIdentity, least privilege, approvals and auditability remain essential—even when an AI agent is doing the work.'''),
  'products':('Products','''## [FastFileLink](https://fastfilelink.com/)\n\nFile delivery and large artifacts.\n\n## [MailTrigger](https://www.mailtrigger.net/)\n\nEmail automation and API-driven workflows.\n\n## [Company Notes](https://company-notes.com/)\n\nFirst-hand field notes on operating a company with AI.'''),
  'about':('About Nuwa','''Founded in 2009, Nuwa Information provides systems engineering and business IT services. Our current focus is AI workflow implementation, MCP integrations, and permission architecture.'''),
  'contact':('Contact','''The new contact form is not active in this preview. Please use the contact details published on the [current Nuwa site](https://www.nuwainfo.com/) until launch.''')
 },
 'zh-hans':{
  'services':('企业 AI 导入与 MCP 系统集成','''## 企业 AI 工作流程\n\n规划 AI 助理角色、审批机制、实际测试与交接。\n\n## MCP 与现有系统\n\n评估邮件、任务、知识库、ERP 系统的 API 与受控工具。客制整合另行评估与报价。\n\n## MIS 与权限\n\n明确身份、最小权限与审计机制。'''),
  'products':('产品与工具','''## [FastFileLink](https://fastfilelink.com/)\n\n文件与大型 AI 成果交付。\n\n## [MailTrigger](https://www.mailtrigger.net/)\n\n邮件与自动化流程。\n\n## [Company Notes](https://company-notes.com/)\n\n实际 AI 公司运营笔记。'''),
  'about':('关于女娲信息','''女娲信息成立于 2009 年，专注企业系统开发与信息服务，目前提供 AI 流程导入、MCP 集成与权限架构服务。'''),
  'contact':('联系','''预览版尚未启用新的联系表单。正式上线前请使用[女娲现有官网](https://www.nuwainfo.com/)的联系信息。''')
 }
}

def emit(site, path,body,locale,title,desc,canonical=None):
    outfile=site/path
    outfile.parent.mkdir(parents=True,exist_ok=True)
    root='/' if locale=='zh-hant' else f'/{locale}/'
    ctx=dict(lang={'zh-hant':'zh-Hant','zh-hans':'zh-Hans','en':'en'}[locale],root=root,nav=NAV[locale],title=title,
             description=(desc or title)[:280],canonical=canonical or 'https://www.nuwainfo.com/'+str(path).replace('index.html',''),
             alternate_zh='https://www.nuwainfo.com/'+str(path).replace('index.html',''),body_html=body)
    ctx['header_html']=ENV.get_template('header.html.j2').render(**ctx)
    ctx['footer_html']=ENV.get_template('footer.html.j2').render(**ctx)
    outfile.write_text(ENV.get_template('layout.html.j2').render(**ctx),encoding='utf-8')

def render_page(tpl,ctx):return ENV.get_template(tpl).render(**ctx)

def ensure_assets(root: Path):
    """Rehydrate private licensed template assets from compact Git blobs."""
    if (root/'static/css/main.css').is_file():return
    parts=sorted((root/'.assets').glob('part-*'))
    if not parts:raise FileNotFoundError('Missing licensed static assets; see README')
    compressed=b''.join(p.read_bytes() for p in parts)
    with tarfile.open(fileobj=io.BytesIO(compressed),mode='r:gz') as tar:
        for member in tar.getmembers():
            target=(root/member.name).resolve()
            if not target.is_relative_to(root.resolve()) or not member.name.startswith('static/') or not (member.isfile() or member.isdir()):
                raise ValueError('Unsafe asset archive member: '+member.name)
        tar.extractall(root)


class EditorialRenderer(Renderer):
    def __init__(self, root: Path):
        self.root = root

    def prepare(self):
        ensure_assets(self.root)

    def render(self, output):
        site = output.directory

        for locale,prefix in LOCALES.items():
            root='/' if not prefix else '/'+prefix+'/'
            base=Path(prefix)
            ctx=dict(root=root,nav=NAV[locale],copy=HOME[locale])
            home=render_page('home.html.j2',ctx)
            emit(site, base/'index.html',home,locale,NAV[locale]['home'],HOME[locale]['services_intro'])
            for name,(title,body) in PAGES[locale].items():
                # Markdown is the editable source of truth, like Company Notes.
                src=self.root/'content'/locale/'pages'/f'{name}.md'
                if not src.is_file():
                    src.parent.mkdir(parents=True,exist_ok=True)
                    src.write_text('---\ntitle: '+yaml.safe_dump(title,allow_unicode=True).strip()+'\n---\n\n'+body+'\n',encoding='utf-8')
                data,text=MarkdownDocument.readParts(src)
                page=render_page('page.html.j2',dict(heading=data.get('title',title),content_html=MD(text)))
                emit(site, base/name/'index.html',page,locale,data.get('title',title),text[:180])

        articles=[]
        for md in sorted((self.root/'content/zh-hant/blog/archive').glob('*.md')):
            meta,body=MarkdownDocument.readParts(md)
            post=dict(title=meta['title'],slug=meta['slug'],date=str(meta['date']),author=meta['author'],cover=meta.get('featured_image',''),description=meta.get('description',''),body=body,url='/zh/blog/'+meta['slug']+'/',archived=True)
            articles.append(post)
            page=render_page('article.html.j2',dict(article=post))
            emit(site, Path('zh')/'blog'/meta['slug']/'index.html',page,'zh-hant',post['title'],post['description'],canonical='https://www.nuwainfo.com/zh/blog/'+meta['slug']+'/')
        articles.sort(key=lambda p:(p['date'],p['title']),reverse=True)

        per_page=12
        for locale,prefix in LOCALES.items():
            root='/' if not prefix else '/'+prefix+'/'
            labels={'zh-hant':('文章與歷史封存','舊站文章保留原始發表日期與作者；新的 AI 系統實戰文章會逐步加入。','下一頁'),
                    'en':('Articles and archive','Historical articles are in Traditional Chinese.','Next page'),
                    'zh-hans':('文章及历史归档','历史文章的原文为繁体中文。','下一页')}[locale]
            # Fresh articles are Markdown with the same metadata model as Company Notes.
            fresh=[]
            catalog = ArticleCatalog(self.root / 'content' / locale / 'blog/posts', recursive=False)

            for article in catalog.visibleArticles():
                meta, body = article.metadata, article.body
                slug = article.slug
                post=dict(title=meta['title'],slug=slug,date=str(meta['date']),author=meta.get('author','Nuwa Information'),cover=meta.get('featured_image',''),description=meta.get('description',''),body=MD(body),url=root+'blog/'+slug+'/',archived=False)
                fresh.append(post)
                page=render_page('article.html.j2',dict(article=post))
                emit(site, Path(prefix)/'blog'/slug/'index.html',page,locale,post['title'],post['description'])
            combined=sorted(articles+fresh,key=lambda p:(p['date'],p['title']),reverse=True)
            for page in Pagination(combined, per_page).pages:
                page_no = page.number
                subset = page.items
                nextpage = (root+'blog/page/'+str(page_no+1)+'/') if page.hasNext else ''
                body=render_page('blog.html.j2',dict(heading=labels[0],note=labels[1],posts=subset,next_label=labels[2],next_page=nextpage,has_more=bool(nextpage)))
                if page_no==1:outpath=Path(prefix)/'blog/index.html'
                else:outpath=Path(prefix)/'blog/page'/str(page_no)/'index.html'
                emit(site, outpath,body,locale,labels[0],labels[1])

        # Preserve theme and Nuwa CSS/JS/images for exact styling. Prefer original assets over rewrites.
        output.copyAssets(self.root / 'static', Path('static'))
        if (self.root / 'content/assets').is_dir():
            output.copyAssets(self.root / 'content/assets', Path('assets'))

        print('built', len(list(site.rglob('index.html'))), 'HTML pages;', len(articles), 'archive articles')

    def writeHostingFiles(self, output):
        site = output.directory

        (site/'robots.txt').write_text('User-agent: *\nDisallow: /\n',encoding='utf-8')
        (site/'_headers').write_text('/*\n  X-Robots-Tag: noindex, nofollow\n  X-Content-Type-Options: nosniff\n',encoding='utf-8')


def build():
    SiteBuilder(ROOT / 'site', EditorialRenderer(ROOT)).build()


if __name__ == '__main__':
    build()
