# Website acceptance

The corporate site follows the [shared CODE_PRINCIPLES.md](https://github.com/company-notes/agent-address/blob/main/CODE_PRINCIPLES.md) and [testing principles](https://github.com/company-notes/agent-address/blob/main/docs/TestingPrinciples.md). This guide owns the website-specific scenarios; the [README](README.md#first-time-setup) owns the build and test commands.

## Reader and editor scenarios

| Scenario | Acceptance |
| --- | --- |
| Reader opens the homepage | Original corporate content, Nuwa branding on desktop/mobile and three plan controls remain; the corporate site contains no active legacy shop or account/cart controls. |
| Reader switches languages | The original header menu opens the same corporate page, historical article or search in another locale and preserves query and fragment. A mobile visitor opens the toolbar to choose a language. All three locale routes contain actual pages; identical fallback copies have correct production indexing policy. |
| Reader navigates historical Blog pages | The original query URL selects the correct captured page; old aliases redirect to the corresponding page; historical related-article links remain in the selected locale; missing routes return 404. |
| Reader searches for an article | A real browser searches the built index, opens a matching article and displays its body; an unmatched query shows an empty result. |
| Editor publishes, revises and withdraws an article | The real browser sees a five-article page boundary, category/tag/author results, latest-news updates, stable article identity, revisions and removal; RSS includes published historical and fresh content in all three locales; translated articles retain a shared slug and withdraw from every locale when their sources become drafts. Invalid sources preserve the last good site. |
| Reader opens a page using the original theme | A real Chrome browser loads the restored Roboto font and reads the SEO service with valid images; compare the hosted desktop and mobile page families. |
| Reader opens a retired template route | Relevant pages redirect to actual plans, services or Blog; obsolete demo/form routes return 410. |
| Maintainer prepares production output | The real build emits canonical public URLs (including query pagination), sitemap, production RSS and robots policy without exposing capture-specific filenames or preview indexing. |
| Visitor opens production or a preview | Production home, service, article, search and query pagination include one configured analytics loader; the real preview browser does not load it. At hosted cutover verify the public tracker request and ensure the Pages hostname sends no analytics. |
| Maintainer imports a capture | The verified archive supplies original content; an incomplete import leaves the prior capture intact. |

Use the shared BrowserTestBase for local reader and editor scenarios. The Pages worker executes at the hosting edge, so query-route acceptance also exercises the deployed preview, rather than interpreting a plain Python file server as Cloudflare Pages. Record the candidate commit, tested URLs, actual outcomes and any limits in the PR. Compare desktop/mobile presentation and resource loading before production cutover.

For each observed defect, retain the regression and actual RED/GREEN evidence. Review Rule 20 semantic spacing after logic passes and rerun relevant tests.
