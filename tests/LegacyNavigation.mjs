import assert from 'node:assert/strict';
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
        const firstHTML = await first.text();
        if (second.status === 200) {
            const html = await second.text();
            assert.notEqual(firstHTML, html, 'Different pages must show different content');
            assert.match(html, new RegExp('data-site-locale="' + locale + '"'));
            assert.match(html, /href="\/en\/blog\/\?page=2"/);
        } else {
            assert.equal(second.status, 404, locale);
        }
    }

    const alias = await reader.open('/zh/blog/tag/SEO/?page=1');
    assert.equal(alias.status, 301);
    const target = new URL(alias.headers.get('Location'));
    assert.equal(target.pathname, '/zh-hant/blog/tag/SEO/');
    assert.equal(target.search, '?page=1');

    for (const locale of ['zh-hant', 'en', 'zh-hans']) {
        const prefix = '/' + locale + '/';
        for (const [source, target] of [['pricing-tables/', '#pricing'], ['seo-analysis/', 'service/'], ['14_blog/', 'blog/']]) {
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

    for (const path of ['/zh-hant/shop/', '/zh-hant/blog/?page=9999']) {
        const response = await reader.open(path);
        assert.equal(response.status, 404, path);
        assert.equal(response.headers.get('X-Robots-Tag'), 'noindex, nofollow');
    }
});

test('Old service URLs open the corresponding current page in one redirect', async () => {
    const reader = await Reader.create();
    const migrated = [
        ['ppc-management', 'ai-work-applications/', ''],
        ['email-marketing', 'it-infrastructure/', ''],
        ['local-seo', 'ai-work-applications/', '#marketing-applications'],
        ['social-media-marketing', 'ai-team-automation/', ''],
        ['seo', '', ''],
    ];
    for (const locale of ['', 'zh/', 'zh-hant/', 'en/', 'zh-hans/']) {
        const targetLocale = ['', 'zh/'].includes(locale) ? 'zh-hant/' : locale;
        for (const [oldPath, currentPath, fragment] of migrated) {
            const response = await reader.open('/' + locale + 'service/' + oldPath + '?source=old');
            assert.equal(response.status, 301, locale + oldPath);
            const location = new URL(response.headers.get('Location'));
            assert.equal(location.pathname, '/' + targetLocale + 'service/' + currentPath);
            assert.equal(location.search, '?source=old');
            assert.equal(location.hash, fragment);

            const page = await reader.open(location.pathname);
            assert.equal(page.status, 200);
            assert.equal(page.headers.get('X-Robots-Tag'), 'noindex, nofollow');
            const html = await page.text();
            assert.match(html, /data-service-page=/);
            if (fragment) {
                assert.ok(html.includes('id="' + fragment.slice(1) + '"'), locale + oldPath);
            }
        }
    }
});
