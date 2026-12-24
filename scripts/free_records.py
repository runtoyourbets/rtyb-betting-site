"""The free team table (Chris, Dec 24): on each Teams index and every conference
page's Standings, one segment and market is open to everyone, every team, sortable:
its record and rate this season. Written into the page (search engines and AI
crawlers read it without running scripts); assets/sport.js draws the same table
over it (#sportApp data-free="1h|ats"). Any other segment, market, side, season
or Today shows the first 5 and the Premium bar (toplock_client.js).

FREE is the shared config: every sport's open view. Finals only, like the team
pages' Season Markets."""
import html as _html

import seo_text
import sports

FREE = {'nhl': ('1p', 'total'), 'mlb': ('1i', 'rfi'), 'ncaabase': ('game', 'ml')}
DEFAULT = ('1h', 'ats')
# (the market in words, the column over the rate, the record's letters)
WORDS = {'nhl': ('1st Period Over 1.5', 'Over %', 'O-U'), 'mlb': ('NRFI', 'NRFI %', 'N-Y'),
         'ncaabase': ('Moneyline', 'Win %', 'W-L-P')}
WORDS_DEFAULT = ('1st Half ATS', 'Cover %', 'W-L-P')
MIN_GAMES = 5

esc = _html.escape


def spec(key):
    return FREE.get(key, DEFAULT)


def attr(key):
    return ' data-free="%s|%s"' % spec(key)


def words(key):
    return WORDS.get(key, WORDS_DEFAULT)


def rows(sp, doc, keys=None):
    """[(team key, Agg)], best rate first (then more games, then the name), as sport.js sorts it."""
    k, m = spec(sp['key'])
    teams = doc.get('teams') or {}
    keys = [t for t in (teams if keys is None else keys) if t in teams]
    by = {t: [] for t in keys}
    for _, day in sorted((doc.get('games') or {}).items()):
        for g in day:
            if g.get('state') != 'final' or not g.get('res'):
                continue
            for t in (g.get('away'), g.get('home')):
                if t in by:
                    by[t].append(g)
    out = [(t, seo_text.Agg(by[t], k, m, t)) for t in keys]

    def order(x):
        a, name = x[1], seo_text.team_name(sp, teams[x[0]]) or ''
        d = a.w + a.l
        return (d == 0, -(a.w / d) if d else 0, -a.gp, name.lower())
    return sorted(out, key=order)


def played(rs):
    return any(a.gp for _, a in rs)


def table(sp, doc, rs, badge, url):
    """The table's HTML; badge(key) and url(key) are the caller's."""
    word, rate, letters = words(sp['key'])
    teams, body = doc['teams'], ''
    college = sp['key'] in sports.COLLEGE

    def link(t, name):   # no page yet: the name alone
        return f'<a class="tl-name" href="{url(t)}">{name}</a>' if url(t) else f'<span class="tl-name">{name}</span>'
    for t, a in rs:
        x = teams[t]
        full, short = (x.get('short') or x['name'], x.get('short') or x['name']) if college else (x['name'], x.get('short') or x['name'])
        name = esc(full) if full == short else f'<span class="tn-full">{esc(full)}</span><span class="tn-short">{esc(short)}</span>'
        pct = f'{a.pct}%' if a.pct is not None else '-'
        body += (f'<tr class="tl-row"><td class="team-cell"><span class="tl-team">{badge(t)}<span class="tl-nm">'
                 f'{link(t, name)}</span></span></td>'
                 f'<td class="num">{a.rec() if a.gp else "-"}</td><td class="num">{pct}</td></tr>')
    return (f'<div class="st-card tl-card tl-free"><table id="leagueTable" class="tl-table"><thead><tr><th>Team</th>'
            f'<th class="num">{esc(word)} <span class="tl-th2">({letters})</span></th><th class="num">{rate}</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def _list(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def summary(sp, doc, rs, url, season):
    """Three or four sentences from the table's own numbers; '' before enough games."""
    key, teams = sp['key'], doc['teams']
    good = [(t, a) for t, a in rs if a.pct is not None and a.gp >= MIN_GAMES]
    if len(good) < 8:
        return ''
    college = key in sports.COLLEGE
    the = '' if college else 'the '
    label = sports.seo_name(sp)

    def nm(t):
        return f'{the}<a href="{url(t)}">{esc(seo_text.team_name(sp, teams[t]))}</a>'

    def one(x):
        return f'{nm(x[0])} at {x[1].pct}% ({x[1].rec()})'
    top, low = _list([one(x) for x in good[:3]]), _list([one(x) for x in good[::-1][:3]])
    over = sum(1 for _, a in good if a.w > a.l)
    n = len(good)
    if key == 'nhl':
        s = [f'The best 1st period Over 1.5 records in {season}: {top}.', f'The lowest: {low}.',
             f'{over} of the {n} teams have gone Over 1.5 in more than half of their 1st periods.']
        head = 'NHL 1st Period Over 1.5 Records by Team'
    elif key == 'mlb':
        s = [f'The best NRFI records in {season}: {top}.', f'The lowest: {low}.',
             f'{over} of the {n} teams had a scoreless 1st inning in more than half of their games.']
        head = 'MLB NRFI Records by Team'
    elif key == 'ncaabase':
        s = [f'The best moneyline records in {season}: {top}.', f'{over} of the {n} teams with {MIN_GAMES}+ lined games won more than they lost.']
        head = 'College Baseball Moneyline Records by Team'
    else:
        s = [f'The best {label} 1st half records against the spread in {season}: {top}.', f'The worst: {low}.',
             f'{over} of the {n} teams have covered the 1st half spread more often than not.']
        head = f'{label} 1st Half ATS Records by Team'
    return (f'<section class="fr-sec tl-sum"><div class="fr-head"><h2>{esc(head)}</h2></div><p>{" ".join(s)}</p>'
            + ('<p class="tl-note">Finished games only' + ('.' if key in ('nhl', 'mlb') else ', with a line. Pushes stay out of the %.') + '</p></section>'))
