# Simple Border localization drafts

English still uses the ten existing URLs. This batch adds ten translated equivalents per locale under this excluded source directory. Included locales are de, es, fr, hi, ja, ko and pt-BR. Every localized language remains a draft pending review.

`manifest.json` is the route map and release allowlist. It carries the English source hashes used for this translation. The builder refuses multilingual staging if an English source has changed since the checked translation. Refresh and review the affected equivalents before updating a hash. Add future languages by supplying a complete new bundle and route column.

## Preview and stage

From the checkout:

```sh
python3 _localization/build.py /tmp/simpleborder-preview --preview --serve
python3 _localization/verify.py /tmp/simpleborder-preview en de es fr hi ja ko pt-BR --preview
python3 _localization/build.py /tmp/simpleborder-default
python3 _localization/verify.py /tmp/simpleborder-default en
python3 _localization/build.py /tmp/simpleborder-fr-review --simulate fr
python3 _localization/verify.py /tmp/simpleborder-fr-review en fr
```

Choose new output directories when repeating builds. The first command binds to 127.0.0.1 and prints the port. Preview pages include a robots meta tag and response header with noindex, and omit analytics. A simulation generates a local release candidate without updating the allowlist. Never publish the preview or simulation directory.

## Publication boundary

GitHub Pages still builds the checkout root. The root has only the English routes. Jekyll's underscore convention and the explicit exclusion in `_config.yml` both keep `_localization` out of the Pages artifact. English source contains no alternate links or locale navigation for draft URLs. The default stage recreates the same English page and sitemap bytes. Neither the builder nor the validator deploys or modifies the checkout.

A later, explicitly approved release can use the existing Pages setup. Set the approved bundle's state to `released` and add it to `release`. Stage and verify the release outside the repository. Copy only the staged HTML, sitemap and approved locale directory into a release worktree, leaving the excluded sources and existing Pages setup in place. The HTML head carries reciprocal alternates for precisely the enabled pages. The language switch in the footer links to the equivalent page, and the sitemap contains precisely the staged routes. If removing a locale, stage the reduced allowlist, copy the refreshed English and remaining locale pages and sitemap, and remove the now-disabled public locale directory in that release worktree. The locale's excluded draft sources remain available. Stage and verify that reduced output before any publication.

## Editorial status

The translations were drafted with machine translation of the already-public English text and then edited locally. The app strings for the main tap targets and the Siri phrase were checked against Simple Border iOS 9.1.1 (build 132) and Android 3.1.0. Screenshots remain the original app captures, with a note where controls may be labelled in English. iOS and Android retain separate steps and release histories. The Android HDR note is limited to device- and codec-dependent video export. The app comparison retains the historic dates, market and measurements.

The automated check also validates localized navigation labels against their destinations, catches long passages left in English, and checks known product terms and the comparison dimensions.

French has had the most editorial attention on navigation, headings, double-border instructions and main claims. It remains a candidate for the first release after independent review of all ten pages. German, Spanish and Brazilian Portuguese have reviewed headings and key controls, with a full idiomatic copy pass still due. Hindi, Japanese and Korean also need native-language review of phrasing, typography, and fit in the interface. All seven are draft bundles. Prioritize a complete, clear localized experience over the number of indexed pages.

References: [Google localized pages](https://developers.google.com/search/docs/specialty/international/localized-versions) and [scaled content abuse policy](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content).
