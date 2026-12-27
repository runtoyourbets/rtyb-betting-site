"""
The Picks Strip (Chris, Dec 15; canvas "Picks Cards": E on a computer, M1 on phones): one slim line between features
that sends people to Picks. A gold "RTYB PICKS" tag, the sentence, "View →". Phones: the short line (never wraps).

What rotates (only green numbers ever show, and only sports with a lined game still to start today; Chris, Dec 27):
  Hot right now      each sport's hottest angle lately (scripts/hot_hand.py: 5+ picks, up in units)
  Top Bettor         the persona with the best win rate on the latest game day (58%+, 3+ decided)
  Stacked today      today's plays that fit 3+ personas and have the move
Home and the index pages rotate every sport; an arena only its own. Every item links to that sport's Picks (the
Picks index for a cross-sport item). A random item opens each page view, then the rest follow in a shuffled order,
8 seconds each; hovering stops it. Never on Picks pages.
"""
import json
import os
from html import escape as esc

import sports

FLAME = 'M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-3 2-4 2-7 1 1 2 2 3 4 0-3 0-5 0-8z'
TROPHY = 'M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0zM7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4'
STACK = 'M4 7l8-4 8 4-8 4zM4 12l8 4 8-4M4 17l8 4 8-4'
GREEN = 58
SECS = 8
_LOG = None


def _log():
    global _LOG
    if _LOG is None:
        import picks_v2
        try:
            with open(picks_v2.log_path(), encoding='utf-8') as f:
                _LOG = json.load(f)
        except (OSError, ValueError):
            _LOG = {}
    return _LOG


SHORT = [('College Basketball', 'CBB'), ('College Football', 'CFB'), ('College Baseball', 'CBASE'), ('1st Quarter', '1Q'),
         ('1st Half', '1H'), ('2nd Half', '2H'), ('1st Period', '1P'), ('1st Inning', '1I'), ('First 5', 'F5'),
         ('Game Moneyline', 'ML'), ('Moneyline', 'ML'), ('Game ', ''), ('Puck Line', 'PL'), ('Run Line', 'RL')]


def short(name):
    """The phone line's name: NBA 1st Quarter Unders -> NBA 1Q Unders (never wraps)."""
    for a, b in SHORT:
        name = name.replace(a, b)
    return ' '.join(name.split())


def _pct(w, l):
    return round(100 * w / (w + l)) if w + l else 0


def items(keys, root, now_utc, S=None):
    """[(icon, kicker, desktop sentence, phone line, href)] for these sports."""
    import hot_hand
    import bettor_types
    import picks_pages
    log = _log()
    out = []
    one = len(keys) == 1
    can = hot_hand.playable(keys, now_utc, S)   # nothing to bet today: nothing to promote (Chris, Dec 27)
    if not can:
        return out
    for k in keys:
        sp = sports.BY_KEY.get(k)
        if not sp or k not in can:
            continue
        href = f'{root}{sports.picks_path(sp).lstrip("/")}'
        h = hot_hand.best(log, k, now_utc)
        if h and _pct(h['w'], h['l']) >= GREEN:
            v = _pct(h['w'], h['l'])
            out.append((FLAME, 'Hot right now:',
                        f'{h["name"]} went {h["w"]}-{h["l"]} ({v}%) {"yesterday" if h["label"] == "Yesterday" else "the " + h["label"].lower()}',
                        f'{short(h["name"])} · {v}%', href))
    try:
        picks, wins = bettor_types._prep(log, keys, now_utc, any(sports.BY_KEY.get(k, {}).get('schedule') == 'week' for k in keys) and one)
        if wins:
            wk, _p, word, label, xs = wins[0]
            pk, t, _ = bettor_types.board(xs)[0]
            n = t['w'] + t['l']
            if n >= bettor_types.MIN_TOP and _pct(t['w'], t['l']) >= GREEN:
                name = bettor_types.BY[pk][1]
                v = _pct(t['w'], t['l'])
                when = 'yesterday' if wins[0][1] == 'Yesterday' else ('last week' if word == 'Week' else f'on {label}')
                href = f'{root}{sports.picks_path(sports.BY_KEY[keys[0]]).lstrip("/")}' if one else f'{root}picks/'
                out.append((TROPHY, f'Top Bettor of the {word}:', f'the {name} Bettor hit {v}% {when}', f'{name} Bettor · {v}%', href))
        bettor_types._done(picks)
    except Exception:   # never let a strip stop a page
        pass
    try:
        from datetime import datetime, timezone
        import front
        S = S if S is not None else front.load(now_utc or datetime.now(timezone.utc))
        tl = picks_pages.todays(log, now_utc or datetime.now(timezone.utc), S)
        n = sum(1 for k in keys if k in can for p in tl.get(k) or [] if picks_pages.stacked(p) and not picks_pages.started(p, now_utc or datetime.now(timezone.utc)))
        if n:
            href = f'{root}{sports.picks_path(sports.BY_KEY[keys[0]]).lstrip("/")}' if one else f'{root}picks/'
            out.append((STACK, 'Stacked today:', f'{n} play{"s fit" if n != 1 else " fits"} three or more personas and {"have" if n != 1 else "has"} the move',
                        f'{n} Stacked play{"s" if n != 1 else ""} today', href))
    except Exception:
        pass
    return out


def icon(d):
    return (f'<svg class="ps-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>')


def strip(keys, root, now_utc=None, S=None):
    """The strip's HTML, or '' when nothing green to show."""
    xs = items([k for k in keys if k in sports.BY_KEY], root, now_utc, S)
    if not xs:
        return ''
    slides = ''.join(
        f'<a class="ps-item" href="{esc(href)}"{"" if i == 0 else " hidden"}>{icon(ic)}<span class="ps-tag">RTYB Picks</span>'
        f'<span class="ps-txt"><span class="ps-d"><b>{esc(kick)}</b> {esc(desk)}</span><span class="ps-m"><b>{esc(mob)}</b></span></span>'
        f'<span class="ps-go">View &rarr;</span></a>'
        for i, (ic, kick, desk, mob, href) in enumerate(xs))
    return f'<div class="ps" data-ps="{SECS}">{slides}</div>{JS}'


JS = ('<script>(function(){function go(){document.querySelectorAll(".ps").forEach(function(s){if(s.dataset.on)return;s.dataset.on=1;'
      'var it=[].slice.call(s.querySelectorAll(".ps-item"));if(!it.length)return;'
      # a random spot between the features, never the top (Chris, Dec 15: "mix it up"): Home / arenas after one of
      # their sections, index pages after one of the sport groups but the first; it rides at the end of that block
      'var fv=s.closest(".fv"),ix=s.closest(".ix"),c=[];'
      'if(fv)c=[].slice.call(fv.children).filter(function(x){return /^fv-(bn|bb|tm|pair|trends|picks|conf)$/.test(x.className.split(" ")[0])&&x.offsetHeight>0;});'
      'else if(ix)c=[].slice.call(ix.querySelectorAll(":scope > .ix-group")).slice(0,-1).filter(function(x){return x.offsetHeight>0;});'
      'if(c.length){var box=s.parentNode;c[Math.floor(Math.random()*c.length)].appendChild(s);s.classList.add("ps-in");'
      'if(box&&box.classList.contains("fv-ps")&&!box.querySelector(".ps"))box.remove();}'
      'for(var i=it.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=it[i];it[i]=it[j];it[j]=t;}'   # a shuffled order, a random first
      'var n=0,hold=false;function show(){it.forEach(function(x,k){x.hidden=k!==n;});}show();'
      's.addEventListener("mouseenter",function(){hold=true;});s.addEventListener("mouseleave",function(){hold=false;});'
      'if(it.length>1)setInterval(function(){if(hold||document.hidden)return;n=(n+1)%it.length;show();},(+s.dataset.ps||8)*1000);'
      '});}if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",go);else go();})();</script>')
