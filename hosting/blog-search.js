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
            this.status.textContent = this.status.dataset.emptyMessage;
            return;
        }

        this.status.textContent = this.status.dataset.loadingMessage;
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
            ? this.status.dataset[matches.length === 1 ? 'singleMessage' : 'resultsMessage']
                .replace('{count}', matches.length)
            : this.status.dataset.noneMessage;
    }
}

const search = new BlogSearch();
search.run().catch(error => {
    console.error(error);
    search.status.textContent = search.status.dataset.errorMessage;
});
