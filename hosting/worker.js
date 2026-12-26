const routeTable = /* ROUTE_TABLE */ null;
const production = /* PRODUCTION */ false;

class LocalePreference {
    static choose(headers) {
        const saved = this._savedLocale(headers.get('Cookie') || '');
        if (Object.hasOwn(routeTable.localePaths, saved)) {
            return saved;
        }

        return this._browserLocale(headers.get('Accept-Language'));
    }

    static _savedLocale(cookie) {
        for (const entry of cookie.split(';')) {
            const [name, ...value] = entry.trim().split('=');
            if (name === routeTable.languageCookie) {
                return value.join('=').trim();
            }
        }

        return null;
    }

    static _browserLocale(header) {
        if (!header) {
            return routeTable.defaultLocale;
        }

        const languages = header.split(',').map(entry => {
            const [tag, ...parameters] = entry.split(';');
            const quality = parameters.find(parameter => /^\s*q\s*=/i.test(parameter));
            return {
                tag: tag.trim().toLowerCase().replace(/_/g, '-'),
                weight: quality === undefined ? 1 : Number(quality.split('=')[1]),
            };
        }).filter(language => language.tag && language.weight > 0 && language.weight <= 1)
            .sort((left, right) => right.weight - left.weight);

        for (const language of languages) {
            if (/^zh-(?:cn|sg|hans)(?:-|$)/.test(language.tag)) {
                return 'zh-hans';
            }

            if (/^zh(?:-|$)/.test(language.tag)) {
                return 'zh-hant';
            }

            if (/^en(?:-|$)/.test(language.tag)) {
                return 'en';
            }
        }

        return languages.some(language => language.tag !== '*') ? 'en' : routeTable.defaultLocale;
    }

    static redirect(request, url) {
        const locale = this.choose(request.headers);
        const target = new URL(url);
        target.pathname = routeTable.localePaths[locale];

        return new Response(null, {status: 302, headers: {
            'Location': target.href,
            'Cache-Control': 'private, no-store',
            'Vary': 'Accept-Language, Cookie',
        }});
    }
}

class PublicRouter {
    constructor(assets) {
        this.assets = assets;
    }

    async respond(request) {
        const url = new URL(request.url);
        const path = decodeURIComponent(url.pathname);
        if (path === '/') {
            return LocalePreference.redirect(request, url);
        }

        const legacyLocale = path.startsWith('/zh/');
        const localizedPath = legacyLocale ? '/zh-hant/' + path.slice('/zh/'.length) : path;
        const canonicalPath = localizedPath.endsWith('/') ? localizedPath : localizedPath + '/';

        if (!legacyLocale && routeTable.retired.includes(canonicalPath)) {
            const missing = await this.assets.fetch(new Request(new URL('/404', url), request));
            return new Response(missing.body, {status: 410, headers: missing.headers});
        }

        if (Object.hasOwn(routeTable.redirects, canonicalPath)) {
            const target = new URL(routeTable.redirects[canonicalPath], url);
            target.search = url.search;
            return Response.redirect(target, 301);
        }

        if (legacyLocale) {
            const target = new URL(url);
            target.pathname = localizedPath;
            return Response.redirect(target, 301);
        }

        if (Object.hasOwn(routeTable.aliases, path)) {
            const target = new URL(routeTable.aliases[path], url);

            if (!target.search) {
                target.search = url.search;
            }

            return Response.redirect(target, 301);
        }

        const page = url.searchParams.get('page');
        const locale = path.split('/')[1];

        if (page !== null && routeTable.localePrefixes.includes(locale) && path.startsWith('/' + locale + '/blog/')) {
            const pagePath = path.endsWith('/') ? path : path + '/';
            const target = routeTable.pages[pagePath + '?page=' + page];
            if (target) {
                return this.assets.fetch(new Request(new URL(target, url), request));
            }

            const hasPagination = routeTable.listingPaths.includes(pagePath);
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
        if (production && url.hostname === routeTable.canonicalHost.replace(/^www\./, '')) {
            url.hostname = routeTable.canonicalHost;
            return Response.redirect(url, 301);
        }

        const publicHost = production && url.hostname === routeTable.canonicalHost;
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
