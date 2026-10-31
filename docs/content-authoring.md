# Content editing and publishing workflow

## Two distinct modes (do not confuse them)

### `snapshot` — current production preview

`python build.py` reproduces captured HTTP HTML **exactly as the old site rendered it at crawl time**. It is meant to establish reliable visual parity. Its page content is in the compressed `.snapshot/` source; `content/**/*.md` does **not** rewrite the snapshot automatically. This is intentional: bulk Markdown re-rendering would change markup, margins, typography and CSS selectors and break the 1:1 requirement.

To update an original page during parity review: edit the upstream HTML/theme and regenerate the snapshot source, then build and compare. Avoid new service copy until visual parity has been accepted.

### `editorial` — existing alternative prototype (not for 1:1)

`python build.py --mode editorial` builds the earlier Markdown + Jinja concept. Its content is in `content/{locale}/pages/*.md` and `content/zh-hant/blog/archive/*.md`; `build_editorial.py` handles article processing and templates. This output has *different* structure and text and must not replace the preview unless specifically approved.

## Planned Markdown transition after parity acceptance

The intended end state is a version-controlled Markdown CMS with the original TopTen **DOM structure** preserved:

1. Choose a single page type (e.g. blog detail) and extract its original header, footer, article and sidebar into Jinja template partials without changing their HTML or class names.
2. Extract captured body text/HTML into Markdown with frontmatter (`title`, `date`, `slug`, `category`, `tags`, `featured_image`, `featured`, `status`). Preserve inline HTML where needed for exact rendering.
3. Render the new page and compare it against the snapshot at desktop/mobile widths.
4. After sign-off, enable that page type in the actual build; then repeat for listing and homepage pages.
5. Create new posts in Markdown, commit/push, let GitHub Actions/Cloudflare Pages rebuild them. No CMS server required.

Suggested frontmatter for *future* Blog posts:

```yaml
---
title: 實際文章標題
date: 2026-11-01
slug: article-slug
category: Field Notes
tags: [MCP, Grok Bot]
featured_image: /static/blog-covers/my-cover.webp
featured: false
status: review
---
```

Cover files live in the private repository's static media tree. `review` means visible draft only after the reviewer approves that behavior; `draft: true` should be excluded. This metadata-driven workflow requires connecting the original TopTen listing/card templates to the article catalogue; **do not assume it is already active in `snapshot` mode**.

## Publishing standard

Before publishing: verify facts, image usage rights, proper links, dates, translations, attribution, and sensitive data. AI assistance for polishing/translation is allowed but should not misrepresent first-hand experience. Blog posts may link to Company Notes, MailTrigger and FFL as relevant.
