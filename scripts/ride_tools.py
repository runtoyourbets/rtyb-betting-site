"""The betting tools (Chris, Dec 28): Let It Ride (/let-it-ride/), the Bet Size Simulator (/bet-size-simulator/) and
Sudden Death (/futures/sudden-death/, and on the NFL, College Football and College Basketball futures pages).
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
LIR, BSS, SDC = 'let-it-ride/', 'bet-size-simulator/', 'futures/sudden-death/'
TOOLS = [(LIR, 'Let It Ride'), (SDC, 'Sudden Death'), (BSS, 'Bet Size Simulator')]
# sport -> its segments, first one first
SEGS = {'nhl': ('1p', 'game'), 'mlb': ('1i', 'f5', 'game'), 'nba': ('1q', '1h', 'game'), 'wnba': ('1q', '1h', 'game'),
        'nfl': ('1q', '1h', 'game'), 'ncaaf': ('1q', '1h', 'game'), 'ncaab': ('1h', 'game')}
SEG = {'1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5', '1q': '1st Quarter', '1h': '1st Half', 'game': 'Game'}
# BetOnline's posted max wager: (spread, moneyline, total). help.betonline.ag "Wagering Limits", read Dec 28, 2026; a
# market it doesn't list has none here and the page says $1,000 is our guess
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
    """One sport's file: {name, label, bets: [[label, market, posted limit]], teams: {slug: [name, [[day, opponent, bet 1's payout,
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


def tool_pills(root, on):
    out = ''.join(f'<a class="bb-pill{" on" if on == p else ""}" href="{root}{p}">{esc(n)}</a>' for p, n in TOOLS)
    return f'<nav class="bb-pills" aria-label="Betting tools">{out}</nav>'


def head(h1, sub):
    return f'<div class="ix-head"><h1>{esc(h1)}</h1><p class="ix-sub">{esc(sub)}</p></div>'


def money(v):
    return f'${v:,.0f}'


def faq(items):
    import futures_pages as F
    return F.faq_block(items)


FOOT = ('<p class="dp-21">These are what-ifs, not a plan for tonight. House limits are the ones BetOnline posts; every book sets its own and '
        'can lower yours. 21+ only. Gambling problem? Call <span class="nw">1-800-GAMBLER</span>.</p>')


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
          ('Is a rollover the same as a parlay?', 'The math is close to the same. The difference is that you can stop, cash out some or shop for a better price between games. A parlay is locked the moment you bet it.'),
          ('Will a sportsbook let you keep rolling it over?', 'Not forever. Every book has a max wager, and it is small on quarters, periods and halves. BetOnline, one of the few that posts its limits, lists $500 for an NHL 1st Period bet and $1,000 for an NBA quarter.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{head("Let It Ride Calculator", "Roll every win into the next bet and see where it takes you.")}'
            f'{tool_pills(root, LIR)}{inline("lr-sports", tool_sports())}<div data-lr-app="ride"><noscript><p>Turn on JavaScript to use the calculator.</p></noscript></div>'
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
    cards = ''.join(f'<div class="st-card lr-sys lr-m{i}"><h3>{n}</h3><p>{esc(w)}</p><p><b class="lr-up">Good:</b> {esc(g)}</p><p><b class="lr-dn">Bad:</b> {esc(b)}</p></div>'
                    for i, (n, w, g, b) in enumerate(SYSTEMS))
    qa = [('Does the Martingale system work in sports betting?', 'It wins small a lot and loses big once in a while. If your picks lose at the price you are laying, doubling up loses too, and the bad streak gets here sooner than you think.'),
          ('What is the Paroli system?', 'The opposite of Martingale: you double after a win instead of a loss, up to three wins in a row, then go back to your first bet.'),
          ('What is Fibonacci betting?', 'You size your bets by the Fibonacci numbers: 1, 1, 2, 3, 5, 8. Move up one after a loss and back two after a win.'),
          ('Which bet sizing system is best?', 'None of them turns a losing bet into a winning one. Flat betting is the easiest on your bankroll and the easiest to track, which is why our records count every pick at the same size.')]
    return (f'<div class="lr hp-sec" data-lr-root="{root}">{head("Bet Size Simulator", "Same bets, four ways to size them: flat, Martingale, Fibonacci and Paroli. See who ends up ahead.")}'
            f'{tool_pills(root, BSS)}{inline("lr-sports", tool_sports())}<div data-lr-app="sim"><noscript><p>Turn on JavaScript to use the simulator.</p></noscript></div>'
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
            f'<ol class="lr-lad">{rows}</ol><p class="lr-note">$100 on {who} to win {esc(c["title"])}. The future is {esc(c["book"])}&rsquo;s price {esc(c["when"])}; '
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


def sudden_section(kind, root):
    """The Sudden Death block on a sport's futures page ('' when there's nothing to roll)."""
    import sudden_death as S
    t = S.all_built().get(kind)
    if not t:
        return ''
    return (f'<section class="lr-sec lr-onfut" id="sudden-death"><h2>Sudden Death: take the future or roll it?</h2>'
            f'<p class="lr-p">Win or go home. Bet {esc(t["prize"])} odds today, or put it on the moneyline and roll every win into the next game?</p>'
            f'{sd_app({kind: t}, root)}<p class="lr-p"><a href="{root}{SDC}">Every tournament in Sudden Death &rarr;</a></p></section>')


def sudden_page(root):
    import sudden_death as S
    kinds = S.all_built()
    if not kinds:
        return ''
    qa = [('Is it better to bet a Super Bowl future or roll over the moneyline?', 'It depends on the prices. Last season $100 on the Seahawks at +350 going into the playoffs paid $450. Rolling $100 through their three moneylines paid $345.'),
          ('Why can the future pay more than rolling it over?', 'When a team keeps winning big, every moneyline after that gets more expensive. The future locked its price before any of that happened.'),
          ('When does rolling it over pay more?', 'When your team is an underdog, or close to it, along the way. You also get to shop for the best price each game and stop whenever you want.'),
          ('Why only the NFL, the College Football Playoff and March Madness?', 'One loss ends it in all three, so a future is really a string of single games. The NBA, NHL and MLB play series, so there is no single moneyline to roll each round.')]
    return (f'<div class="hp-sec lr-page">{head("Sudden Death Calculator", "Win or go home. Take the future, or roll the moneyline game by game?")}{tool_pills(root, SDC)}'
            f'{sd_app(kinds, root)}<section class="lr lr-sec"><h2>Future or roll it?</h2>{PROS}</section>{faq(qa)}{FOOT}</div>')


PAGES = [(LIR, 'Let It Ride Calculator: Roll Over Your Winning Bets | Run To Your Bets',
          'See what a bet becomes if you let every win ride: count the wins, hit a goal or replay a real team\'s streak at real prices, with house limits built in.', ride_page),
         (BSS, 'Bet Size Simulator: Martingale, Fibonacci & Paroli vs Flat | Run To Your Bets',
          'Test Martingale, Fibonacci, Paroli and flat betting on a real team\'s season or your own numbers. See the profit, the biggest bet and how often each goes broke.', sim_page),
         (SDC, 'Sudden Death: Super Bowl, CFP & March Madness Future or Rollover? | Run To Your Bets',
          'Should you bet the future or roll the moneyline? Compare both for every team in the NFL playoffs, the College Football Playoff and March Madness.', sudden_page)]
