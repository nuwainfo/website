"""Strip obsolete Django Blog engagement UI during the static build.

Only modifies generated site/ HTML. Does not edit Markdown or licensed assets.
"""
from pathlib import Path
import re
from bs4 import BeautifulSoup

METRIC = re.compile(
    r'^\s*(?:瀏覽|浏览|觀看|观看|留言|評論|评论|按讚|点赞|'
    r'瀏覽數|浏览量|views?|likes?|comments?)\s*[:：]?\s*\d*\s*$',
    re.IGNORECASE,
)
SELECTOR = (
    '.comments, .comment-respond, .leave-reply, '
    '.post-additional-info, form.leave-comment-form, '
    'form[action*="/comments/add"]'
)


def remove_engagement(out: Path) -> int:
    modified = 0
    for page in out.rglob('*.html'):
        if 'blog' not in page.relative_to(out).parts:
            continue
        content = page.read_text(encoding='utf-8', errors='replace')
        if not any(name in content for name in (
            'article-info', 'post-additional-info', 'comment-respond',
            'leave-comment-form', 'leave-reply', 'class="comments"',
        )):
            continue
        doc = BeautifulSoup(content, 'html.parser')
        changed = False
        for node in list(doc.select(SELECTOR)):
            if node.parent is not None:
                node.decompose()
                changed = True
        for item in list(doc.select('.article-info li')):
            if METRIC.fullmatch(item.get_text(' ', strip=True)):
                item.decompose()
                changed = True
        if changed:
            page.write_text(str(doc), encoding='utf-8')
            modified += 1
    print(f'Removed Blog comments, views and likes from {modified} generated HTML pages')
    return modified
