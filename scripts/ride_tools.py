"""The betting tools (Chris, Dec 28): the hub (/betting-tools/), Let It Ride, the Bet Size Simulator, a page a system, and
Sudden Death (/futures/sudden-death/).
Let It Ride: what a bet becomes if every win rides on the next one: count the wins, hit a goal, or replay a real team's
streak at the prices the books posted, with a max wager field (0 = none) and a gold box for what a house limit leaves.
Bet Size Simulator: flat, Martingale, Fibonacci and Paroli on the same bets, a real team's season or your own numbers.
Both read assets/ride/{slug}.json: every team's games this season, each bet's payout per $1 (1000 = even money,
-1000 lost, 0 a push, null no price), the bet and the fade. The calculators are open to everyone; picking a real team
takes a free account (config actions ride-real), but a guest can replay the biggest ride.
Everything is drawn by scripts/ride_client.js (assets/ride.js). Look-backs and arithmetic only: never "bet this tonight".
"""
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = os.path.join(ROOT, 'scripts', 'ride_client.js')
OUT = os.path.join(ROOT, 'assets', 'ride')
esc = html.escape
HUB = 'betting-tools/'   # Chris, Dec 28: one Betting Tools page; the new tools live under it
LIR, BSS, SDC = HUB + 'let-it-ride/', HUB + 'bet-size-simulator/', 'futures/sudden-death/'
MYL = HUB + 'make-your-own-line/'   # scripts/power_ratings.py
MAR, FIB, PAR = HUB + 'martingale-calculator/', HUB + 'fibonacci-calculator/', HUB + 'paroli-calculator/'
PLC, RRC, PAY = 'parlays/parlay-calculator/', 'parlays/round-robin-calculator/', 'parlays/payouts/'   # they stay under Parlays
OLD = {'let-it-ride/': LIR, 'bet-size-simulator/': BSS}   # the first night's addresses forward
# page -> (name, the hub card's line, its icon)
CARDS = {
    LIR: ('Let It Ride', 'What your bet becomes if every win rides on the next one. Play back real streaks.', '<path d="M4 17l5-5 4 4 7-8"/><path d="M15 8h5v5"/>'),
    SDC: ('Sudden Death', 'Take the future or roll the moneyline? NFL playoffs, CFP and March Madness.', '<path d="M7 4h10v4a5 5 0 0 1-10 0z"/><path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 13v4M8 20h8"/>'),
    MYL: ('Make Your Own Line', 'Pick two teams, move our power ratings and see your spread and total.', '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>'),
    BSS: ('Bet Size Simulator', 'Four ways to size the same bets, side by side.', '<path d="M5 20V11M10 20V5M15 20v-8M20 20V8"/>'),
    MAR: ('Martingale', 'Double after a loss. See your next bet and when it blows up.', '<path d="M4 20h4v-3H4zM10 20h4v-7h-4zM16 20h4V5h-4z"/>'),
    FIB: ('Fibonacci', 'Climb 1, 1, 2, 3, 5, 8 after losses. Step back two after a win.', '<path d="M12 12a2 2 0 1 1 2 2 4 4 0 0 1-4-4 6 6 0 0 1 6-6 8 8 0 0 1 4 12"/>'),
    PAR: ('Paroli', 'Double after a win. Three straight and you take the money.', '<path d="M4 16l5-5 3 3 8-9"/><path d="M14 5h6v6"/><path d="M4 21h16"/>'),
    PLC: ('Parlay Calculator', 'What any parlay pays, the true odds and how much the book keeps.', '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>'),
    RRC: ('Round Robin Calculator', 'Every ticket, the cost and what comes back when some legs lose.', '<circle cx="12" cy="12" r="8"/><path d="M12 4v16M4 12h16"/>'),
    PAY: ('Parlay Payouts', 'What 2 to 10 team parlays pay, next to the true odds.', '<path d="M4 6h16M4 12h16M4 18h16M10 6v12"/>'),
}
HUB_GROUPS = [('Streaks and futures', 'Ride a hot team, or a whole playoff run.', [LIR, SDC]),
              ('Lines', 'Build your own number, then check it against the books.', [MYL]),   # Chris, Dec 29
              ('Bet sizing', 'Same bets, different amounts. See what each system does to your bankroll.', [BSS, MAR, FIB, PAR]),
              ('Parlays', 'Price the ticket before you bet it.', [PLC, RRC, PAY])]
# sport -> its segments, first one first
SEGS = {'nhl': ('1p', 'game'), 'mlb': ('1i', 'f5', 'game'), 'nba': ('1q', '1h', 'game'), 'wnba': ('1q', '1h', 'game'),
        'nfl': ('1q', '1h', 'game'), 'ncaaf': ('1q', '1h', 'game'), 'ncaab': ('1h', 'game')}
SEG = {'1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5', '1q': '1st Quarter', '1h': '1st Half', 'game': 'Game'}
# A typical max wager: (spread, moneyline, total), read Dec 28, 2026. Never name a book or prediction market on these pages
# (Chris, Dec 28); a market with none here uses $1,000
LIMITS = {'nhl': {'1p': (500, 500, 500), 'game': (3000, 6000, 6000)},
          'nba': {'1q': (1000, 1000, 1000), '1h': (3000, 3000, 3000), 'game': (30000, 10000, 5000)},
          'nfl': {'1h': (5000, 2500, 2500), 'game': (50000, 20000, 20000)},
          'ncaaf': {'1h': (5000, 2500, 2500), 'game': (25000, 5000, 10000)},
          'mlb': {'f5': (1000, 1500, 1000), 'game': (10000, 15000, 10000)},
          'wnba': {'1q': (1000, 1000, 0), '1h': (1000, 1000, 1000), 'game': (1000, 1000, 1000)},
          'ncaab': {'1h': (1000, 1000, 500), 'game': (5000, 2000, 1000)}}


def spread_word(key):
    return {'nhl': 'Puck Line', 'mlb': 'Run Line'}.get(key, 'spread')


def bets_of(key):
    """[(segment, market, side, label)]: every bet a team's games are kept for."""
    out = []
    for s in SEGS[key]:
        if s == '1i':
            out += [(s, 'rfi', 'U', 'NRFI'), (s, 'rfi', 'O', 'YRFI')]
            continue
        out.append((s, 'su', 'W', f'{SEG[s]} moneyline'))
        if not (key == 'nhl' and s == '1p'):   # the 1st period has no puck line
            out.append((s, 'ats', 'W', f'{SEG[s]} {spread_word(key)}'))
        out += [(s, 'tot', 'O', f'{SEG[s]} Over'), (s, 'tot', 'U', f'{SEG[s]} Under')]
    return out


def limit_of(key, seg, mk):
    row = (LIMITS.get(key) or {}).get(seg)
    return row[{'ats': 0, 'su': 1}.get(mk, 2)] if row else 0


def sport_doc(sp):
    """One sport's file: {name, label, bets: [[label, market, typical limit]], teams: {slug: [name, [[day, opponent, bet 1's payout,
    its fade's, bet 2's...]]]}} for the latest season with games, regular season only."""
    import recaps as R
    key = sp['key']
    games = [x for x in R._games(sp['slug']) if x.get('as') is not None and x.get('hs') is not None and not x.get('post')
             and x.get('state') == 'final' and (x.get('res') or x.get('fr'))]
    if not games:
        return None
    games.sort(key=lambda x: (x['start'], str(x.get('id'))))
    T = R._teams({'_slug': sp['slug']})
    bets = bets_of(key)
    cents = lambda v: None if v is None else int(round(v * 1000))
    teams = {}
    for x in games:
        day = R._day(x)
        for j, side in enumerate(('away', 'home')):
            t = x[side]
            if t not in T:
                continue
            opp = x['home' if side == 'away' else 'away']
            on = T.get(opp, {}).get('short') or x.get(('home' if side == 'away' else 'away') + 'Name') or opp
            row = [f'{day.month}/{day.day}', ('@ ' if side == 'away' else 'vs ') + on]
            for s, mk, bet, _ in bets:
                r = R._seg(x, s) or {}
                u = (r.get('u') or {}).get(mk)
                if not u or r.get(mk) is None or u[0] is None or u[1] is None:
                    row += [None, None]
                elif mk in ('tot', 'rfi'):   # the first number is the Over's (YRFI's)
                    row += [cents(u[0]), cents(u[1])] if bet == 'O' else [cents(u[1]), cents(u[0])]
                else:
                    row += [cents(u[j]), cents(u[1 - j])]
            if any(v is not None for v in row[2:]):
                teams.setdefault(t, [T[t].get('short') or T[t].get('name') or t, []])[1].append(row)
    if not teams:
        return None
    return {'name': sports.seo_name(sp), 'when': 'this season' if sports.in_season(sp) else 'last season', 'through': f'{R._day(games[-1]).strftime("%b")} {R._day(games[-1]).day}',
            'bets': [[lab, mk, limit_of(key, s, mk)] for s, mk, _b, lab in bets], 'teams': dict(sorted(teams.items()))}


def runs(rows, i):
    """A team's winning runs on bet i: [(games, the game that ended it, None when still alive, or 'gap' for a game with no price)].
    A push neither adds to a run nor ends it."""
    out, run = [], []
    for z in rows:
        v = z[2 + 2 * i]
        if v is None:
            if run:
                out.append((run, 'gap'))
            run = []
        elif v > 0:
            run.append(z)
        elif v < 0:
            if run:
                out.append((run, z))
            run = []
    if run:
        out.append((run, None))
    return out


def grown(run, i, start=100.0):
    for z in run:
        start *= 1 + z[2 + 2 * i] / 1000
    return start


def top_rides(doc, n=6):
    """The season's biggest: [(amount from $100, team slug, bet index, games, end)], one a team and bet."""
    best = []
    for t, (_, rows) in doc['teams'].items():
        for i in range(len(doc['bets'])):
            rs = [r for r in runs(rows, i) if len(r[0]) >= 4]
            if rs:
                g, end = max(rs, key=lambda r: grown(r[0], i))
                best.append((grown(g, i), t, i, len(g), end))
    best.sort(key=lambda x: (-x[0], x[1], x[2]))
    return best[:n]


_DOCS = {}


def write_data():
    """assets/ride/{slug}.json for every launched sport and assets/ride.js. Returns the sports with a file."""
    os.makedirs(OUT, exist_ok=True)
    _DOCS.clear()
    for sp in sports.SPORTS:
        if not sp.get('launched') or sp['key'] not in SEGS:
            continue
        try:
            doc = sport_doc(sp)
        except Exception as e:   # noqa: BLE001  one sport's data never stops the pages
            print(f'Let It Ride {sp["key"]}: skipped ({e!r})')
            doc = None
        if not doc:
            continue
        _DOCS[sp['slug']] = doc
        save(os.path.join(OUT, sp['slug'] + '.json'), json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    with open(CLIENT, encoding='utf-8') as f:
        save(os.path.join(ROOT, 'assets', 'ride.js'), f.read())
    return list(_DOCS)


def save(path, text):
    try:
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return
    except OSError:
        pass
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def script_tag(root):
    with open(CLIENT, 'rb') as f:
        v = hashlib.sha1(f.read()).hexdigest()[:8]
    return f'<script src="{root}assets/ride.js?v={v}" defer></script>'


def inline(kind, data):
    return f'<script type="application/json" data-{kind}>' + json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'


def crumb(name, root, rel):
    import seo
    base = seo.site_url()
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Betting Tools', 'item': base + HUB},
            {'@type': 'ListItem', 'position': 2, 'name': name, 'item': base + rel}]},
        {'@type': 'WebApplication', 'name': name, 'url': base + rel, 'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Any',
         'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}}]}
    # the tools row above the page is the visible way back (Chris, Dec 29)
    return f'<script type="application/ld+json">{json.dumps(ld).replace("</", "<" + chr(92) + "/")}</script>'


def strip(root, keys, title='Betting tools', line=''):
    """A row of tool pills for any page (Chris, Dec 28: "everything across the site")."""
    pl = ''.join(f'<a class="gd-pill" href="{root}{k}">{esc(CARDS[k][0])}</a>' for k in keys) + f'<a class="gd-pill" href="{root}{HUB}">All betting tools</a>'
    return (f'<section class="lr-strip"><h2>{esc(title)}</h2>' + (f'<p class="lr-p">{esc(line)}</p>' if line else '') + f'<div class="gd-pills">{pl}</div></section>')


def head(h1, sub):
    return f'<div class="ix-head"><h1>{esc(h1)}</h1><p class="ix-sub">{esc(sub)}</p></div>'


def money(v):
    return f'${v:,.0f}'


def faq(items):
    import futures_pages as F
    return F.faq_block(items)


FOOT = ('<p class="dp-21">These are what-ifs, not a plan for tonight. Every betting shop and prediction market sets its own limits, and '
        'they are always changing. 21+ only. Gambling problem? Call <span class="nw">1-800-GAMBLER</span>.</p>')


def order():
    """The sports with a file: in season first, the biggest ride's sport on top."""
    def score(s):
        r = top_rides(_DOCS[s], 1)
        return (_DOCS[s]['when'] != 'this season', -(r[0][0] if r else 0))
    return sorted(_DOCS, key=score)


def tool_sports():
    return [[s, _DOCS[s]['name']] for s in order()]


def ride_words():
    """A sentence on each sport's biggest ride, in the built page (crawlers read it)."""
    out = ''
    for s in order():
        d = _DOCS[s]
        r = top_rides(d, 1)
        if not r:
            continue
        amt, t, i, n, end = r[0]
        tail = 'and it is still alive' if end is None else f'before it lost on {end[0]}' if end != 'gap' else 'before a game with no price'
        out += f'<li><b>{esc(d["name"])}:</b> {esc(d["teams"][t][0])}, {esc(d["bets"][i][0])}. {n} straight {esc(d["when"])}, {tail}. $100 became {money(amt)}.</li>'
    return f'<ul class="lr-ul">{out}</ul>' if out else ''


def ride_page(root):
    qa = [('What does let it ride mean in sports betting?', 'You put the whole payout from one win, your bet and the profit, on the next bet. Keep winning and it grows fast. Lose once and it is all gone.'),
          ('How much does $100 become after 5 straight wins at -110?', f'About {money(100 * (1 + 100 / 110) ** 5)}. You would hit five straight about 1 time in 32.'),
          ('Is letting it ride the same as a parlay?', 'The math is close to the same. The difference is that you can stop, cash out some or shop for a better price between games. A parlay is locked the moment you bet it.'),
          ('Will a sportsbook let you keep letting it ride?', 'Not forever. Every betting shop and prediction market sets its own max wager, and they are always changing. Expect a lower one on quarters, periods and halves, often around $500 to $1,000, and a higher one on full games.')]
    return (f'<div class="lr hp-sec" data-lr-tool="letitride" data-lr-root="{root}">{crumb("Let It Ride Calculator", root, LIR)}{head("Let It Ride Calculator", "Roll every win into the next bet and see where it takes you.")}'
            f'{inline("lr-sports", tool_sports())}<div data-lr-app="ride"><noscript><p>Turn on JavaScript to use the calculator.</p></noscript></div>'
            f'<section class="lr-sec"><h2>Each sport&rsquo;s biggest ride</h2><p class="lr-p">The best run by any team on any bet, rolled over at the prices the books posted. '
            f'No book would take the last few bets at that size.</p>{ride_words()}</section>'
            f'{faq(qa)}{FOOT}</div>{script_tag(root)}')


SYSTEMS = [('Flat', 'Bet the same amount every time.', 'You always know what you can lose, and your record is your record.', "It's slow. No single night changes your month."),
           ('Martingale', 'Double after every loss. Go back to the first bet after a win.', 'Most nights end in a small win.',
            "One long cold streak wipes out all of them. Lose 4 straight at $10 and you're down $150. Lose 6 and it's $630."),
           ('Fibonacci', 'After a loss, move up the line: 1, 1, 2, 3, 5, 8. After a win, move back two.', 'The bets grow slower than Martingale, so your bankroll lasts longer.',
            "One win doesn't get it all back. You need a few."),
           ('Paroli', 'Double after a win. Stop after 3 straight wins, or any loss, and start over.', "You're pressing with money you just won. It loves a hot streak.",
            'Win two and lose the third, and you gave it all back.')]


def sim_page(root):
    links = ['', MAR, FIB, PAR]
    cards = ''.join(f'<div class="st-card lr-sys lr-m{i}"><h3>{f"<a href={chr(34)}{root}{links[i]}{chr(34)}>{n} &rarr;</a>" if links[i] else n}</h3><p>{esc(w)}</p><p><b class="lr-up">Good:</b> {esc(g)}</p><p><b class="lr-dn">Bad:</b> {esc(b)}</p></div>'
                    for i, (n, w, g, b) in enumerate(SYSTEMS))
    qa = [('Does the Martingale system work in sports betting?', 'It wins small a lot and loses big once in a while. If your picks lose at the price you are laying, doubling up loses too, and the bad streak gets here sooner than you think.'),
          ('What is the Paroli system?', 'The opposite of Martingale: you double after a win instead of a loss, up to three wins in a row, then go back to your first bet.'),
          ('What is Fibonacci betting?', 'You size your bets by the Fibonacci numbers: 1, 1, 2, 3, 5, 8. Move up one after a loss and back two after a win.'),
          ('What is the best bet sizing system?', 'None of them turns a losing bet into a winning one. Flat betting is the easiest on your bankroll and the easiest to track, which is why our records count every pick at the same size.')]
    return (f'<div class="lr hp-sec" data-lr-tool="betsize" data-lr-root="{root}">{crumb("Bet Size Simulator", root, BSS)}{head("Bet Size Simulator", "Same bets, four ways to size them: flat, Martingale, Fibonacci and Paroli. See who ends up ahead.")}'
            f'{inline("lr-sports", tool_sports())}<div data-lr-app="sim"><noscript><p>Turn on JavaScript to use the simulator.</p></noscript></div>'
            f'<section class="lr-sec"><h2>What&rsquo;s your next bet?</h2><p class="lr-p">Tap Won or Lost after each game and every system tells you what to bet next.</p><div data-lr-app="next"></div></section>'
            f'<section class="lr-sec"><h2>The four systems</h2><div class="lr-learn">{cards}</div>'
            f'<p class="lr-lead lr-gold">None of these turn a losing bet into a winning one. They only change how it feels on the way.</p></section>{faq(qa)}{FOOT}</div>{script_tag(root)}')


# ---------------------------------------------------------------- Sudden Death

def ptxt(a):
    return f'+{a:,}' if a > 0 else f'{a:,}'


def as_price(mult):
    """A total payout multiple (2.5 = $250 back on $100) as a price."""
    return ptxt(int(round((mult - 1) * 100)) if mult >= 2 else -int(round(100 / (mult - 1))))


def champ_box(kind, c):
    """Last year's champion, both ways (Chris, Dec 28: "show examples of these from last year")."""
    import sudden_death as S
    if not c:
        return ''
    fut, a, rows = 100 * (1 + c['future'] / 100), 100.0, ''
    for i, (rd, opp, p) in enumerate(c['games'], 1):
        a *= 1 + S.payout(p)
        rows += f'<li><i>{i}</i><span>{esc(rd)} vs {esc(opp)} <em>{ptxt(p)}</em></span><b>{money(a)}</b></li>'
    d = abs(fut - a)
    who = esc(c['short'])
    if d < fut * 0.05:
        verdict = f'It was a wash. {"Rolling it" if a > fut else "The future"} paid {money(d)} more.'
    else:
        verdict = f'{"Rolling it" if a > fut else "The future"} paid {money(d)} more.'
    return (f'<article class="st-card lr-champ"><h3>{who}, {esc(c["season"])}</h3><p class="lr-lead">{verdict}</p>'
            f'<div class="lr-vs"><div class="lr-box{" lr-win" if fut >= a else ""}"><span>Future at {ptxt(c["future"])}</span><b>{money(fut)}</b></div>'
            f'<div class="lr-box{" lr-win" if a > fut else ""}"><span>Rolled every game</span><b>{money(a)}</b></div></div>'
            f'<ol class="lr-lad">{rows}</ol><p class="lr-note">$100 on {who} to win {esc(c["title"])}. The future is the price {esc(c["when"])}; '
            f'the moneylines are the best we saved for each game.</p></article>')


def sd_table(kind, t):
    import sudden_death as S
    rows = ''
    for i, x in enumerate(t['teams']):
        m = S.rolled([z[1] for z in x['r']], 1.0)
        f = 1 + S.payout(x['f'])
        q = m / f
        word = 'Roll it' if q > 1.1 else 'Future' if q < 1 / 1.1 else 'Close'
        rows += (f'<tr data-sd-row="{i}"><th scope="row"><button type="button">{esc(x["n"])}</button></th><td>{ptxt(x["f"])}</td><td>{as_price(m)}</td>'
                 f'<td>{word}</td></tr>')
    lead = ('Too early to trust: these get real when the bracket comes out.' if t.get('early') else
            'What each one pays if they win it all. Only as good as our price guesses.')
    return (f'<div class="lr-tabw"><h3>{esc(t["name"])}: both ways, team by team</h3><p class="lr-p">{lead} Tap a team to try it.</p>'
            f'<table class="lr-tab"><thead><tr><th scope="col">Team</th><th scope="col">Future</th><th scope="col">Roll it</th><th scope="col">Pays more</th></tr></thead><tbody>{rows}</tbody></table></div>')


def sd_app(kinds, root, champs=True):
    """The calculator for these tournaments ({kind: tournament}); more than one gets pills."""
    data = {k: {x: v for x, v in t.items() if x != 'champ'} for k, t in kinds.items()}
    first = next(iter(kinds))
    tabs = ''
    if len(kinds) > 1:
        tabs = '<div class="lr-pills" role="group" aria-label="Tournament">' + ''.join(
            f'<button type="button" class="seg-btn" data-sd-kind="{k}" aria-pressed="{"true" if k == first else "false"}">{esc(t["name"])}</button>' for k, t in kinds.items()) + '</div>'
    tables = ''.join(f'<div data-sd-pane="{k}"{"" if k == first else " hidden"}>{sd_table(k, t)}'
                     + (f'<h3 class="lr-h3">Last year&rsquo;s champion</h3>{champ_box(k, t.get("champ"))}' if champs and t.get('champ') else '') + '</div>'
                     for k, t in kinds.items())
    return f'<div class="lr" data-lr-root="{root}">{inline("sd-data", data)}{tabs}<div data-lr-app="sudden"></div>{tables}</div>{script_tag(root)}'


PROS = ('<div class="lr-learn"><div class="st-card lr-sys lr-m1"><h3>Take the future</h3><p><b class="lr-up">Good:</b> One bet, one price, locked today. If your team gets hot, everybody else gets a worse number than you.</p>'
        '<p><b class="lr-dn">Bad:</b> Your money is tied up until the end, and the book keeps a bigger cut on futures than on a single game.</p></div>'
        '<div class="st-card lr-sys lr-m2"><h3>Roll the moneyline</h3><p><b class="lr-up">Good:</b> You can shop every game for the best price, pocket some along the way or stop whenever you want.</p>'
        "<p><b class=\"lr-dn\">Bad:</b> You don't know the prices yet. If your team starts blowing people out, the next moneyline costs more.</p></div></div>")


def sudden_page(root):
    import sudden_death as S
    kinds = S.all_built()
    if not kinds:
        return ''
    qa = [('Is it better to bet a Super Bowl future or roll over the moneyline?', 'It depends on the prices. Last season $100 on the Seahawks at +350 going into the playoffs paid $450. Rolling $100 through their three moneylines paid $345.'),
          ('Why can the future pay more than rolling it over?', 'When a team keeps winning big, every moneyline after that gets more expensive. The future locked its price before any of that happened.'),
          ('When does rolling it over pay more?', 'When your team is an underdog, or close to it, along the way. You also get to shop for the best price each game and stop whenever you want.'),
          ('Why only the NFL, the College Football Playoff and March Madness?', 'One loss ends it in all three, so a future is really a string of single games. The NBA, NHL and MLB play series, so there is no single moneyline to roll each round.')]
    return (f'<div class="hp-sec lr-page" data-lr-tool="suddendeath">{crumb("Sudden Death Calculator", root, SDC)}{head("Sudden Death Calculator", "Win or go home. Take the future, or roll the moneyline game by game?")}'
            f'{sd_app(kinds, root)}<section class="lr lr-sec"><h2>Future or roll it?</h2>{PROS}</section>{faq(qa)}{FOOT}</div>')


# ---------------------------------------------------------------- a page a system
FIBS = [1, 1]
while len(FIBS) < 40:
    FIBS.append(FIBS[-1] + FIBS[-2])


def play(m, seq, base=10.0, roll=500.0, lim=0):
    """The simulator's rules (ride_client.js play), never quitting a chase: (profit, ran out?)."""
    money, step, wins = roll, 0, 0
    for r in seq:
        stake = base * (1 if m == 0 else 2 ** step if m == 1 else FIBS[min(step, 39)] if m == 2 else 2 ** wins)
        if lim:
            stake = min(stake, lim)
        if stake > money + 1e-9:
            return money - roll, True
        if r > 0:
            money += stake * r
            step = 0 if m == 1 else max(0, step - 2)
            wins = 0 if wins >= 2 else wins + 1
        elif r < 0:
            money -= stake
            step, wins = step + 1, 0
    return money - roll, False


_REAL = {}
SHORT = {'college-basketball': 'NCAAB', 'college-football': 'NCAAF'}   # phones


def real_results(m):
    """Every team on every bet, $10 to start and a $500 bankroll: [(sport, seasons, % ahead, % ran out, average, flat's average)]."""
    if not _REAL:
        for s in order():
            d = _DOCS[s]
            seqs = []
            for _n, rows in d['teams'].values():
                for i in range(len(d['bets'])):
                    q = [z[2 + 2 * i] / 1000 for z in rows if z[2 + 2 * i] is not None]
                    if len(q) >= 10:
                        seqs.append(q)
            if len(seqs) >= 50:
                _REAL[s] = (d['name'], d['when'], [[play(k, q) for q in seqs] for k in range(4)])
    out = []
    for s, (name, when, res) in _REAL.items():
        x, n = res[m], len(res[m])
        out.append((name, when, n, sum(1 for e, _ in x if e > 0.5) / n, sum(1 for _, b in x if b) / n, sum(e for e, _ in x) / n, sum(e for e, _ in res[0]) / n, SHORT.get(s, name)))
    return out


def signed(v):
    v = int(round(v))
    return f'{"+" if v > 0 else "-" if v < 0 else ""}${abs(v):,}'


def results_table(m, name):
    rows = real_results(m)
    if not rows:
        return ''
    n = sum(r[2] for r in rows)
    ahead, bust = sum(r[3] * r[2] for r in rows) / n, sum(r[4] * r[2] for r in rows) / n
    avg, flat = sum(r[5] * r[2] for r in rows) / n, sum(r[6] * r[2] for r in rows) / n
    tone = lambda v: 'lr-up' if v > 0.5 else 'lr-dn' if v < -0.5 else ''
    body = ''.join(f'<tr><th scope="row"><span class="nm-full">{esc(r[0])}</span><span class="nm-abbr">{esc(r[7])}</span>{"*" if r[1] == "last season" else ""}</th><td>{r[3] * 100:.0f}%</td><td>{r[4] * 100:.0f}%</td>'
                   f'<td class="{tone(r[5])}">{signed(r[5])}</td><td class="{tone(r[6])}">{signed(r[6])}</td></tr>' for r in rows)
    verdict = ('That is worse than betting $10 every time' if avg < flat - 1 else 'That is better than betting $10 every time' if avg > flat + 1 else 'That is about the same as betting $10 every time')
    return (f'<section class="lr-sec"><h2>{name} on real games</h2><p class="lr-p">We ran {name} on every team and every bet we track: {n:,} runs at the prices the books posted, '
            f'starting at $10 with a $500 bankroll. It finished ahead {ahead * 100:.0f}% of the time and ran out of money {bust * 100:.0f}% of the time. '
            f'The average run ended at {signed(avg)}. {verdict} ({signed(flat)}).</p>'
            f'<div class="lr-tabw"><table class="lr-tab"><thead><tr><th scope="col">Sport</th><th scope="col">Ahead</th><th scope="col">Ran out</th><th scope="col">Average</th>'
            f'<th scope="col">Flat</th></tr></thead><tbody>{body}</tbody></table>'
            + ('<p class="lr-note">* Last season.</p>' if any(r[1] == "last season" for r in rows) else '') + '</div></section>')


SYS = {
    MAR: (1, 'Martingale', 'Double after every loss, go back to your first bet after a win. See your next bet, and how fast it gets big.', [
        ('How the Martingale works', ['Start with your normal bet. Win, and you bet the same amount again. Lose, and you double it. Keep doubling until you win, then start over at the first bet.',
                                      'A $10 bettor goes 10, 20, 40, 80, 160, 320, 640. Six losses in a row and you are down $630, with a $640 bet next just to climb out.']),
        ('The part nobody tells you', ['Doubling only gets you all the way back at even money. At -110 every win pays a little less than you bet, so the hole grows while you chase. Lose four straight, win the fifth, and a $10 bettor is still down about $5.',
                                       'Then there is the max wager. With a $500 limit, a $10 Martingale is finished after six losses because it can&rsquo;t place the seventh bet.']),
        ('The good and the bad', ['<b class="lr-up">Good:</b> most runs end in a small win, and it is simple to follow.', '<b class="lr-dn">Bad:</b> one long losing streak takes back all of those small wins and more. Every team has one of those streaks in it.'])],
        [('Does the Martingale work in sports betting?', 'It wins small a lot and loses big once in a while. It does not turn losing picks into winning ones, and the max wager stops it when you need it most.'),
         ('How many losses in a row can a Martingale take?', 'With a $10 first bet and a $500 bankroll, five. After five losses you are down $310, and the next bet is $320 with only $190 left.'),
         ('What is a safer way to use it?', 'Set a stop before you start, like four losses in a row, and take the loss. Four losses at $10 is $150. You can also bet flat, which is how we track every pick.'),
         ('What is a reverse Martingale?', 'Doubling after a win instead of a loss. The three-win version of it is called Paroli.')]),
    FIB: (2, 'Fibonacci', 'Move up the line after a loss: 1, 1, 2, 3, 5, 8. Move back two after a win. See your next bet and how deep it gets.', [
        ('How Fibonacci betting works', ['Your bets follow the Fibonacci numbers: 1, 1, 2, 3, 5, 8, 13. Each number is the last two added together. Lose, and you move up one spot. Win, and you move back two.',
                                         'A $10 bettor goes 10, 10, 20, 30, 50, 80 on a losing streak. Six losses costs $200. The Martingale would be down $630 by then.']),
        ('What one win does', ['One win doesn&rsquo;t clear the hole. It moves you back two spots, so you need more wins to get all the way back. Lose five straight and you are down $120. Win the next one at -110 and you are still down about $47.',
                               'The bright side is time. The bets grow slower, so your bankroll and the max wager both last longer.']),
        ('The good and the bad', ['<b class="lr-up">Good:</b> it is gentler than the Martingale, and it can take a longer losing streak.', '<b class="lr-dn">Bad:</b> you can win almost as often as you lose and still be stuck in the hole, betting more than you ever planned to.'])],
        [('Does Fibonacci betting work for sports?', 'It spreads the pain out, but it is still chasing. If your picks lose at the price you are laying, bigger bets lose more.'),
         ('What is the Fibonacci betting sequence?', '1, 1, 2, 3, 5, 8, 13, 21, 34. Multiply each number by your first bet. Move up one after a loss and back two after a win.'),
         ('Is Fibonacci better than Martingale?', 'It is slower and safer. After six straight losses at $10, Fibonacci is down $200 and Martingale is down $630. Martingale gets even faster when it works.'),
         ('When do you start over?', 'When you get back to the first number, or when you hit the stop you set before you started.')]),
    PAR: (3, 'Paroli', 'Double after a win. Win three straight and take the money. Any loss sends you back to your first bet.', [
        ('How the Paroli works', ['Start with your normal bet. Win, and you double it. Win again, and you double it again. After three straight wins you stop, keep it all and go back to your first bet. Any loss sends you back too.',
                                  'A $10 bettor goes 10, 20, 40. Hit all three at -110 and you are up about $64.']),
        ('What you are risking', ['You are pressing with money you just won, so a cold streak only costs your normal bet each time. The catch is the third bet. Win two and lose the third, and you gave back everything you won plus about $13.',
                                  'If every bet is a coin flip, you hit three in a row about 1 time in 8.']),
        ('The good and the bad', ['<b class="lr-up">Good:</b> it loves a hot team, and it never has you chasing a loss.', '<b class="lr-dn">Bad:</b> win, win, lose feels terrible, and it happens as often as hitting all three.'])],
        [('Does the Paroli system work for sports betting?', 'It does best when wins come in bunches. It still needs winning picks. What it gets right is that you never raise your bet after a loss.'),
         ('What is the difference between Paroli and letting it ride?', 'Paroli stops after three wins and banks the money. Letting it ride keeps going until you cash out or lose.'),
         ('How many wins in a row should you press?', 'Three is the classic number. Each extra win you go for pays double but comes in about half as often.'),
         ('Is Paroli the same as a reverse Martingale?', 'It is the most common version of it. Both double after a win, and Paroli caps it at three.')]),
}


def system_page(rel, root):
    m, name, sub, secs, qa = SYS[rel]
    h1 = f'{name} Calculator'
    text = ''.join(f'<section class="lr-sec lr-text"><h2>{h}</h2>{"".join(f"<p>{p}</p>" for p in ps)}</section>' for h, ps in secs)
    return (f'<div class="lr hp-sec" data-lr-tool="betsize" data-lr-root="{root}">{crumb(h1, root, rel)}{head(h1, sub)}'
            f'<div data-lr-app="next" data-lr-sys="{m}"><noscript><p>Turn on JavaScript to use the calculator.</p></noscript></div>'
            f'{text}{results_table(m, name)}<p class="lr-p lr-next"><a href="{root}{BSS}">Try {name} against the other systems in the Bet Size Simulator &rarr;</a></p>'
            f'{faq(qa)}{FOOT}</div>{script_tag(root)}')


# ---------------------------------------------------------------- the hub

def tool_card(rel, root):
    n, line, ic = CARDS[rel]
    return (f'<a class="lr-tool" href="{root}{rel}"><span class="lr-tic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round">{ic}</svg></span><span><b>{esc(n)}</b><span>{esc(line)}</span></span></a>')


def live_ride():
    """The hub's featured ride: the biggest one still alive this season, else the season's biggest."""
    best = None
    for s, d in _DOCS.items():
        if d['when'] != 'this season':
            continue
        for amt, t, i, n, end in top_rides(d, 12):
            x = ((end is None, amt), d['teams'][t][0], d['bets'][i][0], n, end is None)
            if best is None or x[0] > best[0]:
                best = x
    return best and (best[0][1],) + best[1:]


def feature(rel, root, kick, big, line, cta):
    return (f'<a class="lr-feat" href="{root}{rel}"><span class="lr-fk"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true">{CARDS[rel][2]}</svg>{esc(CARDS[rel][0])}</span><span class="lr-fl">{kick}</span>{big}<span class="lr-fp">{line}</span><span class="lr-fc">{cta} &rarr;</span></a>')


def features(root):
    """Two real examples on top of the hub (Chris, Dec 29), fresh every build."""
    out, r = '', live_ride()
    if r:
        amt, team, bet, n, alive = r
        out += feature(LIR, root, f'{esc(team)} {esc(bet)}: {n} straight{", still going" if alive else ""}', f'<b class="lr-fb">{money(amt)}</b>',
                       'What $100 becomes if every win rides on the next one. No house would let you bet that much, and the calculator shows where the limits stop you.', 'Play it back')
    else:
        out += feature(LIR, root, 'Roll every win into the next bet', f'<b class="lr-fb">{money(100 * (1 + 100 / 110) ** 5)}</b>', 'What $100 becomes after five straight wins at -110.', 'Try it')
    c = json.load(open(os.path.join(ROOT, 'content', 'tools', 'champions.json'), encoding='utf-8'))['nfl']
    import sudden_death as S
    fut, a = 100 * (1 + c['future'] / 100), 100.0
    for _rd, _opp, p in c['games']:
        a *= 1 + S.payout(p)
    out += feature(SDC, root, f'The {esc(c["short"])}, last season', f'<b class="lr-fb">{money(fut)} <i>vs</i> {money(a)}</b>',
                   f'$100 on the future {esc(c["when"])}, against rolling $100 through every playoff game. See which one fits your team.', 'Try your team')
    return f'<div class="lr-feats">{out}</div>'


def line_page(root):
    import power_ratings
    return power_ratings.line_page(root)


def hub_page(root):
    import seo
    base = seo.site_url()
    secs = ''.join(f'<section class="lr-sec"><h2>{esc(h)}</h2><p class="lr-p">{esc(l)}</p><div class="lr-tools lr-tools{len(g)}">{"".join(tool_card(r, root) for r in g)}</div></section>' for h, l, g in HUB_GROUPS[1:])   # the first group is the two featured cards
    pick = [('My team is hot. What if I keep riding them?', LIR), ('Should I bet them to win it all, or go game by game?', SDC), ('I think a team is better than the line says.', MYL), ('How much should I bet after a loss?', BSS),
            ('What does this parlay pay, and is the price fair?', PLC), ('I like five games but I don&rsquo;t trust all five.', RRC)]
    ask = ''.join(f'<li><span>{q}</span><a href="{root}{r}">{esc(CARDS[r][0])} &rarr;</a></li>' for q, r in pick)
    items = [r for _h, _l, g in HUB_GROUPS for r in g]
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Betting Tools', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': CARDS[r][0], 'url': base + r} for i, r in enumerate(items, 1)]}
    qa = [('Are these betting tools free?', 'Yes. Every calculator is free. Using a real team&rsquo;s season or streak takes a free account.'.replace('&rsquo;', "'")),
          ('What makes these different from other betting calculators?', 'They run on real games. Let It Ride plays back actual streaks at the prices that were posted, and the bet sizing tools test each system on every team we track.'),
          ('Which betting calculator should I start with?', 'If you bet parlays, start with the Parlay Calculator. It shows the true odds next to what you are being paid. If you bet one game at a time, try the Bet Size Simulator.'),
          ('Can a betting system make me a winner?', 'No. Bet sizing changes how your wins and losses feel. Better picks and better prices change your results.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{head("Betting Tools", "Free calculators that show what a bet really pays, what it risks and what happens if you keep going.")}'
            f'{features(root)}{secs}<div class="lr-split"><section class="lr-sec"><h2>Which one do I need?</h2><ul class="lr-ask">{ask}</ul></section>'
            f'<div class="lr-hfaq">{faq(qa)}</div></div><script type="application/ld+json">{json.dumps(ld)}</script>{FOOT}</div>')


PAGES = [(HUB, 'Free Sports Betting Tools & Calculators | Run To Your Bets',
          'Free betting tools: parlay, round robin, Martingale, Fibonacci and Paroli calculators, plus Let It Ride and Sudden Death, all built on real games.', hub_page),
         (LIR, 'Let It Ride Calculator: What a Winning Streak Pays | Run To Your Bets',
          'See what a bet becomes if you let every win ride: count the wins, hit a goal or replay a real team\'s streak at real prices, with house limits built in.', ride_page),
         (MYL, 'Make Your Own Line: Point Spread & Total Calculator | Run To Your Bets',
          'Make your own point spread and total. Pick any two NBA or NFL teams, change the power ratings and home edge, and see your line next to the books.', line_page),
         (BSS, 'Bet Size Simulator: Martingale, Fibonacci & Paroli vs Flat | Run To Your Bets',
          'Test Martingale, Fibonacci, Paroli and flat betting on a real team\'s season or your own numbers. See the profit, the biggest bet and how often each goes broke.', sim_page),
         (MAR, 'Martingale Calculator for Sports Betting | Run To Your Bets',
          'Free Martingale calculator: your next bet after every win or loss, how much you are down, where the max wager stops you and how it did on real games.', lambda root: system_page(MAR, root)),
         (FIB, 'Fibonacci Betting Calculator for Sports | Run To Your Bets',
          'Free Fibonacci betting calculator: your next bet after every win or loss, how deep a losing streak gets and how the system did on this season\'s real games.', lambda root: system_page(FIB, root)),
         (PAR, 'Paroli Betting System Calculator for Sports | Run To Your Bets',
          'Free Paroli calculator: double after a win, stop at three straight. See your next bet, what a hot streak pays and how it did on this season\'s real games.', lambda root: system_page(PAR, root)),
         (SDC, 'Sudden Death: Super Bowl, CFP & March Madness Future or Moneyline? | Run To Your Bets',
          'Should you bet the future or roll the moneyline? Compare both for every team in the NFL playoffs, the College Football Playoff and March Madness.', sudden_page)]
