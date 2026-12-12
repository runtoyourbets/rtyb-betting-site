"""
Premium lockdown (Chris, Dec 11; wkd list "Lock down Premium"). Stage 1: matchup pages.

The Premium cards of a matchup page no longer ship in the page. The build keeps each list's free
cards (the first N of the kind on the page, config/access.json lists, the Free count: Chris's
Dec 4 "A", fixed free cards) and swaps every other card for a stub: the same element with its
filter attributes (segment, market, badge, side) and only public facts (the team chip, the market
label, the start time), plus data-pv, a short hash of the real card. The real cards go to a
bundle, premium/h2h/{folder}/{slug}.json ({items: {pv: html}}), which the refresh copies to
the private repo runtoyourbets/rtyb-premium. The Worker (/premium/h2h) hands a bundle only to a
signed-in Premium or Comp member; scripts/access_client.js puts the cards back in the page.

premium/ is never committed to this repo (.gitignore).
"""
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'premium')
VERSION = '2'   # 2: render_ctx reads the whole trends / streaks files (Dec 11); in the matchup pages' render state: a change rewrites every page and bundle

# kind -> (CSS-ish test on the list's opening tag, the section it sits in)
H2H_LISTS = (
    ('h2h.streaks', re.compile(r'<ul class="mx-list">'), 'mx-streaks'),
    ('h2h.trends.matchup', re.compile(r'<div class="mx-lgrid">'), 'mx-trends'),
    ('h2h.trends.team', re.compile(r'<div class="tr-cards tt-cards">'), 'mx-trends'),
    ('h2h.trends.league', re.compile(r'<div class="mx-lgrid mx-ltgrid">'), 'mx-trends'),
)
KEEP_ATTRS = ('class', 'data-seg', 'data-mk', 'data-b', 'data-s', 'data-w', 'data-side', 'data-kind')
VOID = {'img', 'br', 'input', 'meta', 'link', 'hr', 'source', 'wbr', 'area', 'col', 'embed', 'param', 'track'}
TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>')


def free_count(kind):
    """The Free count of a list kind on one page (config/access.json lists)."""
    with open(os.path.join(ROOT, 'config', 'access.json'), encoding='utf-8') as f:
        lim = (json.load(f).get('lists') or {}).get(kind) or {}
    v = lim.get('free')
    if isinstance(v, dict):
        v = v.get('page')
    return 10 ** 6 if v is None else int(v)


def _close(html, start, tag):
    """The index just past the element opened at start (its matching close tag)."""
    depth = 0
    for m in TAG.finditer(html, start):
        name = m.group(2).lower()
        if name in VOID or m.group(3):
            continue
        if m.group(1):
            depth -= 1
            if depth == 0:
                return m.end()
        else:
            depth += 1
    raise ValueError(f'unclosed <{tag}> at {start}')


def _children(html, start):
    """[(a, b)] spans of the direct child elements of the element opened at start; and its end."""
    end = _close(html, start, 'list')
    inner0 = html.index('>', start) + 1
    out, i = [], inner0
    while True:
        m = TAG.search(html, i, end)
        if not m or m.group(1):   # the list's own close tag
            break
        b = m.end() if (m.group(2).lower() in VOID or m.group(3)) else _close(html, m.start(), m.group(2))
        out.append((m.start(), b))
        i = b
    return out, end


def _section(html, sid):
    """(a, b) of <section ... id="sid"> ... </section>, or None."""
    m = re.search(r'<section\b[^>]*\bid="' + re.escape(sid) + r'"', html)
    return (m.start(), _close(html, m.start(), 'section')) if m else None


def _first(pat, s):
    m = re.search(pat, s)
    return m.group(0) if m else ''


def stub(item, pv):
    """A Premium card's stand-in: its tag, class and filter attributes, the team chip, the market
    label and the start time (public schedule facts), never the trend, the record or the bet."""
    open_tag = re.match(r'<([a-zA-Z0-9]+)([^>]*)>', item)
    tag, attrs = open_tag.group(1), open_tag.group(2)
    keep = ''.join(f' {k}="{v}"' for k, v in re.findall(r'\s([a-z-]+)="([^"]*)"', attrs) if k in KEEP_ATTRS)
    team = _first(r'<a class="gm-team"[^>]*>.*?</a>', item)
    inner = ''
    if 'tt-card' in attrs:   # a Team Trend: the team, its market, the game
        mk = _first(r'<span class="tt-mkt">[^<]*</span>', item)
        tm = _first(r'<span class="tr-time">[^<]*</span>', item)
        mt = _first(r'<span class="tr-match">[^<]*</span>', item)
        inner = (f'<div class="tr-top">{team}</div><div class="tr-rec">{mk}</div>'
                 f'<div class="tr-rows"><div class="tr-row">{tm}{mt}</div></div>')
    elif 'mx-ltc' in attrs:   # a League Trend: its market tag
        inner = '<div class="tr-top">' + _first(r'<span class="lt-tag">[^<]*</span>', item) + '</div>'
    elif tag == 'li':   # a streak: the team
        inner = team
    else:   # a Matchup Trend card: its market
        inner = _first(r'<h4 class="mx-tn">[^<]*</h4>', item)
    return f'<{tag}{keep} data-pv="{pv}">{inner}</{tag}>'


TEAM_LISTS = (   # team pages (stage 3, Dec 11): Current Streaks and Team Trends sit in #tp-streaks
    ('team.streaks', re.compile(r'<ul class="mx-list">'), 'tp-streaks'),
    ('team.trends', re.compile(r'<div class="tr-cards tt-cards">'), 'tp-streaks'),
)


def split_team(html):
    """(public html, {pv: real card html}) for one team page body."""
    return split_h2h(html, TEAM_LISTS)


def split_h2h(html, lists=H2H_LISTS):
    """(public html, {pv: real card html}) for one matchup page body."""
    items = {}
    cuts = []   # (a, b, replacement)
    for kind, opener, sid in lists:
        sec = _section(html, sid)
        if not sec:
            continue
        n, free = 0, free_count(kind)
        for m in opener.finditer(html, sec[0], sec[1]):
            kids, _ = _children(html, m.start())
            for a, b in kids:
                n += 1
                if n <= free:
                    continue
                real = html[a:b]
                pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
                items[pv] = real
                cuts.append((a, b, stub(real, pv)))
    for a, b, rep in sorted(cuts, reverse=True):
        html = html[:a] + rep + html[b:]
    return html, items


def bundle_path(folder, slug):
    return os.path.join(OUT, 'h2h', folder, slug + '.json')


def bundle_ok(folder, slug, public_html):
    """True when this page's bundle has every Premium card its body stands in for."""
    want = set(re.findall(r'data-pv="([0-9a-f]+)"', public_html))
    if not want:
        return True
    try:
        with open(bundle_path(folder, slug), encoding='utf-8') as f:
            return want <= set((json.load(f).get('items') or {}).keys())
    except (OSError, ValueError):
        return False


def write_bundle(folder, slug, items):
    """Writes (or removes, when there's nothing Premium) a page's bundle."""
    p = bundle_path(folder, slug)
    if not items:
        if os.path.exists(p):
            os.remove(p)
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({'items': items}, f, ensure_ascii=False, separators=(',', ':'))


def write_fragment(folder, slug, season, html):
    """A past season's team page sections (Premium, stage 3): premium/h2h/{folder}/{slug}/season-{season}.json."""
    p = os.path.join(OUT, 'h2h', folder, slug, f'season-{season}.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({'html': html}, f, ensure_ascii=False, separators=(',', ':'))
