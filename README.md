# 女媧資訊官網｜網站原始碼

Nuwa Information corporate website: a **static-site build hosted by Cloudflare Pages**. Repository is private because it includes a licensed TopTen (ThemeForest) design and Nuwa-owned assets.

## Start here

- Current release mode: **`snapshot`**, preserving the original Django CMS website as captured on 2026-10-31 by HTTrack. No copy, imagery, menu or design changes are intentional.
- Preview: Cloudflare Pages `*.pages.dev`. The production `www.nuwainfo.com` DNS and original Django site are **not modified** by this repository.
- Online shop, login, checkout, and server forms are **not migrated**. They require a separate backend or reverse proxy when production moves.
- **`build.py` is the build entry point**. GitHub Actions validates it; Cloudflare Pages runs the same command.

## Local development

Python 3.12+ recommended.

```bash
python -m pip install -r requirements.txt
python build.py
python -m http.server 8000 --directory site
```

Open `http://localhost:8000/zh-hant/`. The default `/` follows the original site's locale redirect. Preview mode remains `noindex` even on Cloudflare Pages. To compare the former prototype, run `python build.py --mode editorial` (this is **not** the accepted legacy design; do not deploy it by default).

### Directory map

| Path | Responsibility |
| --- | --- |
| `build.py` | Stable build command / mode selector |
| `build_snapshot.py` | **Current** build: reconstructs the mirrored HTML and static assets |
| `.snapshot/*.part` | Private, compressed original HTTrack HTML/assets, split for Git storage |
| `.assets/*.part` | Licensed TopTen/Nuwa shared asset package from prior import |
| `static/` | Decompressed local assets (generated; not committed) |
| `site/` | Output directory deployed by Cloudflare Pages (generated) |
| `build_editorial.py`, `templates/`, `content/` | Alternate Markdown/Jinja prototype **not used in snapshot builds** |
| `.github/workflows/build.yml` | Repository checks and downloadable build artifact |
| `docs/` | Editorial workflow, snapshot provenance, migration decisions, launch checklist |

## Editing guide

**While visual 1:1 acceptance is underway, do not edit the captured HTML just to change copy.** The current site is the baseline. Once the current version is approved, introduce explicit content overrides or promote selected routes to Markdown/Jinja templates. See [Content authoring and staged conversion](docs/content-authoring.md).

For changes to a front-end asset or snapshot, update the licensed source and re-import the original snapshot with `python tools/import_httrack.py /path/to/HTTrack.zip` (see [Source import](docs/source-import.md)). Review the resulting diff. Do not manually edit compressed `.part` files.

The former Markdown/Jinja prototype may be worked on separately using `python build.py --mode editorial`; the default build must remain `snapshot` until the migration plan is explicitly approved.

## Continuous deployment

1. Commit to the private GitHub repository `nuwainfo/website` on a feature branch.
2. GitHub Actions runs `pip install -r requirements.txt && python build.py` and validates critical URLs and the preview noindex policy.
3. Open a PR and review visual differences. Merge to `main` only after validation.
4. Cloudflare Pages builds `main` with `pip install -r requirements.txt && python build.py`, output directory `site`.
5. View the independent `*.pages.dev` URL. **Do not bind the production domain before sign-off**.

## Next engineering work

- Compare desktop/mobile homepage, service pages, blog listings and long-form article pages to the original site.
- Validate missing/third-party image assets, font licensing and dynamic form behavior.
- Map historical URLs and plan old `/shop` routing before DNS cutover.
- Choose page types and the markdown-to-original-layout renderer incrementally (no bulk visual rewrite).

See [Migration log](docs/migration.md) and [Cutover checklist](docs/cutover-checklist.md).

## Security and licensing

Never commit database dumps with personal data, `.env`, credentials, billing records, contact submissions, or CAPTCHA tokens. The ZIP was treated as untrusted input and dynamic user/shop routes are excluded from the snapshot. This is a private repository and licensed assets may not be redistributed as an open-source template. Keep a safe backup of Django CMS before removal.
