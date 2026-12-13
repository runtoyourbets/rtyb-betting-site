"""
Best Bets drafts (Chris, Dec 13; scripts/best_bets.py): the Betting Desk's
part of each article, written by Claude from the game's numbers and nothing
else: the summary under the headline (dek) and The Angle. The headline is
made here (no model): "{Away} vs {Home} Best Bets: {first segments} Picks
({Mon D})". CD writes the Take and picks the bets in the admin's Best Bets
tab; nothing publishes without him.

Scheduled (the refresh, every 10 minutes, from settings draft_time ET): for
today and the next draft_days days, the best games by the queue's score
(best_bets.candidates) until the day has `cap` articles (any status), at most
DRAFTS_PER_RUN per run. Skipped without ANTHROPIC_API_KEY.

  python3 scripts/best_bets_draft.py                 scheduled
  python3 scripts/best_bets_draft.py nfl 401873120   one game (admin: Draft with AI)
  ... --dry-run                                      print the packet
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import best_bets as bb  # noqa: E402
import hyphens  # noqa: E402
import preview as pv  # noqa: E402
import sports  # noqa: E402

MODEL = 'claude-opus-5-5'
DRAFTS_PER_RUN = 2
GUIDE = os.path.join(bb.ROOT, 'content', 'best_bets_writing_guide.md')

SYSTEM = """You are the Run To Your Bets Betting Desk. You write the data part of a Best Bets
article for one game: a one-sentence summary (the dek) and The Angle. CD, the founder,
writes his own Take and picks the bets; you never pick a side or recommend a bet.

{guide}

Answer with JSON only: {{"dek": "...", "angle": "..."}}. The angle is Markdown: 3 to 5 short
paragraphs, optionally with one or two "### " subheads. Use only numbers from the packet."""


def seg_phrase(sp):
    words = {'1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5'}
    segs = [words.get(s['key'], s['label']) for s in sp.segments if s['key'] in words]
    if sp.key == 'ncaabase' or not segs:
        return 'Run Line & Total' if sp.key == 'ncaabase' else 'Game'
    return ' & '.join(segs[:2])


def headline(sp, g, day):
    d = datetime.fromisoformat(day)
    return f"{bb.nick(sp, g['away'])} vs {bb.nick(sp, g['home'])} Best Bets: {seg_phrase(sp)} Picks ({d.strftime('%b')} {d.day})"


def packet(sp, day, g):
    rates = pv.team_rates(sp, day, {g['away'], g['home']})
    lc = (bb.read_json(os.path.join(sp.dir, 'linecheck.json'), {}) or {}).get('games') or {}
    boxes, _ = bb.bf_items(sp, g, rates, (lc.get(str(g['id'])) or {}).get('m'), '/')
    titles = bb.bf_titles(sp, g)
    try:
        trends = pv.trends_on(sp, day).get(str(g['id'])) or []
    except Exception:
        trends = []
    return {
        'sport': sports.seo_name(sp.sp), 'segments': [s['label'] for s in sp.segments],
        'game': {'away': sp.full_name(g['away']), 'home': sp.full_name(g['home']), 'start': bb.when_txt(g.get('start')),
                 'note': g.get('note') or None, 'venue': g.get('venue') or None, 'tv': g.get('tv') or None},
        'lines': pv.lines_of(sp, day, g),
        'team_rates': {sp.full_name(s): pv.public(rates.get(s) or []) for s in (g['away'], g['home'])},
        'bet_it_or_fade_it': {titles[k]: [x['t'] for x in v] for k, v in boxes.items()},
        'trends': [{'trend': t['text'], 'season_record': f"{t['w']}-{t['l']}"} for t in trends if t.get('text') and t.get('w') is not None],
    }


def write(sp, day, g, pk):
    import anthropic   # only the drafting runs need the SDK
    guide = ''
    if os.path.exists(GUIDE):
        with open(GUIDE, encoding='utf-8') as f:
            guide = f.read()
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=8000, betas=['server-side-fallback-2026-07-01'], fallbacks='default',
        output_config={'effort': 'medium'}, system=SYSTEM.format(guide=guide),
        messages=[{'role': 'user', 'content': 'Write the dek and The Angle for this game.\n\n<packet>\n' + json.dumps(pk, indent=1, ensure_ascii=False) + '\n</packet>'}])
    if resp.stop_reason == 'refusal':
        raise RuntimeError('the model declined')
    text = ''.join(b.text for b in resp.content if b.type == 'text').strip()
    m = re.search(r'\{.*\}', text, re.S)
    if not m:
        raise RuntimeError('no JSON in the answer')
    out = json.loads(m.group(0))
    return hyphens.plain(str(out.get('dek') or '')).strip(), hyphens.plain(str(out.get('angle') or '')).strip(), resp.model


def article_for(sp, day, g, dek='', angle='', model=None):
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return {'id': bb.article_id(sp, day, g['away'], g['home']), 'sport': sp.key, 'game': str(g['id']), 'date': day,
            'away': g['away'], 'home': g['home'], 'start': g.get('start'), 'status': 'draft',
            'headline': headline(sp, g, day), 'dek': dek, 'take': '', 'angle': angle, 'bets': [], 'bf_off': [],
            'image': None, 'go_live': None, 'show': 'kickoff', 'pin': False, 'team_pages': True,
            'published': None, 'updated': now, 'drafted': {'model': model, 'at': now} if model else None}


def path_of(aid):
    return os.path.join(bb.CONTENT, aid + '.json')


def draft_game(key, gid, force=False):
    sp = bb.sport_of(key)
    day, g = bb.find_game(sp, gid)
    if not g:
        sys.exit(f'{key} {gid}: no such game')
    aid = bb.article_id(sp, day, g['away'], g['home'])
    cur = bb.read_json(path_of(aid))
    if cur and cur.get('status') == 'live' and not force:
        sys.exit(f'{aid} is live; take it down before redrafting')
    pk = packet(sp, day, g)
    if '--dry-run' in sys.argv:
        print(json.dumps(pk, indent=1, ensure_ascii=False))
        return
    dek, angle, model = write(sp, day, g, pk)
    a = article_for(sp, day, g, dek, angle, model)
    if cur:   # keep CD's work: only the Desk's parts are replaced
        a = dict(cur, dek=dek, angle=angle, drafted=a['drafted'], updated=a['updated'])
    bb.write_json(path_of(aid), a, pretty=True)
    print(f'drafted {aid}')


def scheduled(now=None):
    now = now or datetime.now(timezone.utc)
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('ANTHROPIC_API_KEY not set; no Best Bets drafts')
        return
    st = bb.settings()
    et = now.astimezone(bb.ET)
    hh, mm = (int(x) for x in str(st.get('draft_time') or '08:00').split(':')[:2])
    if (et.hour, et.minute) < (hh, mm):
        return
    have = {}
    for a in bb.load():
        have.setdefault(a.get('date'), set()).add(a['id'])
    done = 0
    last = (et.date() + timedelta(days=int(st['draft_days']))).isoformat()
    for c in bb.candidates(now, days=int(st['draft_days'])):
        if done >= DRAFTS_PER_RUN:
            break
        if c['date'] > last or c['aid'] in have.get(c['date'], set()) or len(have.get(c['date'], set())) >= int(st['cap']):
            continue
        sp = bb.sport_of(c['sport'])
        day, g = bb.find_game(sp, c['id'])
        try:
            dek, angle, model = write(sp, day, g, packet(sp, day, g))
        except Exception as e:   # one failed draft never stops the refresh; the next run retries
            print(f"{c['aid']} failed: {e}")
            continue
        bb.write_json(path_of(c['aid']), article_for(sp, day, g, dek, angle, model), pretty=True)
        have.setdefault(c['date'], set()).add(c['aid'])
        done += 1
        print(f"drafted {c['aid']}")


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) >= 2:
        draft_game(args[0], args[1], force='--force' in sys.argv)
    else:
        scheduled()
