import {readFile, stat} from 'node:fs/promises';
import {extname, join} from 'node:path';
import {register} from 'node:module';

register('./CloudflareSocketLoader.mjs', import.meta.url);

export class StaticAssets {
    static TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript',
                    '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
                    '.webp': 'image/webp', '.woff2': 'font/woff2'};

    async fetch(request) {
        const relative = decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
        const target = join('site', relative);

        for (const path of [target, join(target, 'index.html'), target + '.html']) {
            const info = await stat(path).catch(error => {
                if (['ENOENT', 'ENOTDIR'].includes(error.code)) {
                    return null;
                }
                throw error;
            });
            if (info?.isFile()) {
                return new Response(await readFile(path), {headers: {
                    'Content-Type': StaticAssets.TYPES[extname(path)] || 'application/octet-stream',
                }});
            }
        }

        return new Response(await readFile('site/404.html'), {status: 404, headers: {'Content-Type': 'text/html'}});
    }
}


export class WorkerTestRuntime {
    static async load() {
        const source = await readFile('site/_worker.js', 'utf8');
        const module = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

        return module.default;
    }
}
