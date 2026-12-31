// Node executes the generated Worker with the external Cloudflare socket boundary supplied by the scenario.
export async function resolve(specifier, context, nextResolve) {
    if (specifier === 'cloudflare:sockets') {
        return {url: 'data:text/javascript,' + encodeURIComponent(
            'export const connect = (...args) => globalThis.contactSMTPFixture.connect(...args);'), shortCircuit: true};
    }

    return nextResolve(specifier, context);
}
