class BlogSearch {
    constructor() {
        this.queryField = document.getElementById('search-query');
        this.status = document.getElementById('search-status');
        this.results = document.getElementById('search-results');
    }

    async run() {
        const query = new URLSearchParams(location.search).get('q') || '';
        this.queryField.value = query;
        const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
        if (!words.length) {
            this.status.textContent = '請輸入搜尋關鍵字。';
            return;
        }

        const response = await fetch(new URL('index.json', location.href));
        if (!response.ok) {
            throw new Error('Article search index unavailable: ' + response.status);
        }

        const articles = await response.json();
        const matches = articles.filter(article => {
            const text = (article.title + ' ' + article.body).toLowerCase();
            return words.every(word => text.includes(word));
        });

        for (const article of matches) {
            const item = document.createElement('li');
            const link = document.createElement('a');
            link.href = article.url;
            link.textContent = article.title;
            item.append(link);
            this.results.append(item);
        }

        this.status.textContent = matches.length
            ? '找到 ' + matches.length + ' 篇文章'
            : '找不到符合的文章。';
    }
}

const search = new BlogSearch();
search.run().catch(error => {
    console.error(error);
    search.status.textContent = '搜尋暫時無法使用。';
});
