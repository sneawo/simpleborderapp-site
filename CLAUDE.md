# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Marketing site for the **Simple Border** iOS/macOS/Android app (App Store id `6451375021`, Google Play id `com.sneawo.simpleborder`), served as a static site at https://simpleborder.app via GitHub Pages (see `CNAME`). There is no app source code here — only the public website.

## Commands

No build, bundler, test runner, or linter. To preview locally:

```
python3 -m http.server 8000
```

Then open http://localhost:8000. Changes to `main` deploy automatically via GitHub Pages.

## Architecture

- **Pages are self-contained HTML files at the repo root** — each one inlines its own `<style>` and `<script>` blocks. There is no shared CSS/JS file. The dark-theme CSS variables (`--bg`, `--fg`, `--accent: #7ee787`, etc.) and the footer nav are duplicated across pages; when changing them, update every HTML file.
- **Pages currently shipped:** `index.html`, `changelog.html`, `changelog-android.html`, `how-to-add-borders-to-photos-on-iphone.html`, `how-to-add-borders-to-photos-on-android.html`, `how-to-add-black-borders-to-photos.html`, `how-to-add-borders-to-photos-without-losing-hdr-or-exif.html`, `how-to-format-images-for-instagram-without-cropping.html`, `how-to-prepare-instagram-carousel-photos-on-iphone.html`, and `best-white-border-app.html`. The homepage uses `i/icons.svg` for feature and rating icons.
- **Assets live under `i/`** (`screenshots/`, `examples/`, `changelog/`, `how-to/`, plus `favicon.png`, `icon.png`, `og-image.png`, `demo.mp4`). Reference them with root-relative paths like `i/screenshots/1.jpeg`.
- **SEO surface** — `sitemap.xml`, `robots.txt`, `llms.txt`, and per-page `<meta>` / Open Graph / canonical tags. When adding or renaming a page, update `sitemap.xml` (including `lastmod`) and add new guides to the Guides section on the homepage. The shared footer links to /#guides. **Exception:** platform variants of the same content (e.g. `changelog.html` ↔ `changelog-android.html`) are linked to each other via the in-page **platform switcher** at the top of each variant — they should NOT also be cross-linked from the shared footer nav of unrelated pages.
- **Smart App Banner** uses the `apple-itunes-app` meta tag on `index.html`, with app id `6451375021` and campaign attribution in `affiliate-data`. Keep the app id in sync if it changes; see `README.md` for the page campaign mapping and provider token.
- **Umami analytics** uses the direct `https://cloud.umami.is/script.js` snippet on each page. Do not add local-host guards to the static HTML; for local preview sessions, disable tracking in the browser console with `localStorage.setItem("umami.disabled", 1)`.

## Conventions

- Keep the tone and visual style consistent with `index.html` — the dark theme, the green accent, and the existing section structure are the reference.
- Don't introduce a build step, framework, or package manager for small additions; prefer inline CSS/JS to match the rest of the site.
- Use clint for commit messages.
