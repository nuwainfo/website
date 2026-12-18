import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, stat} from 'node:fs/promises';
import {join} from 'node:path';
import {test} from 'node:test';

class StaticAssets {
    async fetch(request) {
        const path = decodeURIComponent(new URL(request.url).pathname);
        const target = join('site', path);

        for (const candidate of [target, join(target, 'index.html'), target + '.html']) {
            const info = await stat(candidate, {throwIfNoEntry: false}).catch(error => {
                if (error.code === 'ENOENT' || error.code === 'ENOTDIR') {
                    return undefined;
                }
                throw error;
            });
            if (info?.isFile()) {
                return new Response(await readFile(candidate));
            }
        }

        return new Response(await readFile('site/404.html'), {status: 404});
    }
}

class Reader {
    static async create() {
        const source = await readFile('site/_worker.js', 'utf8');
        const module = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
        return new Reader(module.default);
    }

    constructor(worker) {
        this.worker = worker;
        this.assets = new StaticAssets();
    }

    open(path) {
        return this.worker.fetch(new Request('https://preview.example' + path), {ASSETS: this.assets});
    }
}

test('A visitor can open page two, follow an old locale URL, and receive real missing-page responses', async () => {
    const reader = await Reader.create();

    for (const locale of ['zh-hant', 'en', 'zh-hans']) {
        const first = await reader.open('/' + locale + '/blog/');
        const second = await reader.open('/' + locale + '/blog/?page=2');
        assert.equal(first.status, 200, locale);
        assert.equal(second.status, 200, locale);
        assert.match(await first.text(), /女媧資訊實習心得_How/);

        const html = await second.text();
        assert.match(html, /女媧資訊實習心得_Trista/);
        assert.match(html, new RegExp('data-site-locale="' + locale + '"'));
        assert.match(html, /href="\/en\/blog\/\?page=2"/);
    }

    const alias = await reader.open('/zh/blog/tag/SEO/?page=1');
    assert.equal(alias.status, 301);
    const target = new URL(alias.headers.get('Location'));
    assert.equal(target.pathname, '/zh-hant/blog/tag/SEO/');
    assert.equal(target.search, '?page=1');
    assert.equal((await reader.open(target.pathname + target.search)).status, 200);

    for (const locale of ['zh-hant', 'en', 'zh-hans']) {
        const prefix = '/' + locale + '/';
        for (const [source, target] of [['pricing-tables/', '#pricing'], ['seo-analysis/', 'service/seo/'], ['14_blog/', 'blog/']]) {
            const response = await reader.open(prefix + source);
            assert.equal(response.status, 301, source);
            assert.equal(new URL(response.headers.get('Location')).href,
                         'https://preview.example' + prefix + target);
        }

        for (const route of ['our-clients/', 'testimonials/', 'single-post-no-stunning/', 'error-page-404/', 'thank/']) {
            assert.equal((await reader.open(prefix + route)).status, 410, route);
        }
    }

    const rootAlias = await reader.open('/14_blog?ref=archive');
    assert.equal(rootAlias.status, 301);
    assert.equal(rootAlias.headers.get('Location'), 'https://preview.example/zh-hant/blog/?ref=archive');

    for (const locale of ['zh-hant', 'en', 'zh-hans']) {
        const prefix = '/' + locale + '/blog/tag/';
        const response = await reader.open(prefix + 'Landing-Page/');
        assert.equal(response.status, 301);
        const target = new URL(response.headers.get('Location'));
        assert.equal(target.pathname, prefix + 'Landing/');
        const archive = await reader.open(target.pathname);
        assert.equal(archive.status, 200);
        assert.match(await archive.text(), /集客式行銷/);

        for (const [source, destination] of [
            ['tag/LINE-行銷/', 'category/LINE行銷-2-1/'],
            ['tag/Email-行銷/', 'tag/Email/'],
            ['CP值超高行銷法！集客式行銷的第一步：吸引你的顧客/', 'CP值超高行銷法-集客式行銷的第一步-吸引你的顧客/'],
        ]) {
            const oldPage = await reader.open('/' + locale + '/blog/' + source);
            assert.equal(oldPage.status, 301, source);
            const redirected = new URL(oldPage.headers.get('Location'));
            assert.equal(decodeURIComponent(redirected.pathname), '/' + locale + '/blog/' + destination);
            assert.equal((await reader.open(redirected.pathname)).status, 200, destination);
        }
    }

    for (const path of ['/zh-hant/shop/', '/zh-hant/blog/?page=9999']) {
        const response = await reader.open(path);
        assert.equal(response.status, 404, path);
        assert.equal(response.headers.get('X-Robots-Tag'), 'noindex, nofollow');
    }
});

test('A reader can discover all 101 historical articles in each locale without duplication', async () => {
    const reader = await Reader.create();
    for (const locale of ['zh-hant', 'en', 'zh-hans']) {
        const paths = [];
        for (let page = 1; page <= 21; page += 1) {
            const response = await reader.open('/' + locale + '/blog/?page=' + page);
            assert.equal(response.status, 200, locale + ' page ' + page);
            const html = await response.text();
            const matches = [...html.matchAll(/<h2[^>]*class="[^"]*\bpost-title\b[^"]*"[^>]*>\s*<a[^>]*href="([^"]+)"/g)];
            assert.equal(matches.length, page === 21 ? 1 : 5);

            for (const match of matches) {
                const path = decodeURIComponent(new URL(match[1], 'https://preview.example').pathname);
                assert.ok(path.startsWith('/' + locale + '/blog/'), path);
                paths.push(path.replace(/^\/[^/]+\//, '/zh-hant/'));
            }
        }

        assert.equal(new Set(paths).size, 101, locale);
        const digest = createHash('sha256').update(paths.join('\n')).digest('hex');
        assert.equal(digest, '83c4ada7a1353d5bfc67c3aab99c28455f1944c897726881719bd2bbcf240fb4',
                     'Original chronological article order: ' + locale);
    }
});
