import {connect} from 'cloudflare:sockets';

const routeTable = /* ROUTE_TABLE */ null;
const production = /* PRODUCTION */ false;

/* LANGUAGE_PREFERENCE */

/* CONTACT_FORM */

class LanguageEntrance {
    static redirect(request, url) {
        const preference = new LanguagePreference(routeTable.languagePreference);
        const locale = preference.chooseFromHeaders(request.headers, routeTable.languageCookie);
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
            return LanguageEntrance.redirect(request, url);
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

        const mailProfile = {
            ...routeTable.contactMail,
            environment: publicHost ? '' : routeTable.contactMail.previewLabel,
        };
        const response = url.pathname === '/api/contact'
            ? await new ContactFormHandler(env, connect, {mailProfile}).respond(request)
            : await new PublicRouter(env.ASSETS).respond(request);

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
