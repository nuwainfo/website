const routeTable = /* ROUTE_TABLE */ null;
const production = /* PRODUCTION */ false;

class PublicRouter {
    constructor(assets) {
        this.assets = assets;
    }

    async respond(request) {
        const url = new URL(request.url);
        const path = decodeURIComponent(url.pathname);

        if (path.startsWith('/zh/')) {
            const target = new URL(url);
            target.pathname = '/zh-hant/' + path.slice('/zh/'.length);
            return Response.redirect(target, 301);
        }

        if (Object.hasOwn(routeTable.aliases, path)) {
            const target = new URL(routeTable.aliases[path], url);

            if (!target.search) {
                target.search = url.search;
            }

            return Response.redirect(target, path === '/' ? 302 : 301);
        }

        const page = url.searchParams.get('page');
        const locale = path.split('/')[1];
        if (page !== null && routeTable.localePrefixes.includes(locale) && path.startsWith('/' + locale + '/blog/')) {
            const suffix = path.slice(locale.length + 1);
            const defaultPath = '/' + routeTable.defaultPrefix + suffix;
            const pagePath = defaultPath.endsWith('/') ? defaultPath : defaultPath + '/';
            const target = routeTable.pages[pagePath + '?page=' + page];
            if (target) {
                const localized = '/' + locale + target.slice(routeTable.defaultPrefix.length + 1);
                return this.assets.fetch(new Request(new URL(localized, url), request));
            }

            const hasPagination = Object.keys(routeTable.pages).some(key => key.startsWith(pagePath + '?page='));
            if (hasPagination) {
                const missing = await this.assets.fetch(new Request(new URL('/404', url), request));
                return new Response(missing.body, {status: 404, headers: missing.headers});
            }
        }

        return this.assets.fetch(request);
    }
}

export default {
    async fetch(request, env) {
        const url = new URL(request.url);
        const publicHost = production && url.hostname === 'www.nuwainfo.com';
        if (!publicHost && url.pathname === '/robots.txt') {
            return new Response('User-agent: *\nDisallow: /\n', {headers: {
                'Content-Type': 'text/plain; charset=utf-8',
                'X-Robots-Tag': 'noindex, nofollow',
            }});
        }

        const router = new PublicRouter(env.ASSETS);
        const response = await router.respond(request);

        // Pages Function responses must retain preview indexing protection.
        const headers = new Headers(response.headers);
        if (!publicHost) {
            headers.set('X-Robots-Tag', 'noindex, nofollow');
        }

        return new Response(response.body, {
            status: response.status,
            statusText: response.statusText,
            headers,
        });
    },
};
