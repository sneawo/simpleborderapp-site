"""Regression checks for localized reader-facing labels and editorial claims."""
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from build import LOCALES, PAGES, SOURCE, filename

LABELS = json.loads((Path(__file__).parent / 'navigation.json').read_text())
COPY_BLOCKS = {'p', 'h1', 'h2', 'h3', 'h4', 'li', 'dt', 'figcaption'}
ENGLISH_WORDS = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)?")
COMMON_NAMES = re.compile(r'\b(?:White Border|No Crop(?: [–-] Square quick sized)?|Square Fit|InstaSize|Whitagram)\b')


def cleaned(parts):
    return ' '.join(' '.join(parts).split())


class EditorialPage(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.footer = False
        self.footer_navs = []
        self.language_members = []
        self.promo_links = []
        self.promo = False
        self.nav = None
        self.groups = {}
        self.link = None
        self.ctas = []
        self.cta = False
        self.open_blocks = []
        self.blocks = []
        self.labels = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '').split()
        if 'aria-label' in a:
            self.labels.append((tag, cls, a['aria-label']))
        if tag in COPY_BLOCKS:
            entry = (tag, [])
            self.open_blocks.append(entry)
            self.blocks.append(entry)
        if tag == 'footer':
            self.footer = True
        if tag == 'nav':
            if 'sb-languages' in cls:
                assert self.footer, 'Language switcher outside footer'
                key = 'sb-languages'
            elif self.footer:
                key = 'footer'
            else:
                key = next((name for name in ('platform-switch', 'guide-nav', 'contents') if name in cls), None)
            if key:
                if self.footer:
                    self.footer_navs.append(key)
                assert key not in self.groups
                self.groups[key] = (a.get('aria-label'), [])
                self.nav = key
        if self.nav == 'sb-languages' and tag in ('a', 'span'):
            self.language_members.append((tag, a.get('lang'), a.get('hreflang'), a.get('href'), a.get('aria-current')))
        if tag == 'a' and (self.nav or 'store-badge' in cls or 'promo-bar' in cls):
            self.link = [a.get('href'), a.get('aria-current'), a.get('aria-label'), []]
            self.cta = 'store-badge' in cls
            self.promo = 'promo-bar' in cls

    def handle_endtag(self, tag):
        if tag in COPY_BLOCKS:
            assert self.open_blocks and self.open_blocks[-1][0] == tag, tag
            self.open_blocks.pop()
        if tag == 'a' and self.link:
            href, current, aria, parts = self.link
            link = (href, current, aria or cleaned(parts))
            if self.nav:
                self.groups[self.nav][1].append(link)
            if self.cta:
                self.ctas.append((urlsplit(href).hostname, link[2]))
            if self.promo:
                self.promo_links.append(link)
            self.link = None
            self.cta = False
            self.promo = False
        if tag == 'nav':
            self.nav = None
        if tag == 'footer':
            self.footer = False

    def handle_data(self, data):
        if self.link:
            self.link[-1].append(data)
        for _, parts in self.open_blocks:
            parts.append(data)

    def word_runs(self):
        for _, parts in self.blocks:
            s = cleaned(parts)
            # Punctuation and non-Latin text interrupt runs of English words.
            for run in re.finditer(r"(?:[A-Za-z]+(?:['’-][A-Za-z]+)? +){8,}[A-Za-z]+", s):
                words = ENGLISH_WORDS.findall(run[0].lower())
                for i in range(len(words) - 8):
                    yield ' '.join(words[i:i+9])


def check(source, route, actual, base, lang, enabled):
    parsed = EditorialPage(actual)
    link = lambda href, label, active=False: (href, 'page' if active else None, label)
    footer_navs = ['footer']
    if len(enabled) > 1:
        footer_navs.append('sb-languages')
        routes = PAGES[source]['routes']
        other_links = [link(routes[code], LOCALES[code]['label']) for code in enabled if code != lang]
        assert parsed.groups['sb-languages'] == (LOCALES[lang]['switchLabel'], other_links), (route, 'language link purpose')
        members = [('span', lang, None, None, 'page') if code == lang else
                   ('a', code, code, routes[code], None) for code in enabled]
        assert parsed.language_members == members, (route, 'language list membership')
    else:
        assert 'sb-languages' not in parsed.groups, (route, 'unexpected language switcher')
    assert parsed.footer_navs == footer_navs, (route, 'footer navigation placement')

    if lang == 'en':
        return
    labels = LABELS[lang]
    baseline = EditorialPage(base)

    home = PAGES['index.html']['routes'][lang]
    footer = [link(home+'#guides', labels['guides'])]
    if not source.startswith('changelog'):
        changelog = 'changelog-android.html' if source.endswith('-android.html') else 'changelog.html'
        footer += [link(PAGES[changelog]['routes'][lang], labels['changelog'])]
    footer += [
        link('mailto:support+simpleborder@sneawo.com', labels['support']),
        link('https://sneawo.com/privacy-policy.html', labels['privacy']),
        link('https://sneawo.com/terms.html', labels['terms']),
    ]
    assert parsed.groups['footer'] == (labels['footer'], footer), (route, 'footer link purpose')

    if 'platform-switch' in baseline.groups:
        release = source.startswith('changelog')
        ios, android = (('changelog.html', 'changelog-android.html') if release else
                        ('how-to-add-borders-to-photos-on-iphone.html', 'how-to-add-borders-to-photos-on-android.html'))
        term = labels['releasePlatform' if release else 'photoPlatform']
        expected = [link(PAGES[ios]['routes'][lang], 'iOS' if release else labels['iosDevices'], source == ios),
                    link(PAGES[android]['routes'][lang], 'Android', source == android)]
        assert parsed.groups['platform-switch'] == (term, expected), (route, 'platform link purpose')

    for landmark in ('guide-nav', 'contents'):
        if landmark in baseline.groups:
            targets = [href for href, _, _ in baseline.groups[landmark][1]]
            expected = [link(href, labels['contents'][href[1:]]) for href in targets]
            assert parsed.groups[landmark] == (labels['inPage'], expected), (route, 'contents link purpose')

    assert parsed.ctas, (route, 'missing store badge')
    stores = {'apps.apple.com': labels['apple'], 'play.google.com': labels['google']}
    assert all(stores.get(vendor) == name for vendor, name in parsed.ctas), (route, 'store label/destination mismatch')

    android_guide = source == 'how-to-add-borders-to-photos-on-android.html'
    english_android = android_guide and 'android' not in LOCALES[lang]['appUi']
    ios_workflow = source in (
        'how-to-add-borders-to-photos-on-iphone.html',
        'how-to-add-borders-to-photos-without-losing-hdr-or-exif.html',
        'how-to-prepare-instagram-carousel-photos-on-iphone.html',
    )
    if english_android or (ios_workflow and 'ios' not in LOCALES[lang]['appUi']):
        assert '<p class="guide-language-note">' in actual and labels['guideLanguageNote'] in actual, (route, 'missing UI language note')

    if android_guide:
        formats = [cleaned(parts) for tag, parts in parsed.blocks if tag == 'dt']
        assert formats[1:] == labels['androidFormats'], (route, 'Android format labels')
        assert f'<strong>{labels["androidBlur"]}</strong>' in actual, (route, 'Android blur label')
        if english_android:
            for name in ('Choose Media', 'Outer border', 'Inner border', 'Save Complete'):
                assert f'<strong>{name}</strong>' in actual, (route, 'English app control', name)
    if source == 'how-to-add-borders-to-photos-on-iphone.html':
        assert f'<strong>{labels["appleTutorial"]}</strong>' in actual, (route, 'iOS tutorial label')
    if source == 'index.html':
        changelog = PAGES['changelog.html']['routes'][lang]
        expected = EditorialPage((SOURCE / filename(changelog)).read_text()).promo_links
        assert len(expected) == 1 and expected[0][0] == changelog + '#release-9-0-0', (route, 'iOS promo reference')
        assert parsed.promo_links == expected, (route, 'homepage promo')
        control_labels = [value for tag, _, value in parsed.labels if tag == 'button']
        assert control_labels == [labels['scrollLeft'], labels['scrollRight']], (route, 'screenshot controls')

    untranslated = set(parsed.word_runs()) & set(baseline.word_runs())
    assert not untranslated, (route, 'untranslated copy', untranslated)
    assert 'After in square' not in actual, (route, 'untranslated caption')
    if not english_android:
        assert '<strong>Blur</strong>' not in actual, (route, 'untranslated blur label')
    if lang == 'fr':
        assert not re.search(r'une culture|frontière|poteaux de grille|L.IA dérogne|faits saillants|Tutoriel Frame|Toujours enregistrer en tant que SDR', actual, re.I), (route, 'known word-choice regression')

    if source == 'best-white-border-app.html':
        source_copy = [cleaned(parts) for tag, parts in baseline.blocks if tag in ('p','h2')]
        target_copy = [cleaned(parts) for tag, parts in parsed.blocks if tag in ('p','h2')]
        assert len(source_copy) == len(target_copy), (route, 'comparison content count')
        for original, translated in zip(source_copy, target_copy, strict=True):
            for name in COMMON_NAMES.findall(original):
                assert name in translated, (route, 'comparison app name', name)
        def dimensions(markup):
            table = re.search(r'<table[^>]+id="export-results"[^>]*>.*?</table>', unescape(markup), re.S)
            assert table, route
            return re.findall(r'(\d+)\s*[x×]\s*(\d+)', table[0])

        assert dimensions(actual) == dimensions(base), (route, 'comparison dimensions')
