"""Localize Blog interface text without translating editorial content or taxonomy."""

from bs4 import Comment, NavigableString


class BlogChrome:
    _LABELS = {
        'zh-hans': {
            'Homepage': '首页', 'Blog': '博客', 'Post Category': '文章分类',
            'Latest News': '最新文章', 'Follow Us': '关注我们', 'Tags': '标签',
            'All News': '查看全部文章', 'Previous Article': '上一篇',
            'Next Article': '下一篇', 'RSS 文章訂閱': 'RSS 文章订阅',
            'Follow on LINE': '在 LINE 上关注', 'Share on Facebook': '分享到 Facebook',
            'Share on LINE': '分享到 LINE', 'Share this post:': '分享文章：',
            'sidebar': '侧栏', 'Search': '搜索', '搜索': '搜索', '搜尋': '搜索',
        },
        'en': {
            'RSS 文章訂閱': 'RSS subscription',
            '搜索': 'Search', '搜尋': 'Search',
        },
    }
    _PREFIXES = {
        'zh-hans': {'分類：': '分类：', '目錄：': '分类：', '標籤：': '标签：'},
        'en': {'作者：': 'Author: ', '日期：': 'Date: ', '分類：': 'Categories: ',
               '目錄：': 'Categories: ', '標籤：': 'Tags: '},
    }
    _SEARCH = {
        'zh-hant': {
            'heading': '文章搜尋', 'keyword': '關鍵字', 'button': '搜尋',
            'empty': '請輸入搜尋關鍵字。', 'loading': '搜尋中…',
            'single': '找到 {count} 篇文章', 'results': '找到 {count} 篇文章',
            'none': '找不到符合的文章。', 'error': '搜尋暫時無法使用。',
        },
        'zh-hans': {
            'heading': '文章搜索', 'keyword': '关键词', 'button': '搜索',
            'empty': '请输入搜索关键词。', 'loading': '正在搜索…',
            'single': '找到 {count} 篇文章', 'results': '找到 {count} 篇文章',
            'none': '未找到符合条件的文章。', 'error': '搜索暂时不可用。',
        },
        'en': {
            'heading': 'Search articles', 'keyword': 'Search terms', 'button': 'Search',
            'empty': 'Enter a search term.', 'loading': 'Searching…',
            'single': '{count} article found', 'results': '{count} articles found',
            'none': 'No matching articles.', 'error': 'Search is temporarily unavailable.',
        },
    }

    @classmethod
    def searchLabels(cls, locale):
        return cls._SEARCH[locale.key]

    @staticmethod
    def allArticlesLabel(locale):
        return {'zh-hant': '所有', 'zh-hans': '全部', 'en': 'All'}[locale.key]

    @staticmethod
    def _replaceText(element, labels):
        for node in list(element.contents):
            if not isinstance(node, NavigableString) or isinstance(node, Comment):
                continue

            value = str(node).strip()
            replacement = labels.get(value)
            if replacement is not None and replacement != value:
                node.replace_with(str(node).replace(value, replacement, 1))

    @classmethod
    def localize(cls, document, locale):
        labels = cls._LABELS.get(locale.key)
        if labels is None:
            return

        # Only theme controls and metadata labels, not article text, titles or category names.
        selectors = (
            '.breadcrumbs-item:first-child > a, .breadcrumbs-item.trail-end > span, '
            '.post-pagination .btn-content-title, .sidebar .title-text-wrap h4, '
            '.sidebar .title-text-wrap p, .sidebar .w-latest-news a.crumina-button, '
            '.sidebar .w-newsletter a[href$="feed.xml"], .sidebar .socials a, '
            '.post-details-content .socials a'
        )
        for element in document.select(selectors):
            cls._replaceText(element, labels)

        for social in document.select('.post-details-content .socials'):
            for label in social.parent.find_all('span', recursive=False):
                cls._replaceText(label, labels)

        for element in document.select('.sidebar[aria-label], .sidebar input[placeholder], '
                                       '.sidebar button[aria-label], .sidebar .socials a[aria-label], '
                                       '.post-details-content .socials a[aria-label]'):
            for attribute in ('aria-label', 'placeholder'):
                if element.has_attr(attribute):
                    element[attribute] = labels.get(element[attribute], element[attribute])

        prefixes = cls._PREFIXES[locale.key]
        for item in document.select('.article-info > li'):
            for node in list(item.contents):
                if not isinstance(node, NavigableString) or isinstance(node, Comment):
                    continue

                for prefix, translated in prefixes.items():
                    if str(node).lstrip().startswith(prefix):
                        node.replace_with(str(node).replace(prefix, translated, 1))
                        break

        # A listing's theme caption is not an authored article title.
        if document.select_one('article.entry .post-details-content') is None:
            for heading in document.select('.stunning-header-content > h1.page-title'):
                cls._replaceText(heading, {'Blog': labels.get('Blog', 'Blog')})

            if document.title and document.title.get_text(strip=True) == 'Blog | Nuwa Information':
                cls._replaceText(document.title, {'Blog | Nuwa Information':
                                                 labels.get('Blog', 'Blog') + ' | Nuwa Information'})
