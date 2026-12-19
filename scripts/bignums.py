"""
The Big Numbers: the most extreme lines on the board for each market, games
not started only (front.upcoming: today's, then the next game day's;
football: every game left in the current week with a line). Home (in Line Mover's old place, sport
pills), each hub, and the top of every sport's Odds page.

Rows per sport and segment:
  spread sports   SPREAD (largest favorite), MONEYLINE (shortest favorite
                  price), TOTAL (highest total)
  NHL (1P)        1P MONEYLINE (biggest favorite), 1P OVER 1.5 (the most
                  expensive Over price), 1P 3-WAY (biggest team favorite,
                  never the tie), 1P TIE (shortest tie price)
  MLB             1st inning and First 5, the same three rows where the
                  markets exist

The line is the consensus across the sportsbooks (the line most books
hang, never an alternate or one book's outlier; a spread's favorite is the
side most books favor); the price shown is the best one at that line, with
its book's logo. Each cell also carries every book's price at that line
(data-bn-px) and the card the books' logos (data-bn-books), so a visitor's
Books picker (assets/sport.js) re-picks the best price among their books
(front.BN_PICK_JS).
Ties: spread -> the more expensive favorite price, then the earlier start;
moneyline -> the earlier start; total -> the higher Over price, then the
earlier start.
"""
import json
from datetime import timedelta
from statistics import median

import front
import books as books_cfg
import icons
import sports
import sport_build

esc = front.esc
ET = front.ET

# (market key, side picker, phone label, desktop card label)
SPREAD_ROWS = (('ats', 'Spread', 'Largest Spread'), ('ml', 'Moneyline', 'Heaviest Favorite'), ('total', 'Total', 'Highest Total'))
# NHL 1st period: the pill already says 1st Period, so the rows don't (Chris, Dec 1)
NHL_ROWS = (('ml', 'Moneyline', 'Heaviest Favorite'), ('total', 'Total', 'Heaviest Over 1.5'),
            ('ml3', '3-Way', 'Heaviest 3-Way Favorite'), ('tie', 'Tie', 'Shortest Tie Price'))
# the Game pill: the full game (NHL / MLB: the puck / run line is always 1.5, so no "largest" one)
GAME_ROWS = (('ats', 'Spread', 'Largest Spread'), ('ml', 'Moneyline', 'Heaviest Favorite'), ('total', 'Total', 'Highest Total'))
PERIOD_GAME_ROWS = (('ml', 'Moneyline', 'Heaviest Favorite'), ('total', 'Total', 'Highest Total'))


def books_of(sport, og, k, m):
    """{book: row} for one market from the sportsbooks (no exchanges, no
    book left out of the best price); the exchanges only when no book has it."""
    rows = ((og.get('books') or {}).get(k) or {}).get(m) or {}
    cfg = books_cfg.settings()   # the Books tab: hidden books are already gone; some never set the best price
    keep = {b: r for b, r in rows.items() if isinstance(r, dict) and cfg.counts(b) and not (sport.sources.get(b) or {}).get('x')}
    return keep or {b: r for b, r in rows.items() if isinstance(r, dict) and cfg.counts(b)}


def price(v):
    p = (v or {}).get('price') if isinstance(v, dict) else None
    return p if isinstance(p, (int, float)) and abs(p) <= front.ML_CAP else None


def consensus(values):
    """The value most books have (ties: the one nearest the median)."""
    if not values:
        return None
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    mid = median(values)
    return max(counts, key=lambda v: (counts[v], -abs(v - mid)))


def best_at(rows, side, line=None, line_of=None):
    """(best price, book) on one side at that line."""
    best = None
    for b, r in rows.items():
        p = price(r.get(side))
        if p is None or (line is not None and line_of(r, side) != line):
            continue
        if best is None or p > best[0]:
            best = (p, b)
    return best


def prices_at(rows, side, line=None, line_of=None):
    """{book: price} on one side (at that line): the cell's choices."""
    out = {}
    for b, r in rows.items():
        p = price(r.get(side))
        if p is not None and (line is None or line_of(r, side) == line):
            out[b] = p
    return out


def side_line(r, side):
    return ((r.get(side) or {}).get('line'))


def spread_pick(sport, og, k):
    """(line, price, book, side): the favorite's consensus spread. The
    favorite is the side most books make the favorite (one book's outlier
    never flips it); the line is the one most of those books hang."""
    rows = books_of(sport, og, k, 'ats')
    lines = {s: [side_line(r, s) for r in rows.values() if isinstance(side_line(r, s), (int, float))] for s in ('away', 'home')}
    favs = {s: [x for x in v if x < 0] for s, v in lines.items()}
    if not favs['away'] and not favs['home']:
        return None
    side = max(('away', 'home'), key=lambda s: (len(favs[s]), -median(favs[s]) if favs[s] else 0))
    line = consensus(favs[side])
    got = best_at(rows, side, line, side_line)
    return (line, got[0], got[1], side) if got else None


def ml_pick(sport, og, k, m='ml', sides=('away', 'home')):
    """(consensus price, best price, book, side): the favorite (the lower
    consensus price) on a moneyline (3-way: the teams, never the tie)."""
    rows = books_of(sport, og, k, m)
    med = {}
    for s in sides:
        ps = [price(r.get(s)) for r in rows.values()]
        ps = [p for p in ps if p is not None]
        if ps:
            med[s] = median(ps)
    if not med:
        return None
    side = min(med, key=lambda s: med[s])
    got = best_at(rows, side)
    return (med[side], got[0], got[1], side) if got else None


def total_pick(sport, og, k, at=None):
    """(line, consensus Over price, best Over price, book) at the consensus
    total (NHL: at 1.5 only)."""
    rows = books_of(sport, og, k, 'total')
    lines = [r.get('line') for r in rows.values() if isinstance(r.get('line'), (int, float))]
    line = at if at is not None else consensus(lines)
    if line is None:
        return None
    rows = {b: r for b, r in rows.items() if r.get('line') == line}
    overs = [price(r.get('over')) for r in rows.values()]
    overs = [p for p in overs if p is not None]
    got = best_at(rows, 'over')
    return (line, median(overs), got[0], got[1]) if got and overs else None


def tt_pick(sport, og, k, at=None):
    """(line, consensus Over price, best Over price, book, side): the team with
    the highest consensus team total in the game (NHL 1st period: every line
    is 0.5, so the dearest Over at 0.5), and the best Over at that line."""
    rows = books_of(sport, og, k, 'tt')
    best = None
    for side in ('away', 'home'):
        sub = {b: r.get(side) for b, r in rows.items() if isinstance(r.get(side), dict)}
        lines = [x.get('line') for x in sub.values() if isinstance(x.get('line'), (int, float))]
        line = at if at is not None else consensus(lines)
        if line is None:
            continue
        sub = {b: x for b, x in sub.items() if x.get('line') == line}
        overs = [price(x.get('over')) for x in sub.values()]
        overs = [o for o in overs if o is not None]
        got = best_at(sub, 'over')
        if not got or not overs:
            continue
        x = (line, median(overs), got[0], got[1], side, {b: price(r.get('over')) for b, r in sub.items() if price(r.get('over')) is not None})
        if best is None or (x[1] if at is not None else (x[0], x[1])) > (best[1] if at is not None else (best[0], best[1])):
            best = x
    return best


def segments_of(sport):
    """[(segment key, tag, label)] with a Big Numbers card: NHL 1P; MLB
    1st inning and First 5 (where the markets exist); the rest every segment."""
    return [(s['key'], s['tag'], s['label']) for s in sport.segments] + [('game', 'Game', 'Game')]


ALTS = 4   # runners-up kept per market (BN_PICK_JS rtybBnLive)


def rows_for(sport, k, games):
    """[{key, label, long, game, day, top, sub, book, fav}] for one segment,
    in the sport's row order; a market no game has is left out."""
    nhl = sport.key == 'nhl' and k != 'game'
    period = sport.key in ('nhl', 'mlb')
    rows_def = (PERIOD_GAME_ROWS if period else GAME_ROWS) if k == 'game' else NHL_ROWS if nhl else SPREAD_ROWS
    import oddsapi
    if k in (oddsapi.TT.get(sport.key) or {}):   # team totals (Chris, Dec 6)
        rows_def = rows_def + (('tt', 'Team Total', 'Heaviest TT Over 0.5' if nhl else 'Highest Team Total'),)
    out = []
    for m, label, long in rows_def:
        best = None
        cands = []   # every game's row for this market, ranked (the page skips the ones that have started)
        for d, g in games:
            og = sport.odds_game(d, g)
            if k == 'game':   # the full game: the Odds day file's `full` block
                og = og.get('full') or {}
            start = g.get('start') or ''
            if m == 'ats':
                x = spread_pick(sport, og, k)
                if not x:
                    continue
                score = (x[0], x[1], start)            # most negative line, then the dearer price (-115 before -110), then earlier
                row = {'top': front.signed(x[0]), 'sub': front.price_txt(x[1]), 'book': x[2], 'fav': x[3],
                       'px': prices_at(books_of(sport, og, k, 'ats'), x[3], x[0], side_line)}
            elif m in ('ml', 'ml3'):
                x = ml_pick(sport, og, k, m)
                if not x:
                    continue
                score = (x[0], start)
                row = {'top': sport.code(g[x[3]]), 'sub': front.price_txt(x[1]), 'book': x[2], 'fav': x[3],   # like the spread cells
                       'px': prices_at(books_of(sport, og, k, m), x[3])}
            elif m == 'tie':
                rows = books_of(sport, og, k, 'ml3')
                ps = [price(r.get('draw')) for r in rows.values()]
                ps = [p for p in ps if p is not None]
                got = best_at(rows, 'draw')
                if not ps or not got:
                    continue
                score = (median(ps), start)
                row = {'top': front.price_txt(got[0]), 'sub': 'Tie', 'book': got[1], 'fav': None, 'slot': 'top',
                       'px': prices_at(rows, 'draw')}
            elif m == 'tt':
                x = tt_pick(sport, og, k, 0.5 if nhl else None)
                if not x:
                    continue
                score = (-x[1], start) if nhl else (-x[0], -x[2], start)   # the highest team total, then the dearer Over
                row = {'top': 'o' + front.line_txt(x[0]), 'sub': front.price_txt(x[2]), 'book': x[3], 'fav': x[4], 'px': x[5]}
            else:
                x = total_pick(sport, og, k, 1.5 if nhl else None)
                if not x:
                    continue
                # NHL: every total is 1.5, so the dearest Over wins; else the highest total, then the dearer Over
                score = (x[1], start) if nhl else (-x[0], -x[2], start)
                row = {'top': 'o' + front.line_txt(x[0]), 'sub': front.price_txt(x[2]), 'book': x[3], 'fav': None,
                       'px': prices_at(books_of(sport, og, k, 'total'), 'over', x[0], lambda r, s: r.get('line'))}
            cands.append((score, dict(row, game=g, day=d)))
            if best is None or score < best[0]:
                best = (score, dict(row, game=g, day=d))
        if best:
            if m == 'ats' and sport.key in ('mlb', 'ncaabase'):   # MLB's spread is the Run Line
                label = 'Run Line'
            # the next ones in line (Chris, Dec 10): when a game starts before the next rebuild, the
            # page shows the next game still to start (BN_PICK_JS rtybBnLive) instead of a game underway
            alts = [dict(c[1], key=m, label=label, long=long) for c in sorted(cands, key=lambda c: c[0])[:1 + ALTS]]
            out.append(dict(best[1], key=m, label=label, long=long, alts=alts[1:]))
    return out


def board(sport, now_utc):
    """(day, [(date, game)]): the games still to start on the board
    (front.upcoming): the next game day; football the whole current week
    (the week of the next game with a line)."""
    today = now_utc.astimezone(ET).date().isoformat()
    games = front.upcoming(sport, today, now_utc)
    if not games:
        return None, []
    if sport.weekly:
        wk = games[0][1].get('wk')
        games = [x for x in games if x[1].get('wk') == wk]
    else:
        games = [x for x in games if x[0] == games[0][0]]
    return games[0][0], games


def when(sport, g, today, odds_page=False):
    """"1:00 PM ET" (the Odds page shows its day above, so daily sports
    never repeat it); another day elsewhere: "Sat, Nov 21 · 1:00 PM ET";
    football: its day and time, "Thu, Nov 26 · 8:20 PM ET"."""
    t = front.parse(g.get('start'))
    if not t:
        return 'TBD'
    t = t.astimezone(ET)
    hm = t.strftime('%-I:%M %p') + ' ET'
    if sport.weekly:
        return front.day_label(t.date().isoformat()) + ' · ' + hm
    if odds_page or t.date().isoformat() == today:
        return hm
    return front.day_label(t.date().isoformat()) + ' · ' + hm


def odds_href(sport, r, k, root):
    g = r['game']
    m = {'tie': 'ml3'}.get(r['key'], r['key'])
    q = f"?week={g['wk']}" if sport.weekly and g.get('wk') else f"?date={r['day']}"
    return f"{root}{sport.odds_page}{q}&seg={k}&mkt={m}#og-{g['away']}-{g['home']}"


def teams_html(sport, r, root, big=False):
    g, size = r['game'], 40 if big else 20
    if r.get('key') == 'tt' and r.get('fav'):   # a team total is one team's number: its logo and code only (Chris, Dec 6)
        s = r['fav']
        return f'<span class="bn-teams">{sport.link(g[s], f"{sport.badge(g[s], size, root)}<span>{esc(sport.code(g[s]))}</span>", root, "bn-team bn-fav")}</span>'
    out = []
    for s in ('away', 'home'):
        code = esc(sport.code(g[s]))
        # the logo and code open the team's page (the card itself links nowhere)
        out.append(sport.link(g[s], f'{sport.badge(g[s], size, root)}<span>{code}</span>', root, f'bn-team{" bn-fav" if r["fav"] == s else ""}'))
    return f'<span class="bn-teams">{out[0]}<span class="bn-at">@</span>{out[1]}</span>'


def odds_html(sport, r, root):
    px = {b: [p, front.price_txt(p)] for b, p in (r.get('px') or {}).items()}
    return (f'<span class="bn-odds" data-bn-px=\'{esc(json.dumps(px, separators=(",", ":")))}\' data-bn-slot="{r.get("slot", "sub")}">'
            f'<span class="bn-book">{front.book_html(sport, r["book"], root)}</span>'
            f'<span class="bn-cell">{front.cell(r["top"], r["sub"])}</span></span>')


def live_attr(r, alt=False):
    """data-bn-key (the market) and data-st (the start): rtybBnLive shows each market's first
    game still to start; a runner-up starts hidden."""
    return f' data-bn-key="{esc(r["key"])}" data-st="{esc(r["game"].get("start") or "")}"' + (' hidden' if alt else '')


def row_html(sport, r, k, today, root, odds_page=False, alt=False):
    """A phone row: the yellow market label and time, both teams (the
    favorite bold); the book's logo and the odds cell on the right."""
    return (f'<div class="bn-row"{live_attr(r, alt)}><span class="bn-left">'
            f'<span class="bn-label">{esc(r["label"])} &middot; {esc(when(sport, r["game"], today, odds_page))}</span>{teams_html(sport, r, root)}</span>'
            f'{odds_html(sport, r, root)}</div>')


def card_html(sport, r, k, today, root, odds_page=False, alt=False):
    """A desktop card (Odds pages, home, hubs): the long label, large logos, the book
    and the odds cell, the time."""
    return (f'<div class="st-card bn-dcard"{live_attr(r, alt)}><span class="bn-label">{esc(r["long"])}</span>'
            f'{teams_html(sport, r, root, big=True)}{odds_html(sport, r, root)}'
            f'<span class="bn-time">{esc(when(sport, r["game"], today, odds_page))}</span></div>')


def books_attr(sport, segs, root):
    """data-bn-books: {book: [logo html, on by default]} for the cells' books."""
    cfg = books_cfg.settings()
    ids = sorted({b for x in segs for r in x[3] for y in [r] + r.get('alts', []) for b in (y.get('px') or {})})
    data = {b: [front.book_html(sport, b, root), cfg.row(b)['group'] == 'Sportsbook'] for b in ids}
    return f" data-bn-books='{esc(json.dumps(data, separators=(',', ':')))}'"


def seg_panes(sport, games, today, root, odds_page=False, on_odds=False):
    """The segment toggle (where the sport has two) and a pane per segment."""
    segs = [(k, tag, label, rows_for(sport, k, games)) for k, tag, label in segments_of(sport)]
    segs = [x for x in segs if x[3]]
    if not segs:
        return '', []
    panes = ''
    for i, (k, tag, label, rows) in enumerate(segs):
        def each(fn):   # each market's pick, then its runners-up (hidden until the pick starts)
            return ''.join(fn(sport, x, k, today, root, on_odds, alt=j > 0) for r in rows for j, x in enumerate([r] + r.get('alts', [])))
        inner = each(row_html)
        if odds_page:
            inner = f'<div class="bn-rows">{inner}</div><div class="bn-dcards">{each(card_html)}</div>'
        panes += f'<div data-pane="{k}"{"" if i == 0 else " hidden"}>{inner}</div>'
    toggle = front.pills(f'{sport.label} segment', [(k, front.seg_name(sport, k)) for k, _, _, _ in segs], segs[0][0]) if len(segs) > 1 else ''
    return toggle + panes, segs


def sport_card(sport, now_utc, root):
    """Home / hub: "[icon] NBA · 1st Quarter" with the 1Q / 1H toggle, the
    rows, "All NBA odds →"; desktop: the Odds page's cards in a full-width
    row (3 across, NHL 4; template.html .fv-bn)."""
    day, games = board(sport, now_utc)
    if not games:
        return '', None
    body, segs = seg_panes(sport, games, now_utc.astimezone(ET).date().isoformat(), root, odds_page=True)   # desktop: the Odds page's cards, full width
    if not segs:
        return '', None
    title = f'{icons.sport_icon(sport.sp)}{esc(sport.label)}'
    names = {k: label for k, _, label, _ in segs}
    return (f'<div class="st-card bn-card" data-bn-names=\'{esc(json.dumps(names))}\'{books_attr(sport, segs, root)}><div class="st-head"><h4>{title} &middot; <span data-bn-seg>{esc(segs[0][2])}</span></h4></div>'
            f'<div class="bn-body">{body}</div>'
            f'<div class="fr-links">{front.more_link(f"{root}{sport.odds_page}", f"All {esc(sport.label)} odds")}</div></div>'), day


def section(S, now_utc, root='', hub=False):
    """Home: THE BIG NUMBERS, a pill per sport with games still to start
    (no games today: its next game day's), a card per sport; a hub: its own
    card. Each card shows its game's day and time (bignums.when)."""
    cards = []
    # the Slate's day (front.slate_day, Chris, Nov 29): home shows the sports
    # with a game that day still to start, the soonest first (the default pill)
    sday = front.slate_day(S, now_utc) if not hub else None
    for sport in S.values():
        # football: its week's games with a line, whatever the Slate's day (Chris, Dec 2)
        if sday and not sport.weekly and not any(not front.started(g, now_utc) for g in front.today_lined(sport, sday)):
            continue
        html, day = sport_card(sport, now_utc, root)
        if html:
            first = min((g.get('start') or '9') for _, g in board(sport, now_utc)[1])
            cards.append((sport, html, day, first))
    if not cards:
        return ''
    cards = [c[:3] for c in sorted(cards, key=lambda c: c[3])]
    pill = '' if hub or len(cards) == 1 else front.pills('Sport', [(s.key, s.label, icons.sport_icon(s.sp)) for s, _, _ in cards], cards[0][0].key)
    panes = ''.join(f'<div data-pane="{s.key}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (s, h, _) in enumerate(cards))
    return (f'<section class="fr-sec bn" id="big-numbers"><div class="fr-head fr-stack"><h2>The Big Numbers</h2>'
            f'</div>{pill}{panes}</section>')


def odds_top(sp, now_utc, root):
    """The top of /{sport}/odds/: THE BIG NUMBERS + date with the segment
    toggle; desktop one card per market, phones the rows in one card."""
    sport = front.Sport(sp)
    day, games = board(sport, now_utc)
    if not games:
        return ''
    body, segs = seg_panes(sport, games, now_utc.astimezone(ET).date().isoformat(), root, odds_page=True, on_odds=True)
    if not segs:
        return ''
    # daily sports: the date bar under it names the day; football: the week's label
    week = games[0][1].get('wk') if sport.weekly else None
    date = next((w.get('label') for w in sport.doc.get('weeks') or [] if w.get('key') == week), '') if sport.weekly else ''
    # data-bn-day: the Odds page shows it only on its own day (or week), not on others
    return (f'<section class="bn bn-odds-top" id="big-numbers" data-bn-day="{esc(week or day)}"><div class="fr-head fr-stack"><h2>The Big Numbers</h2>'
            + (f'<span class="fr-date">{esc(date)}</span>' if date else '') +
            f'</div><div class="st-card bn-card"{books_attr(sport, segs, root)}>{body}</div></section>')


# the Odds page's segment toggle (sport pages run assets/sport.js, not front.FRONT_JS)
ODDS_JS = '''<script>
document.querySelectorAll('#big-numbers [data-pills]').forEach(function(g) {
  g.addEventListener('click', function(e) {
    var b = e.target.closest('[data-pick]'); if (!b) return;
    var v = b.getAttribute('data-pick');
    g.querySelectorAll('[data-pick]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
    [].forEach.call(g.parentNode.children, function(el) { if (el.hasAttribute('data-pane')) el.hidden = el.getAttribute('data-pane') !== v; });
  });
});
</script>''' + front.BN_PICK_JS


def top_moves(sps, root, link=False, title='Top Line Moves'):
    """Line Check: Top Moves (Chris, Dec 10): an empty section scripts/topmoves_client.js
    (assets/access.js) fills from each sport's linecheck.json and shows once it has a move.
    sps: the sports (Home: every one with games, with sport pills; a hub or Odds page: its own).
    link: an "All {sport} moves" link to the Odds page's #top-moves (Home, hubs)."""
    if not sps:
        return ''
    data = json.dumps([[sp['slug'] if isinstance(sp, dict) else sp.sp['slug'], sp['label'] if isinstance(sp, dict) else sp.label] for sp in sps])
    # no icon before the heading (Chris, Dec 19)
    _ic = ('<svg class="tm-ic" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" '
          'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17V7M4 10l3-3 3 3"/><path d="M17 7v10M14 14l3 3 3-3"/></svg>')
    return (f'<section class="fr-sec tm-sec" id="top-moves" data-top-moves data-tm-sports=\'{esc(data)}\'{" data-tm-link" if link else ""} hidden>'
            f'<div class="fr-head"><h2>{esc(title)}</h2></div><div class="tm-body"></div></section>')


def odds_chips(has_bn=True, moves_href='', futures_href=''):
    """The top of every Odds page (Chris, Dec 19): Line Moves | Big Numbers | Futures, one row, one look (the Futures
    pill's purple with an icon). Line Moves and Futures open their pages (sport to sport, index to index); The Big
    Numbers jumps down this page."""
    ico = lambda d: f'<svg class="fu-ft-ico" viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
    lm = ico('<path d="M3 17l6-6 4 4 8-8M15 7h6v6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    bn = ico('<path d="M5 20V10M12 20V4M19 20v-7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>')
    out = []
    if moves_href:
        out.append(f'<a class="fu-ft" href="{moves_href}">{lm}<span>Line Moves</span><span aria-hidden="true">&rarr;</span></a>')
    if has_bn:
        out.append(f'<a class="fu-ft" href="#big-numbers" data-bn-chip>{bn}<span>Big Numbers</span><span aria-hidden="true">&darr;</span></a>')
    if futures_href:
        import futures_pages
        out.append(futures_pages.odds_pill(futures_href))
    return f'<nav class="fu-ft-row ot-nav" aria-label="On this page">{"".join(out)}</nav>' if out else ''
