# Corporate website migration and architecture

## 1. Purpose

The Nuwa Information corporate website provides company information, service descriptions and public articles. This project replaces the public presentation layer of the original Django CMS website with a maintainable static site, preserving its established content, visual identity and public URLs. The corporate site presents service plans and purchase calls to action. Commerce, customer accounts, carts and checkout belong to a separate shop. Each purchase call to action keeps its plan identity and visual styling; it becomes an active link when an approved external shop destination is configured. Until then it is inactive.

A static site is a collection of ready-to-serve HTML pages, stylesheets, scripts and images. The build prepares them before deployment, so ordinary page requests need no CMS database. Editorial changes are made in version-controlled source, reviewed, validated and then published.

## 2. Architecture

```mermaid
flowchart TD
    A["HTTrack: original HTML and media capture"] --> R["Nuwa website renderer"]
    T["TopTen: licensed layout and assets"] --> R
    M["Markdown: editable content and article metadata"] --> R
    C["Nuwa CMS: shared publishing library"] --> R
    R --> S["Complete static site: site/"]
    S --> P["Cloudflare Pages"]
    U["Visitor: www.nuwainfo.com"] --> H["Production hostname and route policy"]
    H --> P
    P --> U
    P -. "Configured purchase link" .-> D["Independent shop"]
```

The diagram describes the production target. The route policy is an explicit deployment deliverable; see the [current comparison and gaps](content-audit.md) and [cutover procedure](cutover-checklist.md).

| Component | Responsibility |
| --- | --- |
| Django CMS | The original server application and content-management system. Its original data remains separate from this presentation migration. |
| HTTrack | A website capture utility that saves browser-visible HTML and resources. The reviewed capture is the migration reference for original copy, layout and URLs. |
| TopTen | The purchased HTML/CSS/JS theme that provides the original site layout and visual assets. |
| [Nuwa CMS](https://github.com/nuwainfo/nuwa-cms) | The shared Python library for Markdown parsing, article identity and publication validation, RSS (article subscription feeds), and transactional staged builds. |
| This repository | Nuwa's content, TopTen renderer, locale settings, legacy URL policy, hosting files, and site-specific tests. |
| Cloudflare Pages | Builds and hosts the generated static files, retains deployed versions and supports deployment rollback; the production routing configuration preserves public presentation URLs. |
| GitHub Actions | Builds and tests a specific revision before release, records build provenance in logs, and enforces the release gate. It does not retain a duplicate deployment archive. The [README](../README.md) defines installation and validation commands. |

Company Notes is a separate consumer of Nuwa CMS. It owns its own site, brand and content. The shared library is updated through the cross-repository compatibility gate described in the [README](../README.md#cross-repository-cms-compatibility-gate).

## 3. Source and build responsibilities

| Source or module | Responsibility |
| --- | --- |
| `.snapshot/manifest.json`, `.snapshot/*.part` | Captured HTML and assets, with archive integrity hashes. Maintenance: [source import](source-import.md). |
| `.assets/part-*`, `LicensedAssets.py` | Private licensed theme asset bundle and restoration. |
| `content/`, `data/markdown-baseline.json` | Editable content and original fingerprints; see [content editing](content-authoring.md). |
| `build.py` | Standard entry point for the website. |
| `build_snapshot.py`, `SnapshotArchive.py` | Reconstruct the captured site, apply site-specific transformations and write hosting configuration. |
| `LocalePages.py`, `hosting/locale-switcher.js` | Generate locale-specific pages and language navigation from the shared baseline; retain the current page, query and fragment. |
| `PublicSite.py` | Apply corporate-only presentation, retire obsolete forms and commerce widgets, and retain purchase-plan identities. |
| `LegacyRoutes.py`, `hosting/worker.js` | Derive original pagination URL mappings from captured annotations and serve them at the hosting edge. |
| `BlogCatalog.py` | Unified historical and fresh article model, using the shared CMS article index. |
| `BlogDiscovery.py`, `BlogSidebar.py` | Generate locale-specific listing, pagination, taxonomy, latest-news and article neighbors from the catalog. |
| `PublicPolicy.py`, `data/public-route-policy.json` | Explicit disposition of old public routes, legacy category ancestors and unavailable original images. |
| `SocialLinks.py` | Direct article sharing and LINE follow links. |
| `BlogSearch.py`, `hosting/blog-search.js` | Generate a public article search index and browser-side search results. |
| `FontAssets.py`, `vendor/roboto/` | Restore licensed Roboto faces and normalize font declarations. |
| `ProductionMetadata.py` | Canonical URLs and sitemap for the explicit production build. |
| `PublicAnalytics.py`, `data/analytics.json`, `static/js/umami-loader.js` | First-party Umami tracking and recorder scripts on the canonical production hostname only. The loader respects Do Not Track and Global Privacy Control; query strings and fragments are excluded from the tracker. Replay and heatmap sampling/masking are managed in Umami. Review privacy disclosure and input masking before collecting session recordings. |
| `markdown_overlay.py` | Apply edited content inside captured page shells; create new article pages and listing entries. |
| `NuwaArticleCatalog.py`, `SiteConfig.py`, `SitePublishing.py` | Site-specific article directories, locale configuration and RSS integration with the shared library. |
| `site/` | Generated deployment output. Source changes are made in the corresponding source modules, not in generated files. |

The standard public-site renderer is `python build.py` (snapshot preview mode). `python build.py --production` prepares production metadata; deploying that output is a separate approved release step. The separately tested editorial renderer is an alternative design, outside the production migration scope.

Nuwa CMS's staged build prepares a complete output directory before replacing the prior good output. A source validation or render failure leaves the previous successful site available. Run one builder per output directory.

## 4. Enduring compatibility rules

The corporate site exposes three locale prefixes defined in `data/site-locales.json`. The original public default is `/zh-hant/`; `/en/` and `/zh-hans/` serve corresponding pages. During baseline migration all three use the same existing content. The language menu retains the original TopTen header placement, with real static links. The [content editing guide](content-authoring.md#2-source-locations) owns localized content sources and the fallback policy.

- Preserve original page identity, visible copy, theme structure, and media during baseline migration. About and Services include original template sample text as part of the reference; business-approved copy changes are a distinct editorial task.
- Normalize captured asset URLs to root-relative paths so nested routes resolve the same stylesheets, scripts and media. The legacy `FixTemplate.js` DOM helpers remain; its CMS-only runtime asset-URL rewriting handler is disabled in generated output. Reintroducing that handler can make CSS disappear after the page has rendered.
- The static host serves an actual HTTP 404 for a missing route or asset. Returning an HTML fallback for a CSS or JavaScript request hides deployment defects and can break the page.
- Public Blog pages present articles, covers, author/date, categories and tags. Legacy comments, likes and view counts are retired consistently by the build.
- Preserve existing article slugs and implement an explicit mapping for historical URLs and query parameters. HTTrack filenames are capture artifacts; URL identity is the original HTTP request.
- The purchased theme and original archives remain in the private repository. Publish font and image resources only under their applicable licenses.

For current evidence, outstanding compatibility work and scope, consult the [migration coverage audit](content-audit.md). For release, follow the [production cutover procedure](cutover-checklist.md).
