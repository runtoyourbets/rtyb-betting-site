"""
RTYB 101 (Chris, Dec 10): the site's learning mark. A teal "RTYB 101" pill (the logo's
stopwatch in a graduation cap) next to a page's title opens a short how-to for that page:
a title, up to 6 steps and optional tips. Chris writes them in admin (How to use tab;
worker /rtyb101/save commits content/rtyb101.json).

content/rtyb101.json: pages.{key} = the draft (label, show, new, title, steps, tips) plus
`live`, the published copy (null: not on the site). The build writes assets/rtyb101.json
(each page's live copy, and its draft for ?rtyb101=draft previews); the pill and window
are scripts/rtyb101_client.js (part of assets/access.js), styled by template.html's .r101-*
rules with the --learn tokens. Teal is for learning only (never a button that sells, never a
result).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content', 'rtyb101.json')
ASSET = os.path.join(ROOT, 'assets', 'rtyb101.json')
# the page keys the client knows (rtyb101_client.js pageKey)
PAGES = ('hub', 'odds', 'matchups', 'picks', 'trends', 'streaks', 'due', 'stats', 'splits', 'days', 'combos',
         'teams', 'team', 'matchup', 'conferences', 'futures', 'parlays', 'linemoves', 'power', 'letitride', 'suddendeath', 'betsize', 'parlaycalc', 'roundrobin')   # linemoves: /line-moves/ and each sport's (Chris, Dec 21)   # futures: the /futures/ index only (Chris, Dec 15)
MAX_STEPS, MAX_TIPS, MAX_TITLE, MAX_TEXT = 6, 4, 80, 240
FIELDS = ('show', 'new', 'title', 'steps', 'tips')
# the all-sports index pages that can carry the pill (Chris, Dec 11): on only when listed in on_index
INDEX_PAGES = ('picks', 'trends', 'streaks', 'matchups', 'odds', 'stats')


def load(path=CONTENT):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'pages': {}}


def clean_page(p):
    """One page's content cut to the limits (what the worker also enforces)."""
    def txt(x, n):
        return str(x or '').strip()[:n]
    steps = [{'title': txt(s.get('title'), MAX_TITLE), 'text': txt(s.get('text'), MAX_TEXT),
              'sports': [str(x) for x in (s.get('sports') or []) if isinstance(x, str)][:8]}
             for s in (p.get('steps') or [])[:MAX_STEPS] if isinstance(s, dict) and (s.get('title') or s.get('text'))]
    tips = [{'text': txt(t.get('text'), MAX_TEXT), 'sports': [str(x) for x in (t.get('sports') or []) if isinstance(x, str)][:8]}
            for t in (p.get('tips') or [])[:MAX_TIPS] if isinstance(t, dict) and t.get('text')]
    return {'show': bool(p.get('show', True)), 'new': bool(p.get('new', True)), 'title': txt(p.get('title'), MAX_TITLE),
            'steps': steps, 'tips': tips}


def asset(doc=None):
    """{page: {live, draft}}: what the site reads."""
    doc = doc or load()
    out = {}
    for key, p in (doc.get('pages') or {}).items():
        if key not in PAGES:
            continue
        live = p.get('live')
        out[key] = {'live': clean_page(live) if isinstance(live, dict) else None, 'draft': clean_page(p)}
    out['_on_index'] = [k for k in (doc.get('on_index') or []) if k in INDEX_PAGES]
    return out


def write_asset(root=ROOT):
    with open(os.path.join(root, 'assets', 'rtyb101.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(asset(), f, ensure_ascii=False, separators=(',', ':'))
