# Content editing and publishing

## 1. Purpose and workflow

The website's editorial sources let the company update its information and publish articles while retaining the TopTen theme and existing URLs. Markdown is the text format used for editable content; frontmatter is the YAML metadata block at the beginning of a Markdown file. Nuwa CMS validates article metadata and controls publication. The [migration architecture](migration.md) explains the source and renderer responsibilities.

```mermaid
flowchart LR
    A["Approved copy and assets"] --> B["Edit Markdown source"]
    B --> C["Build and preview"]
    C --> D["Review content and acceptance"]
    D --> E["Merge reviewed PR"]
    E --> F["Deploy and verify"]
```

Follow the [README setup and validation commands](../README.md#first-time-setup) for each change. For the initial production switch, follow the [cutover procedure](cutover-checklist.md).

## 2. Source locations

| Source | Published route |
| --- | --- |
| `content/zh-hant/pages/about.md` | `/zh-hant/about_us/` |
| `content/zh-hant/pages/services.md` | `/zh-hant/service/` |
| `content/zh-hant/blog/archive/*.md` | `/zh-hant/blog/<original-slug>/` |
| `content/zh-hant/blog/posts/*.md` | `/zh-hant/blog/<slug>/` |
| `content/en/blog/posts/*.md` | `/en/blog/<slug>/` |
| `content/zh-hans/blog/posts/*.md` | `/zh-hans/blog/<slug>/` |

The current editable-page scope and remaining homepage, service detail and index work are maintained in the [coverage audit](content-audit.md).

The baseline fingerprints in `data/markdown-baseline.json` identify the original imported sources. An unchanged source retains the captured page; an intentional edit activates its Markdown overlay on the next build. Ordinary editing leaves the baseline fingerprints intact. Baseline re-import follows the [capture maintenance procedure](source-import.md).

## 3. Edit existing pages and articles

1. Open the source file for the intended page or article.
2. For About and Services, edit the copy within the existing raw HTML sections to preserve the original TopTen grid and styling. A full section-layout change is an explicit design decision. For a legacy article, preserve the slug and edit the article text/body; the captured page supplies the surrounding theme and original metadata.
3. Build the site and compare the changed page to its reference. Verify text, images, links, header, footer and mobile layout.
4. Submit a reviewed PR and verify the deployed page after merge.

## 4. Publish a new article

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
draft: true
---

## 文章內文

這裡使用一般 Markdown。可用 **粗體**、連結和表格。
```

The [Nuwa CMS article contract](https://github.com/nuwainfo/nuwa-cms/blob/main/README.md#integration) defines shared required fields, publication states and validation. Choose a unique lowercase ASCII slug for new articles. The filename can include the date; the slug determines the permanent route. Preserve slug and publication date when revising a published article.

Store the cover in the maintained static asset source and verify that its URL exists in the generated output. Use normal Markdown for the body. The renderer uses the TopTen article and card layouts, and featured articles precede ordinary new articles in the Traditional Chinese listing.

| Publication intent | Metadata | Generated behavior |
| --- | --- | --- |
| Private working draft | `status: review`, `draft: true` | Excluded from generated site and feed |
| Visible review | `status: review`, `draft: false` | Visible article, excluded from RSS |
| Approved public article | `status: published`, `draft: false` | Visible article, included in localized RSS |

The owner approves content before public release. The current preview deployment is globally noindex; production indexing behavior is part of the cutover configuration.

Optional localized articles are maintained separately in their respective locale directories. The same slug identifies translations. The current snapshot renderer generates localized new detail pages and feeds; its new listing cards are inserted into the Traditional Chinese listing. Consult the [coverage audit](content-audit.md) for remaining index and locale work.

## 5. Review and release

Use the private repository for content and licensed resources. Public material contains only approved copy and assets; keep credentials, customer submissions and private commercial data in their authorized systems.

The standard validation includes the actual build, article publication/revision/withdrawal in a browser, and the cross-repository CMS compatibility gate. Inspect the affected pages and feed after deployment. Withdraw an article by setting `draft: true`, rebuilding and verifying the old route returns 404 and disappears from the listing and feed.

The [migration architecture](migration.md#4-enduring-compatibility-rules) defines the site-wide Blog interaction and asset compatibility policies.
