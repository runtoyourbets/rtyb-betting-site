"""
Best Bets drafts (Chris, Dec 13; scripts/best_bets.py): the Betting Desk's
part of each article, written by Claude from the game's numbers and nothing
else, in the Run To Your Bets Betting Staff's voice (Chris, Dec 13 evening:
content first, the story and the script, not just data): the dek, the Quick
Summary lines, Beyond the Numbers (the story) and The Numbers Behind Our Lean.
The headline is made here (no model): "{Away} vs {Home} Best Bets, Picks &
Predictions: {first segments} ({Mon D})". The bets are picked in the admin's
Best Bets tab, and nothing publishes until CD signs off.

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

SYSTEM = """You are the Run To Your Bets Betting Staff. You write a Best Bets article for one game:
the story of the matchup and the numbers behind it, simplified for bettors. The staff picks the bets
in the admin after you write; you never name a bet or a side to play.

{guide}

Answer with JSON only:
{{"dek": "one sentence, 140-160 characters, for under the headline and Google's description",
  "summary": ["3 short lines: the spot, the key number, how the game should unfold"],
  "beyond": "Beyond the Numbers, Markdown: 3 to 4 short paragraphs on the script and the story",
  "angle": "The Numbers Behind Our Lean, Markdown: 3 to 5 short paragraphs, one or two ### subheads"}}
Use only facts and numbers from the packet.
When the packet has "our_bets", the staff has already picked them: The Numbers Behind Our Lean is the
case for those bets. Lead with the numbers that back them (the bet's own segment and market first),
name the bet once, and never argue for the other side of a bet. The summary's key number backs the bet too."""


def seg_phrase(sp):
    words = {'1q': '1st Quarter', '1h': '1st Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5'}
    segs = [words.get(s['key'], s['label']) for s in sp.segments if s['key'] in words]
    if sp.key == 'ncaabase' or not segs:
        return 'Run Line & Total' if sp.key == 'ncaabase' else 'Game'
    return ' & '.join(segs[:2])


def bowl_name(g):
    """A bowl or playoff game's name from ESPN's note, else ''. A leading sponsor code is dropped
    ("IS4S Salute to Veterans Bowl" -> "Salute to Veterans Bowl"); sponsor names in words stay."""
    note = (g.get('note') or '').split(' - ')[0].strip()
    if not re.search(r'bowl|classic|playoff|championship', note, re.I):
        return ''
    parts = note.split(' ', 1)
    if len(parts) == 2 and re.fullmatch(r'[A-Z0-9]{3,}', parts[0]) and re.search(r'\d', parts[0]):
        note = parts[1]
    return re.sub(r'\s+Game$', '', note)   # "College Football Playoff First Round Game" -> "... First Round" (Chris, Dec 18)


def headline(sp, g, day):
    d = datetime.fromisoformat(day)
    bowl = bowl_name(g) if sp.key == 'ncaaf' else ''
    if bowl:   # the bowl's name first (Chris, Dec 14): "Frisco Football Classic Best Bets: Buffalo vs North Texas Picks & Predictions (Dec 15)"
        return f"{bowl} Best Bets: {bb.nick(sp, g['away'])} vs {bb.nick(sp, g['home'])} Picks & Predictions ({d.strftime('%b')} {d.day})"
    return f"{bb.nick(sp, g['away'])} vs {bb.nick(sp, g['home'])} Best Bets, Picks & Predictions: {seg_phrase(sp)} ({d.strftime('%b')} {d.day})"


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
        'for_and_against': {titles[k]: [x['t'] for x in v] for k, v in boxes.items()},
        'trends': [{'trend': t['text'], 'season_record': f"{t['w']}-{t['l']}"} for t in trends if t.get('text') and t.get('w') is not None],
    }


def bets_of(sp, g, cur):
    """The staff's bets in words, for the packet (a redraft writes around them)."""
    out = []
    for b in (cur or {}).get('bets') or []:
        try:
            team = g['away'] if b.get('side') == 'away' else g['home'] if b.get('side') == 'home' else ''
            lab = bb.bet_label(sp, dict(b, team=team))
            seg = 'Full Game' if b.get('seg') == 'game' else bb.seg_info(sp, b.get('seg'))['label']
            out.append(f"{lab} ({seg}, {bb.MK_WORD.get(b.get('mk'), b.get('mk'))}, {b.get('price')}, {b.get('u')}u)")
        except Exception:
            out.append(json.dumps(b))
    return out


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
        messages=[{'role': 'user', 'content': 'Write the staff sections of the Best Bets article for this game.\n\n<packet>\n' + json.dumps(pk, indent=1, ensure_ascii=False) + '\n</packet>'}])
    if resp.stop_reason == 'refusal':
        raise RuntimeError('the model declined')
    text = ''.join(b.text for b in resp.content if b.type == 'text').strip()
    m = re.search(r'\{.*\}', text, re.S)
    if not m:
        raise RuntimeError('no JSON in the answer')
    out = json.loads(m.group(0))
    clean = lambda x: hyphens.plain(str(x or '')).strip()
    return {'dek': clean(out.get('dek')), 'summary': [clean(x) for x in (out.get('summary') or [])][:4],
            'take': clean(out.get('beyond')), 'angle': clean(out.get('angle'))}, resp.model


def article_for(sp, day, g, parts=None, model=None):
    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    parts = parts or {}
    return {'id': bb.article_id(sp, day, g['away'], g['home']), 'sport': sp.key, 'game': str(g['id']), 'date': day,
            'away': g['away'], 'home': g['home'], 'start': g.get('start'), 'status': 'draft',
            'headline': headline(sp, g, day), 'dek': parts.get('dek', ''), 'summary': parts.get('summary', []),
            'take': parts.get('take', ''), 'angle': parts.get('angle', ''), 'bets': [], 'bf_off': [],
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
    live = bool(cur and cur.get('status') == 'live')
    pk = packet(sp, day, g)
    ours = bets_of(sp, g, cur)
    if ours:
        pk['our_bets'] = ours
    if '--dry-run' in sys.argv:
        print(json.dumps(pk, indent=1, ensure_ascii=False))
        return
    parts, model = write(sp, day, g, pk)
    a = article_for(sp, day, g, parts, model)
    if cur:   # the bets this draft was written around (admin warns when they change: Chris, Dec 14)
        a['drafted'] = dict(a['drafted'] or {}, bets=[{k: b.get(k) for k in ('seg', 'mk', 'side', 'ou') if b.get(k) is not None} for b in cur.get('bets') or []])
    if cur and live:   # a live article: only The Numbers Behind Our Lean is rewritten
        a = dict(cur, angle=parts['angle'], drafted=a['drafted'], updated=a['updated'])
    elif cur:   # keep the edits: the bets, the image and a Beyond the Numbers already written stay
        a = dict(cur, dek=parts['dek'], summary=parts['summary'], angle=parts['angle'], drafted=a['drafted'], updated=a['updated'],
                 take=cur.get('take') if (cur.get('take') or '').strip() else parts['take'])
    bb.write_json(path_of(aid), a, pretty=True)
    print(f'drafted {aid}')


def scheduled(now=None):
    now = now or datetime.now(timezone.utc)
    if not os.environ.get('ANTHROPIC_API_KEY'):
        print('ANTHROPIC_API_KEY not set; no Best Bets drafts')
        return
    st = bb.settings()
    if not st.get('auto_draft'):   # Chris, Dec 16: off; he picks the games later and uses Draft with AI
        print('Best Bets auto-drafts are off (settings auto_draft)')
        return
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
            parts, model = write(sp, day, g, packet(sp, day, g))
        except Exception as e:   # one failed draft never stops the refresh; the next run retries
            print(f"{c['aid']} failed: {e}")
            continue
        bb.write_json(path_of(c['aid']), article_for(sp, day, g, parts, model), pretty=True)
        have.setdefault(c['date'], set()).add(c['aid'])
        done += 1
        print(f"drafted {c['aid']}")


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) >= 2:
        draft_game(args[0], args[1], force='--force' in sys.argv)
    else:
        scheduled()
