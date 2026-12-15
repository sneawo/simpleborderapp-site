#!/usr/bin/env python3
"""Check all routes, hreflang, links, assets, and protected page elements in a staged site."""
import argparse
from collections import Counter
import json
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

from build import SITE, ORIGIN, PAGES, LOCALES, filename, original_english
from editorial import check as verify_editorial


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.lang = ''
        self.body_classes = set()
        self.title = ''
        self.headlines = []
        self.description = ''
        self.canonicals = []
        self.og_url = []
        self.alternates = []
        self.links = []
        self.stylesheets = []
        self.embedded_css = False
        self.media = []
        self.store_links = []
        self.store_badges = []
        self.badge_images = None
        self.ids = []
        self.analytics = []
        self.robots = []
        self.json_sources = []
        self.open_text = None
        self.buffer = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('title', 'h1') or (tag == 'script' and a.get('type') == 'application/ld+json'):
            self.open_text = tag
            self.buffer = []
        if tag == 'style' or 'style' in a:
            self.embedded_css = True
        if tag == 'body':
            self.body_classes = set(a.get('class', '').split())
        if tag == 'html':
            self.lang = a.get('lang')
        if a.get('id'):
            self.ids.append(a['id'])
        if a.get('href') and tag != 'link':
            href = a['href']
            self.links.append(href)
            if urlsplit(href).netloc in ('apps.apple.com', 'play.google.com'):
                store_link = (href, tuple(sorted((k, v) for k, v in a.items() if k.startswith('data-umami-'))))
                self.store_links.append(store_link)
                if tag == 'a' and 'store-badge' in a.get('class', '').split():
                    self.badge_images = []
                    self.store_badges.append((store_link, self.badge_images))
            if tag == 'use':
                self.media.append(href)
        if tag == 'img' and self.badge_images is not None:
            image = a.copy()
            assert (image.pop('alt', '') or '').strip(), 'Store badge is missing alternative text'
            image['src'] = '/' + image['src'].lstrip('/')
            self.badge_images.append(image)
        if tag == 'link':
            if a.get('rel') == 'canonical':
                self.canonicals.append(a['href'])
            elif a.get('rel') == 'alternate' and a.get('hreflang'):
                self.alternates.append((a['hreflang'], a['href']))
            elif a.get('rel') == 'stylesheet':
                self.stylesheets.append(a['href'])
                self.links.append(a['href'])
            elif a.get('rel') == 'icon':
                self.links.append(a['href'])
        if tag == 'meta':
            if a.get('name') == 'robots':
                self.robots.append(a['content'])
            if a.get('name') == 'description':
                self.description = a['content']
            if a.get('property') == 'og:url':
                self.og_url.append(a['content'])
        for key in ('src', 'poster'):
            if a.get(key):
                self.links.append(a[key])
                if tag in ('img', 'source', 'video'):
                    self.media.append(a[key])
        if 'srcset' in a:
            for part in a['srcset'].split(','):
                address = part.strip().split()[0]
                self.links.append(address)
                self.media.append(address)
        if tag == 'script' and a.get('src', '').startswith('https://cloud.umami.is/'):
            self.analytics.append({key: (value or '') for key, value in a.items()})

    def handle_endtag(self, tag):
        if tag == 'a':
            self.badge_images = None
        if self.open_text != tag:
            return
        text = ''.join(self.buffer).strip()
        if tag == 'title':
            self.title = text
        elif tag == 'h1':
            self.headlines.append(text)
        else:
            self.json_sources.append(json.loads(text))
        self.open_text = None

    def handle_data(self, data):
        if self.open_text:
            self.buffer.append(data)


def verify(directory, enabled, preview):
    assert (directory / 'style.css').read_bytes() == (SITE / 'style.css').read_bytes(), 'Shared stylesheet differs'
    pages = {}
    file_set = set(directory.rglob('*.html'))
    expected_urls = set()
    for source, spec in PAGES.items():
        base = original_english((SITE / source).read_text())
        ref = Page(base)
        canonical_en = ORIGIN + spec['routes']['en']
        for lang in enabled:
            route = spec['routes'][lang]
            path = directory / filename(route)
            actual = path.read_text()
            file_set.remove(path)
            parsed = pages[route] = Page(actual)
            expected_urls.add(ORIGIN + route)
            assert parsed.lang == lang, (route, parsed.lang)
            assert parsed.body_classes == ref.body_classes, (route, "page layout classes differ")
            sheets = [urljoin(ORIGIN + route, href) for href in parsed.stylesheets]
            assert sheets == [ORIGIN + '/style.css'] and not parsed.embedded_css, (route, 'expected only style.css')
            assert len(parsed.headlines) == 1 and parsed.title and parsed.description, route
            assert parsed.canonicals == [ORIGIN + route] and parsed.og_url == [ORIGIN + route], route
            expected_alternates = ([(code, ORIGIN + spec['routes'][code]) for code in enabled] +
                                   [('x-default', canonical_en)] if len(enabled) > 1 else [])
            assert parsed.alternates == expected_alternates, (route, parsed.alternates)
            assert len(parsed.ids) == len(set(parsed.ids)), (route, 'duplicate ids')
            assert Counter(parsed.ids) == Counter(ref.ids), (route, 'anchors changed')
            assert Counter(parsed.store_links) == Counter(ref.store_links), (route, 'store links changed')
            assert parsed.store_badges == ref.store_badges, (route, 'store badge asset, dimensions or placement changed')
            assert 'localized-store-cta' not in actual, (route, 'text-only store badge or stale CSS')
            normalize = lambda address: urljoin(ORIGIN + '/', address)
            assert Counter(map(normalize, parsed.media)) == Counter(map(normalize, ref.media)), (route, 'media changed')
            assert len(parsed.json_sources) == len(ref.json_sources), (route, 'JSON-LD inventory changed')
            if preview:
                assert parsed.robots == ['noindex, nofollow'] and not parsed.analytics, route
            else:
                assert parsed.robots == ref.robots and parsed.analytics == ref.analytics, route
                if lang == 'en':
                    assert original_english(actual) == base, (route, 'English HTML changed')
            verify_editorial(source, route, actual, base, lang, enabled)
            if lang != 'en':
                assert parsed.title != ref.title and parsed.description != ref.description and parsed.headlines != ref.headlines, route
                assert not any(token in actual for token in ('data-sb=', '◆', 'translate.google', 'simpleborder-app.translate.goog')), route
    assert not file_set, file_set
    assert not (directory / '_localization').exists(), 'Private sources copied'
    sitemap_urls = [e.find('{*}loc').text for e in ET.parse(directory / 'sitemap.xml').getroot()]
    assert len(sitemap_urls) == len(set(sitemap_urls)) and set(sitemap_urls) == expected_urls, sitemap_urls
    total_links = 0
    for route, parsed in pages.items():
        for address in parsed.links:
            target = urlsplit(urljoin(ORIGIN + route, address))
            if target.hostname != urlsplit(ORIGIN).hostname:
                continue
            path = unquote(target.path)
            total_links += 1
            if path in pages:
                anchor = unquote(target.fragment)
                assert not anchor or anchor in pages[path].ids, (route, address, 'anchor missing')
                if parsed.lang != 'en':
                    assert pages[path].lang == parsed.lang or any(link[1] == ORIGIN + path for link in parsed.alternates), (route, address, 'wrong language')
            else:
                assert (directory / filename(path)).is_file(), (route, address, 'file missing')
    return len(pages), total_links


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('languages', nargs='+', choices=LOCALES)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    pages, links = verify(args.directory, args.languages, args.preview)
    print(f'Passed {pages} pages and {links} internal links/assets ({", ".join(args.languages)}).')
