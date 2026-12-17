# Migration coverage and production readiness

## 1. Purpose and verification boundary

This document owns the current acceptance status of the static corporate website. The [architecture](migration.md) defines the permanent design; the [content editing guide](content-authoring.md) defines editorial sources; the [cutover procedure](cutover-checklist.md) defines release and rollback.

```mermaid
flowchart TD
    A["Original Django source + database"] --> D["Public route and service inventory"]
    B["HTTrack capture + current original website"] --> D
    C["Generated Pages preview + CI"] --> E["Reader and editor acceptance"]
    D --> E
    E --> F["Close route, publishing and service gaps"]
    F --> G["Owner-approved website cutover"]
    G --> H["Separate old-origin retirement assessment"]
```

**Assessment: 2026-12-17 — historical Blog content verified; production cutover pending.**

Candidate: [ff5eb85](https://github.com/nuwainfo/website/commit/ff5eb852aef1707c7d6e00d8421c9503dd06fb2f), [deployed Pages preview](https://3fc25e62.website-1w3.pages.dev/), [CI run 49966772521](https://github.com/nuwainfo/website/actions/runs/49966772521).

References: the 2026-10-31 HTTrack capture (SHA-256 `1684f988936d4a5a147857c98d723a2855820b11053cd792bf35da181b97d8bd`), the current original public website, and the supplied private `Nuwa.zip` Django project and database snapshot. The capture's URL/status log is `hts-cache/new.txt`. The archived database is older than the current website; it establishes historical data and service responsibilities, not current production transactions. Preserve the original archive privately.

## 2. Public page coverage

| Public route group | Result |
| --- | --- |
| Homepage, About, Services and five service details | Eight captured corporate pages are present. The previous artifact matched the original HTML after resource URL normalization; current hosted corporate routes return 200. Approved UI changes retain pricing plans and remove old shop/account/cart controls. |
| Historical articles | 101 unique canonical articles in the live original and all three locale prefixes. All 303 deployed detail pages return successfully and retain the original article text. |
| Blog listing | 21 pages per locale, 63 hosted pages verified, with identical 101-article URL sets and counts. |
| Authors, categories, tags | 258 successful historical taxonomy URLs (including pagination) checked on the hosted zh-hant preview against the capture; exact article title/order digest match, all returned 200, all article links remain in the locale. Other locales share the generated baseline; full taxonomy response sweep in those locales remains pending. |
| Legacy aliases | Captured legacy /zh/ URLs use the edge redirect; representative redirect and out-of-range pagination acceptance passes. Full old alias and trailing-slash verification remains pending. |
| Retired commerce | Separate shop boundary approved; preserve three plan CTAs without active old shop URLs. Verify retired routes and UI in all retained pages. |
| Original public sitemap | 20 entries: 8 corporate pages, Blog, 4 retired commerce pages, 7 additional public routes outside the capture. All 7 currently return 200 on the original and 404 on the candidate. See below. |

The original capture contains 510 HTML files including redirects, query-file variants, error pages and dynamic captures. Counts of physical HTML files are not counts of unique public pages. The original Blog capture contains 382 successful responses and 3 tag errors. Its 176 successful query URLs consist of 175 page parameters and one Facebook tracking variant of an existing article.

### Additional original public routes

| Original route (under /zh-hant/) | Original / candidate | Required disposition |
| --- | --- | --- |
| `our-clients/` | 200 / 404 | Review actual content and retain or approve retirement. |
| `testimonials/` | 200 / 404 | Review actual content and retain or approve retirement. |
| `pricing-tables/` | 200 / 404 | Retain useful plans or redirect to the equivalent approved pricing section. |
| `seo-analysis/` | 200 / 404 | Review form/service behavior and approved replacement. |
| `single-post-no-stunning/` | 200 / 404 | Review template demonstration page; approve retirement or preserve. |
| `error-page-404/` | 200 / 404 | Approve retirement of the demonstration URL; the actual error response is 404. |
| `thank/` | 200 / 404 | Resolve with the newsletter/landing form policy. |

These routes were discovered from the source database's published CMS pages and independently confirmed against the current original sitemap and actual HTTP responses. Review current content and any external links/traffic before deciding their disposition. The original sitemap uses the apex hostname, while the candidate production configuration uses www; approve a canonical hostname and preserve both hostnames.

## 3. Blog verification and publication

### Historical content

The original database contains 99 published zh-hant article translations. All 99 slugs and titles match the capture. The two additional current articles are the How and Jacky internship articles. The live original listing contains 101 articles across 21 pages (20 pages of 5 and the final page of 1). The live original, capture and candidate locale listings have the same canonical path-set SHA-256 (locale prefixes normalized to zh-hant):

`aed7821be38fa14f9b7892fb72d227e7c89caaf032993413717db33efaaa97db`

All 101 original detail pages and all 303 hosted candidate detail pages were fetched. Normalize article body text-node whitespace and remove the approved legacy comment/like/view-count UI from the original. Sort by normalized canonical path, hash each article body, then hash newline-separated path/hash rows. The original, downloaded baseline artifact and every candidate locale yield:

`81508cd83de287226acb11ca8381434ed72d868569021f07f6f47186d658d4f5`

The capture and downloaded baseline artifact also match image references on all 101 canonical article bodies. The current original and each candidate locale contain 275 article image elements. The candidate has 263 distinct same-origin image URLs (262 return image MIME types; one resolves to HTML), plus two distinct external Google image URLs that fail actual browser image loading. The malformed source is `src="#"` in `什麼是數位行銷與數位行銷策略-上-1`; external images occur in the `踩到地雷了嗎-9-種別發在社群媒體上的內容` articles. Recover authorized assets where possible, or approve their removal; verify browser image decode.

The 258 successful zh-hant taxonomy pages match the captured ordered article-title digest:

`2b28a8bb11194a11be698b563536ecd7a2a424b890ac7cd45d21f245a8d15fdc`

Three tag paths returned 404 on the original capture: Landing-Page, LINE-行銷, Email-行銷. Resolve any visible dead tag links by an approved mapping or removal.

### Reader features

| Feature | Present status |
| --- | --- |
| Article body, title, author/date, covers and taxonomy links | Historical body and route verification passed; image exceptions above. |
| Main list and pagination | All three historical lists verified; captured page order retained. |
| Author/category/tag archive | Full original-locale historical verification passed. |
| Sidebar category, latest news, tags | Original layout and links retained; original/candidate sample has 17 category, 6 latest-news and 74 tag links. |
| Previous/next article and sharing | Original template includes previous/next and social placeholders; sampled previous article control remains. Complete navigation and external-sharing checks pending. |
| Search | Static title/body index, locale-aware results; Chrome search/open/empty-result scenario passed. |
| Three-language navigation | Real routes and dropdown; same page/query/fragment acceptance passed. |
| RSS | Locale feeds implemented for new published Markdown articles; historical archive inclusion and subscription behavior require an explicit publishing contract. |
| Newsletter submission | Replaced by RSS in the candidate. Original collected email addresses; owner approval for retirement or a replacement service remains required. |
| Comments, public likes and view counts | Approved retirement. Historical data remains private. |

### Ongoing publishing contract

The [editorial guide](content-authoring.md) defines the Markdown source and publication states. CI proves publication, revision, withdrawal, article identity, feed updates and last-good-output recovery. New locale-specific posts appear in their locale listing and search index. The legacy category, tag, author and paginated listing pages and latest-news/sidebar/previous-next data are still captured snapshots. Adding a post to the first page alone does not reproduce the original five-per-page behavior or Company Notes' generated discovery indexes.

Before production acceptance, generate the public Blog discovery model from a single article catalog containing legacy and newly published sources. Reuse Nuwa CMS capabilities where applicable and keep TopTen-specific rendering here. Preserve historical slugs, taxonomy URLs, display order and metadata. Generate listing/pagination, author/category/tag archives, sidebar counts/latest articles, previous/next links and RSS/Sitemap from that catalog. Establish the treatment of old archived posts, review status and missing translations. Add end-to-end reader/editor scenarios covering a new three-language article, a page-boundary shift, new and existing taxonomy, sidebar, search, RSS/Sitemap, revision and withdrawal. See [Company Notes publishing workflow](https://github.com/company-notes/website/blob/main/docs/editorial-publishing.md).

## 4. Original application and shutdown boundary

See [legacy application dependency audit](legacy-system-audit.md) for the source, database and DNS findings, required backup and independent service-retirement conditions. Website cutover and shutting down the old origin are separate operations.

## 5. Remaining production acceptance

| Priority | Completion condition |
| --- | --- |
| P0 | Resolve the seven additional live public routes; confirm original site aliases, all mapped statuses, canonical hostname and SEO configuration. |
| P0 | Complete the ongoing publishing contract in section 3, with real reader/editor regression coverage and a full green release gate. |
| P0 | Resolve image exceptions, dead taxonomy links, newsletter and remaining sharing/navigation checks; complete desktop/mobile hosted visual and interaction acceptance. |
| P0 | Confirm independent backend dependencies, backup current production database/media/configuration, and rehearse DNS rollback; see [legacy application audit](legacy-system-audit.md). |
| P0 | Verify production-mode output, public hostname indexing, sitemap and feeds; preserve preview isolation and company email/other DNS records. |
| P1 | Establish editable localized homepage/service page sources for the approved subsequent content redesign; see [editorial guide](content-authoring.md). |

## 6. Build and compatibility evidence

The candidate uses the unchanged Nuwa CMS pin `20ead1213753544f6bca5226fc0bcb478a5cacb4e092be0560b0e9dc9103d2b2`. CI run 49966772521 completed all 20 snapshot tests and the content audit successfully, as well as CMS core, Company Notes and Editorial jobs. GitHub artifact upload failed because the account artifact-storage quota is exhausted; the aggregate release gate remains failed. Resolve storage and verify the final reviewed revision. This assessment used the original source and database read-only, the downloaded baseline artifact, the current hosted original and deployed candidate; no new private-source local build or complete screenshot comparison was performed. No DNS changes were made.
