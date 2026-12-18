# Nuwa Information — corporate website

Private source for the [Nuwa Information](https://www.nuwainfo.com/) corporate website. This project preserves the existing site's public content, TopTen theme and URL identity in a maintainable static publishing system. The shared [Nuwa CMS](https://github.com/nuwainfo/nuwa-cms) library manages Markdown article parsing, validation, feeds and staged builds; this repository owns the corporate site's content, renderer and hosting integration.

**Start here:** [Migration architecture](docs/migration.md) introduces the project and its components. [Migration coverage and production readiness](docs/content-audit.md) is the current status source, including the comparison against the original website and outstanding gaps. The [preview](https://website-1w3.pages.dev/) is the isolated review deployment; the formal production switch follows the cutover procedure.

## Documentation

| Topic | Authoritative guide |
| --- | --- |
| Project purpose, architecture and compatibility rules | [Migration architecture](docs/migration.md) |
| Current page and resource coverage, differences and blockers | [Migration coverage](docs/content-audit.md) |
| Content source locations, editing and publication | [Content authoring](docs/content-authoring.md) |
| Scenario-based tests and shared code rules | [Testing](TESTING.md) |
| Original HTTrack capture maintenance | [Source import](docs/source-import.md) |
| Production readiness, deployment and rollback | [Cutover procedure](docs/cutover-checklist.md) |

The licensed theme and capture archives are private source material. Keep this repository private.

## First-time setup

Use Python 3.12+, Git with SHA-256 support Node.js 22+ and Chrome for browser acceptance.

```bash
python -m pip install -r requirements.txt -r REQUIREMENTS_TEST.txt
python build.py
python -m tests.AcceptanceSuites
python -m http.server --directory site 8000
```

Open `http://localhost:8000/zh-hant/` through the local HTTP server. Assets use site-root paths and require HTTP serving. The generated `site/` directory is the deployment output.

For Cloudflare Pages, the build command is `pip install -r requirements.txt && python build.py`, output directory `site`, and production branch `main` for the Pages preview project. GitHub Actions checks the same snapshot build on pushes and PRs without storing a duplicate website archive. Cloudflare Pages owns deployment versions and rollback. See the [cutover procedure](docs/cutover-checklist.md) for independently verified deployment identity and optional offline release backups. The separate editorial renderer has its own acceptance suite:

```bash
python -m tests.AcceptanceSuites --editorial
```

Capture import and re-seeding checks are available on demand with
`python -m tests.AcceptanceSuites --maintenance`.

For the approved production candidate, use `python build.py --production`; the default build remains preview-safe. See the cutover procedure before deploying production output.

The maintained content procedure and production acceptance requirements are linked above.

## Shared publishing library

The exact reviewed Nuwa CMS revision is pinned in `requirements.txt`. Company Notes and the Nuwa corporate website use the same library with independent site renderers and editorial policies. The real-browser article flow uses a small synthetic catalog and the production renderer. It can also be run directly with `python -m unittest tests.CoreFlowTest -v` after installing the test dependencies. It uses an isolated temporary website copy, including isolated synthetic fixtures.

## Cross-repository CMS compatibility gate

The private `Validate Nuwa preview` workflow resolves one immutable CMS SHA and runs the core suite, Company Notes full validation, Nuwa snapshot and Nuwa editorial suites together. Normal pushes/PRs use the committed dependency pin. The daily schedule and manual dispatch test public CMS main (or an explicitly reviewed candidate SHA). Candidate runs leave both consumer pins unchanged, forward no credentials, upload no candidate artifact and deploy no public website. Run only reviewed CMS revisions against this private repository.

To release a CMS change, run the gate for the candidate, inspect all four results, then update both consumer pins in reviewed PRs and merge after their checks pass.

The private workflow exposes a single `Private CMS release gate` check. It fails unless revision resolution, core, Company Notes, snapshot and editorial jobs all succeed. The snapshot job records the tested commit, tree and SHA-256 digest of the ordered site file manifest in its log. A pull request run can validate GitHub's merge commit rather than the branch head; confirm the source tree matches the reviewed deployment. The digest describes the CI output, not a downloaded Pages deployment. No routine run uploads the generated site to GitHub Artifact storage. The acceptance runner verifies that every `*Test.py` module belongs to exactly one suite. Build the snapshot site first for the snapshot suite; the editorial suite builds its own site before browser tests. The repository administrator configures the check as required in branch rules.
