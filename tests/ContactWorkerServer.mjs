import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {StaticAssets, WorkerTestRuntime} from './WorkerTestRuntime.mjs';

const fixtureSource = await readFile(process.argv[2], 'utf8');
const fixtureModule = await import('data:text/javascript;base64,' + Buffer.from(
    "import assert from 'node:assert/strict';\n" + fixtureSource + '\nexport {ContactScenario};').toString('base64'));
const scenario = new fixtureModule.ContactScenario();
scenario.hostname = '127.0.0.1';
scenario.env.CONTACT_HOSTNAMES = scenario.hostname;
scenario.env.CONTACT_DIAGNOSTICS = '1';
globalThis.contactSMTPFixture = scenario.smtp;

const realFetch = globalThis.fetch;
globalThis.fetch = (url, options) => {
    if (url === 'https://challenges.cloudflare.com/turnstile/v0/siteverify') {
        return scenario.verify(url, options);
    }

    return realFetch(url, options);
};

const worker = await WorkerTestRuntime.load();
const assets = new StaticAssets();
const server = createServer(async (incoming, outgoing) => {
    const url = new URL(incoming.url, 'http://' + incoming.headers.host);

    try {
        // Only the isolated test server exposes observations of the fake mailbox.
        if (url.pathname === '/__test/mailbox') {
            const messages = scenario.smtp.messages.map(message => {
                const [headers, payload] = message.split('\r\n\r\n');
                return {headers, body: Buffer.from(payload.replace(/\r\n\.\r\n$/, ''), 'base64').toString('utf8')};
            });
            outgoing.writeHead(200, {'Content-Type': 'application/json'}).end(JSON.stringify(messages));
            return;
        }

        if (url.pathname === '/__test/reject') {
            scenario.smtp.reject = true;
            outgoing.writeHead(204).end();
            return;
        }

        const chunks = [];
        for await (const chunk of incoming) {
            chunks.push(chunk);
        }

        const options = {method: incoming.method, headers: incoming.headers};
        if (!['GET', 'HEAD'].includes(incoming.method)) {
            options.body = Buffer.concat(chunks);
        }

        const response = await worker.fetch(new Request(url, options), {...scenario.env, ASSETS: assets});
        outgoing.writeHead(response.status, Object.fromEntries(response.headers.entries()));
        outgoing.end(Buffer.from(await response.arrayBuffer()));
        if (url.pathname === '/api/contact' && incoming.method === 'POST') {
            scenario.smtp.reject = false;
        }
    } catch (error) {
        console.error(error.name, error.message);
        outgoing.writeHead(500).end();
    }
});

server.listen(0, '127.0.0.1', () => {
    console.log(server.address().port);
});
