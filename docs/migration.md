# Static migration record (historical)

## 2026-10-31: Capture-based baseline

Original intention is an **exact visual and textual match to the existing Nuwa Django CMS site** before any AI-services rebranding. The earlier prototype incorrectly replaced the SEO home content and deviated from the original layout. That prototype is retained in `build_editorial.py` but no longer used by the default build.

Source priority:
1. `HTTrack.zip` — actual browser-visible HTML and assets captured on 2026-10-31.
2. `Nuwa.zip` — Django CMS theme overrides, static assets, and separate historical blog JSON export.
3. ThemeForest TopTen original — licensed baseline for any missing front-end asset.

The HTTrack snapshot provides 473 copied HTML documents (excluding dynamic shop/CAPTCHA routes) and 380 assets (excluding font binaries and dynamic external scripts); the build also reuses existing private `.assets/` asset bundle. It is an **HTTP capture, not a lossless backup of Django CMS server state**. User sessions, live search, authentication, form POST, payment and administrative editing cannot be restored from it.

Original content is intentionally not edited. Main home: `/zh-hant/`; legacy blog listing `/zh-hant/blog/`; localized paths are captured only where the old site served them. Do not invent translations to meet an arbitrary three-language parity goal.

## Acceptance standard

Visual and behavioral comparison must cover the same viewport size, font loading, image placement, menu interactions, slider timing, article styles, and internal links. Capturing page HTML is not proof of full browser-visual parity; preview needs human review.

## Prior prototype

`build_editorial.py`, `content/`, `templates/` contain the previous AI-services proposal and Markdown archive. It is NOT the 1:1 baseline. Reuse that code later as a reference only after approving original pages.

## 2026-10-31: Static asset repair and Markdown integration

After the first Cloudflare preview, the captured homepage appeared unstyled (default blue links and visible TopTen logo). The capture used relative `../static/...` resource paths. The default snapshot build now rewrites captured CSS/JS/media references to root-absolute URLs and checks that all five primary TopTen stylesheets exist in the output. This addresses a major class of path-resolution failures; the actual Cloudflare Pages response headers and browser Network tab still need checking on the deployed preview.

The default build also now uses `markdown_overlay.py`:

- Original `about_us` and `service` page sections have been imported to Markdown **with the original HTML section markup intact**.
- All 99 previously imported archival Markdown posts plus 2 separately captured internship articles are wired to their original `/zh-hant/blog/<slug>/` page layouts.
- Unchanged imported sources retain the exact original HTML content, while edited Markdown content is rendered within the purchased theme shell. Fingerprints are stored in `data/markdown-baseline.json`.
- New posts in `content/<locale>/blog/posts/*.md` build to new pages and appear in the original Blog listing; additional locales remain optional.
- The previous AI-services redesign remains separate (`build.py --mode editorial`) and is not the preview default.

No change has been made to the production DNS or original Django CMS. Image, font, and dynamic-function verification remains required before approval.

## 2026-10-31: Fix CSS disappearing after page load

The original Django-CMS `static/js/FixTemplate.js` contains a `#2982` workaround that scans every `<link>` and `<script>` on DOM-ready and rewrites local URLs by prefixing `CMS_STATIC`. In the HTTrack snapshot, `CMS_STATIC` points to a pseudo-file like `/static/index.html`; this produces invalid stylesheet paths. Cloudflare Pages may serve an HTML fallback for these requests, triggering the workaround's success callback and replacing **valid** stylesheet URLs after they were already loaded. This explains the observed flash of correct styling followed by completely unstyled markup.

The build now modifies **only the output copy** of `FixTemplate.js`: it retains its legacy CMS placeholder markup fixes, while removing the unsafe `#2982` CSS/JS URL rewriting handler. The licensed source archive remains unchanged. A regression test verifies that the resulting script cannot mutate stylesheet URLs after load and that the homepage references real local CSS files. The production Django site and DNS are not touched.

## 2026-11-02: Restore HTTrack as the only published-copy source

As explicitly requested, the current public website captured via HTTrack is the exclusive baseline. The previously reconstructed 2018 About/Services text was replaced with full raw content sections extracted from the captured About Us and Services HTML. Those Markdown sources are fingerprinted to preserve the original HTML until consciously edited. Regression tests compare complete generated About/Services HTML with the captured pages; content auditing now treats original TopTen demo text as part of the snapshot, not as missing migration data. CSS/JS compatibility fixes and previously approved Blog engagement removal remain; DNS remains unchanged.
