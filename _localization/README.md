# Simple Border localization drafts

Snapshot: December 14, 2026. English retains its ten existing URLs. All translations live under this excluded source directory. The source set consists of the homepage, six guides, one app comparison and two complete changelogs.

| Website locale | Expected pages | Drafts present | iOS UI 9.1.1 | Android UI 3.1.0 |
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
| Total | 140 | 10 originals + 130 drafts | 13 languages | 9 languages |

The website language applies to the page. App languages were checked against the iOS 9.1.1 build 132 archive and Android 3.1.0 locale configuration. Where the app lacks that locale, the guide identifies the difference and uses the English app labels in its steps. Screenshots remain the original app captures.

`manifest.json` is the route map and release allowlist. It carries the English source hashes used for translation. The builder refuses multilingual staging if an English source has changed since the translations were checked. Refresh and review affected equivalents before updating a hash.

## Preview and stage

From the checkout:

```sh
python3 _localization/build.py /tmp/simpleborder-preview --preview --serve
python3 _localization/verify.py /tmp/simpleborder-preview en de es fr hi ja ko pt-BR da id it nl pl sv --preview
python3 _localization/build.py /tmp/simpleborder-default
python3 _localization/verify.py /tmp/simpleborder-default en
python3 _localization/build.py /tmp/simpleborder-review --simulate de es fr hi ja ko pt-BR da id it nl pl sv
python3 _localization/verify.py /tmp/simpleborder-review en de es fr hi ja ko pt-BR da id it nl pl sv
```

Choose new output directories when repeating builds. Preview binds to 127.0.0.1 and prints its port. It includes a robots meta tag and response header with noindex and omits analytics. A simulation stages a candidate locally without updating the allowlist. Never publish preview or simulation output.

## Publication boundary

GitHub Pages still builds the checkout root. The root has only the English routes. Jekyll's underscore convention and the explicit exclusion in `_config.yml` keep `_localization` out of the Pages artifact. English source contains no alternate links or locale navigation for draft URLs. The default stage recreates the same English page and sitemap bytes. The language switch in the footer links to the equivalent page in each enabled language. Neither the builder nor the validator deploys or modifies the checkout.

After independent review, a separately approved release can include all 13 bundles together using the existing Pages setup. Set their states to `released` and add all of them to `release` in manifest order. Stage and verify outside the repository. Copy only staged HTML, sitemap and approved locale directories into a release worktree, leaving the excluded sources and Pages setup in place. The HTML head carries reciprocal alternates for the enabled routes. For rollback, restore the English-only allowlist, verify a fresh English stage, copy the refreshed English pages and sitemap, and remove all public localized directories in the release worktree. The excluded draft sources remain available.

## Editorial status

The drafts use machine translation of the already-public English text followed by a local editorial pass. Main tap targets and the Siri phrase were checked against shipping resources where available. Android Double Border requires Android app version 3.0.0 or later. HDR photo and video export controls in the HDR guide apply to compatible files on iOS and macOS. Android HDR video export depends on the device and codec. The comparison retains the original market, dates and measurements.

The automated checks cover localized navigation labels and destinations, footer switcher placement, longer passages left in English, known product terms and comparison dimensions. They also compare visible changelog dates with the original ISO dates and check that guide controls and Android FAQ structured data agree with the visible instructions. French has had more rounds of wording review. The six added languages have checked titles, descriptions, navigation, platform notices, app labels and comparison names. Idiom and the long release histories still need review by fluent speakers. All 13 bundles remain drafts until the independent review is complete.

References: [Google localized pages](https://developers.google.com/search/docs/specialty/international/localized-versions) and [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).
