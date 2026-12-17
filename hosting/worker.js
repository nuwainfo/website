const routeTable = /* ROUTE_TABLE */ null;

class PublicRouter {
    constructor(assets) {
        this.assets = assets;
    }

    async respond(request) {
        const url = new URL(request.url);
        const path = decodeURIComponent(url.pathname);

        if (Object.hasOwn(routeTable.aliases, path)) {
            const target = new URL(routeTable.aliases[path], url);
            if (!target.search) {
                target.search = url.search;
            }
            return Response.redirect(target, path === '/' ? 302 : 301);
        }

        const page = url.searchParams.get('page');
        if (page !== null && path.startsWith('/zh-hant/blog/')) {
            const pagePath = path.endsWith('/') ? path : path + '/';
            const target = routeTable.pages[pagePath + '?page=' + page];
            if (target) {
                return this.assets.fetch(new Request(new URL(target, url), request));
            }
        }

        return this.assets.fetch(request);
    }
}

export default {
    async fetch(request, env) {
        const router = new PublicRouter(env.ASSETS);
        const response = await router.respond(request);

        // Pages Function responses must retain preview indexing protection.
        const headers = new Headers(response.headers);
        headers.set('X-Robots-Tag', 'noindex, nofollow');
        return new Response(response.body, {
            status: response.status,
            statusText: response.statusText,
            headers,
        });
    },
};
