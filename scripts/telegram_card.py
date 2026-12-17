"""
Telegram's morning card (Chris, Dec 9): today's slate, the Matchup of the Day (Dec 17), 1 free pick, the 3 hottest
trends, the 3 longest streaks and the biggest line moves, from the same data and
functions as the home page (front.py), so the card never says more than the site
shows a guest. Every game links its matchup page and the free pick its sport's Picks page (Dec 17).

Posts on its own since Dec 17 (Chris: "make that automatic"): the refresh runs --draft --if-due --auto from 8:00 AM ET,
which posts the card and sends Chris a copy. Without --auto it is the old approve-first flow (Dec 9):
  --draft    build today's card, save it to data_feed/telegram_drafts/{date}-morning.json
             and send it privately to Chris (config/telegram.json review_chat) with
             "Approve: Actions > Telegram post > publish"
  --publish  post today's saved draft to the channel, once (telegram_log.json)
  --print    build and print it, nothing sent
"""
import argparse
import html
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import front  # noqa: E402
import picks_pages  # noqa: E402
import telegram_post  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York')
DRAFTS = os.path.join(ROOT, 'data_feed', 'telegram_drafts')
CONFIG = os.path.join(ROOT, 'config', 'telegram.json')
SITE = 'https://runtoyourbets.com/'
ICON = {'nba': '🏀', 'ncaab': '🏀', 'wnba': '🏀', 'nfl': '🏈', 'ncaaf': '🏈', 'nhl': '🏒', 'mlb': '⚾', 'ncaabase': '⚾'}


def e(s):
    return html.escape(str(s), quote=False)


def link(url, text):
    """A link to the page the line is about (Chris, Dec 17: posts link the page, not just the home page)."""
    return f'<a href="{e(url)}">{text}</a>' if url else text


def matchup_url(sp, g):
    try:
        import h2h
        p = h2h.path(sp.sp, sp.doc, g['away'], g['home'])
    except Exception:
        p = None
    return SITE + p.lstrip('/') if p else ''


def picks_url(sp):
    return f"{SITE}{sp.sp['slug']}/picks/"


def game_link(sp, g):
    """'DAL @ PHI', linked to the matchup page."""
    return link(matchup_url(sp, g), f"{e(sp.code(g['away']))} @ {e(sp.code(g['home']))}")


def motd(S, now):
    """Matchup of the Day (Chris, Dec 17, for Telegram): tonight's game with the most trends behind one bet
    (front.motd_pick, hub.py's rule), its bet, its top trends, a link to the matchup page."""
    try:
        got = front.motd_pick(S, now)
    except Exception as x:
        print('motd:', x)
        return ''
    if not got:
        return ''
    sp, m, g = got
    if started(g, now):
        return ''
    rows = [f"{ICON.get(sp.key, '')} {e(sp.label)} · {game_link(sp, g)} · {e(when(g.get('start') or m.get('start'), now))}",
            f"Trend to watch: <b>{e(m.get('bet') or '')}</b>" + (f" · {e(m['label'])}" if m.get('label') else '')]
    for t in (m.get('trends') or [])[:3]:
        txt, rec = t.get('text') or '', t.get('rec') or ''
        rows.append(f"• {e(txt)}" + (f": {e(rec)}" if rec and rec not in txt else ''))
    url = matchup_url(sp, g)
    if url:
        rows.append(link(url, 'Full matchup →'))
    return '\n'.join(rows)


def best_bets(now, hours=48):
    """Our Best Bets still to start in the next two days, each linked to its article (Dec 17)."""
    import best_bets as bb
    out = []
    for a in bb.front_order([a for a in bb.load() if bb.on_front(a, now)]):
        t = front.parse(a.get('start'))
        if not t or (t - now).total_seconds() > hours * 3600:
            continue
        b = bb.lead_bet(a)
        try:
            spx = bb.sport_of(a['sport'])
            bet = bb.bet_label(spx, bb.with_team(a, b), short=True) if b else ''
            game = f"{spx.code(a['away'])} @ {spx.code(a['home'])}"
        except Exception:
            bet, game = '', a.get('game') or ''
        out.append(f"{ICON.get(a['sport'], '')} {link(SITE + bb.page_dir(a), e(game))} · {e(when(a.get('start'), now))}"
                   + (f"\n    <b>{e(bet)}</b>" if bet else ''))
    return out


def started(g, now):
    return front.started(g, now)


def when(start, now):
    """'7:00 PM ET', another day 'Sun 1:00 PM ET'."""
    t = front.parse(start) if start else None
    if not t:
        return ''
    t = t.astimezone(ET)
    return (t.strftime('%a ') if t.date() != now.astimezone(ET).date() else '') + t.strftime('%-I:%M %p') + ' ET'


def slate_line(S, now):
    today = now.astimezone(ET).date().isoformat()
    parts = []
    for sp in S.values():
        n = len([g for g in front.today_lined(sp, today) if not started(g, now)])
        if n:
            parts.append(f'{sp.label} {n}')
    return ' · '.join(parts)


def free_pick(S, now, prefer=None):
    """The strongest pick still to start that a guest sees open on the site (picks_pages.free_ids; Dec 13:
    read from the private log the build has, since the public one drops today's picks until they start);
    prefer: that sport's free pick when it has one (NFL game days)."""
    try:
        with open(picks_pages.picks_v2.log_path(), encoding='utf-8') as f:
            log = json.load(f)
    except (OSError, ValueError):
        return ''
    stamp = now.strftime('%Y-%m-%dT%H:%M')
    free = picks_pages.free_ids()
    cands = [p for xs in picks_pages.todays(log, now, S).values() for p in xs
             if p.get('id') in free and (p.get('start') or '')[:16] > stamp and p.get('status') in ('pending', None)]
    if prefer and any(p.get('sport') == prefer for p in cands):
        cands = [p for p in cands if p.get('sport') == prefer]
    if not cands:
        return ''
    today = now.astimezone(ET).date().isoformat()
    todays = [p for p in cands if front.parse(p['start']) and front.parse(p['start']).astimezone(ET).date().isoformat() == today]
    p = max(todays or cands, key=lambda p: (p.get('net') or 0, p.get('agree') or 0))   # today's games first
    sp = S.get(p['sport'])
    if not sp:
        return ''
    t = when(p.get('start'), now)
    why = (p.get('says') or [''])[0]
    return (f"{ICON.get(sp.key, '')} {e(sp.label)} · {game_link(sp, p)} · {e(t)}\n"
            f"<b>{e(picks_pages.picks_v2.line_words(p['pick'], sp.key))} {e(picks_pages.price_txt(p['price']))}</b>"
            + (f"\n<i>{e(why)}</i>" if why else '')
            + f"\n{link(picks_url(sp), 'All of today’s ' + e(sp.label) + ' picks →')}")


def trends(S, now, n=3):
    out = []
    for sp, c, by_id, xs in front.hot_cards(S, now, left=True)[:n]:
        x = xs[0]
        g = by_id[str(x['id'])]
        num = front.bet_num(c, x, g)
        bet = (f"{sp.code(g[x['side']])} {num}".strip() if x.get('side') else (x.get('label') or '').split(' · ')[0])
        out.append(f"{ICON.get(sp.key, '')} {e(c['title'])}: <b>{round(c['rate'] * 100)}%</b> ({c['w']}-{c['l']})\n"
                   f"    → {game_link(sp, g)}: {e(bet)}")
    return out


def streaks(S, now, n=3):
    out = []
    for x in front.streaks(S, now)[:n * 2]:
        sp, g, side = x['sport'], x['game'], x['side']
        if started(g, now):
            continue
        opp = g['home' if side == 'away' else 'away']
        line = front.streak_line(sp, x['m'], x['st'], x['k'])
        out.append(f"{ICON.get(sp.key, '')} <b>{e(sp.code(g[side]))}</b> {e(line)} · {link(matchup_url(sp, g), ('@ ' if side == 'away' else 'vs ') + e(sp.code(opp)))} {e(when(g.get('start'), now))}")
        if len(out) == n:
            break
    return out


def line_moves(S, now, n=2):
    """The biggest moves since the open on today's games still to start (Line Check)."""
    today = now.astimezone(ET).date().isoformat()
    seg_name = {'1q': '1Q', '1h': '1H', '1p': '1P', '1i': '1st inning', 'f5': 'F5', 'game': 'Game'}
    found = []
    for sp in S.values():
        try:
            with open(os.path.join(ROOT, sp.sp['slug'], 'linecheck.json'), encoding='utf-8') as f:
                lc = json.load(f)
        except (OSError, ValueError):
            continue
        games = {str(g['id']): g for g in sp.games(today) if not started(g, now)}
        for gid, gm in (lc.get('games') or {}).items():
            g = games.get(gid)
            if not g:
                continue
            for seg, row in gm['m'].items():
                for m in ('ats', 'total'):
                    x = row.get(m)
                    if not x or not x.get('d') or x.get('kind') != 'line':
                        continue
                    if m == 'ats':
                        team = gm['h'] if x['d'] > 0 else gm['a']
                        what = f"{seg_name.get(seg, seg)} spread: {x['pts']:g} pt{'' if x['pts'] == 1 else 's'} toward {team}"
                        detail = f"home {x['o'][0]:+g} → {x['n'][0]:+g}"
                    else:
                        what = f"{seg_name.get(seg, seg)} total {'up' if x['d'] > 0 else 'down'} {x['pts']:g}"
                        detail = f"{x['o'][0]:g} → {x['n'][0]:g}"
                    found.append((x['pts'], f"{ICON.get(sp.key, '')} {link(matchup_url(sp, g), e(gm['a']) + ' @ ' + e(gm['h']))} {e(what)} ({e(detail)})"))
    found.sort(key=lambda f: -f[0])
    return [t for _, t in found[:n]]


def build(now=None):
    now = now or datetime.now(timezone.utc)
    S = front.load(now)
    day = now.astimezone(ET)
    parts = [f"☀️ <b>Run To Your Bets · {day.strftime('%a, %b')} {day.day}</b>"]
    sl = slate_line(S, now)
    if sl:
        parts.append(f"📅 Today: {e(sl)}")
    mo = motd(S, now)
    if mo:
        parts.append(f"⭐ <b>Matchup of the Day</b>\n{mo}")
    bb_rows = best_bets(now)
    if bb_rows:
        parts.append('📝 <b>Best Bets</b> (full write-ups)\n' + '\n'.join(bb_rows))
    fp = free_pick(S, now, prefer='nfl')
    if fp:
        parts.append(f"🎯 <b>Free pick</b>\n{fp}")
    # NFL game days (Chris, Dec 13: "push more NFL"): its own block first (2 trends, 3 streaks, 2 line
    # moves), and the rest of the card from the other sports, so nothing shows twice
    nfl = {k: v for k, v in S.items() if k == 'nfl'}
    if nfl and any(not started(g, now) for g in front.today_lined(nfl['nfl'], day.date().isoformat())):
        block = trends(nfl, now, 2) + streaks(nfl, now, 3) + line_moves(nfl, now, 2)
        if block:
            parts.append(f"🏈 <b>NFL {day.strftime('%A')}</b>\n" + '\n'.join(block))
            S = {k: v for k, v in S.items() if k != 'nfl'}
    tr = trends(S, now)
    if tr:
        parts.append('🔥 <b>Hottest trends</b>\n' + '\n'.join(tr))
    st = streaks(S, now)
    if st:
        parts.append('📈 <b>Streaks on the line</b>\n' + '\n'.join(st))
    lm = line_moves(S, now)
    if lm:
        parts.append('↕️ <b>Line Check: biggest moves</b>\n' + '\n'.join(lm))
    parts.append(f'More picks, trends and streaks free at <a href="{SITE}">runtoyourbets.com</a>')
    return '\n\n'.join(parts).replace('–', '-').replace('—', '-').replace('−', '-')


def config():
    try:
        with open(CONFIG, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def draft_path(now):
    return os.path.join(DRAFTS, f"{now.astimezone(ET).date().isoformat()}-morning.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--draft', action='store_true')
    ap.add_argument('--publish', action='store_true')
    ap.add_argument('--print', action='store_true')
    ap.add_argument('--if-due', action='store_true',
                    help="the refresh's daily draft (Chris, Dec 10): only from 8:00 AM ET (Chris, Dec 12; was 10:30), and only if today has none yet")
    ap.add_argument('--auto', action='store_true',
                    help="with --draft (Chris, Dec 17: \"make that automatic\"): post the card to the channel right away, then send Chris a copy")
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    if a.print:
        print(build(now))
        return
    if a.draft and a.if_due:
        et = now.astimezone(ET)
        if (et.hour, et.minute) < (8, 0) or os.path.exists(draft_path(now)):
            print('morning draft not due (before 8:00 AM ET, or already made)')
            return
    if a.draft:
        text = build(now)
        os.makedirs(DRAFTS, exist_ok=True)
        with open(draft_path(now), 'w', encoding='utf-8') as f:
            json.dump({'made': now.strftime('%Y-%m-%dT%H:%MZ'), 'text': text, 'posted': None}, f, indent=1, ensure_ascii=False)
        review = config().get('review_chat')
        if a.auto:
            msg = telegram_post.post(text, kind='morning')
            with open(draft_path(now), 'w', encoding='utf-8') as f:
                json.dump({'made': now.strftime('%Y-%m-%dT%H:%MZ'), 'text': text, 'posted': now.strftime('%Y-%m-%dT%H:%MZ'),
                           'message_id': msg.get('message_id'), 'auto': True}, f, indent=1, ensure_ascii=False)
            if review:
                telegram_post.api('sendMessage', {'chat_id': review, 'text': '✅ Posted to the channel automatically:\n\n' + text,
                                                  'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
            print(f"posted message {msg.get('message_id')}")
            return
        if review:
            telegram_post.api('sendMessage', {'chat_id': review, 'text': '📝 Draft for the channel. To post it: GitHub > Actions > Telegram post > Run workflow > publish.\n\n' + text,
                                              'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
            print('draft sent for review')
        else:
            print('no review_chat in config/telegram.json: draft saved only')
        print(text)
        return
    if a.publish:
        p = draft_path(now)
        try:
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            sys.exit('no draft for today: run --draft first')
        if d.get('posted'):
            sys.exit(f"already posted at {d['posted']}")
        msg = telegram_post.post(d['text'], kind='morning')
        d['posted'] = now.strftime('%Y-%m-%dT%H:%MZ')
        d['message_id'] = msg.get('message_id')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
        print(f"posted message {msg.get('message_id')}")
        return
    ap.print_help()


if __name__ == '__main__':
    main()
