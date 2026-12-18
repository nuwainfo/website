# Website acceptance

The corporate site follows the [shared CODE_PRINCIPLES.md](https://github.com/company-notes/agent-address/blob/main/CODE_PRINCIPLES.md) and [testing principles](https://github.com/company-notes/agent-address/blob/main/docs/TestingPrinciples.md). The [README](README.md#first-time-setup) owns the commands.

## Everyday acceptance

Run the private CMS release gate for each change. It verifies the pinned CMS core, Company Notes, the corporate site and the separate editorial renderer. The corporate suite has two complementary responsibilities:

- A complete preview build verifies the deployable site, local assets, indexing isolation, reader navigation and the existing public route policy.
- A small isolated site built by the actual corporate renderer uses synthetic articles to exercise publication, revision, withdrawal, search, pagination, taxonomy, feeds, locale switching, production SEO and failure recovery. It does not rely on the number, titles, order or prose of live articles. Invalid input and corrupt source must leave the last successful output intact.

The fixture retains the captured theme and its asset pipeline as rendering inputs. It replaces historical article data with a small synthetic catalog; it does not introduce a second renderer. It is created in a temporary directory and never modifies published content. Removing an archive source must also remove its generated pages, listing entries and feed entries in each locale. An empty archive must build cleanly and still allow a new post to be published.

The release gate continues to build the complete current site. Validate current source/output consistency and critical assets without asserting a historical article count or comparing normal edits against the old site. Preserve published URL compatibility according to the public route policy. The historical capture comparison and `tools/audit_content.py` are migration records and may be run on demand; they are not a routine release gate. Run `python -m tests.AcceptanceSuites --maintenance` when changing the capture import or re-seeding tools.

## Deployment acceptance

For a production candidate, verify canonical URLs, sitemap, robots, RSS, analytics configuration and preview isolation. On the deployed site verify the public hostname, HTTPS, reader navigation, an article and pagination where available. Check the real tracker request separately from the presence of a script tag. Record the candidate commit, URLs, outcomes and limitations in the PR. Do not change DNS or hosting configuration as part of ordinary test runs.

For each observed defect, retain the regression and actual RED/GREEN evidence. Review Rule 20 semantic spacing after logic passes and rerun relevant tests.
