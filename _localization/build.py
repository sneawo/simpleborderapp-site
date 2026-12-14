#!/usr/bin/env python3
"""Stage simpleborder.app with explicitly selected locale bundles, or preview all drafts."""
import argparse
import hashlib
from html import escape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path, PurePosixPath
import re
from shutil import copyfile
import subprocess
from xml.etree import ElementTree as ET

LOCAL = Path(__file__).resolve().parent
SITE = LOCAL.parent
SOURCE = LOCAL / 'pages'
MANIFEST = json.loads((LOCAL / 'manifest.json').read_text())
ORIGIN = MANIFEST['origin']
PAGES = MANIFEST['pages']
LOCALES = MANIFEST['locales']
START = '<!-- simple-border:localization:{0}:start -->'
END = '<!-- simple-border:localization:{0}:end -->'
UMAMI = re.compile(r'<script\b[^>]*\bsrc="https://cloud\.umami\.is/script\.js"[^>]*>\s*</script>', re.S)
SLUG = re.compile(r'/[a-z0-9-]+/(?:[a-z0-9-]+\.html)?')
LOCALE_TAG = re.compile(r'[a-z]{2}(?:-[A-Z]{2})?')


def marked(label, inner):
    return START.format(label) + '\n' + inner + '\n' + END.format(label) + '\n'


def strip_block(text, label):
    pattern = re.escape(START.format(label)) + r'\n.*?' + re.escape(END.format(label)) + r'\n'
    cleaned, count = re.subn(pattern, '', text, flags=re.S)
    if count > 1 or START.format(label) in cleaned or END.format(label) in cleaned:
        raise ValueError(f'Invalid managed block: {label}')
    return cleaned


def original_english(text):
    return strip_block(strip_block(text, 'head'), 'nav')


def insert(text, anchor, block):
    if text.count(anchor) != 1:
        raise ValueError(f'Expected one {anchor}')
    return text.replace(anchor, block + anchor)


def filename(route):
    return PurePosixPath(route.lstrip('/') + ('index.html' if route.endswith('/') else ''))


def validate_manifest():
    codes = set(LOCALES)
    release = MANIFEST['release']
    if release not in (['en'], list(LOCALES)):
        raise ValueError('Release English alone or the complete reviewed set of languages.')
    if any(not info['appUi'] or not set(info['appUi']) <= {'ios', 'android'} for info in LOCALES.values()):
        raise ValueError('Each website locale must list its supported app interfaces.')
    for lang in release:
        if LOCALES[lang]['state'] != 'released':
            raise ValueError(f'{lang}: release requires a reviewed bundle with state=released.')
    used = set()
    for source, info in PAGES.items():
        routes = info['routes']
        if set(routes) != codes or routes['en'] != ('/' if source == 'index.html' else '/' + source):
            raise ValueError(f'Invalid locale map for {source}')
        for lang, route in routes.items():
            if lang != 'en' and (not LOCALE_TAG.fullmatch(lang) or not SLUG.fullmatch(route)
                                 or route.split('/')[1] != lang.lower()):
                raise ValueError(f'Invalid locale route: {lang} {route}')
            if route in used:
                raise ValueError(f'Duplicate route: {route}')
            used.add(route)


def english_sitemap():
    base = strip_block((SITE / 'sitemap.xml').read_text(), 'sitemap')
    by_url = {e.find('{*}loc').text: e for e in ET.fromstring(base)}
    urls = {ORIGIN + p['routes']['en'] for p in PAGES.values()}
    if set(by_url) != urls:
        raise ValueError('English sitemap and page inventory differ.')
    return base, by_url


def augment(text, routes, lang, enabled):
    if len(enabled) == 1:
        return text
    label = LOCALES[lang]['switchLabel']
    alternatives = '\n'.join(f'<link rel="alternate" hreflang="{tag}" href="{ORIGIN}{routes[tag]}">'
                             for tag in enabled)
    alternatives += f'\n<link rel="alternate" hreflang="x-default" href="{ORIGIN}{routes["en"]}">'
    css = '''<style>
footer > .sb-languages{display:block;flex:0 0 100%;min-width:0}
.sb-languages summary{width:fit-content;max-width:100%;cursor:pointer;padding:6px 0;color:var(--fg,#f5f7f5)}
.sb-languages ul{display:flex;flex-wrap:wrap;gap:6px 16px;list-style:none;padding:0;margin:6px 0}
.sb-languages a,.sb-languages [aria-current]{display:inline-block;padding:6px 0}
.sb-languages a{color:var(--accent,#7ee787);text-decoration:underline;text-underline-offset:3px}
.sb-languages summary:focus-visible,.sb-languages a:focus-visible{outline:2px solid currentColor;outline-offset:3px}
</style>'''
    text = insert(text, '</head>', marked('head', alternatives + '\n' + css))
    links = []
    for code in enabled:
        name = escape(LOCALES[code]['label'])
        item = (f'<span lang="{code}" aria-current="page">{name}</span>' if code == lang else
                f'<a lang="{code}" hreflang="{code}" href="{routes[code]}">{name}</a>')
        links.append('<li>' + item + '</li>')
    nav = (f'\n<nav class="sb-languages" aria-label="{escape(label)}"><details>'
           f'<summary>{escape(label)} · {escape(LOCALES[lang]["label"])}</summary>\n<ul>\n'
           + '\n'.join(links) + '\n</ul>\n</details></nav>')
    return insert(text, '</footer>', marked('nav', nav))


def check_source(source, english):
    expected = PAGES[source]['sourceSha256']
    actual = hashlib.sha256(english.encode()).hexdigest()
    if actual != expected:
        raise ValueError(f'{source}: English changed since translation. Refresh and review affected pages.')


def build(destination, enabled, preview=False):
    validate_manifest()
    if destination.exists():
        raise ValueError(f'Choose a new output directory: {destination}')
    if destination == SITE or SITE in destination.parents:
        raise ValueError('Stage the output outside the checkout.')
    if not set(enabled) <= set(LOCALES) or len(enabled) != len(set(enabled)) or enabled[0] != 'en':
        raise ValueError('Select known locales with English first.')
    base_sitemap, by_url = english_sitemap()
    generated = {}
    urls = []
    for source, info in PAGES.items():
        english = original_english((SITE / source).read_text())
        if len(enabled) > 1:
            check_source(source, english)
        routes = info['routes']
        for lang in enabled:
            path = filename(routes[lang])
            text = english if lang == 'en' else (SOURCE / path).read_text()
            text = augment(text, routes, lang, enabled)
            if preview:
                text = UMAMI.sub('', text)
                text = insert(text, '</head>', '<meta name="robots" content="noindex, nofollow">\n')
            generated[path] = text
            if lang != 'en':
                date = by_url[ORIGIN + routes['en']].findtext('{*}lastmod')
                urls.append(f'  <url>\n    <loc>{ORIGIN}{routes[lang]}</loc>\n    <lastmod>{date}</lastmod>\n  </url>')
    generated['sitemap.xml'] = insert(base_sitemap, '</urlset>', marked('sitemap', '\n'.join(urls))) if urls else base_sitemap
    if preview:
        generated['robots.txt'] = 'User-agent: *\nDisallow: /\n'
    static = subprocess.check_output(['git', 'ls-files', '-z', 'i'], cwd=SITE, text=True).split('\0')
    static = [Path(p) for p in static if p] + [Path('CNAME'), Path('llms.txt')]
    if not preview:
        static.append(Path('robots.txt'))
    destination.mkdir(parents=True)
    for path in static:
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(SITE / path, target)
    for path, text in generated.items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    (destination / '.nojekyll').touch()
    print(f'{len(PAGES) * len(enabled)} HTML pages ({", ".join(enabled)}) → {destination}', flush=True)


class PreviewHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('X-Robots-Tag', 'noindex, nofollow')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New output directory outside the site checkout')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--preview', action='store_true', help='Build all locales with noindex and no analytics')
    mode.add_argument('--simulate', nargs='+', metavar='LANG', help='Stage future languages locally without changing the release allowlist')
    parser.add_argument('--serve', action='store_true', help='Serve a preview on 127.0.0.1 with an ephemeral port')
    options = parser.parse_args()
    if options.serve and not options.preview:
        parser.error('--serve requires --preview')
    destination = options.destination.resolve()
    enabled = list(LOCALES) if options.preview else (['en', *options.simulate] if options.simulate else MANIFEST['release'])
    build(destination, enabled, options.preview)
    if options.serve:
        def handler(*args, **kwargs):
            return PreviewHandler(*args, directory=str(destination), **kwargs)
        with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            print(f'http://127.0.0.1:{server.server_port}/', flush=True)
            server.serve_forever()


if __name__ == '__main__':
    main()
