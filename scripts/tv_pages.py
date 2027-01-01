"""Games on TV (Chris, Dec 14): a search play. Simple pages that answer "what channel is the game on":
one line a game, "7:00 p.m. ET - Raptors at Hornets - YES Network | NBA League Pass", at most 2 ways
to watch (ESPN's listing, national first, then the league's own stream). No odds on the page: each game
links to its matchup page, where the odds are.

Pages (rebuilt every refresh, titles carry the date):
  /tv/                   tonight, every in-season sport
  /tv/{sport}/           tonight, one sport; football (Chris, Dec 16): the week, Tuesday to Monday, the full slate
  /tv/tomorrow/          tomorrow, every sport
  (/tv/ and /tv/tomorrow/ list football last, as its week from that day on, 5 games then More)
  /tv/bowl-games/        every bowl and College Football Playoff game still to play (December to January)

SEO: the date in every title, a short answer up top, SportsEvent markup per game (ItemList) with the
channel, FAQPage from the day's own data, linked from the footer, each arena's Slate and Best Bets.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front  # noqa: E402
import sports  # noqa: E402

ET = front.ET
TV = 'tv/'
BOWLS = 'tv/bowl-games/'

# national TV and streaming: shown first, in gold (anything else is local or a team's own channel)
NATIONAL = {'ESPN', 'ESPN2', 'ESPNU', 'ESPNEWS', 'ABC', 'CBS', 'FOX', 'NBC', 'TNT', 'TBS', 'truTV', 'NBA TV', 'NHL Network',
            'NFL Network', 'MLB Network', 'FS1', 'FS2', 'CBS Sports Network', 'Big Ten Network', 'SEC Network', 'ACC Network',
            'Peacock', 'Prime Video', 'Netflix', 'ESPN+', 'Paramount+', 'Max', 'ION', 'CW', 'USA Network', 'NBC Sports Network'}
CLEAN = {'NHLN': 'NHL Network', 'NFLN': 'NFL Network', 'MLBN': 'MLB Network', 'CBSSN': 'CBS Sports Network', 'BTN': 'Big Ten Network',
         'SECN': 'SEC Network', 'ACCN': 'ACC Network', 'ACC Network': 'ACC Network', 'ESPNU': 'ESPNU', 'HBO MAX': 'Max', 'HBO Max': 'Max',
         'Fox': 'FOX', 'NBCSN': 'NBC Sports Network', 'DAZN (YES)': 'YES Network', 'DAZN MEM': 'FanDuel Sports Network',
         'DAZN MIN': 'FanDuel Sports Network', 'DAZN SAS': 'FanDuel Sports Network', 'DAZN IND': 'FanDuel Sports Network',
         'DAZN CLE': 'FanDuel Sports Network', "Arizona's Family 3TV": '3TV', "Arizona's Family CBS5": 'CBS5', 'MNMT': 'Monumental Sports',
         'NBCSP': 'NBC Sports Philadelphia', 'NBCSCA': 'NBC Sports California', 'NBCSBA': 'NBC Sports Bay Area', 'NBCSCH': 'NBC Sports Chicago',
         'NBCSB': 'NBC Sports Boston', 'ALT': 'Altitude', 'MSG': 'MSG Network', 'MSGSN': 'MSG Sportsnet', 'SNP': 'Sportsnet Pacific',
         'SN': 'Sportsnet', 'SNO': 'Sportsnet Ontario', 'TVAS': 'TVA Sports', 'KFAA-TV': 'KFAA', 'KJZZ-TV': 'KJZZ', 'ACCNX': 'ACC Network Extra',
         'B1G+': 'B1G+', 'MW+': 'Mountain West Network', 'SECN+': 'SEC Network+'}
# every game gets a way to watch: the league's own out-of-market stream when ESPN lists one channel or none
STREAM = {'nba': 'NBA League Pass', 'wnba': 'WNBA League Pass', 'nhl': 'ESPN+', 'mlb': 'MLB.TV', 'nfl': 'NFL+'}
SPORT_WORD = {'nba': 'NBA', 'nhl': 'NHL', 'nfl': 'NFL', 'mlb': 'MLB', 'wnba': 'WNBA', 'ncaab': 'College Basketball',
              'ncaaf': 'College Football', 'ncaabase': 'College Baseball'}


def esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))


def clean(ch):
    ch = str(ch).strip()
    return CLEAN.get(ch, ch)


def channels(key, tv):
    """At most 2 ways to watch: national first, then the listed local channel, then the league's stream."""
    names = []
    for c in tv or []:
        c = clean(c)
        if c and c not in names:
            names.append(c)
    nat = [c for c in names if c in NATIONAL]
    local = [c for c in names if c not in NATIONAL]
    out = (nat + local)[:2]
    s = STREAM.get(key)
    if s and s not in out and len(out) < 2:
        out.append(s)
    return out


def time_txt(iso):
    t = datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone(ET)
    return t.strftime('%-I:%M ') + ('a.m.' if t.hour < 12 else 'p.m.') + ' ET'


def day_of(iso):
    return datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone(ET).date()


def name(sp, slug):
    t = sp.team(slug)
    return t.get('short') or t.get('name') or (sp.doc.get('otherTeams') or {}).get(slug) or sp.code(slug)


def bowl_of(sp, g):
    if sp.key != 'ncaaf':
        return ''
    note = (g.get('note') or '').split(' - ')[0].strip()
    if not re.search(r'bowl|classic|playoff|championship', note, re.I):
        return ''
    p = note.split(' ', 1)
    if len(p) == 2 and re.fullmatch(r'[A-Z0-9]{3,}', p[0]) and re.search(r'\d', p[0]):
        note = p[1]
    return note


_SP = {}


def sport(key):
    if key not in _SP:
        _SP[key] = front.Sport(sports.BY_KEY[key])
    return _SP[key]


def games_on(day, keys=None, bowls=False, start_after=None, until=None):
    """[(sport, game)] starting on an ET day, or from `day` through `until` (bowls: every bowl from today on), by start time."""
    out = []
    for s in sports.LAUNCHED:
        k = s['key']
        if keys and k not in keys:
            continue
        if bowls and k != 'ncaaf':
            continue
        try:
            sp = sport(k)
        except Exception:
            continue
        for d, g in sp.all_games():
            st = g.get('start')
            if not st or g.get('state') in ('postponed', 'canceled'):
                continue
            gd = day_of(st)
            if bowls:
                if gd < day or not bowl_of(sp, g) or g.get('state') in ('final', 'post'):
                    continue
            elif until:
                if not (day <= gd <= until):
                    continue
            elif gd != day:
                continue
            teams = sp.doc.get('teams') or {}
            if g.get('away') not in teams or g.get('home') not in teams:
                continue   # only games where both teams have a team page (Chris, Dec 15: they're the ones with odds)
            out.append((sp, g))
    out.sort(key=lambda x: (x[1].get('start') or '', x[0].key))
    return out


FOOTBALL = ('nfl', 'ncaaf')


def football_week(day, key):
    """Football's TV week (Chris, Dec 16): Tuesday to Monday, from `day` on. Nothing left this week: the next one."""
    start = day - timedelta(days=(day.weekday() - 1) % 7)   # the Tuesday on or before `day`
    end = start + timedelta(days=6)                           # through Monday
    gs = games_on(max(day, start), keys=[key], until=end)
    if not gs:
        start, end = start + timedelta(days=7), end + timedelta(days=7)
        gs = games_on(start, keys=[key], until=end)
    return start, end, gs


def span(a, b):
    """'Dec 15-21' or 'Dec 29 - Jan 4'."""
    if a.month == b.month:
        return f"{a.strftime('%b')} {a.day}-{b.day}"
    return f"{a.strftime('%b')} {a.day} - {b.strftime('%b')} {b.day}"


def matchup_href(sp, g, root):
    try:
        import h2h
        p = h2h.path(sp.sp, sp.doc, g['away'], g['home'])
    except Exception:
        p = None
    return f"{root}{p.lstrip('/')}" if p else ''


def line_html(sp, g, root, with_sport=False, with_day=False):
    chs = channels(sp.key, g.get('tv'))
    ch = ' <span class="tv-sep">|</span> '.join(f'<span class="tv-ch{" tv-nat" if c in NATIONAL else ""}">{esc(c)}</span>' for c in chs) \
        or '<span class="tv-ch tv-none">No TV listed</span>'
    def side(slug):
        # Chris, Dec 16: the full name where there's room (Miami Dolphins, South Alabama Jaguars), the short name on phones
        short = name(sp, slug)
        full = sp.team(slug).get('name') or short
        nm = (f'<span class="tv-nm-l">{esc(full)}</span><span class="tv-nm-s">{esc(short)}</span>' if full != short
              else f'<span>{esc(short)}</span>')
        return f'<span class="tv-tm">{sp.badge(slug, 20, root)}{nm}</span>'
    game = f'{side(g["away"])}<span class="tv-at">at</span>{side(g["home"])}'
    href = matchup_href(sp, g, root)
    game = f'<a class="tv-game" href="{href}">{game}</a>' if href else f'<span class="tv-game">{game}</span>'
    when = f'<span class="tv-hr">{esc(time_txt(g["start"]))}</span>'
    if with_day:   # bowl and multi-day lists: the day on its own line above the time
        day = datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).strftime('%a, %b %-d')
        when = f'<span class="tv-day">{esc(day)}</span>' + when
    bowl = bowl_of(sp, g)
    extra = f'<span class="tv-note">{esc(bowl)}</span>' if bowl else ''
    tag = f'<span class="tv-sp">{esc(SPORT_WORD.get(sp.key, sp.key))}</span>' if with_sport else ''
    return (f'<li class="tv-row{" tv-row2" if with_day else ""}"><span class="tv-t">{when}</span>'
            f'<span class="tv-g">{tag}{game}{extra}</span><span class="tv-c">{ch}</span></li>')


def event_ld(sp, g, base):
    ev = {'@type': 'SportsEvent', 'name': f"{sp.full_name(g['away'])} at {sp.full_name(g['home'])}", 'startDate': g['start'],
          'sport': SPORT_WORD.get(sp.key, sp.key),
          'awayTeam': {'@type': 'SportsTeam', 'name': sp.full_name(g['away'])},
          'homeTeam': {'@type': 'SportsTeam', 'name': sp.full_name(g['home'])},
          'eventStatus': 'https://schema.org/EventScheduled'}
    chs = channels(sp.key, g.get('tv'))
    if chs:
        ev['description'] = 'On ' + ' and '.join(chs)
    ven = g.get('ven') or g.get('venue')
    if isinstance(ven, str) and ven:
        ev['location'] = {'@type': 'Place', 'name': ven}
    href = matchup_href(sp, g, '/')
    if href:
        ev['url'] = base.rstrip('/') + href
    return ev


def site_base():
    try:
        import seo
        return seo.site_url()
    except Exception:
        return 'https://runtoyourbets.com/'


def faq(items):
    if not items:
        return '', ''
    html = '<section class="tv-faq"><h2>FAQ</h2>' + ''.join(f'<h3>{esc(q)}</h3><p>{a}</p>' for q, a in items) + '</section>'
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub(r'<[^>]+>', '', a)}} for q, a in items]}
    return html, ld


_ACTIVE = {}


def active_keys(today, days=10):
    """The sports with a game in the next `days` days (an off-season sport gets no TV page or pill)."""
    if today in _ACTIVE:
        return _ACTIVE[today]
    keys = _ACTIVE.setdefault(today, [])
    for s in sports.LAUNCHED:
        if s['key'] not in SPORT_WORD:
            continue
        try:
            sp = sport(s['key'])
        except Exception:
            continue
        if any(g.get('start') and today <= day_of(g['start']) <= today + timedelta(days=days) for _, g in sp.all_games()):
            keys.append(s['key'])
    return keys


def pills(root, cur):
    keys = active_keys(datetime.now(timezone.utc).astimezone(ET).date())
    out = [f'<a class="bb-pill{" on" if cur == "all" else ""}" href="{root}{TV}">All sports</a>']
    out += [f'<a class="bb-pill{" on" if cur == k else ""}" href="{root}{TV}{sports.BY_KEY[k]["slug"]}/">{sports.pill_name(k, SPORT_WORD[k])}</a>' for k in keys]
    out.append(f'<a class="bb-pill{" on" if cur == "tomorrow" else ""}" href="{root}{TV}tomorrow/">Tomorrow</a>')
    if 'ncaaf' in keys:
        out.append(f'<a class="bb-pill{" on" if cur == "bowls" else ""}" href="{root}{BOWLS}">Bowl Games</a>')
    return f'<nav class="bb-pills tv-pills" aria-label="TV schedule">{"".join(out)}</nav>'


CONTENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'content', 'tv')


def intro(name):
    """Chris's own words for a TV page (content/tv/{name}.md), under the title; '' if none."""
    path = os.path.join(CONTENT, name + '.md')
    if not os.path.exists(path):
        return ''
    import daily
    with open(path, encoding='utf-8') as f:
        return f'<div class="tv-intro pv-body">{daily.to_html(f.read())}</div>'


def page_body(root, h1, sub, groups, cur, faq_items, base, empty, words=''):
    rows, ld_items = '', []
    for head, gs, opts in groups:
        if not gs:
            continue
        opts = dict(opts)
        more = opts.pop('more', 0)   # show the first `more` games, the rest behind More (Chris, Dec 16)
        cut = more if more and len(gs) > more + 1 else len(gs)
        items = ''.join(line_html(sp, g, root, **opts).replace('<li class="tv-row', '<li class="tv-row tv-xtra', 1) if j >= cut
                        else line_html(sp, g, root, **opts) for j, (sp, g) in enumerate(gs))
        rows += f'<h2 class="tv-h">{esc(head)}</h2><ul class="tv-list">{items}</ul>'
        if cut < len(gs):   # the rest open inside the same card (Chris, Dec 16: a second card looked broken on desktop)
            rows += (f'<button type="button" class="tv-more" onclick="this.previousElementSibling.classList.toggle(\'tv-open\');this.classList.toggle(\'tv-open\')">'
                     f'<span class="tv-more-o">More games ({len(gs) - cut})</span><span class="tv-more-c">Less</span></button>')
        ld_items += [event_ld(sp, g, base) for sp, g in gs]
    if not rows:
        rows = f'<p class="tv-empty">{esc(empty)}</p>'
    fh, fld = faq(faq_items)
    lds = []
    if ld_items:
        lds.append({'@context': 'https://schema.org', '@type': 'ItemList', 'name': h1,
                    'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': e} for i, e in enumerate(ld_items[:200])]})
    if fld:
        lds.append(fld)
    scripts = ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace('</', '<\\/') + '</script>' for x in lds)
    return (f'<div class="bb-hub tv-page"><h1 class="pv-h1 bb-hub-h1">{esc(h1)}</h1><p class="ix-sub bb-hub-sub">{sub}</p>'
            f'{words}{pills(root, cur)}{rows}'
            f'<p class="tv-foot">Times are Eastern. Each game links to its matchup page with tonight&rsquo;s odds, trends and streaks. '
            f'Channels come from the league&rsquo;s listings and can change; local broadcasts are blacked out outside the team&rsquo;s area.</p>'
            f'{fh}</div>{scripts}')


def nat_count(gs):
    return sum(1 for sp, g in gs if any(c in NATIONAL for c in channels(sp.key, g.get('tv'))))


def pages(now_utc=None):
    """[(dir, title, description, body(root))] for every TV page."""
    now_utc = now_utc or datetime.now(timezone.utc)
    today = now_utc.astimezone(ET).date()
    tom = today + timedelta(days=1)
    md = f"{today.strftime('%b')} {today.day}"
    mt = f"{tom.strftime('%b')} {tom.day}"
    base = site_base()
    out = []
    live = active_keys(today)

    def by_sport(gs, day):
        """The day's games by sport; football (Chris, Dec 16) goes last as its Tuesday-to-Monday week, 5 games then More."""
        groups = []
        for k in live:
            if k in FOOTBALL:
                continue
            sub = [x for x in gs if x[0].key == k]
            if sub:
                groups.append((f"{SPORT_WORD.get(k, k)} · {len(sub)} game{'s' if len(sub) != 1 else ''}", sub, {}))
        for k in FOOTBALL:
            if k not in live:
                continue
            a, b, fgs = football_week(day, k)
            if fgs:
                groups.append((f"{SPORT_WORD[k]} this week · {span(a, b)} · {len(fgs)} game{'s' if len(fgs) != 1 else ''}", fgs,
                               {'with_day': True, 'more': 5}))
        return groups

    def first_nat(gs):
        for sp, g in gs:
            chs = [c for c in channels(sp.key, g.get('tv')) if c in NATIONAL]
            if chs:
                return sp, g, chs[0]
        return None

    # /tv/: tonight, every sport
    gs = games_on(today)
    nat = nat_count(gs)
    fq = [(f'What games are on TV tonight?', f'{len(gs)} games across {len({sp.key for sp, _ in gs})} sports on {today.strftime("%A, %B %-d")}, {nat} of them on national TV. Every game is listed above with its channel and start time.' if gs else 'No games are scheduled tonight in the sports we cover.')]
    fn = first_nat(gs)
    if fn:
        sp, g, ch = fn
        fq.append((f"What channel is {name(sp, g['away'])} vs {name(sp, g['home'])} on?", f"{ch}, at {time_txt(g['start'])}."))
    fq.append(('How do I watch a game that isn\'t on national TV?', 'Local games air on the team&rsquo;s regional network in its market. Outside that area, the league&rsquo;s own stream carries them: NBA League Pass, ESPN+ for the NHL, NFL+ and MLB.TV.'))
    out.append((TV, f"Games on TV Today: What's On Tonight, Channels & Start Times ({md}) | Run To Your Bets",
                f"Every game on TV tonight, {md}: NBA, NHL, college basketball and more, with the channel, the stream and the start time for each game.",
                (lambda root, gs=gs, fq=fq: page_body(root, 'Games on TV Tonight', f'What channel every game is on, {esc(today.strftime("%A, %B %-d"))}. Up to two ways to watch each game.',
                                                      by_sport(gs, today), 'all', fq, base, 'No games tonight in the sports we cover. See tomorrow&rsquo;s schedule.', intro('tv')))))

    def football_page(k, word, slug):
        """/tv/nfl/ and /tv/college-football/ (Chris, Dec 16): the week, Tuesday to Monday, the full slate (no More)."""
        a, b, fgs = football_week(today, k)
        wk = span(a, b)
        n = len(fgs)
        sfq = [(f'What {word} games are on TV this week?', (f'{n} {word} game{"s" if n != 1 else ""} from {a.strftime("%A, %B %-d")} to {b.strftime("%A, %B %-d")}, {nat_count(fgs)} on national TV.' if n else f'No {word} games are scheduled this week.'))]
        fn = first_nat(fgs)
        if fn:
            sp, g, ch = fn
            sfq.append((f"What channel is the {name(sp, g['away'])} vs {name(sp, g['home'])} game on?",
                        f"{ch}, {datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).strftime('%A')} at {time_txt(g['start'])}."))
        if STREAM.get(k):
            sfq.append((f'How can I stream {word} games?', f'{STREAM[k]} carries {word} games on your phone or tablet; national games stream on the network&rsquo;s own app.'))
        # Chris, Dec 19 (Search Console: "nfl games today where to watch", "nfl games on tv today", "nfl games today live"):
        # on a game day the page leads with today's games in one plain answer, worded the way people search
        tg = [(sp, g) for sp, g in fgs if day_of(g['start']) == today]

        def watch(sp, g):
            ch = ' or '.join(channels(sp.key, g.get('tv'))) or 'TBA'
            return f"{name(sp, g['away'])} at {name(sp, g['home'])}, {time_txt(g['start'])} on {ch}"
        if tg:
            ans = f"{len(tg)} {word} game{'s' if len(tg) != 1 else ''} today, {today.strftime('%A, %B %-d')}: " + '; '.join(watch(sp, g) for sp, g in tg) + '.'
            sfq.insert(0, (f'What {word} games are on today, and where can I watch them?', ans))
            if STREAM.get(k):
                sfq.insert(1, (f'How can I watch {word} games live today?', f'On the channel listed for each game, or live on {STREAM[k]} and the network&rsquo;s own app.'))
            # Chris, Jan 1 (SEO plan: the searches say "today", "live", "where to watch")
            title = f"{word} Games Today ({md}): TV Channel, Live Stream & Kickoff Times | Run To Your Bets"
            tail = f" Every {word} game this week with its channel and kickoff."
            desc = f"Where to watch {word} games today, {md}: {watch(*tg[0])}." + tail
            if len(desc) > 165:   # Search Console's 110-165 (tests/test_seo_text)
                desc = f"Where to watch {word} games today, {md}: {len(tg)} game{'s' if len(tg) != 1 else ''} with the channel, the stream and the kickoff time, plus the rest of this week."
            h1 = f'{word} Games Today: TV Channels and How to Watch Live'
            today_box = (f'<div class="tv-today"><h2 class="tv-h">Today &middot; {esc(today.strftime("%A, %B %-d"))}</h2>'
                         f'<p class="tv-ans">{esc(ans)}</p></div>')
        else:
            # Chris, Jan 1: "Today" stays in the title on a day off (Google keeps the title it last saw);
            # the page says there's none today and names the next game
            nxt = [(sp, g) for sp, g in fgs if day_of(g['start']) > today]
            title = f"{word} Games Today ({md}): TV Channels, Live Stream & Kickoff Times This Week | Run To Your Bets"
            if nxt:
                sp0, g0 = nxt[0]
                nday = datetime.fromisoformat(g0['start'].replace('Z', '+00:00')).astimezone(ET).strftime('%A, %B %-d')
                ans = f"No {word} games today, {today.strftime('%A, %B %-d')}. Next up: {watch(sp0, g0)}, {nday}."
                desc = f"No {word} games today, {md}. Next up {nday}: every {word} game this week with its TV channel, live stream and kickoff time."
                if len(desc) > 165:
                    desc = f"No {word} games today, {md}. Every {word} game this week with its TV channel, live stream and kickoff time."
            else:
                ans = f"No {word} games today, {today.strftime('%A, %B %-d')}."
                desc = f"Where to watch {word} games this week, {wk}: the channel, the stream and the kickoff time for every game, with links to the odds and matchups."
            sfq.insert(0, (f'What {word} games are on today?', ans))
            h1 = f'{word} Games Today: TV Channels and How to Watch Live'
            today_box = (f'<div class="tv-today"><h2 class="tv-h">Today &middot; {esc(today.strftime("%A, %B %-d"))}</h2>'
                         f'<p class="tv-ans">{esc(ans)}</p></div>')
        return (f'{TV}{slug}/', title, desc,
                (lambda root, fgs=fgs, sfq=sfq, word=word, k=k, wk=wk, h1=h1, today_box=today_box: page_body(
                    root, h1, f'What channel every {esc(word)} game is on, {esc(wk)} (Tuesday to Monday).',
                    [(f"{word} · {wk} · {len(fgs)} game{'s' if len(fgs) != 1 else ''}", fgs, {'with_day': True})], k, sfq, base,
                    f'No {word} games this week.', today_box + intro(slug))))

    # /tv/{sport}/: tonight, one sport (in-season sports)
    for k in live:
        if k not in SPORT_WORD:
            continue
        word = SPORT_WORD[k]
        sgs = [x for x in gs if x[0].key == k]
        slug = sports.BY_KEY[k]['slug']
        if k in FOOTBALL:
            out.append(football_page(k, word, slug))
            continue
        n = len(sgs)
        fn = first_nat(sgs)
        sfq = [(f'What {word} games are on TV tonight?', (f'{n} {word} game{"s" if n != 1 else ""} on {today.strftime("%A, %B %-d")}, {nat_count(sgs)} on national TV.' if n else f'No {word} games are scheduled tonight.'))]
        if fn:
            sp, g, ch = fn
            sfq.append((f"What channel is the {name(sp, g['away'])} vs {name(sp, g['home'])} game on?", f"{ch}, at {time_txt(g['start'])}."))
        if STREAM.get(k):
            sfq.append((f'How can I stream {word} games?', f'{STREAM[k]} carries out-of-market {word} games; national games stream on the network&rsquo;s own app.'))
        desc = (f"{word} games on TV tonight, {md}: the channel, the stream and the start time for every game, with links to tonight's odds and matchups.")
        out.append((f'{TV}{slug}/', f"{word} Games Today ({md}): TV Channel, Live Stream & Start Times | Run To Your Bets", desc,
                    (lambda root, sgs=sgs, sfq=sfq, word=word, k=k: page_body(root, f'{word} Games Today: TV Channels and How to Watch',
                                                                            f'What channel every {esc(word)} game is on, {esc(today.strftime("%A, %B %-d"))}.',
                                                                            [(f"{word} · {len(sgs)} game{'s' if len(sgs) != 1 else ''}", sgs, {})], k, sfq, base,
                                                                            f'No {word} games tonight. See tomorrow&rsquo;s schedule.', intro(sports.BY_KEY[k]['slug'])))))

    # /tv/tomorrow/
    tgs = games_on(tom)
    tfq = [('What games are on TV tomorrow?', f'{len(tgs)} games on {tom.strftime("%A, %B %-d")}, {nat_count(tgs)} on national TV.' if tgs else 'No games are scheduled tomorrow in the sports we cover.')]
    out.append((f'{TV}tomorrow/', f"Games on TV Tomorrow: Channels & Start Times ({mt}) | Run To Your Bets",
                f"Every game on TV tomorrow, {mt}: the channel, the stream and the start time for NBA, NHL, college basketball, football and more.",
                (lambda root, tgs=tgs, tfq=tfq: page_body(root, 'Games on TV Tomorrow', f'What channel every game is on, {esc(tom.strftime("%A, %B %-d"))}.',
                                                          by_sport(tgs, tom), 'tomorrow', tfq, base, 'No games tomorrow in the sports we cover.', intro('tomorrow')))))

    # /tv/bowl-games/
    if 'ncaaf' in live:
        bgs = games_on(today, bowls=True)
        season = today.year if today.month >= 8 else today.year - 1
        bfq = [('What bowl games are on TV today?', ('; '.join(f"{bowl_of(sp, g)}: {name(sp, g['away'])} vs {name(sp, g['home'])}, {time_txt(g['start'])} on {' and '.join(channels('ncaaf', g.get('tv'))) or 'TBA'}" for sp, g in bgs if day_of(g['start']) == today) or 'No bowl games today. The next ones are listed above.'))]
        if bgs:
            sp, g = bgs[0]
            bfq.append((f"What channel is the {bowl_of(sp, g)} on?", f"{' and '.join(channels('ncaaf', g.get('tv'))) or 'Not announced yet'}, {datetime.fromisoformat(g['start'].replace('Z', '+00:00')).astimezone(ET).strftime('%A, %B %-d')} at {time_txt(g['start'])}."))
        bfq.append(('Where can I stream the bowl games?', 'Bowls on ESPN, ESPN2, ABC and ESPNU stream on the ESPN app; FOX and CBS bowls stream on their own apps.'))
        out.append((BOWLS, f"Bowl Games TV Schedule {season}-{str(season + 1)[2:]}: Channels, Dates & Kickoff Times | Run To Your Bets",
                    f"Every bowl game still to play in the {season}-{str(season + 1)[2:]} season: the date, kickoff time and channel, with a link to each matchup's odds and trends.",
                    (lambda root, bgs=bgs, bfq=bfq: page_body(root, 'Bowl Games TV Schedule', 'Every bowl game still to play: the date, kickoff and channel.',
                                                              [(f'{len(bgs)} bowl game{"s" if len(bgs) != 1 else ""} to go', bgs, {'with_day': True})], 'bowls', bfq, base,
                                                              'The bowl schedule is set in early December.', intro('bowl-games')))))
    return out


def sitemap_dirs(now_utc=None):
    return [d for d, *_ in pages(now_utc)]
