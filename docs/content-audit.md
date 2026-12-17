# Migration coverage and production readiness

## 1. Purpose and verification boundary

This is the single status source for the corporate website migration. It answers which original pages and assets are present in the generated site, which differences are intentional, and which gaps remain before the static website can replace the original public website.

The [architecture](migration.md) describes the permanent design; the [cutover procedure](cutover-checklist.md) describes the standard release process. Update this audit when the candidate or its acceptance evidence changes.

```mermaid
flowchart LR
    A["HTTrack ZIP + original URL/status log"] --> C["Compare files, content, URLs and resources"]
    B["CI-generated site ZIP"] --> C
    C --> D["Coverage and differences"]
    D --> E["Close cutover gaps"]
    E --> F["Hosted browser + routing acceptance"]
    F --> G["Production readiness"]
```

**Assessment: 2026-12-17. Migration implementation is in preview acceptance; production cutover is pending.**

Reference: the supplied HTTrack capture of 2026-10-31 (ZIP SHA-256 `1684f988936d4a5a147857c98d723a2855820b11053cd792bf35da181b97d8bd`). The capture's `hts-cache/new.txt` records original URL, HTTP status and local capture filename. A file may be a redirect or error document rather than a successful public page.

Pre-change baseline: [main commit 7cd2974](https://github.com/nuwainfo/website/commit/7cd297448276c93417604a9a5ac8ebcfcac19278), [CI run 48510560559](https://github.com/nuwainfo/website/actions/runs/48510560559), [generated artifact 16386335782](https://github.com/nuwainfo/website/actions/runs/48510560559/artifacts/16386335782). Downloaded artifact SHA-256 matches GitHub: `b68d0ee109f71f283b64dbb58e2b82938fd02d0c46e6b6e30af1ddc37d557bb6`. Counts below describe this exact artifact, not an assumption about a live deployment. The external inspection environment could not access the Cloudflare Pages preview or independently navigate local Chromium; deployed response, visual and interaction acceptance remains pending.

## 2. Baseline page and file coverage

| Group in the original capture | Original HTML files | Present in candidate | Result |
| --- | ---: | ---: | --- |
| Root and language/service entry redirects (`/`, `/zh/`, `/service/`) | 3 | 3 | Captured redirect HTML; verify production HTTP redirects. |
| Traditional Chinese homepage, About and Services (listing + 5 details) | 8 | 8 | Identical HTML after the approved static URL normalization. |
| Traditional Chinese Blog article detail files (101 canonical + 1 variant) | 102 | 102 | All 101 canonical article pages retain full visible text after agreed engagement removal. |
| Traditional Chinese Blog listing/pagination | 22 | 22 | Files present; query URL compatibility pending. |
| Traditional Chinese Blog author / category / tag | 261 | 261 | 33 author, 47 category, 181 tag files; includes three captured tag 404 responses. |
| Legacy `/zh/blog/` | 54 | 54 | Captured 301 redirect documents; verify real redirect behavior. |
| `/zh-hant/14_blog/` | 1 | 1 | File present; validate navigation and forms. |
| Root shop, CAPTCHA and Cloudflare challenge | 37 | 0 | 12 shop, 24 CAPTCHA, 1 challenge; retired from the corporate site. |
| Localized shop and challenge captures | 12 | 12 | 11 shop (8 original 404s, 3 redirects), 1 challenge (original 404); remove these capture artifacts from static output. |
| Static/media HTML artifacts | 10 | 10 | Captured resource/error placeholders; classify and verify real response types. |
| **Total original host HTML files** | **510** | **473** | 37 root dynamic captures excluded. |
| Generated error page | — | 1 | Dedicated `404.html`. |

The candidate contains 1,146 files, including 474 HTML files (473 matching capture paths plus the generated 404 page). Running the current import selection rules against the supplied ZIP independently yields the same 473 HTML and 380 asset records as `.snapshot/manifest.json`. These are file counts, not the number of distinct successful public pages.

### Protected corporate content

The following pages compare byte-for-byte after the exact asset URL normalization in the renderer: `/zh-hant/`, `/zh-hant/about_us/`, `/zh-hant/service/`, and the five service details under `/zh-hant/service/`: `seo/`, `local-seo/`, `email-marketing/`, `social-media-marketing/`, `ppc-management/`.

The reference is the actual captured website, including its original TopTen demonstration phrases. An editorial update to business copy is a separate approved change.

### Blog content

All 385 Traditional Chinese Blog files and 54 legacy language redirect files are present. The capture log identifies 382 successful Traditional Chinese Blog responses and three tag 404 responses. Applying the agreed comment/metric removal to the source, all 101 canonical article pages have identical full visible text to the candidate. The generated Blog HTML is reserialized by the HTML parser; raw HTML equality is therefore not the Blog acceptance criterion.

The 103 editable baseline fingerprints correspond to the two corporate pages and 101 archived articles. The initial homepage and five service detail pages still use captured HTML; their independent editing workflow is a follow-up requirement for a maintainable corporate site.

### Resources

All original-host non-HTML file paths except 58 font binaries appear in the candidate. Among the retained non-HTML files, the only byte difference is the intentional `static/js/FixTemplate.js` compatibility change. The candidate has zero font binaries; CSS references 58 missing local font paths. Resolve licensing and supply the authorized fonts or approved substitutes before claiming visual parity.

## 3. Production gaps and completion criteria

Implementation candidate: [7da787c](https://github.com/nuwainfo/website/commit/7da787c2c3bda974cada91cc92e94ea8194c4d57), [Pages preview](https://ddb8a6e8.website-1w3.pages.dev/), [CI](https://github.com/nuwainfo/website/actions/runs/49963697089). The baseline counts above are retained as the comparison reference, not presented as counts for this new candidate.

| Area | Observed implementation / acceptance |
| --- | --- |
| Commerce | Hosted preview retains all three plan controls, removes account/cart UI, and returns 404 for retired shop routes. External purchase destinations are not configured. |
| Blog URLs | 175 pagination URLs generated from captured mirror annotations; hosted samples distinguish page 1 (How) from page 2 (Trista), preserve a legacy `/zh/blog/tag/SEO/?page=1` request and return the error page for page 9999. Exhaustive hosted route verification remains pending. |
| Search | Hosted query for Trista returns one matching article; local Chrome acceptance exercises article navigation and empty results. |
| Language and subscription | The three-language route generation and static language selector are implemented in the PR; see the [architecture](migration.md) and [content editing guide](content-authoring.md). Hosted three-locale acceptance is pending. The legacy newsletter form becomes an RSS link; owner approval of the subscription change is pending. |
| Fonts | Twelve licensed Roboto 2.137 TTF faces supplied with upstream license and provenance; obsolete shop fonts are unnecessary. Hosted mobile Chrome loads the regular face and measures 390px document width at a 390px viewport. Full visual parity remains pending. |
| Production output | Explicit `--production` build provides canonical, sitemap, robots and RSS configuration. Preview remains isolated; no production DNS change or production deployment. |

### Remaining acceptance criteria


| Priority | Gap observed in the candidate | Completion criterion |
| --- | --- | --- |
| P0 | Commerce retirement: complete route and UI verification across all retained pages. | Remove legacy shop URLs and account/cart/checkout UI in all locales; preserve the pricing sections and their three purchase CTAs as inactive controls with plan identities until approved external shop URLs exist. Verify retired routes return 404. |
| P0 | Legacy URL identity: the capture log maps 176 successful Blog URLs with query parameters to distinct HTML filenames. E.g. `/zh-hant/blog/?page=2` maps to `zh-hant/blog/index4658.html`, which has different articles from page 1. The new generated edge router handles captured pagination and legacy aliases. | Establish a complete reviewed mapping from original request URLs/statuses, including query pages, old locale aliases and trailing slashes; prove correct content/redirect/404 for every mapped route at the production-like edge. |
| P0 | Dynamic forms: search is implemented; confirm the proposed newsletter-to-RSS replacement and verify three-locale navigation. | Provide working backend routing or approved static replacements for language selection, search and newsletter/contact submission. Validate actual results and spam protections; explicitly approve the retirement of any unused form. |
| P0 | Fonts and missing local assets: compare the restored Roboto faces and removal of obsolete dependencies across page families. | Serve authorized required assets with correct MIME types, or remove obsolete dependencies after reviewing their UI. Verify desktop/mobile rendering and actual browser network responses. |
| P0 | Hosting configuration: production mode is implemented; verify final production-like candidate and indexing policy. | Provide production-specific canonical host, RSS URLs, robots/indexing, sitemap and hosting route configuration while preserving isolated preview settings. |
| P0 | Some captured HTML files were HTTP errors or redirects, including three Blog tags, shop/challenge and static/media placeholders. | Serve accurate status codes and redirect targets. Validate that missing resources receive real 404 responses rather than error HTML masquerading as valid content. |
| P0 | Full hosted verification is pending; sampled hosted routes and mobile font loading have passed. | Verify the actual Pages deployment at the exact candidate revision: all mapped page URLs, desktop/mobile layout, navigation, assets, retained forms and public workflows. Complete the [cutover checklist](cutover-checklist.md). |
| P1 | The homepage and five service details are currently capture-backed, while About/Services and legacy Blog articles have editable source. | Establish an approved editable homepage/remaining page workflow that preserves the original visual baseline, then use it for the separate business-copy revision. |
| P1 | New posts appear in the Blog listing and feed; original category/tag archives and homepage remain captured. | Define and test the standard ongoing article discovery/index update behavior before using the site as a long-term publishing system. |

The capture is a finite crawl. Before production cutover, supplement its URL inventory with the current Django URL configuration, sitemap and relevant traffic/access logs, then verify every required route. An HTTP 200 by itself is insufficient: check page identity, response content type, canonical target and redirect chain.

## 4. Build and compatibility evidence

The pre-change baseline's normal push workflow used the exact Nuwa CMS revision pinned in `requirements.txt` (`20ead1213753544f6bca5226fc0bcb478a5cacb4e092be0560b0e9dc9103d2b2`). The Nuwa CMS core tests, Company Notes full validation, Nuwa snapshot build and real Chrome acceptance, editorial build/Chrome acceptance and private release gate all passed. The existing Chrome flow covers publish, revise, withdraw, RSS identity and preservation of the last good site on failed source/render operations.

These baseline checks establish shared-core compatibility at the tested revision. The implementation candidate's own CI is linked above; its final result must be checked before merge. They do not establish exhaustive original-URL coverage, production backend behavior or deployed visual parity. The candidate inspection above used the actual build artifact and the supplied capture; no fresh private-source build was run locally. The [standard test commands](../README.md#first-time-setup) and [cross-repository gate](../README.md#cross-repository-cms-compatibility-gate) are the maintained execution entry points.
