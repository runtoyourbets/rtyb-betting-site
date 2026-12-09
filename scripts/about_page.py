"""
/about/: "Why Run To Your Bets" (Chris, Dec 8: project About RTYB). Chris's own
story in his words, from content/about.md (front matter: title, description,
lead), in the Betting Guides' article style (purple section headers, 720px
body). Linked from the footer's Run To Your Bets column and the avatar menu.
The "How to use each feature" section fills in feature by feature.
"""
import html
import json
import os

import daily
import guides

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'content', 'about.md')
SLUG = 'about'


def ld(meta):
    return ('<script type="application/ld+json">' + json.dumps({
        '@context': 'https://schema.org', '@type': 'AboutPage', 'name': meta['title'],
        'description': meta['description'], 'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets'}}) + '</script>')


def write(page, status, logo_svg):
    with open(SRC, encoding='utf-8') as f:
        meta, body = daily.parse(f.read())
    root = '../'
    lead = f'<p class="lead">{html.escape(meta["lead"])}</p>' if meta.get('lead') else ''
    content = guides.guide_html(body, root)
    out = (f'<article class="hp-sec gd-page ab-page"><h1>{html.escape(meta["title"])}</h1>{lead}'
           f'<div class="dp-body">{content}</div>{ld(meta)}</article>')
    doc = page(f'{meta["title"]} | Run To Your Bets', meta['description'], out, status, depth=root).replace('__LOGO_SVG__', logo_svg)
    os.makedirs(os.path.join(ROOT, SLUG), exist_ok=True)
    with open(os.path.join(ROOT, SLUG, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(doc)
