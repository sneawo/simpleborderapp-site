# Simple Border localization

Snapshot: December 14, 2026. English retains its ten existing URLs. All translations live under this excluded source directory. The source set consists of the homepage, six guides, one app comparison and two complete changelogs.

| Website locale | Expected pages | Pages prepared | iOS UI 9.1.1 | Android UI 3.1.0 |
| --- | ---: | ---: | --- | --- |
| en | 10 | 10 originals | Yes | Yes |
| de | 10 | 10 | Yes | Yes |
| es | 10 | 10 | Yes | Yes |
| fr | 10 | 10 | Yes | Yes |
| hi | 10 | 10 | Yes | Yes |
| ja | 10 | 10 | Yes | Yes |
| ko | 10 | 10 | Yes | Yes |
| pt-BR | 10 | 10 | Yes | Yes |
| da | 10 | 10 | Yes | — |
| id | 10 | 10 | — | Yes |
| it | 10 | 10 | Yes | — |
| nl | 10 | 10 | Yes | — |
| pl | 10 | 10 | Yes | — |
| sv | 10 | 10 | Yes | — |
| Total | 140 | 10 originals + 130 translations | 13 languages | 9 languages |

The website language applies to the page. App languages were checked against the iOS 9.1.1 build 132 archive and Android 3.1.0 locale configuration. Where the app lacks that locale, the guide identifies the difference and uses the English app labels in its steps. Screenshots remain the original app captures.

`manifest.json` is the route map and release allowlist. It carries the English source hashes used for translation. The builder refuses multilingual staging if an English source has changed since the translations were checked. Refresh and review affected equivalents before updating a hash.

## Shared styling

The ten English pages and their translations all use the root `style.css`. The English link is `style.css` and the localized link is `../style.css`, relative to the public page. Use the same body class on every translation of a page. Shared typography, layout, component rules and the language selector belong in this stylesheet.

For a CSS-only change, edit `style.css` once. The existing HTML links remain valid and the English source hashes stay the same. The builder copies the stylesheet for every mode. Verification checks the staged file, each page's stylesheet link and the consistency of body classes across languages.

## Preview and stage

From the checkout:

```sh
python3 _localization/build.py /tmp/simpleborder-preview --preview --serve
python3 _localization/verify.py /tmp/simpleborder-preview en de es fr hi ja ko pt-BR da id it nl pl sv --preview
python3 _localization/build.py /tmp/simpleborder-default
python3 _localization/verify.py /tmp/simpleborder-default en de es fr hi ja ko pt-BR da id it nl pl sv
python3 _localization/build.py /tmp/simpleborder-review --simulate de es fr hi ja ko pt-BR da id it nl pl sv
python3 _localization/verify.py /tmp/simpleborder-review en de es fr hi ja ko pt-BR da id it nl pl sv
```

Choose new output directories when repeating builds. Preview binds to 127.0.0.1 and prints its port. It includes a robots meta tag and response header with noindex and omits analytics. A simulation stages a candidate locally without updating the allowlist. Never publish preview or simulation output.

## Publication boundary

GitHub Pages builds the checkout root. Jekyll's underscore convention and the explicit exclusion in `_config.yml` keep the source files in `_localization` out of the Pages artifact. The release allowlist in `manifest.json` determines which locale routes the production stage generates, lists in the sitemap and links in each page's footer and head. Neither the builder nor the validator deploys or modifies the checkout.

Stage the approved release with `python3 _localization/build.py /tmp/simpleborder-release` and verify it with all languages in manifest order. Copy the staged HTML, `style.css`, sitemap and locale directories into the release worktree. The HTML head carries reciprocal alternates for the enabled routes. For rollback, restore the English-only allowlist, verify a fresh English stage, copy the refreshed English pages and sitemap, and remove all public localized directories in the release worktree. The excluded translation sources remain available.

## Editorial status

The drafts use machine translation of the already-public English text followed by a local editorial pass. Main tap targets and the Siri phrase were checked against shipping resources where available. Android Double Border requires Android app version 3.0.0 or later. HDR photo and video export controls in the HDR guide apply to compatible files on iOS and macOS. Android HDR video export depends on the device and codec. The comparison retains the original market, dates and measurements.

The automated checks cover localized navigation labels and destinations, footer switcher placement, longer passages left in English, known product terms and comparison dimensions. They also compare visible changelog dates with the original ISO dates and check that guide controls and Android FAQ structured data agree with the visible instructions. French has had more rounds of wording review. The six added languages have checked titles, descriptions, navigation, platform notices, app labels and comparison names. A full fluent-speaker copyedit of all pages and long release histories has yet to be completed.

References: [Google localized pages](https://developers.google.com/search/docs/specialty/international/localized-versions) and [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).
