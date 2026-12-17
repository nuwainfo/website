# Production cutover procedure

## 1. Purpose and completion

The production cutover transfers the public presentation pages of `www.nuwainfo.com` to the generated static website, while preserving the original public content and URLs within the approved scope. The [architecture](migration.md) defines the independent shop boundary. Retain the original application and its database for rollback until the new deployment is accepted.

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

- [ ] Record immutable website and Nuwa CMS commits, the original capture, and the CI-generated site file manifest digest. For a PR merge-ref run, compare the validated tree with the reviewed source tree.
- [ ] Complete the P0 items in the [coverage audit](content-audit.md). Review the live site's URL inventory and apply the approved static-site scope.
- [ ] Configure the production route policy at the hosting edge: public presentation to the static output. Keep a single approved mapping for each retained original URL, including Blog query pagination and aliases. Keep the old origin available for rollback.
- [ ] Build the production candidate with `python build.py --production` and verify canonical URLs, feeds, robots, sitemap and indexing. Preserve preview noindex protection.
- [ ] After the reviewed production-capable code reaches the Pages production branch, configure the Pages build command to select `--production` on that branch and the default preview build on other branches. The Pages project currently uses `pip install -r requirements.txt && python build.py`. Record the prior setting for rollback. Verify the resulting production-branch deployment on its Pages hostname before attaching public domains; the edge worker keeps non-public hostnames noindex.
- [ ] Run the [standard build and acceptance commands](../README.md#first-time-setup) and require the private CMS release gate to pass. Confirm that the successful Pages deployment metadata identifies the reviewed commit (or the merged commit with the same tree), that the pinned CMS revision matches CI, and that hosted acceptance passes. The CI log's digest identifies the tested build only; it is not proof of byte-for-byte equality with an independently built Pages deployment. Preserve the previous Pages deployment ID for rollback. Routine CI does not upload the generated site; use the optional offline backup procedure below when an archive is required.

### Optional offline release backup

In a clean checkout of the reviewed commit, install the pinned dependencies and run the production build and acceptance commands described in the [README](../README.md). Then archive the generated production output in approved private storage. For example, on a machine with Python and the installed project dependencies:

```bash
python build.py --production
python -m zipfile -c nuwa-production-site.zip site
python -m zipfile -t nuwa-production-site.zip
```

Record the website commit, CMS revision, archive SHA-256 and Pages deployment ID alongside the archive. Do not commit the archive or private database/configuration backups. The offline archive is a separate maintenance operation, not a dependency of the CI release gate; retain it according to the owner's backup policy. Pages rollback uses a previously successful deployment, whereas a routing rollback restores the saved original DNS records.

## 3. Acceptance at the hosted candidate

- [ ] Verify every approved original URL against its expected HTTP status, final destination and page identity, including redirects, encoded Chinese slugs, query parameters and trailing slashes.
- [ ] Compare desktop and mobile layouts to the reference: fonts, logo, menus, hero images, slider, About/Services, all article families and footer. Validate interactive navigation and resource MIME types. Review browser network/console errors.
- [ ] Verify the independent commerce boundary in the [coverage audit](content-audit.md): retained plans and purchase controls, retired commerce routes and account/cart UI.
- [ ] Verify search and all retained actions against their approved implementation. Verify the three-language selector and RSS links. Confirm the route dispositions and replacement of email subscription with RSS.
- [ ] Verify article publishing/revision/withdrawal, feed discovery and stable article URLs; check canonical host, robots, sitemap and missing-resource 404 behavior.
- [ ] Confirm licensed assets and approved business copy. Record evidence and unresolved deviations in the coverage audit; the owner approves any intentional functional or content changes.

## 4. Release and rollback

- [ ] Back up the current original Django database, media, deployment and DNS/routing configuration. Follow the [legacy system audit](legacy-system-audit.md) for the independent service inventory. Record the prior known-good target and test restoration of routing.
- [ ] Obtain owner approval of the release candidate, route mapping, production indexing configuration and rollback plan.
- [ ] Switch production routing after the hosted acceptance passes. Verify HTTPS certificates, root and localized URLs, critical static assets and retained public functions on the public hostname.
- [ ] Monitor errors, redirect loops and retained public functions during the overlap period. Restore the prior routing immediately if a critical acceptance condition fails, preserving backend data and the previous known-good deployment.
- [ ] Mark the migration accepted in the [coverage audit](content-audit.md) after production verification. Retire obsolete presentation infrastructure only after the agreed overlap and recovery requirements are met.

The owner approves production DNS/routing and indexing changes. Ordinary documentation, source review and preview builds do not authorize a production switch.
