# Migration coverage and production readiness

## 1. Purpose and verification boundary

This document owns acceptance of the static corporate website against the original Django site. The [architecture](migration.md) owns the permanent design, the [editorial guide](content-authoring.md) owns content sources, and the [cutover procedure](cutover-checklist.md) owns release and rollback.

```mermaid
flowchart TD
    A["Original source, database and live website"] --> D["Public routes and service inventory"]
    B["HTTrack reference capture"] --> D
    C["Generated Pages preview and CI"] --> E["Reader and editor acceptance"]
    D --> E
    E --> F["Close remaining release conditions"]
    F --> G["Owner-approved website cutover"]
    G --> H["Separate old-origin retirement assessment"]
```

**Assessment: 2026-12-17 — deployed historical content, internal navigation and multilingual publishing are verified; final release gate remains open.**

Evidence: [unified publishing candidate ed4a62b](https://github.com/nuwainfo/website/commit/ed4a62b2573d1512694b0f83f9b77d27058d587d), [deployed preview](https://4e4df9e9.website-1w3.pages.dev/), [CI 49980437517](https://github.com/nuwainfo/website/actions/runs/49980437517). The current website logic is deployed at [f4c1e54 preview](https://4794d152.website-1w3.pages.dev/) ([CI 49998791195](https://github.com/nuwainfo/website/actions/runs/49998791195)). The remaining browser-test harness corrections are in [ba1ad55](https://github.com/nuwainfo/website/commit/ba1ad557a3cabb1fd1c30dd8fb4013dcbf362c30) ([CI 50001438790](https://github.com/nuwainfo/website/actions/runs/50001438790)). Follow [PR #12](https://github.com/nuwainfo/website/pull/12) for the latest revision and test results.

Reference sources: HTTrack capture dated 2026-10-31 (SHA-256 `1684f988936d4a5a147857c98d723a2855820b11053cd792bf35da181b97d8bd`), its URL/status log `hts-cache/new.txt`, the live original website, and the supplied private `Nuwa.zip` Django source/database snapshot. The database is older than the current live website; it establishes historical data and service responsibilities. Keep the original archive private.

## 2. Public page and historical article coverage

| Public route group | Verified result |
| --- | --- |
| Homepage, About, Services and five service details | Eight corporate pages present. Original content parity checks passed, and representative live routes return 200. Plans retained; retired account/cart/shop UI removed. |
| Historical article detail | 101 unique original articles, 303 localized article pages. Hosted verification on the preceding candidate matched normalized original text. The unified publishing CI repeats the comparison against the capture and passed. |
| Blog listing | 21 pages per locale, 63 total. The original 101-article ordered listing and five-per-page contract passed in the unified publishing regression. |
| Author, category, tag archive | All 774 hosted taxonomy responses (258 per locale) on ed4a62b returned 200, matched the captured article title/order digest, and linked to articles within the selected locale. |
| Images | All 262 distinct remaining article image URLs decoded successfully in Chrome on ed4a62b. |
| Legacy aliases and retired routes | Seven additional original public pages reviewed and disposition implemented; hosted checks on ed4a62b confirm pricing/SEO redirects and five 410 responses. Root All News and the related-article aliases have passed the final deployed link crawl. |
| Three-language RSS | Each hosted locale feed contains 101 published historical entries. Fresh article publication, revision and withdrawal passed the prior full editor test; the three-translation publish, revise and withdraw regression also passed on f4c1e54. |

### Historical evidence

The archived database contains 99 published zh-hant article translations; all 99 slugs and titles match the capture. How and Jacky internship articles account for the two newer current articles. The live original Blog has 20 pages of five articles and a final page with one. Original/captured article path-set SHA-256 (locale prefixes normalized to zh-hant):

`aed7821be38fa14f9b7892fb72d227e7c89caaf032993413717db33efaaa97db`

Original/captured normalized article body SHA-256, sorted by route and excluding retired engagement UI:

`81508cd83de287226acb11ca8381434ed72d868569021f07f6f47186d658d4f5`

Captured ordered taxonomy title digest, also reproduced by every locale of the unified publishing preview:

`2b28a8bb11194a11be698b563536ecd7a2a424b890ac7cd45d21f245a8d15fdc`

The original has 275 article image elements. One malformed `src="#"` and two unavailable external Google image URLs (one repeated) were removed after checking the supplied media export; no corresponding original image files were identified. The remaining 271 elements reference 262 distinct images, all decoded successfully. The removal is an intentional resource repair and preserves article prose.

### Public URL disposition

The original sitemap contains eight corporate pages, Blog, four retired commerce pages and seven additional routes that were outside the capture. The seven include TopTen demonstration content, dummy pricing, a template SEO form and the old landing-email completion page. The executable decisions are centralized in [public route policy](../data/public-route-policy.json): redirect equivalent pricing and SEO routes; retire the five demonstration/obsolete form routes with 410. The former All News root route and broken historical article/tag links use equivalent real Blog destinations. The old commerce boundary is described in the [architecture](migration.md).

The final f4c1e54 hosted crawl covered eight corporate pages and 101 historical detail pages per locale (327 pages total). All 424 distinct same-site non-asset URL references per locale responded successfully (1,272 locale-level checks). Every scanned page had the correct localized Nuwa mobile logo link. The executable route policy and captured query annotations preserve legacy aliases and query filenames.

## 3. Reader and editor acceptance

The [editorial guide](content-authoring.md) owns the ongoing Markdown publishing workflow. Historical and new sources enter the unified locale catalog, generating listing/pagination, author/category/tag indexes, sidebar, article neighbors, search, RSS and sitemap. The [testing guide](../TESTING.md) defines the scenarios.

| Feature | Current evidence |
| --- | --- |
| New posts, five-per-page listings, taxonomy and Latest News | Passed the real Chrome publish/revise/withdraw scenario, including the three locale sources, on f4c1e54. |
| Draft and review state | Draft withdrawal, review RSS exclusion, production canonical URLs and query pagination sitemap checks passed on f4c1e54. |
| Search and language switching | Chrome scenario passed; historical locale coverage above. |
| Previous/next and social sharing | Hosted sample links follow chronological article neighbors; Chrome share/current-article and LINE follow scenario passed. External social-provider submission is outside the site test. |
| Historical related links | All historical related-article and alias HTTP checks passed on f4c1e54. The browser scenario now follows the original new-tab behavior; final CI for the harness correction is pending. |
| Mobile branding and language menu | The responsive header shares Nuwa branding and the localized home route. The mobile language toolbar and actual logo navigation passed on f4c1e54. The obsolete inline script that replaced image links with # is removed. |
| Newsletter | RSS replaces the original email submission; owner acceptance remains required. |
| Public comments, likes, views | Approved retirement; historical data preserved privately. |

Desktop screenshots of the original and ff68279a at 1280x900 (scaled captures) were compared for the homepage, Blog list and representative article. The original hero, header, column layout and imagery remain recognizable, with intentional commerce and RSS differences. The original mobile header discrepancy was identified through a 390x844 screenshot. Hosted browser layout checks on f4c1e54 covered 13 page families at 1280px and 390px: all retained the correct brand, main stylesheet, and viewport width. The original SEO page has an empty Case image (HTTrack converts it to #); the current repair removes that source-less image while preserving its surrounding layout and available artwork. Final regression and complete visual review remain open. Hosted Chrome verified that scrolling to each of the three pricing controls makes it visible; the CI scenario now waits for full load and enters the pricing section before checking the controls.

## 4. Original application and release boundary

The [legacy application dependency audit](legacy-system-audit.md) owns the original application, transaction data, DNS inventory, current backup and separate shutdown conditions.

The Pages project currently builds its main branch using the default preview command. The [cutover procedure](cutover-checklist.md) defines the production-branch build configuration, canonical www hostname, preview isolation, approval and rollback. Current production DNS and the existing application remain unchanged.

## 5. Remaining release conditions

| Priority | Completion condition |
| --- | --- |
| P0 | Final browser harness regression passes; then Rule 20 whitespace-only review and relevant revalidation. Restore the artifact storage quota so the aggregate release gate can pass. |
| P0 | Complete desktop/mobile visual acceptance and confirm intended retirements, image repair, RSS subscription replacement and public content. The final deployed link sweep passed. |
| P0 | Verify the production-mode deployment and hosting configuration. The production build's public pagination canonicals and sitemap checks passed. |
| P0 | Back up current production database/media/configuration, confirm active transactions and external dependencies, record and rehearse DNS rollback. See the [legacy audit](legacy-system-audit.md). |
| P0 | Obtain owner release approval and switch only the approved web hostnames; verify production and independent services. |
| P1 | Localized corporate homepage/service source editing for the subsequent content redesign. |

## 6. Build evidence

The unchanged Nuwa CMS pin is `20ead1213753544f6bca5226fc0bcb478a5cacb4e092be0560b0e9dc9103d2b2`. CI [49980437517](https://github.com/nuwainfo/website/actions/runs/49980437517) completed 22/22 Snapshot tests, content audit, CMS Core, Company Notes and Editorial successfully. The observed original seven-card pagination defect was reproduced in [49978142651](https://github.com/nuwainfo/website/actions/runs/49978142651) and corrected by the unified catalog. The later [f4c1e54 CI](https://github.com/nuwainfo/website/actions/runs/49998791195) completed 22 of 24 Snapshot scenarios successfully. The two remaining failures are new-tab navigation and pricing visibility timeouts; the corrected test harness retains actual clicks and visibility checks. GitHub artifact upload also remains blocked by account storage quota. The release gate retains its existing success requirements; preview artifacts now have a seven-day retention period and main artifacts a 30-day retention period. Existing artifacts require authorized cleanup; see the cutover procedure. Current-head results and the final Rule 20 review are recorded in the PR. No production routing, database or legacy-service changes were made.
