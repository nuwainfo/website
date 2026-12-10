# Nuwa Information — corporate website

Private source for the [Nuwa Information](https://www.nuwainfo.com/) website. This repository generates a **static site** using Python, Markdown and the licensed TopTen HTML/CSS/JS theme. It does **not** require Django CMS or a database to build and publish content.

**Deployment status:** the preview is built at [website-1w3.pages.dev](https://website-1w3.pages.dev/). The production `www.nuwainfo.com` and its Django/shop backends remain unchanged. Preview pages have `noindex` headers and should not be treated as a finished production cutover.

## Original-site content policy

**The HTTrack capture is the sole authority for the current public website's copy.** The default build must reproduce the online website's text, layout and images as captured, without using the earlier proposed AI service copy, the 2018 Blog recap, or the alternate 2025 CMS database versions. The source About Us genuinely contains **both** Nuwa's *Our Vision* and TopTen example headings; keep both until a separate editorial revision is approved.

`content/zh-hant/pages/about.md` and `services.md` are now seeded directly from the exact HTTrack HTML sections. They start with baseline fingerprints that prevent changing the generated page until someone deliberately edits its Markdown. CI checks that unedited About/Services HTML matches the snapshot after necessary static-asset URL normalization.

Hosting-specific fixes to CSS/JS and the previously agreed removal of unused Blog comments/likes/views remain in effect. Shop, login and other dynamic functions are not migrated. See [source audit](docs/content-audit.md) for details.

## First-time setup

Requires Python 3.12+:

```bash
python -m pip install -r requirements.txt
python build.py
python -m tests.AcceptanceSuites
python -m http.server --directory site 8000
```

Open `http://localhost:8000/zh-hant/`. Use a local HTTP server, **not** `file://`: the captured TopTen CSS/JS and assets are served from absolute `/static/...` and `/media/...` URLs.

For Cloudflare Pages: **Build command** `pip install -r requirements.txt && python build.py`, **output directory** `site`, production branch `main`. GitHub Actions checks the same build and source files on push. The Cloudflare preview remains isolated from the old live domain.

## Where content lives

| Source | Published route | How it works |
| --- | --- | --- |
| `content/zh-hant/pages/about.md` | `/zh-hant/about_us/` | Editable original About sections; TopTen header/footer untouched |
| `content/zh-hant/pages/services.md` | `/zh-hant/service/` | Editable original Services sections; TopTen layout preserved |
| `content/zh-hant/blog/archive/*.md` | `/zh-hant/blog/<original-slug>/` | 101 imported legacy posts, with original URL, author, date and content |
| `content/zh-hant/blog/posts/*.md` | `/zh-hant/blog/<slug>/` | New Markdown posts published and added to the captured Blog listing |
| `content/en/blog/posts/*.md` | `/en/blog/<slug>/` | Optional new English-language posts |
| `content/zh-hans/blog/posts/*.md` | `/zh-hans/blog/<slug>/` | Optional new Simplified Chinese posts |
| `site/` | Build output | Generated, never edited or committed |

### Editing existing pages

1. Edit the relevant `.md` in `content/zh-hant/pages/` or `content/zh-hant/blog/archive/`.
2. Run `python build.py`. The generator updates the content area **inside the existing captured TopTen page shell**; site-wide navigation, CSS and footer are left alone.
3. Preview the exact page, commit, and push to `main`. GitHub Actions validates and Cloudflare Pages rebuilds the preview.

For **1:1 migration parity**, existing content files are fingerprinted in `data/markdown-baseline.json`. As long as a file is unchanged, the original captured HTML is left intact. The first time it is edited, its Markdown content is rendered into the preserved page structure. This prevents inadvertent changes to old marketing text during migration. Do **not** update the baseline merely to hide changes.

The imported About/Services `.md` files intentionally contain **raw HTML sections inside Markdown**: this preserves the original purchased theme's precise Bootstrap/TopTen layout. Edit text within the tags to retain the layout. Alternatively, replace the body with ordinary Markdown (`#`, `##`, paragraphs, links); this uses a single standard TopTen content section and naturally changes the *inside-page* layout. The header/footer remain the same.

### Publishing a new Blog post

Create `content/zh-hant/blog/posts/2026-11-01-my-article.md`:

```markdown
---
title: 新文章標題
slug: my-article
date: 2026-11-01
author: 女媧資訊
description: 文章摘要
categories: [技術實作]
tags: [MCP, AI]
featured_image: /static/blog-covers/your-cover.webp
featured: false
status: review
---

## 文章內文

這裡使用一般 Markdown。可用 **粗體**、連結和表格。
```

Place the image in the `static/` source asset pack / import procedure, and confirm it exists in the generated `site/static/`. Posts with `draft: true` are not included. New articles use the original Blog article/card CSS classes; they do **not** inherit fabricated old view counts, author details or likes. `featured: true` places a new post ahead of ordinary new articles in the Blog listing; the historical homepage remains unchanged until a separate, reviewed homepage editorial conversion.

See [Content authoring](docs/content-authoring.md) for review steps and limitations.

## Architecture

```text
HTTrack snapshot + licensed TopTen assets (private archives)
      |                         Markdown sources
      |                               |
      +------ build.py -> build_snapshot.py -> markdown_overlay.py
                                      |
                                     site/
                                      |
                           Cloudflare Pages preview
```

- `build.py`: standard build entry point (`snapshot` is the default).
- `build_snapshot.py`: decompresses the legacy HTML/assets; fixes asset URLs to absolute local paths; asserts required stylesheets exist.
- `markdown_overlay.py`: replaces edited Markdown content *inside* captured page shells; creates new Blog post pages and listing cards.
- `data/markdown-baseline.json`: original editor-source fingerprints for snapshot parity.
- `.snapshot/*.part`: private compressed HTTrack HTML/assets; do not hand-edit.
- `.assets/*.part`: private licensed TopTen/Nuwa source assets; fonts may be excluded because of license restrictions.
- `tools/seed_markdown.py`: intentional re-import of captured About/Services sections from the original verified HTML pack, not the generated site. It overwrites those two Markdown files and updates their fingerprints while retaining existing archive article fingerprints. Review the diff before committing; do not run against edited pages casually.
- `tools/import_httrack.py`: stages a complete new capture before replacing the source packs. A failed import retains the previous capture. Review new packs and manifest before committing.
- `build_editorial.py`/`templates/`: an earlier **unapproved alternative** prototype, not the deployment build.
- `.github/workflows/build.yml`: automated verification.

## CSS and JavaScript compatibility

The preview build also emits a top-level `404.html` so Cloudflare Pages returns a real 404 for missing files instead of SPA HTML fallback.\n\nThe original Django CMS used `static/js/FixTemplate.js` to fix placeholder markup and to rewrite local CSS/JS paths at runtime. In static hosting, the URL rewrite can remove the working stylesheets **after page load** (the screen briefly looks correct, then turns into unstyled links).

`python build.py` automatically disables that obsolete URL-rewrite handler **in the output copy only**, preserving the older placeholder DOM helpers and the private licensed source archive. Tests verify that the generated homepage's CSS links exist and that the unsafe handler is absent. Do not re-enable the `#2982` runtime URL-rewriting block. For further investigation, see [migration notes](docs/migration.md).

## Blog interaction policy

The Blog is a simple, static publication: article body, cover, author, date, category and tags. Historical HTML has its old **comments, comment forms, public view counters and like counts** removed during every build, including Blog archive/listing pages and new Markdown posts. The website does not provide or require a comments/likes/views backend. This avoids dead links to the former Django `/comments/add` endpoint and prevents obsolete engagement statistics from being shown as current data.

Do not add Blog engagement UI back without an explicit product requirement. Existing static page markup and the licensed TopTen CSS/JS remain otherwise unchanged.

## Operational limits

- The `snapshot` is a **captured HTML website**, not an interactive CMS. Login, shopping cart, checkout, forms, CAPTCHA and backend search still need a server or explicit separate service. They are **not** migrated by static hosting.
- Historical HTML routes and old images are preserved where captured; the original Django database and commerce backend are not migrated.
- Preview is `noindex`; **do not switch DNS** before validating mobile/desktop visual parity, legacy URLs, assets, external links, HTTPS and shopping routing.
- Preserve the license: this repository must remain **private**. Do not publish the purchased theme's source as an open-source project.

## Editorial provenance and content verification

The first source import intentionally captured the old Django/TopTen DOM. **That does not mean the captured text is company-authored content.** In particular, the original CMS published About Us and Services pages include paid-template demonstration prose. The generated `about.md` and `services.md` now use company-authored 2018 historical material, explicitly marked `status: historical-review`. They are **not** a statement of current services.

Run `python tools/audit_content.py` after `python build.py` to review remaining non-migrated pages. The audit fails for regressions to the repaired About and Services pages, and warns for the homepage and five legacy service detail pages. The preview is not approved for production domain cutover until those warnings have received editorial decisions.

See [Content source audit](docs/content-audit.md) for evidence, route-by-route status, and outstanding review.

## Documentation

- [Content editing workflow](docs/content-authoring.md)
- [Migration history and current limitations](docs/migration.md)
- [HTTrack source import](docs/source-import.md)
- [Production cutover checklist](docs/cutover-checklist.md)

## Shared publishing library

[Nuwa CMS](https://github.com/nuwainfo/nuwa-cms) provides Markdown/frontmatter parsing,
article discovery, draft filtering, article identity and output-directory management.
The reviewed revision is pinned in `requirements.txt`. The snapshot and editorial
renderers use that installed library while retaining the private TopTen assets,
legacy article URLs and the preview's noindex policy. No production cutover or new
indexing behavior is implied by this dependency.

Run `pip install -r REQUIREMENTS_TEST.txt` and `python -m unittest tests.CoreFlowTest -v`
for the real-browser publish, revise and withdraw flow. It uses a temporary copy
of the website and cannot publish fixture content to the deployed preview.

## Preview RSS

Fresh published Markdown articles appear in localized `feed.xml` files. Review and
draft articles are excluded, and archived legacy articles remain outside the feed.
Feed discovery appears in blog listing and fresh article heads; the preview feed
URLs target the stable Pages preview domain, not the current Django production site.
The preview remains noindex and does not publish a search sitemap.

## Cross-repository CMS compatibility gate

The private `Validate Nuwa preview` workflow resolves one immutable CMS SHA and
runs the core suite, Company Notes full validation, Nuwa snapshot and Nuwa
editorial suites together. Normal pushes/PRs use the committed dependency pin.
The daily schedule and manual dispatch test public CMS main (or an explicitly
reviewed candidate SHA). No credentials are forwarded, no candidate artifact is
uploaded and no public website is deployed by the compatibility run. Only run
reviewed CMS revisions against this private repository. To release, run the gate
for the candidate, inspect all four results, then update both consumer pins in
reviewed PRs and merge after their checks pass. Candidate tests do not change pins.

The private workflow exposes a single `Private CMS release gate` check. It fails
unless revision resolution, core, Company Notes, snapshot and editorial jobs all
succeed. The two local acceptance commands (`python -m tests.AcceptanceSuites`
and `python -m tests.AcceptanceSuites --editorial`) verify all `*Test.py` modules
are assigned to exactly one build mode; build the snapshot site first for the
snapshot command. The editorial suite builds its own site before browser tests.
The repository administrator must explicitly require the check in branch rules.
