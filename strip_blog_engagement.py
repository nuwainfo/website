"""Strip obsolete Django Blog engagement widgets from generated documents."""

import re


class BlogEngagement:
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

    @classmethod
    def applyDocument(cls, document, relative):
        if 'blog' not in relative.split('/'):
            return False

        changed = False

        for node in list(document.select(cls.SELECTOR)):
            if node.parent is not None:
                node.decompose()
                changed = True

        for item in list(document.select('.article-info li')):
            if cls.METRIC.fullmatch(item.get_text(' ', strip=True)):
                item.decompose()
                changed = True

        return changed
