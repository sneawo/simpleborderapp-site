# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Marketing site for the **Simple Border** iOS/macOS/Android app (App Store id `6451375021`, Google Play id `com.sneawo.simpleborder`), served as a static site at https://simpleborder.app via GitHub Pages (see `CNAME`). There is no app source code here — only the public website.

## Commands

The site is static. Serve the checkout directly for a quick local preview. For multilingual staging and validation, follow `_localization/README.md`.

```
python3 -m http.server 8000
```

Then open http://localhost:8000. Changes to `main` deploy automatically via GitHub Pages.

## Architecture

- **Shared styles** live in `style.css` at the site root. Edit that file for all pages and languages. Keep page-specific rules under the component or body class. English pages link to `style.css` and translated pages link to `../style.css`. Keep the body class consistent across translations. Page scripts remain inline.
- **English source pages** are the ten HTML files listed in `_localization/manifest.json`. Translated HTML sources live under `_localization/pages/`. Update sources first and regenerate the public locale directories using the localization workflow. The homepage uses `i/icons.svg` for feature and rating icons.
- **Assets live under `i/`** (`screenshots/`, `examples/`, `changelog/`, `how-to/`, plus `favicon.png`, `icon.png`, `og-image.png`, `demo.mp4`). Reference them with root-relative paths like `i/screenshots/1.jpeg`.
- **SEO surface** — `sitemap.xml`, `robots.txt`, `llms.txt`, and per-page `<meta>` / Open Graph / canonical tags. When adding or renaming a page, update `sitemap.xml` (including `lastmod`) and add new guides to the Guides section on the homepage. The shared footer links to /#guides. **Exception:** platform variants of the same content (e.g. `changelog.html` ↔ `changelog-android.html`) are linked to each other via the in-page **platform switcher** at the top of each variant — they should NOT also be cross-linked from the shared footer nav of unrelated pages.
- **Smart App Banner** uses the `apple-itunes-app` meta tag on `index.html`, with app id `6451375021` and campaign attribution in `affiliate-data`. Keep the app id in sync if it changes; see `README.md` for the page campaign mapping and provider token.
- **Umami analytics** uses the direct `https://cloud.umami.is/script.js` snippet on each page. Do not add local-host guards to the static HTML; for local preview sessions, disable tracking in the browser console with `localStorage.setItem("umami.disabled", 1)`.

## Conventions

- Keep the dark theme and green link and control colors. The coral italic no-crop message is specific to the homepage in all languages.
- Use plain CSS and the existing Python localization tools. Keep page and language selector styles in `style.css`.
- Use clint for commit messages.
