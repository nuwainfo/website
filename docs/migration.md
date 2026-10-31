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
