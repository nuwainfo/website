# Public content source audit — 2026-10-31

This document distinguishes **replicating the captured HTML** from **recovering real Nuwa company content**. It is intended for site maintainers, not visitors. It does not authorize switching the production domain.

## Verified input sources

- `HTTrack.zip`, captured `www.nuwainfo.com/zh-hant/`: rendered HTML, images, CSS, JavaScript and some Blog routes. The capture can contain the purchased template's original demonstration copy.
- `Nuwa.zip`, `templates/`: Django CMS Jinja templates with `{% placeholder %}` slots. The slots alone are not published copy.
- `Nuwa.zip`, `WebsiteProject/fixtures/initial_data.json`: full historical Django fixture. **Do not commit it**: it also includes user, session, operational and non-public records. A local inspection of `cms.page` / `cms.placeholder` / `cms.cmsplugin` / `djangocms_text_ckeditor.text` confirms that the **published** About Us (`cms.page` 30) and Services (`cms.page` 18) text still contain TopTen samples; they are not missing because the importer chose a draft.
- `/zh-hant/blog/關於-Nuwa/`, published 2018-05-02: actual Nuwa company introduction. Source supports historical IT services for startups and SMBs, company domains, email, websites, basic customer/staff record management and customized assistance. Does **not** substantiate current prices or availability.

## Page-by-page audit

| Captured route | 2026-10-31 source status | Action in preview | Remaining work |
| --- | --- | --- | --- |
| `/zh-hant/` | SEO homepage from published Django CMS; contains generic marketing and old pricing | Preserve unchanged during 1:1 review | Update after company approves current services and prices |
| `/zh-hant/about_us/` | Both HTTrack and CMS published page contain TopTen example *Short Story About Our Company*, *To be continue*, *We Work for Your Profit* | **Replace with the sourced 2018 Nuwa history** via `content/zh-hant/pages/about.md`, mark `historical-review`; update page H1, breadcrumbs and title | Confirm and rewrite for current business; do not pass off 2018 copy as 2026 facts |
| `/zh-hant/service/` | Both captured and CMS published pages contain *FULL SERVICES OF OUR DIGITAL AGENCY*, *Our Product Based Services*, etc. | **Replace with the sourced 2018 service overview** via `content/zh-hant/pages/services.md`, mark `historical-review` | Replace with confirmed AI implementation / MCP offering only after review |
| `/zh-hant/service/seo/` | Historical SEO template, not evidence of today's offering | Retain captured route, **flag as legacy demo** | Decide retire/redirect or supply real copy |
| `/zh-hant/service/local-seo/` | Historical template, includes *Quality Skills* | Retain, flag | Decide retire/redirect or supply real copy |
| `/zh-hant/service/email-marketing/` | Historical marketing template, includes *The Best Email Marketing Strategy* | Retain, flag | Decide retire/redirect or supply real copy |
| `/zh-hant/service/social-media-marketing/` | Historical marketing template, page title includes *TopTen* | Retain, flag | Decide retire/redirect or supply real copy |
| `/zh-hant/service/ppc-management/` | Historical marketing template, page title includes *TopTen* | Retain, flag | Decide retire/redirect or supply real copy |
| `/zh-hant/blog/` and 101 imported article Markdown files | Real archive content and original slugs; template shells and some captured category/tag pages | Preserve prose, images and links; old comments/likes/views disabled | Review copyright, broken links, category/tag indexes, SEO and archival relevance |
| Header, off-canvas navigation, footer and modal widgets | Still include global TopTen demo fragments (e.g. `Cool HTML Template`, `info@topten.com`) | **Not yet fully sanitized** to avoid unreviewed structural changes during visual parity phase | Replace any visible dummy branding/contacts in a dedicated theme-chrome pass |
| Login, checkout, CAPTCHA, search, contact submission | Cannot be restored from a rendered HTML capture | Excluded/disabled or linked back to old backend for preview | Handle separately and audit forms before DNS cutover |

## Important limitations

1. **This is not a lossless restoration of historical CMS data.** The 2018 About article is a documented company source, not the former `/about_us/` CMS page text. The content now shown on `/about_us/` is an explicitly dated reconstruction, not a claim that the original CMS had this exact copy.
2. `status: historical-review` is editorial metadata, not permission to publish to the live corporate domain.
3. Only the two reconstructed pages have enforced content checks. Other routes are intentionally WARNs because they need business decisions. `python tools/audit_content.py` prints the outstanding flags.
4. A GitHub Actions success means the build works, **not** that the site is ready for production DNS switch. Visual and link audits, page copy review, asset checks and former dynamic features remain gating items.

## Maintenance

Edit `content/zh-hant/pages/about.md` or `services.md`, commit, and push. `markdown_overlay.py` renders the edited HTML/Markdown inside the existing TopTen shell; the YAML `title` controls the browser `<title>`, main banner and breadcrumb. Article content continues to live under `content/zh-hant/blog/`.

Never add the original Django fixture to Git, and never rewrite historical content as current claims without verification.
