"""
/betting-staff/ (Chris, Dec 17): the Run To Your Bets Betting Staff's author page. The staff writes Run It Back every
night, plus any Best Bet (or later article) set to author "staff". Bylines: CD covers the pros, Donovan James (DJ)
college sports (best_bets.AUTHORS); both are pen names, so no bio here invents a career.
"""
import html
import json
import os
import sys
from datetime import date as Date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = 'betting-staff/'
TITLE = 'Run To Your Bets Betting Staff: Run It Back & Betting Articles | Run To Your Bets'
DESC = ('The Run To Your Bets Betting Staff writes Run It Back every morning: last night\'s covers, bad beats and swings, '
        'from our own results database. Every staff article in one place.')
RB_SHOWN = 30


def body(root, now_utc):
    import best_bets
    import run_it_back
    esc = html.escape
    nights = run_it_back.live_nights()
    lis = ''.join(f'<li><a href="{root}{run_it_back.HUB}{d["night"]}/"><span class="bs-when">'
                  f'{esc(Date.fromisoformat(d["night"]).strftime("%a, %b %-d"))}</span> {esc(d["headline"])}</a></li>'
                  for d in nights[:RB_SHOWN])
    rb = (f'<section class="bb-sec"><h2 class="bb-h2">Run It Back</h2><ul class="bs-list">{lis}</ul>'
          + (f'<a class="bb-more" href="{root}{run_it_back.HUB}">Every night &rarr;</a>' if len(nights) > RB_SHOWN else '')
          + '</section>') if nights else ''
    arts = [a for a in best_bets.load() if best_bets.is_live(a, now_utc) and best_bets.author_of(a) == 'staff']
    bb = (f'<section class="bb-sec"><h2 class="bb-h2">Best Bets</h2><div class="bb-grid bb-grid-3">'
          + ''.join(best_bets.card_html(a, root, now_utc) for a in arts) + '</div></section>') if arts else ''
    try:
        import seo
        base = seo.site_url()
    except Exception:   # noqa: BLE001
        base = 'https://runtoyourbets.com/'
    ld = {'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': base + DIR,
          'mainEntity': {'@type': 'Organization', 'name': best_bets.STAFF, 'url': base + DIR,
                         'parentOrganization': {'@type': 'Organization', 'name': 'Run To Your Bets', 'url': base}}}
    au = best_bets.AUTHORS
    return (f'<div class="bb-hub bb-author"><h1 class="pv-h1 bb-hub-h1">RTYB Betting Staff</h1>'
            f'{rb}{bb}'
            '<section class="bb-sec pv-body bb-au-about"><h2>About the Betting Staff</h2>'
            '<p>The Run To Your Bets Betting Staff writes Run It Back every morning: what cashed, what didn&rsquo;t and the swings '
            'that decided it, built from the same results database as the rest of the site. Parts of each recap are drafted with AI '
            'from our numbers, and every number is checked against the results before it posts.</p>'
            f'<p>Best Bets have their own bylines: <a href="{root}{au["cd"]["dir"]}">CD</a> covers the pros and '
            f'<a href="{root}{au["dj"]["dir"]}">Donovan James (DJ)</a> covers college sports and the pros, and '
            f'<a href="{root}{au["tom"]["dir"]}">Tom Andersen</a> covers basketball and hockey. '
            f'<a href="{root}about/">Read the story behind Run To Your Bets</a> or <a href="{root}contact/">get in touch</a>.</p></section>'
            '<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p>'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script></div>')
