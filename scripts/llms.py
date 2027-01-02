"""llms.txt (Chris, Dec 14): a plain-language map of Run To Your Bets for AI search tools (ChatGPT, Claude,
Perplexity...), written by every build next to robots.txt (seo.finish), so its links follow sports.LAUNCHED,
the segment Odds pages, the guides and the live Best Bets articles. Format: llmstxt.org (an H1, a one-line
summary in a quote, then ## sections of "- [name](url): what it is")."""
import os

import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'llms.txt')


def lab(sp):
    return {'NCAAB': 'College Basketball', 'NCAAF': 'College Football'}.get(sp['label'], sp['label'])


def link(base, rel, name, what=''):
    return f'- [{name}]({base}{rel}){": " + what if what else ""}'


def text(base):
    import guides
    import seg_pages
    out = ['# Run To Your Bets', '',
           '> Run To Your Bets is a sports betting data site built around first-segment bets: the 1st period (NHL), '
           'the 1st quarter and 1st half (NBA, WNBA, NFL, college football and college basketball), the 1st inning and first five '
           'innings (MLB). It shows today\'s odds at every major U.S. sportsbook with the best price outlined, '
           'and trends, streaks, team records and picks for each segment, graded every night from saved lines and final scores.', '',
           'Key facts:', '',
           '- Records and units are graded at the closing line and price we saved; pushes are left out of win rates.',
           '- The 1st Quarter / 1st Half moneyline is measured 2-way (a tied segment is a push). The NHL also has a 3-way 1st Period line.',
           '- Overtime never counts in a 1st Quarter, 1st Half or 1st Period bet.',
           '- Free accounts get 4 picks a day per sport; Premium unlocks every pick, parlay, trend and ranking.',
           '- 21+ only. Run To Your Bets is information, not a sportsbook: it takes no bets.', '']
    out += ['## Sports', '']
    for sp in sports.LAUNCHED:
        s, sec = sp['slug'], sp['sections']
        out.append(link(base, f'{s}/', f'{lab(sp)} betting', f'today\'s {lab(sp)} games, The Big Numbers, line moves and the top trends'))
        out.append(link(base, f'{s}/{sec["odds"]}/', f'{lab(sp)} odds', 'every sportsbook, every segment, the best price outlined'))
        for k in seg_pages.pages(sp):
            seg = seg_pages.NAME[k]
            out.append(link(base, seg_pages.rel(sp, k) + '/', f'{lab(sp)} {seg} odds', f'today\'s {seg} lines, how the {seg} line is set and past seasons'))
        if os.path.exists(os.path.join(ROOT, s, 'line-moves', 'index.html')):   # Line Moves (Chris, Dec 19)
            out.append(link(base, f'{s}/line-moves/', f'{lab(sp)} line moves', 'every line that moved since the open, the top 10 first, past days graded'))
        out.append(link(base, f'{s}/{sec["trends"]}/', f'{lab(sp)} trends', 'betting trends on today\'s games, graded every night'))
        out.append(link(base, f'{s}/{sec["streaks"]}/', f'{lab(sp)} streaks', 'teams on runs of covers, Overs and Unders'))
        out.append(link(base, f'{s}/{sec["stats"]}/', f'{lab(sp)} stats', 'league-wide records in every segment and market, with units; splits, day of week and combos'))
        out.append(link(base, f'{s}/{sec["teams"]}/', f'{lab(sp)} teams', 'every team\'s record against the spread, the total and the moneyline by segment'))
        out.append(link(base, f'{s}/picks/', f'{lab(sp)} picks', 'today\'s picks with their reasons and a public record'))
        if sp['key'] in sports.CONF_SPORTS:
            out.append(link(base, f'{s}/conferences/', f'{lab(sp)} conferences', 'conference betting records and every conference\'s page'))
    if os.path.exists(os.path.join(ROOT, 'line-moves', 'index.html')):   # Line Moves (Chris, Dec 19)
        out += ['', '## Line moves', '', link(base, 'line-moves/', 'Line moves', 'every line move since the open today, 1st quarter, 1st half, 1st period and full game, by sport')]
    if os.path.exists(os.path.join(ROOT, 'power-ratings', 'index.html')):   # Power Ratings (Chris, Dec 29)
        out += ['', '## Power ratings', '', link(base, 'power-ratings/', 'Power ratings', 'every NBA, NFL, NHL, MLB, WNBA, college basketball and college football team rated, plus the power conferences in college baseball, 100 is the baseline, with the chance to win and fair moneyline, updated every day'),
                link(base, 'betting-tools/make-your-own-line/', 'Make Your Own Line', 'pick two teams, change the ratings and see the projected spread, moneyline and total')]
    if os.path.exists(os.path.join(ROOT, 'betting-tools', 'series-price', 'index.html')):
        out.append(link(base, 'betting-tools/series-price/', 'Series Price Calculator', 'the projected series price for any two NBA, NHL, MLB or WNBA teams, best of 3, 5 or 7, with home court'))
    if os.path.exists(os.path.join(ROOT, 'futures', 'index.html')):   # written by the build before llms.txt
        out += ['', '## Futures odds', '', link(base, 'futures/', 'Futures odds', 'odds to win the Super Bowl, the NBA title, the Stanley Cup, March Madness and the College Football Playoff, best price per team')]
    if os.path.exists(os.path.join(ROOT, 'tv', 'index.html')):   # written by the build before llms.txt (tests run on committed pages)
        out += ['', '## Games on TV', '',
                link(base, 'tv/', 'Games on TV tonight', 'what channel every game is on tonight, every sport, with the start time'),
                link(base, 'tv/tomorrow/', 'Games on TV tomorrow', 'tomorrow\'s games and channels')]
    if os.path.exists(os.path.join(ROOT, 'parlays', 'index.html')):   # written by the build
        out += ['', '## Parlays', '',
                link(base, 'parlays/', 'Parlay picks by sport', 'each sport\'s parlays from our picks (NBA, NHL, college basketball, NFL, college football), the tools and the five parlay types'),
                link(base, 'parlays/multi-sport/', 'Multi-sport parlays', 'the best legs from every sport on one ticket, three of each parlay type'),
                link(base, 'parlays/parlay-calculator/', 'Parlay calculator', 'what any parlay pays, with the true odds and the book\'s edge when you add the other side of each leg'),
                link(base, 'parlays/round-robin-calculator/', 'Round robin calculator', 'tickets, cost and the average return for 3 to 8 legs and any parlay sizes'),
                link(base, 'parlays/payouts/', 'Parlay payouts', 'what 2 to 10 team parlays pay at apps vs a Vegas parlay card vs true odds')]
    if os.path.exists(os.path.join(ROOT, 'betting-tools', 'index.html')):   # the betting tools (Chris, Dec 28)
        out += ['', '## Betting tools', '',
                link(base, 'betting-tools/', 'Betting tools', 'every calculator in one place'),
                link(base, 'betting-tools/let-it-ride/', 'Let It Ride calculator', 'what a bet becomes when every win rolls into the next one, with house limits and real team streaks'),
                link(base, 'futures/sudden-death/', 'Sudden Death calculator', 'take the future or roll the moneyline: every team in the NFL playoffs, the College Football Playoff and March Madness'),
                link(base, 'betting-tools/bet-size-simulator/', 'Bet size simulator', 'flat betting, Martingale, Fibonacci and Paroli compared on real seasons or your own numbers'),
                link(base, 'betting-tools/martingale-calculator/', 'Martingale calculator', 'the next bet after every win or loss, and how it did on every team this season'),
                link(base, 'betting-tools/fibonacci-calculator/', 'Fibonacci calculator', 'the next bet after every win or loss, and how it did on every team this season'),
                link(base, 'betting-tools/paroli-calculator/', 'Paroli calculator', 'the next bet after every win or loss, and how it did on every team this season')]
    out += ['', '## Best Bets', '',
            link(base, 'best-bets/', 'Best Bets', 'one article per game: our bets, the story and the numbers behind them, graded at the posted price'),
            link(base, 'best-bets/cd/', 'CD', 'an author of the pro sports Best Bets')]
    for u, n, d in (('best-bets/dj/', 'Donovan James (DJ)', 'an author of the college and pro Best Bets'),
                    ('best-bets/tom/', 'Tom Andersen', 'an author of the basketball and hockey Best Bets'),
                    ('betting-staff/', 'Betting Staff', 'the staff behind Run It Back, the nightly betting recap')):
        if os.path.exists(os.path.join(ROOT, u, 'index.html')):   # written by the build (tests run on committed pages)
            out.append(link(base, u, n, d))
    try:
        import best_bets
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        live = [a for a in best_bets.load() if a.get('status') == 'live' and a.get('published')]
        live.sort(key=lambda a: a.get('start') or '', reverse=True)
        for a in live[:20]:
            out.append(link(base, best_bets.page_dir(a), a.get('headline') or 'Best Bets', (a.get('dek') or '').strip()))
    except Exception:
        pass
    out += ['', '## Learn', '',
            link(base, 'how-to-use/', 'How to use Run To Your Bets', 'every page explained, step by step'),
            link(base, f'{guides.INDEX_DIR}/', 'Betting guides', 'how each bet works, with real examples')]
    for slug, name, what in guides.GENERAL:
        out.append(link(base, f'{guides.INDEX_DIR}/{slug}/', name, what))
    out.append(link(base, f'{guides.INDEX_DIR}/glossary/', 'Betting glossary', 'every term on the site, A to Z'))
    for sp in sports.LAUNCHED:
        out.append(link(base, f'{sp["slug"]}/betting-guide/', f'{lab(sp)} betting guide', f'the {lab(sp)} first-segment bets explained'))
    out += ['', '## About', '',
            link(base, 'about/', 'About Run To Your Bets', 'why it was built and how the data works'),
            link(base, 'pricing/', 'Pricing', 'Free and Premium'), '',
            '## Optional', '',
            link(base, 'sitemap.xml', 'Sitemap', 'every page, including each team and matchup page'), '']
    return '\n'.join(out)


def write(base):
    body = text(base)
    with open(PATH, 'w', encoding='utf-8') as f:
        f.write(body)
    return body
