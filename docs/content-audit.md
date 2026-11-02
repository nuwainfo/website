# HTTrack baseline: authoritative content

This site migration reproduces the online HTML captured from `www.nuwainfo.com` by HTTrack. **Do not replace that content with CMS history, old blog summaries, new marketing plans or generic template text from elsewhere.**

The source About Us page contains *Short Story About Our Company*, *To be continue*, *We Work for Your Profit*, **and** Nuwa's original *Our Vision* / mission text. All of this exists in the source. Similarly, Services contains *FULL SERVICES OF OUR DIGITAL AGENCY* and the original SEO-related offers. These sections are retained because the requirement is a faithful source snapshot, not an editorial review.

## Protected content routes

| Route | Origin | Expected |
| --- | --- | --- |
| `/zh-hant/` | HTTrack homepage | Original SEO homepage |
| `/zh-hant/about_us/` | HTTrack About Us | All captured company and template sections |
| `/zh-hant/service/` | HTTrack Services | All captured service content |
| `/zh-hant/service/seo/` | HTTrack | Original captured article |
| `/zh-hant/service/local-seo/` | HTTrack | Original captured article |
| `/zh-hant/service/email-marketing/` | HTTrack | Original captured article |
| `/zh-hant/service/social-media-marketing/` | HTTrack | Original captured article |
| `/zh-hant/service/ppc-management/` | HTTrack | Original captured article |
| Blog and all other captured pages | HTTrack | Original content (except agreed engagement-widget removal) |

Both About/Services Markdown sources contain the complete raw HTML sections from HTTrack. Their `data/markdown-baseline.json` SHA256 fingerprints match these sources, so the default build does not rewrite the generated original HTML. Once the business owner deliberately edits the Markdown files, those pages may be changed by the Markdown overlay.

## Technical exceptions

- Asset paths are normalized to working `/static/` and `/media/` paths for Cloudflare Pages.
- The obsolete Django CMS asset-rewrite JavaScript handler is disabled in generated output to prevent CSS disappearing after first paint.
- Old Blog comments, likes and public counters are omitted as explicitly requested previously. Article text, titles, authors, dates, tags and covers remain.
- Dynamic login, CAPTCHA, search, forms and checkout are not reimplemented. The existing Django/shop infrastructure is unaffected.
- This preview remains `noindex`; production DNS is not changed.

`python -m unittest discover -s tests -v` compares unchanged About/Services built HTML directly against the corresponding snapshot archive after asset normalization. `python tools/audit_content.py` checks their captured passages are present. These tests deliberately **do not flag TopTen demo text as a migration error**; the decision to replace old website content belongs to a future rebranding project.
