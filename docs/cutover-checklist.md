# Production cutover procedure

## 1. Purpose and completion

The production cutover transfers the public presentation pages of `www.nuwainfo.com` to the generated static website, while preserving original URLs, content and the required dynamic services. The original Django application and its database remain available for transactions and rollback until the new deployment is accepted.

See [architecture and component responsibilities](migration.md) for the target design and [migration coverage](content-audit.md) for the current blockers and evidence. A preview URL displaying the homepage is one acceptance step; the cutover is complete when the entire approved public route and service contract works on the production hostname.

```mermaid
flowchart TD
    A["Freeze candidate and source URL inventory"] --> B["Close route, resource and backend gaps"]
    B --> C["Build and run release gate"]
    C --> D["Deploy isolated production-like candidate"]
    D --> E["Hosted browser and transaction acceptance"]
    E --> F["Backup and rehearse rollback"]
    F --> G["Owner approves release"]
    G --> H["Switch production routing"]
    H --> I["Verify live site and monitor"]
    I -->|critical regression| J["Restore previous routing"]
```

## 2. Prepare the release candidate

- [ ] Record immutable website and Nuwa CMS commits, the original capture, and the generated site artifact digest.
- [ ] Complete the P0 items in the [coverage audit](content-audit.md). Review the live site's URL inventory and agree which dynamic endpoints and services remain active.
- [ ] Configure the production route policy at the hosting edge: public presentation to the static output, dynamic requests to the authorized backend origin. Keep a single approved mapping for each original URL, including Blog query pagination, aliases and shop links. Keep the old origin reachable independently of the public hostname.
- [ ] Prepare separate preview and production configuration for canonical URLs, feeds, robots, sitemap and indexing. Preserve preview noindex protection. A redirect to the same public path on the same hostname causes a loop; verify the shop route before switching.
- [ ] Run the [standard build and acceptance commands](../README.md#first-time-setup) and require the private CMS release gate to pass. Confirm that the deployed artifact matches the reviewed candidate.

## 3. Acceptance at the hosted candidate

- [ ] Verify every approved original URL against its expected HTTP status, final destination and page identity, including redirects, encoded Chinese slugs, query parameters and trailing slashes.
- [ ] Compare desktop and mobile layouts to the reference: fonts, logo, menus, hero images, slider, About/Services, all article families and footer. Validate interactive navigation and resource MIME types. Review browser network/console errors.
- [ ] Verify real shop browsing, account login, basket and authorized checkout test flow against the retained backend. Confirm session/cookie behavior and that routing cannot loop.
- [ ] Verify search, language selection, newsletter/contact forms and all retained actions against their approved implementation. Use controlled test data and verify receipt/error handling.
- [ ] Verify article publishing/revision/withdrawal, feed discovery and stable article URLs; check canonical host, robots, sitemap and missing-resource 404 behavior.
- [ ] Confirm licensed assets and approved business copy. Record evidence and unresolved deviations in the coverage audit; the owner approves any intentional functional or content changes.

## 4. Release and rollback

- [ ] Back up the original Django database, media, deployment and DNS/routing configuration. Record the prior known-good target and test restoration of routing.
- [ ] Obtain owner approval of the release candidate, backend mapping, production indexing configuration and rollback plan.
- [ ] Switch production routing after the hosted acceptance passes. Verify HTTPS certificates, root and localized URLs, critical static assets and backend transactions on the public hostname.
- [ ] Monitor errors, redirect loops and critical transactions during the overlap period. Restore the prior routing immediately if a critical acceptance condition fails, preserving backend data and the previous known-good deployment.
- [ ] Mark the migration accepted in the [coverage audit](content-audit.md) after production verification. Retire obsolete presentation infrastructure only after the agreed overlap and recovery requirements are met.

The owner approves production DNS/routing and indexing changes. Ordinary documentation, source review and preview builds do not authorize a production switch.
