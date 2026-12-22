"""
/about/: "Why Run To Your Bets" (Chris, Dec 8: project About RTYB). Chris's own
story in his words, from content/about.md (front matter: title, description,
lead), in the Betting Guides' article style (purple section headers, 720px
body). Linked from the footer's Run To Your Bets column and the avatar menu.
Dec 11 (Chris): a big gold icon tile on each section heading, "How the data works" as cards
(each bullet's bold name is the card title), one pull quote after "Your bets, your rules",
Free and Premium as two plan cards, and a right rail on desktop (Jump to, Free or Premium,
The Running Tab, Where to go next; sticky); on phones the rail stacks under the story.
"""
import html
import json
import os
import re

import html as _h

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'content', 'about.md')
SLUG = 'about'


def live():
    """False while content/about.md says `status: hidden` (Chris, Dec 8: hidden until his
    edited version): the page still builds, noindexed, with no footer or avatar link."""
    try:
        with open(SRC, encoding='utf-8') as f:
            head = f.read().split('---', 2)[1]
    except (OSError, IndexError):
        return False
    return not re.search(r'^status:\s*hidden\s*$', head, re.M)


def ld(meta):
    return ('<script type="application/ld+json">' + json.dumps({
        '@context': 'https://schema.org', '@type': 'AboutPage', 'name': meta['title'],
        'description': meta['description'], 'publisher': {'@type': 'Organization', 'name': 'Run To Your Bets'}}) + '</script>')


# stroke icons, 24-unit grid, currentColor (Chris, Dec 11)
ICONS = {
    'why': '<circle cx="12" cy="14" r="7"/><path d="M12 14l3-3M10 3h4M12 3v4M18.5 7.5l1.5-1.5"/>',
    'convenience': '<path d="M5 8h14l-1 12H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    'data': '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    'rules': '<path d="M3 8a2 2 0 0 0 0 4v4h18v-4a2 2 0 0 1 0-4V4H3z"/><path d="M14 4v16" stroke-dasharray="2 2"/>',
    'plans': '<path d="M3 8l4 4 5-7 5 7 4-4-2 11H5z"/>',
    'next': '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    'stats': '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
    'trends': '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    'due': '<path d="M12 3v18M5 8h14M5 8l-3 6h6zM19 8l-3 6h6z"/>',
    'combos': '<circle cx="9" cy="12" r="5"/><circle cx="15" cy="12" r="5"/>',
    'conferences': '<path d="M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6"/>',
    'picks': '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
}
SECTION_ICONS = ['why', 'convenience', 'data', 'rules', 'plans', 'next']
CARD_ICONS = {'stats': 'stats', 'trends': 'trends', 'due': 'due', 'combos': 'combos', 'conferences': 'conferences', 'line': 'picks', 'how': 'mail'}
QUOTE_AFTER = 'Your bets, your rules'
QUOTE = "That's why they call it gambling and not winning."


def svg(key, size=24):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</svg>')


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', _h.unescape(t).lower()).strip('-')


def dress(content):
    """The guide HTML -> sections with icon headings, cards, the quote and plan cards; also the Jump to list."""
    # [name@site](mailto:...) links (the guides' Markdown only links site paths): Chris's email (Dec 11)
    content = re.sub(r'\[([^\]\s]+@[^\]\s]+)\]\(mailto:([^)\s]+)\)', r'<a class="ab-mail" href="mailto:\2">\1</a>', content)
    parts = re.split(r'(<h2 class="gd-sh">.*?</h2>)', content)
    out, jump, n = [parts[0]], [], 0
    for i in range(1, len(parts), 2):
        title = re.sub(r'<[^>]+>', '', parts[i])
        body = parts[i + 1]
        key = SECTION_ICONS[min(n, len(SECTION_ICONS) - 1)]
        sid = slug(title)
        nxt = title.startswith('Where to go next')
        if not nxt:
            jump.append((sid, title, key))
        head = (f'<h2 class="gd-sh ab-h" id="{sid}"><span class="ab-ic" aria-hidden="true">{svg(key, 26)}</span>'
                f'<span>{title}</span></h2>')
        if title == 'How the data works':
            body = re.sub(r'<ul>(.*?)</ul>', lambda m: cards(m.group(1)), body, count=1, flags=re.S)
        if title == 'Free and Premium':
            body = re.sub(r'<ul>(.*?)</ul>', lambda m: plans(m.group(1)), body, count=1, flags=re.S)
        if title == QUOTE_AFTER:
            body = body.rstrip() + f'\n<figure class="ab-quote"><blockquote>&ldquo;{_h.escape(QUOTE)}&rdquo;</blockquote></figure>\n'
        cls = 'ab-sec ab-next' if nxt else 'ab-sec'
        out.append(f'<section class="{cls}">{head}{body}</section>')
        n += 1
    return ''.join(out), jump


def cards(items):
    lis = re.findall(r'<li>(.*?)</li>', items, re.S)
    out = []
    for li in lis:
        m = re.match(r'<strong>(.*?):</strong>\s*(.*)', li, re.S)
        if not m:
            continue
        name, text = m.group(1), m.group(2)
        key = CARD_ICONS.get(slug(name).split('-')[0], 'stats')
        out.append(f'<div class="ab-card"><div class="ab-card-h"><span class="ab-cic" aria-hidden="true">{svg(key, 24)}</span>'
                   f'<h3>{name}</h3></div><p>{text}</p></div>')
    return f'<div class="ab-cards">{"".join(out)}</div>'


def plans(items):
    lis = re.findall(r'<li>(.*?)</li>', items, re.S)
    out = []
    for i, li in enumerate(lis):
        m = re.match(r'<strong>(.*?):</strong>\s*(.*?)\s*(<a [^>]*>)(.*?)</a>\s*$', li, re.S)
        if not m:
            continue
        name, text, a, label = m.groups()
        prem = i == 1
        a = a.replace('<a ', f'<a class="{"btn-gold" if prem else "btn-ghost"} ab-plan-btn" ', 1)
        out.append(f'<div class="ab-plan{" prem" if prem else ""}"><div class="ab-card-h"><span class="ab-cic" aria-hidden="true">'
                   f'{svg("plans" if prem else "stats", 24)}</span><h3>{name}</h3></div><p>{text}</p>{a}{label}</a></div>')
    return f'<div class="ab-plans">{"".join(out)}</div>'


def howto_box(root):
    """The RTYB 101 box (Chris, Dec 11), once /how-to-use/ is live."""
    import howto_page
    if not howto_page.is_live():
        return ''
    return (f'<div class="ab-box ab-learn"><div class="ab-box-h"><span class="ab-cic" aria-hidden="true">{howto_page.svg("cap", 22)}</span>New here? RTYB 101</div>'
            f'<p>Every page in a few quick steps, plus my tips.</p><a class="ab-learn-go" href="{root}how-to-use/">How to use Run To Your Bets</a></div>')


def rail(jump, root, nxt_html):
    j = ''.join(f'<li><a href="#{sid}"><span class="ab-ric" aria-hidden="true">{svg(k, 18)}</span>{t}</a></li>' for sid, t, k in jump)
    return (f'<aside class="ab-rail" aria-label="On this page">'
            f'<div class="ab-box ab-jump"><div class="ab-box-k">Jump to</div><ul>{j}</ul></div>'
            f'{howto_box(root)}'
            f'<div class="ab-box ab-prem"><div class="ab-box-h"><span class="ab-cic" aria-hidden="true">{svg("plans", 22)}</span>Free or Premium</div>'
            f'<p>Free: the core data, matchups and odds, plus a few trends, streaks and picks a day. Premium: every trend, streak and pick.</p>'
            f'<a class="btn-ghost" href="{root}login/">Create a free account</a><a class="btn-gold" href="{root}pricing/">See the plans</a></div>'
            + (f'<div class="ab-box"><div class="ab-box-h"><span class="ab-cic" aria-hidden="true">{svg("mail", 22)}</span>The Running Tab</div>'
            f'<p>How I handicap the board each week. Free.</p><a class="btn-gold" href="#running-tab">Subscribe free</a></div>' if __import__('signup').ON else '') +
            f'<div class="ab-box ab-rnext"><div class="ab-box-h"><span class="ab-cic" aria-hidden="true">{svg("next", 22)}</span>Where to go next</div>{nxt_html}</div>'
            f'</aside>')


def write(page, status, logo_svg):
    import daily
    import guides
    with open(SRC, encoding='utf-8') as f:
        meta, body = daily.parse(f.read())
    root = '../'
    lead = f'<p class="lead">{html.escape(meta["lead"])}</p>' if meta.get('lead') else ''
    content = guides.guide_html(body, root)
    content, jump = dress(content)
    m = re.search(r'<div class="gd-pills">.*?</div>(?=</section>)', content, re.S)
    out = (f'<article class="hp-sec gd-page ab-page"><h1>{html.escape(meta["title"])}</h1>{lead}'
           f'<div class="ab-grid"><div class="dp-body">{content}</div>{rail(jump, root, m.group(0) if m else "")}</div>{ld(meta)}</article>')
    doc = page(f'{meta["title"]} | Run To Your Bets', meta['description'], out, status, depth=root, noindex=not live()).replace('__LOGO_SVG__', logo_svg)
    os.makedirs(os.path.join(ROOT, SLUG), exist_ok=True)
    with open(os.path.join(ROOT, SLUG, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(doc)
