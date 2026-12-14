"""Regression checks for localized reader-facing labels and editorial claims."""
from datetime import date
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
RELEASE_TIMES = re.compile(r'<time datetime="([^"]+)">([^<]+)</time>')
ANDROID_FAQ = {
    'missing-inner-border': ('inner_border', 'settings', 'second_border'),
    'single-border': ('inner_border', 'settings', 'second_border'),
    'android-saved-exports': (),
    'save-or-share': ('save', 'share'),
    'missing-save': ('settings', 'show_save_button', 'show_share_button'),
}
PHOTO_BORDER_WORDS = {
    'da': r'\bgrænser?\b|\bgrænsen\b',
    'de': r'\bGrenzen\b',
    'es': r'\bfronteras?\b',
    'id': r'\bperbatasan\b',
    'it': r'\bconfin[ei]\b',
    'nl': r'\bgrenzen\b',
    'pl': r'\bgranic(?:a|e|y|ę|ą|ach|ami)\b',
    'pt-BR': r'\bfronteiras?\b',
    'sv': r'\b(?:video)?gräns(?:en|er|erna)?\b',
}
PHOTO_BORDER_PAGES = {
    'index.html', 'best-white-border-app.html', 'how-to-add-black-borders-to-photos.html',
    'how-to-add-borders-to-photos-on-android.html', 'how-to-add-borders-to-photos-on-iphone.html',
    'how-to-format-images-for-instagram-without-cropping.html',
}


def cleaned(parts):
    return ' '.join(' '.join(parts).split())


def release_date(iso, lang):
    value = date.fromisoformat(iso)
    if lang == 'ko':
        return f'{value.year}년 {value.month}월 {value.day}일'
    if lang == 'ja':
        return value.strftime('%Y.%m.%d')
    return value.strftime('%d.%m.%Y')


def text_content(markup):
    return cleaned([unescape(re.sub(r'<[^>]+>', '', markup))])


def bold_labels(markup):
    return [text_content(part) for part in re.findall(r'<strong>(.*?)</strong>', markup, re.S)]


def section(markup, heading):
    return re.search(rf'<section\b[^>]*aria-labelledby="{heading}"[^>]*>(.*?)</section>', markup, re.S)[1]


def schema(markup):
    return json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', markup, re.S)[1])


def check_android_controls(route, actual, labels):
    controls = labels['androidGuideControls']
    save_block = section(actual, 'save-photo')
    saved = bold_labels(save_block)
    assert saved[:2] == [controls['save'], controls['save_complete_title']], (route, 'Android Save and confirmation labels')
    assert controls['share'] in saved[2:], (route, 'Android Share label')
    assert bold_labels(section(actual, 'choose-photo')) == [controls['choose_media']], (route, 'Android picker label')
    assert bold_labels(section(actual, 'border-width'))[0] == controls['outer_border'], (route, 'Android outer border label')
    double_border = section(actual, 'double-border-title')
    assert bold_labels(double_border)[:2] == [controls['inner_border'], controls['outer_border']], (route, 'Android border-layer labels')
    caption = re.search(r'<figcaption>(.*?)</figcaption>', double_border, re.S)[1]
    assert bold_labels(caption) == [labels['androidFormats'][1]], (route, 'Android Even caption')

    howto, faq, *_ = schema(actual)
    for key in ('save', 'save_complete_title', 'share'):
        assert controls[key] in howto['step'][-1]['text'], (route, 'Android save step schema', key)
    for (anchor, keys), item in zip(ANDROID_FAQ.items(), faq['mainEntity'], strict=True):
        heading, answer = re.search(rf'<h3 id="{anchor}">(.*?)</h3>\s*<p>(.*?)</p>', actual, re.S).groups()
        assert item['name'] == text_content(heading), (route, anchor, 'FAQ question schema')
        assert item['acceptedAnswer']['text'] == text_content(answer), (route, anchor, 'FAQ answer schema')
        assert all(controls[key] in bold_labels(answer) for key in keys), (route, anchor, 'Android FAQ controls')


def check_iphone_controls(route, actual, labels):
    guide = section(actual, 'method-simple-border')
    photo, original, even, inner, outer, save, share = labels['appleGuideControls']
    steps = schema(actual)['step']
    for index, terms in ((1, (photo,)), (2, (original,)), (4, (inner,)), (5, (save, share))):
        assert all(term in bold_labels(guide) and term in steps[index]['text'] for term in terms), (route, 'iOS step control', index)

    double_border = section(actual, 'double-borders')
    assert all(term in bold_labels(double_border) for term in (even, inner, outer)), (route, 'iOS border-layer controls')
    details = re.search(r'<details>(.*?)</details>', double_border, re.S)[1]
    settings, second = labels['appleBorderSettings']
    values = bold_labels(details)
    assert values[0] == f'{settings} → {second}', (route, 'iOS Second border setting')
    assert labels['appleTutorial'] in values, (route, 'iOS tutorial label')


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
        check_android_controls(route, actual, labels)
    if source == 'how-to-add-borders-to-photos-on-iphone.html':
        check_iphone_controls(route, actual, labels)
    if source.startswith('changelog'):
        expected = [(iso, release_date(iso, lang)) for iso, _ in RELEASE_TIMES.findall(base)]
        assert RELEASE_TIMES.findall(actual) == expected, (route, 'visible release dates must match original ISO dates')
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
    if source in PHOTO_BORDER_PAGES and lang in PHOTO_BORDER_WORDS:
        # These phrases refer to Instagram's official size limits.
        copy = actual.replace('officielle grænser', '').replace('officiella gränserna', '')
        assert not re.search(PHOTO_BORDER_WORDS[lang], copy, re.I), (route, 'photo framing terminology')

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
