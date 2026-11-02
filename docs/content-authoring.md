# Editing content and publishing — Nuwa website

This document describes the **working** default build, not the abandoned redesign prototype.

> **Source rule:** The original About Us and Services Markdown files are direct exports of the HTTrack HTML, including the Nuwa and TopTen text that was visible online. They are not reconstructions from the CMS database or 2018 Blog. Keep them unchanged during 1:1 migration verification; an intentional Markdown edit overrides the original page on the next build.

## How the site is generated

The original Django CMS site was captured by HTTrack. Those HTML pages (including purchased TopTen classes, navigation, sliders, header and footer) provide the exact starting structure. The build first reconstructs the capture, normalizes CSS/JS/image URLs to root-absolute `/static/...` and `/media/...`, then overlays **only Markdown files that differ from the original recorded fingerprint**.

Consequently:

- An unchanged imported article or corporate page renders as the original captured HTML.
- An edited Markdown article updates the text/body **inside the original page shell** on rebuild.
- A new Markdown article generates a detail page from the captured TopTen article layout and a listing card inside the original Blog listing.
- The commercial shop, login, original search and Django CMS's administrative interface are **not** implemented by this build.

## Change the current About or Services page

Files:

- `content/zh-hant/pages/about.md` → `/zh-hant/about_us/`
- `content/zh-hant/pages/services.md` → `/zh-hant/service/`

These two Markdown files intentionally include the original `<section class="large-padding ...">` markup. The purchased template's nested classes are the layout, not noise. For *copy-only* changes, change text within the existing headings and paragraphs while keeping their HTML scaffolding. The builder reuses the original page's navigation, hero and footer.

For an entirely new layout inside the page, replace the body with normal Markdown. The generator then places it in a TopTen `container > row > col-lg-12` section; **that is an explicit design change**, not 1:1 parity.

## Edit one of the 101 old Blog articles

1. Find the source in `content/zh-hant/blog/archive/`. Filenames are import identifiers; `slug:` in frontmatter determines its original URL.
2. Update the source Markdown/HTML. Most imported bodies contain HTML from the original CMS export; you can use regular Markdown for new sections and retain inline HTML where styling matters.
3. Run `python build.py`. Only the edited article is rendered into its captured TopTen `post-details-content` layout. Original bylines, header, sidebar and footer remain unless changed separately.
4. Check `/zh-hant/blog/<slug>/`, original links, and local images.

Do not rename a legacy `slug` casually: old links and SEO need a redirect plan.

## Publish a new post

For Traditional Chinese create `content/zh-hant/blog/posts/YYYY-MM-DD-your-slug.md` with:

```yaml
---
title: 文章標題
slug: your-slug
date: 2026-11-01
author: 女媧資訊
description: 簡短摘要
categories: [企業 AI]
tags: [MCP, ERPNext]
featured_image: /static/blog-covers/your-cover.webp
featured: false
status: review
---
```

Use normal Markdown below frontmatter. Supported fields are optional except `title` and `slug`; use a lowercase ASCII slug (`[a-z0-9-]`). An image URL must point to an asset included in the private theme source. `draft: true` prevents publication. Change to `status: published` after actual human verification; there is no automatic fact-checking.

Optional translations: create corresponding files under `content/en/blog/posts/` and `content/zh-hans/blog/posts/` using the same `slug`. No automatic translation is performed. The legacy captured site contains its original zh-Hant pages; an edited Markdown file is not automatically translated.

The listing keeps existing captured articles in their original order and inserts new articles above them, with `featured: true` taking priority over other new articles. No fabricated views/likes/comments are added. The old homepage and old blog category/tag archives remain captured HTML — fully dynamic categorization of the *legacy* homepage is future work and should be explicitly reviewed before activation.

## Preview and deployment

```bash
pip install -r requirements.txt
python build.py
python -m unittest discover -s tests -v
python -m http.server 8000 --directory site
```

Open `/zh-hant/`, `/zh-hant/about_us/`, `/zh-hant/service/`, `/zh-hant/blog/`, and the edited post path. Inspect DevTools → Network for failed CSS, JS or image loads. Cloudflare Pages should run the same build and serve the output directory `site`.

Push reviewed changes to `main` → GitHub Actions verifies the build → Cloudflare Pages updates `*.pages.dev`. Production DNS and Django remain untouched until a separate approved cutover.

## Important details

`data/markdown-baseline.json` records the import's baseline content hashes. It is **not** a cache to regenerate after each edit. If a source file's hash is unchanged, the captured page is retained exactly (except for normalized static-asset URLs); once edited, it becomes the Markdown authority for that page.

Never paste keys, contact submissions, commercial order data, customer attachments, or server configurations into Markdown. Keep the repository private because it includes the purchased TopTen theme.

## Blog comments and counters

The static Blog intentionally does not offer comments, public view counts or likes. `build_snapshot.py` strips old comments, forms and counters from every generated Blog page after Markdown content has been applied. Authors, dates, categories, tags, covers and article text remain visible. There is no historical comment import or engagement backend to maintain. Do not restore the retired Django `/comments/add` form.
