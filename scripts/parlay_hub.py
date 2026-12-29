"""
/parlays/ (Chris, Dec 17, night): the Parlays index. The best multi-sport parlays, the top parlay in each sport, then the
parlay content: a parlay calculator with true odds, a round robin calculator, payout tables (apps vs a Vegas parlay card
vs true odds) and the five parlay bettors. Cards come from scripts/parlays.py (multi() and each sport's today()).
"""
import hashlib
import html
import json
import os

import parlays
import sports

esc = html.escape
DIR = parlays.HUB
TITLE = 'Parlay Picks & Predictions Today: NBA, NHL, College & NFL Parlays & Round Robins | Run To Your Bets'
DESC = ('Today\'s parlay picks from Run To Your Bets, sport by sport, plus multi-sport parlays, a parlay calculator, a round '
        'robin calculator and parlay payout tables.')
# A common Vegas parlay card (fixed payouts, -110 sides); cards vary by book (Las Vegas Advisor, VegasInsider tables)
CARD = {2: 2.6, 3: 6, 4: 10, 5: 20, 6: 40, 7: 75, 8: 150, 9: 300, 10: 700}
LEG = 1 + 100 / 110   # -110


def odds_txt(profit_mult):
    """6.0 -> "6 to 1", 2.6 -> "13 to 5"."""
    if abs(profit_mult - 2.6) < 1e-9:
        return '13 to 5'
    return f'{profit_mult:g} to 1' if profit_mult == int(profit_mult) else f'{profit_mult:.2f} to 1'


def table_html():
    rows = ''
    for n in range(2, 11):
        app = LEG ** n - 1
        fair = 2 ** n - 1
        card = CARD[n]
        e_app = 1 - (app + 1) / 2 ** n
        e_card = 1 - (card + 1) / 2 ** n
        rows += (f'<tr><td>{n} teams</td><td data-l="Apps">{parlays.fmt_price(round(app * 100))}<span class="pcx-sub">{odds_txt(round(app, 2))}</span></td>'
                 f'<td data-l="Vegas card">{parlays.fmt_price(round(card * 100))}<span class="pcx-sub">{odds_txt(card)}</span></td>'
                 f'<td data-l="True odds">{parlays.fmt_price(fair * 100)}<span class="pcx-sub">{fair} to 1</span></td>'
                 f'<td data-l="Edge, apps">{e_app * 100:.1f}%</td><td data-l="Edge, card">{e_card * 100:.1f}%</td></tr>')
    return ('<div class="pcx-wrap"><table class="pcx-table"><thead><tr><th>Legs</th><th>Apps &amp; online books<br><span class="pcx-sub">prices multiplied</span></th>'
            '<th>Vegas parlay card<br><span class="pcx-sub">fixed payout</span></th><th>True odds<br><span class="pcx-sub">no vig</span></th>'
            '<th>Book edge<br><span class="pcx-sub">apps</span></th><th>Book edge<br><span class="pcx-sub">card</span></th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            '<p class="pcx-note">Every leg at -110, both sides of each bet a true 50-50. Parlay cards vary by book; this is a common one.</p>')


PC_HTML = """<section class="pcx st-card" id="parlay-calculator" data-pc>
<p class="pcx-lead">Enter each leg's price, then tap <b>Calculate</b>. Add the other side's price too and you get the true odds: what the ticket should pay with the book's margin taken out. Tap the sign to switch between - and +.</p>
<div class="pcx-row"><label class="pcx-f">Bet amount ($)<input type="text" inputmode="decimal" value="100" data-pc-stake></label></div>
<div class="pcx-legs" data-pc-legs></div>
<div class="pcx-btns"><button type="button" class="seg-btn" data-pc-add>Add a leg</button><button type="button" class="seg-btn" data-pc-clear>Start over</button><button type="button" class="btn-primary pcx-go" data-pc-go>Calculate</button></div>
<div class="pcx-out" data-pc-out></div></section>"""
RR_HTML = """<section class="pcx st-card" id="round-robin-calculator" data-rr>
<p class="pcx-lead">Enter three to eight legs, pick the parlay sizes and the bet on each ticket, then tap <b>Calculate</b>. Tap the sign to switch between - and +.</p>
<div class="pcx-row"><label class="pcx-f">Bet per ticket ($)<input type="text" inputmode="decimal" value="10" data-rr-stake></label></div>
<div class="pcx-legs" data-rr-legs></div>
<div class="pcx-btns"><button type="button" class="seg-btn" data-rr-add>Add a leg</button></div>
<p class="pcx-lab">Parlay sizes</p><div class="pcx-sizes" data-rr-sizes></div>
<div class="pcx-btns"><button type="button" class="btn-primary pcx-go" data-rr-go>Calculate</button></div>
<div class="pcx-out" data-rr-out></div></section>"""
# Phones (Chris, Dec 18: "broken"): the number pad has no minus key, so every price field has a -/+ button and takes digits;
# a typed sign still works. Both calculators run wherever their section is (the hub's tabs, their own pages).
CALC_JS = """<script>(function(){
function dec(p){p=+p;if(!p||(p>-100&&p<100))return 0;return p>0?1+p/100:1+100/-p;}
function imp(p){p=+p;return p>0?100/(p+100):-p/(-p+100);}
function am(d){if(d<=1)return '';var x=d>=2?Math.round((d-1)*100):Math.round(-100/(d-1));return x>0?'+'+x:''+x;}
function money(x){return '$'+(Math.round(x*100)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
function pct(x){return (Math.round(x*1000)/10)+'%';}
function num(el){return +String(el.value).replace(/[^0-9.]/g,'')||0;}
function fld(lab,v,k){v=String(v||'');var sg=v.charAt(0)==='+'?'+':'-',d=v.replace(/[^0-9]/g,'');
return '<label class="pcx-f">'+lab+'<span class="pcx-in"><button type="button" class="pcx-sg" data-sg="'+k+'" aria-label="Switch between minus and plus">'+sg+'</button><input type="text" inputmode="numeric" pattern="[0-9]*" placeholder="110" value="'+d+'" data-'+k+'></span></label>';}
function row(i,a,b,two){return '<div class="pcx-leg"><span class="pcx-n">'+(i+1)+'</span>'+fld('Price',a,'a')+(two?fld('Other side',b,'b'):'')+'<button type="button" class="pcx-x" aria-label="Remove leg" data-x>&times;</button></div>';}
function read(r,k){var inp=r.querySelector('[data-'+k+']'),sb=r.querySelector('[data-sg="'+k+'"]');if(!inp)return '';var v=inp.value;
var m=v.match(/[+-]/);if(m){sb.textContent=m[0];inp.value=v.replace(/[^0-9]/g,'');}var d=inp.value.replace(/[^0-9]/g,'');return d?sb.textContent+d:'';}
function wire(box,list,two,draw,calc,min){
box.addEventListener('input',function(e){var r=e.target.closest('.pcx-leg');if(!r)return;var i=[].indexOf.call(box.children,r);var v=[read(r,'a'),two?read(r,'b'):''];list()[i]=two?v:v[0];calc();});
box.addEventListener('click',function(e){var s=e.target.closest('[data-sg]');if(s){s.textContent=s.textContent==='-'?'+':'-';var r=s.closest('.pcx-leg'),i=[].indexOf.call(box.children,r);var v=[read(r,'a'),two?read(r,'b'):''];list()[i]=two?v:v[0];calc();return;}
if(!e.target.closest('[data-x]'))return;if(list().length<=min)return;list().splice([].indexOf.call(box.children,e.target.closest('.pcx-leg')),1);draw();});}
var P=document.querySelector('[data-pc-legs]');
if(P){var goP=false,legs=[['-110','-110'],['-110','-110']],stP=document.querySelector('[data-pc-stake]');
function drawP(){P.innerHTML=legs.map(function(l,i){return row(i,l[0],l[1],true);}).join('');calcP();}
function calcP(){var st=num(stP),d=1,ch=1,fair=1,ok=true,n=0;
legs.forEach(function(l){var x=dec(l[0]);if(!x)return;n++;d*=x;ch*=imp(l[0]);var y=dec(l[1]);if(y){var a=imp(l[0]),b=imp(l[1]);fair*=a/(a+b);}else ok=false;});
var o=document.querySelector('[data-pc-out]');if(!goP){o.innerHTML='<p class="pcx-note">Enter your prices, then tap Calculate.</p>';return;}if(n<2){o.innerHTML='<p class="pcx-note">Put in two legs or more.</p>';return;}
var h='<div class="pcx-big"><b>'+am(d)+'</b><span>Pays '+money(st*d)+' ('+money(st*(d-1))+' profit)</span></div><dl class="pcx-dl"><dt>Win chance at these prices</dt><dd>'+pct(ch)+'</dd>';
if(ok){h+='<dt>True win chance (no vig)</dt><dd>'+pct(fair)+'</dd><dt>True odds</dt><dd>'+am(1/fair)+' (pays '+money(st/fair)+')</dd><dt>Book edge on this ticket</dt><dd>'+pct(1-d*fair)+'</dd>';}
else h+='<dt>True odds</dt><dd>Add the other side of every leg</dd>';
o.innerHTML=h+'</dl>';}
wire(P,function(){return legs;},true,drawP,calcP,2);
document.querySelector('[data-pc-add]').addEventListener('click',function(){if(legs.length<12){legs.push(['-','-']);drawP();}});
document.querySelector('[data-pc-clear]').addEventListener('click',function(){legs=[['-','-'],['-','-']];drawP();});
stP.addEventListener('input',calcP);
document.querySelector('[data-pc-go]').addEventListener('click',function(){goP=true;calcP();var o=document.querySelector('[data-pc-out]');o.classList.remove('pcx-flash');void o.offsetWidth;o.classList.add('pcx-flash');o.scrollIntoView({block:'nearest',behavior:'smooth'});});
drawP();}
var R=document.querySelector('[data-rr-legs]');
if(R){var goR=false,rl=['-110','-110','-110','-110','-110'],sz={2:1,3:1,4:1,5:1},stR=document.querySelector('[data-rr-stake]');
function combos(a,k){var out=[];(function go(s,c){if(c.length===k){out.push(c.slice());return;}for(var i=s;i<a.length;i++){c.push(a[i]);go(i+1,c);c.pop();}})(0,[]);return out;}
function drawR(){R.innerHTML=rl.map(function(p,i){return row(i,p,'',false);}).join('');var s='';for(var k=2;k<=rl.length;k++)s+='<button type="button" class="seg-btn" data-k="'+k+'" aria-pressed="'+(sz[k]?'true':'false')+'">'+(k===rl.length?'All '+k:'By '+k+'s')+'</button>';document.querySelector('[data-rr-sizes]').innerHTML=s;calcR();}
function calcR(){var st=num(stR),ds=rl.map(dec),idx=[],o=document.querySelector('[data-rr-out]');if(!goR){o.innerHTML='<p class="pcx-note">Enter your prices, then tap Calculate.</p>';return;}
ds.forEach(function(d,i){if(d)idx.push(i);});if(idx.length<3){o.innerHTML='<p class="pcx-note">Put in three legs or more.</p>';return;}
var ks=[];for(var k=2;k<=idx.length;k++)if(sz[k])ks.push(k);var tix=[];ks.forEach(function(k){tix=tix.concat(combos(idx,k));});
if(!tix.length){o.innerHTML='<p class="pcx-note">Pick at least one parlay size.</p>';return;}
function back(w){var t=0;tix.forEach(function(c){if(c.every(function(i){return w.indexOf(i)>=0;})){var d=1;c.forEach(function(i){d*=ds[i];});t+=st*d;}});return t;}
var cost=tix.length*st,h='<div class="pcx-big"><b>'+tix.length+' tickets</b><span>Costs '+money(cost)+'</span></div><dl class="pcx-dl pcx-rr">';
for(var w=idx.length;w>=2;w--){var subs=combos(idx,w),sum=0;subs.forEach(function(s){sum+=back(s);});var avg=sum/subs.length;h+='<dt>'+w+' of '+idx.length+' win</dt><dd>'+money(avg)+' <span class="'+(avg>=cost?'u-pos2':'u-neg2')+'">('+(avg>=cost?'+':'-')+money(Math.abs(avg-cost))+')</span></dd>';}
o.innerHTML=h+'</dl><p class="pcx-note">The average return when that many legs win (profit in parentheses): which legs win changes the number.</p>';}
wire(R,function(){return rl;},false,drawR,calcR,3);
document.querySelector('[data-rr-add]').addEventListener('click',function(){if(rl.length<8){rl.push('-');sz[rl.length]=1;drawR();}});
document.querySelector('[data-rr-sizes]').addEventListener('click',function(e){var b=e.target.closest('[data-k]');if(!b)return;var k=+b.getAttribute('data-k');sz[k]=sz[k]?0:1;b.setAttribute('aria-pressed',sz[k]?'true':'false');calcR();});
stR.addEventListener('input',calcR);
document.querySelector('[data-rr-go]').addEventListener('click',function(){goR=true;calcR();var o=document.querySelector('[data-rr-out]');o.classList.remove('pcx-flash');void o.offsetWidth;o.classList.add('pcx-flash');o.scrollIntoView({block:'nearest',behavior:'smooth'});});
drawR();}
var T=document.querySelector('[data-pc-tabs]');
if(T)T.addEventListener('click',function(e){var b=e.target.closest('[data-pct]');if(!b)return;var v=b.getAttribute('data-pct');
T.querySelectorAll('[data-pct]').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
document.querySelectorAll('[data-pcp]').forEach(function(p){p.hidden=p.getAttribute('data-pcp')!==v;});});
})();</script>"""


# The tools' own pages under /parlays/ (Chris, Dec 18: pills to three pages, not tabs)
TOOLS = [('parlays/parlay-calculator/', 'Parlay Calculator'), ('parlays/round-robin-calculator/', 'Round Robin Calculator'),
         ('parlays/payouts/', 'Parlay Payouts')]
OLD = {'parlay-calculator/': 'parlays/parlay-calculator/', 'round-robin-calculator/': 'parlays/round-robin-calculator/'}   # Dec 18 morning's addresses


def sport_pills(root, on=''):
    """The sport row (Chris, Dec 18: proper navs): All parlays, then each launched sport's parlay page."""
    keys = [sp for sp in sports.SPORTS if sp['key'] in parlays.SPORTS and sp in sports.LAUNCHED]
    out = f'<a class="bb-pill{" on" if not on else ""}" href="{root}{DIR}">All</a>'
    out += ''.join(f'<a class="bb-pill{" on" if on == sp["key"] else ""}" href="{root}{sp["slug"]}/parlays/">{sports.pill_name(sp, sp["label"])}</a>' for sp in keys)
    return f'<nav class="bb-pills pl-spills" aria-label="Parlays by sport">{out}</nav>'


def tool_pills(root, on=''):
    out = ''.join(f'<a class="bb-pill{" on" if on == path else ""}" href="{root}{path}">{esc(n)}</a>' for path, n in TOOLS)
    out += f'<a class="bb-pill" href="{root}betting-tools/">All betting tools</a>'   # Chris, Dec 28
    return f'<nav class="bb-pills pl-tpills" aria-label="Parlay tools">{out}</nav>'


def head(h1, sub, day=''):
    d = f'<span class="sl-date">{esc(day)}</span>' if day else ''
    return f'<div class="ix-head"><h1>{esc(h1)}</h1>{d}<p class="ix-sub">{sub}</p></div>'


MULTI_DIR = 'parlays/multi-sport/'
MULTI_TITLE = 'Multi-Sport Parlay Picks & Predictions Today: Cross-Sport Parlays & Round Robins | Run To Your Bets'
MULTI_DESC = ('Today\'s best multi-sport parlays from Run To Your Bets: NBA, NHL, college basketball and football legs on one ticket, '
              'every leg one of our picks.')
STORIES = os.path.join(parlays.ROOT, 'content', 'parlay-stories')   # Today's Parlay Story (Chris, Dec 18): {day}.json, shown only when live


HUB_KINDS = ('anchor', 'trifecta', 'script')   # the hub's three a sport (Chris, Dec 18: one row, never the Wheel)


def few(cards):
    """The hub's pick from a set: Anchor, Trifecta and Game Script (a 10xer fills a missing one, never the Wheel), one
    of each, and the counts left out (for the panel)."""
    kinds = [t for t in HUB_KINDS if cards.get(t)]
    if len(kinds) < 3 and cards.get('10xer'):
        kinds.append('10xer')
    out, extra = {}, {}
    for t, *_ in parlays.TYPES:
        cs = cards.get(t) or []
        take = 1 if t in kinds else 0
        if take:
            out[t] = cs[:1]
        if len(cs) > take:
            extra[t] = len(cs) - take
    return out, extra


def grid(sport, cards, key, day, items, label):
    """One sport's (or multi-sport's) few cards: the day's open ones for guests and free accounts, the rest stand-ins;
    data-acc-extra carries the cards left out, so the trim panel counts every one (access_client countHtml)."""
    show, extra = few(cards)
    opens = parlays.open_slots(show, key, day, kind='hub')
    out = []
    for t, *_ in parlays.TYPES:
        for i, c in enumerate(show.get(t) or []):
            tier = opens.get((t, i))
            real = parlays.card_html(sport, c, '__ROOT__/', tier=tier or '')
            if tier:
                out.append(real)
                continue
            pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
            items[pv] = real
            out.append(parlays.stub(c).replace('class="pl-card st-card pl-locked"', f'class="pl-card st-card pl-locked" data-pv="{pv}"', 1))
    total = sum(len(v or []) for v in cards.values())
    return (f'<div class="pl-grid" data-acc-sport="{esc(label)}" data-acc-extra="{esc(json.dumps(extra))}">{"".join(out)}</div>', total)


def body(depth, multi_sets, per_sport, now_utc):
    """(html, {pv: Premium card}). Chris, Dec 18 ("follow the Picks logic"): the Picks row on top (nav.index_row
    'parlays'), Picks | Parlays | Best Bets, then each sport's parlays in turn (one of each kind, the day's open one, a
    locked teaser, one panel with the counts: config trim), Multi-Sport last, the tools, How Do You Parlay?"""
    import front
    import icons
    items, secs = {}, ''
    day = front.index_day(now_utc)
    for sport, sets in per_sport:
        cards = (sets or {}).get('all') or {}
        if not cards:
            continue
        lab = sports.seo_name(sport.sp)
        g, total = grid(sport, cards, sport.key, day, items, lab)
        when = 'this week' if getattr(sport, 'weekly', False) else 'today'
        secs += (f'<section class="ix-group pl-hsec" id="ix-{sport.key}"><h2 class="ix-sport">{icons.sport_icon(sport.sp)}{esc(getattr(sport, "label", lab))} Parlays'
                 f' <span class="ix-week">&middot; {total} {when}</span></h2>{g}'
                 f'<div class="fr-links"><a class="more-link" href="__ROOT__/{sport.sp["slug"]}/parlays/">All {esc(lab)} parlays &rarr;</a></div></section>')
    allm = (multi_sets or {}).get('all') or {}
    if allm:
        g, total = grid(None, allm, 'multi-hub', day, items, 'multi-sport')
        secs += (f'<section class="ix-group pl-hsec pl-hmulti" id="ix-multi"><h2 class="ix-sport">Multi-Sport Parlays'
                 f' <span class="ix-week">&middot; every sport, one ticket</span></h2>{g}'
                 f'<div class="fr-links"><a class="more-link" href="__ROOT__/{MULTI_DIR}">All multi-sport parlays &rarr;</a></div></section>')
    if not secs:
        secs = '<section class="ix-group"><p class="fr-empty">Today&rsquo;s parlays post once the lines are up.</p></section>'
    tools = f'<section class="ix-group pl-tools" id="parlay-tools"><h2 class="ix-sport">Parlay tools</h2>{tool_pills("__ROOT__/")}</section>'
    import best_bets
    sub = 'Every leg is one of our picks. Pick a sport, or play every sport on one ticket.'
    html_ = (f'<div class="ix pl-page pl-index" id="pl">{head("Parlay Picks & Predictions Today", sub, front.day_label(day))}'
             + best_bets.picks_tabs('__ROOT__/', None, on='parlays') +   # under the title (Chris, Dec 18)
             f'{story(day, "__ROOT__/", now_utc)}{secs}{tools}{parlays.how_section("__ROOT__/", hub=True)}'
             f'<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>')
    return html_.replace('__ROOT__/', depth), {k: v.replace('__ROOT__/', depth) for k, v in items.items()}


def story(day, root, now_utc=None):
    """Today's Parlay Story (Chris, Dec 18): content/parlay-stories/{day}.json, written in admin's Parlay Story tab
    {status, headline, dek, body, author, kind, price, legs: [{sport, id, seg, label, price, start, away, home, side,
    says, take}]}. Each leg shows its numbers (the pick's own reasons) and Chris's words. Up only until the first leg
    starts (the build drops it, the page's script hides it at the start); no archive. Open to everyone."""
    import daily
    import datetime as _dt
    path = os.path.join(STORIES, f'{day}.json')
    try:
        a = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return ''
    if a.get('status') != 'live' or not a.get('headline'):
        return ''
    legs = [l for l in a.get('legs') or [] if isinstance(l, dict) and l.get('label')]
    first = min((str(l.get('start') or '') for l in legs if l.get('start')), default='')
    now = (now_utc or _dt.datetime.now(_dt.timezone.utc)).strftime('%Y-%m-%dT%H:%M')
    if first and first[:16] <= now:
        return ''   # the first leg has started: the ticket can't be bet as written
    paras = lambda t: ''.join(f'<p>{daily.inline(esc(x))}</p>' for x in str(t or '').split('\n\n') if x.strip())
    by = esc(a.get('author') or 'RTYB Betting Staff')
    kind = parlays.TYPE.get(a.get('kind') or '')
    price = a.get('price')
    kick = 'Today&rsquo;s Parlay Story'
    if kind:
        kick += f' &middot; {esc(kind[1])}'
    if isinstance(price, (int, float)):
        kick += f' &middot; {esc(parlays.fmt_price(int(price)))}'
    rows = ''
    for l in legs:
        sp = parlays.REG.get(l.get('sport'))
        lg = ''
        if sp and l.get('away') and l.get('home'):
            side = l.get('side') if l.get('side') in ('away', 'home') else None
            lg = parlays.logo(sp, l[side], root) if side else parlays.logo(sp, l['away'], root) + parlays.logo(sp, l['home'], root)
        seg = parlays.SEG_CHIP.get(l.get('seg'), str(l.get('seg') or '').upper())
        nums = ''.join(f'<li>{esc(x)}</li>' for x in (l.get('says') or [])[:4])
        pr = esc(parlays.fmt_price(int(l['price']))) if isinstance(l.get('price'), (int, float)) else ''
        rows += (f'<div class="pls-leg"><div class="pl-leg"><span class="pl-seg">{esc(seg)}</span><div class="pl-lp"><span class="pl-lg">{lg}</span>'
                 f'{esc(l["label"])}</div><span class="pl-pr">{pr}</span></div>'
                 + (f'<p class="pls-k">The numbers</p><ul class="pls-n">{nums}</ul>' if nums else '')
                 + (f'<p class="pls-k">Our take</p><div class="pls-t">{paras(l.get("take"))}</div>' if str(l.get('take') or '').strip() else '')
                 + '</div>')
    exp = f' data-exp="{esc(first[:16])}Z"' if first else ''
    pay = (f'<div class="pl-pay"><b>{esc(parlays.fmt_price(int(price)))}</b><span>{parlays.win_txt(int(price))}</span></div>'
           if isinstance(price, (int, float)) else '')
    return (f'<article class="st-card pl-story" id="parlay-story"{exp}><p class="pl-story-k">{kick}</p>'
            f'<h2 class="pl-story-h">{esc(a["headline"])}</h2>' + (f'<p class="pl-story-d">{esc(a["dek"])}</p>' if a.get('dek') else '')
            + f'<p class="pl-story-by">by {by}</p><div class="pl-story-b">{paras(a.get("body"))}</div>{pay}'
            f'<div class="pls-legs">{rows}</div><p class="pls-note">Odds are subject to change. 21+.</p>'
            "<script>(function(){var s=document.getElementById('parlay-story'),e=s&&s.getAttribute('data-exp');"
            "if(e&&Date.now()>=Date.parse(e))s.remove();})();</script></article>")


def multi_body(depth, multi_sets, now_utc):
    """/parlays/multi-sport/ (Chris, Dec 18): the parlay story when one is live, then the best multi-sport parlays, a row
    of each kind (3 each); guests 2 open, a free account 3 more, then 2 locked teasers a row and the count panel."""
    import front
    items, rows = {}, ''
    day = front.index_day(now_utc)
    allc = (multi_sets or {}).get('all') or {}
    opens = parlays.open_slots(allc, 'multi', day, kind='multi')
    for t, name, n, line, *_ in parlays.TYPES:
        out = []
        for i, c in enumerate(allc.get(t) or []):
            tier = opens.get((t, i))
            real = parlays.card_html(None, c, '__ROOT__/', tier=tier or '')
            if tier:
                out.append(real)
                continue
            pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
            items[pv] = real
            out.append(parlays.stub(c).replace('class="pl-card st-card pl-locked"', f'class="pl-card st-card pl-locked" data-pv="{pv}"', 1))
        if out:
            rows += (f'<div class="pl-mrow" data-plrow-kind="{t}"><h3 class="pl-mh">{parlays.icon(t)}{esc(name)} <span class="pl-kind">| {esc(n)}</span></h3>'
                     f'<p class="pl-setd">{esc(line)} {esc(parlays.TYPE[t][5])}</p>'
                     f'<div class="pl-grid" data-acc-sport="multi-sport">{"".join(out)}</div></div>')
    multi = (f'<section class="ix-group pl-sec">{rows}</section>' if rows else
             '<section class="ix-group pl-sec"><p class="fr-empty">Today&rsquo;s multi-sport parlays post once the lines are up.</p></section>')
    import best_bets
    sub = ('Our multi-sport parlays are for bettors who want to mix and match sports: the best legs on the whole card, NBA, '
           'NHL, college and football on one ticket. Our three best of each parlay, every day. Every leg is one of our picks.')
    html_ = (f'<div class="ix pl-page pl-index pl-multi" id="pl">{head("Multi-Sport Parlay Picks & Predictions Today", sub, front.day_label(day))}'
             + best_bets.picks_tabs('__ROOT__/', None, on='parlays') +   # under the title (Chris, Dec 18)
             f'{story(day, "__ROOT__/", now_utc)}{multi}<section class="ix-group pl-tools"><h2 class="ix-sport">Parlay tools</h2>{tool_pills("__ROOT__/")}</section>'
             f'{parlays.how_section("__ROOT__/", hub=True)}<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>')
    return html_.replace('__ROOT__/', depth), {k: v.replace('__ROOT__/', depth) for k, v in items.items()}


# The tools' pages (Chris, Dec 18): /parlays/parlay-calculator/, /parlays/round-robin-calculator/, /parlays/payouts/
CALC_PAGES = {
    'parlays/parlay-calculator/': ('Parlay Calculator', 'calc',
                                   'Work out what any parlay pays: put in each leg&rsquo;s price, and add the other side to see the true odds '
                                   'and how much the book keeps.'),
    'parlays/round-robin-calculator/': ('Round Robin Calculator', 'rr',
                                        'Price a round robin: three to eight legs, the parlay sizes you want and the bet on each ticket, then '
                                        'what you get back when 2, 3 or more legs win.'),
    'parlays/payouts/': ('Parlay Payouts', 'pay',
                         'What a parlay pays at an app or online book, on a common Vegas parlay card and at true odds, 2 to 10 legs, '
                         'and how much the book keeps on each.'),
}


def calc_page_body(rel, depth):
    h1, k, sub = CALC_PAGES[rel]
    if k == 'pay':
        tool = (f'<section class="pcx st-card" id="payout-table"><p class="pcx-lead">Every leg at -110. The app pays the legs&rsquo; '
                f'prices multiplied; a Vegas card pays a fixed table.</p>{table_html()}</section>')
    else:
        tool = PC_HTML if k == 'calc' else RR_HTML
    html_ = (f'<div class="ix pl-page pl-calcpage" id="pl"{' data-lr-tool="parlaycalc"' if k == 'calc' else ' data-lr-tool="roundrobin"' if k == 'rr' else ''}>{head(h1, sub)}{tool_pills("__ROOT__/", rel)}'
             f'<section class="ix-group">{tool}</section>'
             f'<p class="pcx-open"><a href="__ROOT__/{DIR}">Today&rsquo;s parlay picks &rarr;</a></p>'
             f'<p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>{CALC_JS if k != "pay" else ""}')
    return html_.replace('__ROOT__/', depth)
