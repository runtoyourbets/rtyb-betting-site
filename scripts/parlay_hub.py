"""
/parlays/ (Chris, Dec 17, night): the Parlays index. The best multi-sport parlays, the top parlay in each sport, then the
parlay content: a parlay calculator with true odds, a round robin calculator, payout tables (apps vs a Vegas parlay card
vs true odds) and the five parlay bettors. Cards come from scripts/parlays.py (multi() and each sport's today()).
"""
import hashlib
import html
import json

import parlays
import sports

esc = html.escape
DIR = parlays.HUB
TITLE = 'Parlay Picks Today: Best Multi-Sport Parlays, Parlay Calculator & Payout Odds | Run To Your Bets'
DESC = ('Today\'s best parlays from Run To Your Bets: multi-sport parlays and the top parlay in each sport, built from our '
        'picks. Plus a parlay calculator with true odds, a round robin calculator and parlay payout tables.')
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
        rows += (f'<tr><td>{n} teams</td><td data-l="Apps">{parlays.fmt_price(round(app * 100))}<span class="pc-sub">{odds_txt(round(app, 2))}</span></td>'
                 f'<td data-l="Vegas card">{parlays.fmt_price(round(card * 100))}<span class="pc-sub">{odds_txt(card)}</span></td>'
                 f'<td data-l="True odds">{parlays.fmt_price(fair * 100)}<span class="pc-sub">{fair} to 1</span></td>'
                 f'<td data-l="Edge, apps">{e_app * 100:.1f}%</td><td data-l="Edge, card">{e_card * 100:.1f}%</td></tr>')
    return ('<div class="pc-wrap"><table class="pc-table"><thead><tr><th>Legs</th><th>Apps &amp; online books<br><span class="pc-sub">prices multiplied</span></th>'
            '<th>Vegas parlay card<br><span class="pc-sub">fixed payout</span></th><th>True odds<br><span class="pc-sub">no vig</span></th>'
            '<th>Book edge<br><span class="pc-sub">apps</span></th><th>Book edge<br><span class="pc-sub">card</span></th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            '<p class="pc-note">Every leg at -110, both sides of each bet a true 50-50. Parlay cards vary by book; this is a common one.</p>')


CALC = """<section class="pc st-card" id="parlay-calculator"><h2 class="pl-h2">Parlay calculator</h2>
<p class="pc-lead">Put in each leg's price. Add the other side's price too and you get the true odds: what the ticket should pay with the book's margin taken out.</p>
<div class="pc-row"><label class="pc-f">Bet amount ($)<input type="number" inputmode="decimal" min="0" step="1" value="100" data-pc-stake></label></div>
<div class="pc-legs" data-pc-legs></div>
<div class="pc-btns"><button type="button" class="seg-btn" data-pc-add>Add a leg</button><button type="button" class="seg-btn" data-pc-clear>Start over</button></div>
<div class="pc-out" data-pc-out></div></section>
<section class="pc st-card" id="round-robin-calculator"><h2 class="pl-h2">Round robin calculator</h2>
<p class="pc-lead">Three to eight legs, the parlay sizes you want, and the bet on each ticket.</p>
<div class="pc-row"><label class="pc-f">Bet per ticket ($)<input type="number" inputmode="decimal" min="0" step="1" value="10" data-rr-stake></label></div>
<div class="pc-legs" data-rr-legs></div>
<div class="pc-btns"><button type="button" class="seg-btn" data-rr-add>Add a leg</button></div>
<div class="pc-sizes" data-rr-sizes></div>
<div class="pc-out" data-rr-out></div></section>
<script>(function(){
function dec(p){p=+p;if(!p||(p>-100&&p<100))return 0;return p>0?1+p/100:1+100/-p;}
function imp(p){p=+p;return p>0?100/(p+100):-p/(-p+100);}
function am(d){if(d<=1)return '';var x=d>=2?Math.round((d-1)*100):Math.round(-100/(d-1));return x>0?'+'+x:''+x;}
function money(x){return '$'+(Math.round(x*100)/100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});}
function pct(x){return (Math.round(x*1000)/10)+'%';}
function row(i,a,b,two){return '<div class="pc-leg"><span class="pc-n">'+(i+1)+'</span><label class="pc-f">Price<input type="text" inputmode="numeric" placeholder="-110" value="'+(a||'')+'" data-a></label>'+(two?'<label class="pc-f">Other side<input type="text" inputmode="numeric" placeholder="-110" value="'+(b||'')+'" data-b></label>':'')+'<button type="button" class="pc-x" aria-label="Remove leg" data-x>&times;</button></div>';}
var P=document.querySelector('[data-pc-legs]');
if(P){var legs=[['-110','-110'],['-110','-110']];
function drawP(){P.innerHTML=legs.map(function(l,i){return row(i,l[0],l[1],true);}).join('');calcP();}
function calcP(){var st=+document.querySelector('[data-pc-stake]').value||0,d=1,ch=1,fair=1,ok=true,n=0;
legs.forEach(function(l){var x=dec(l[0]);if(!x)return;n++;d*=x;ch*=imp(l[0]);var y=dec(l[1]);if(y){var a=imp(l[0]),b=imp(l[1]);fair*=a/(a+b);}else ok=false;});
var o=document.querySelector('[data-pc-out]');if(n<2){o.innerHTML='<p class="pc-note">Two legs or more.</p>';return;}
var h='<div class="pc-big"><b>'+am(d)+'</b><span>Pays '+money(st*d)+' ('+money(st*(d-1))+' profit)</span></div><dl class="pc-dl"><dt>Win chance at these prices</dt><dd>'+pct(ch)+'</dd>';
if(ok){h+='<dt>True win chance (no vig)</dt><dd>'+pct(fair)+'</dd><dt>True odds</dt><dd>'+am(1/fair)+' (pays '+money(st/fair)+')</dd><dt>Book edge on this ticket</dt><dd>'+pct(1-d*fair)+'</dd>';}
else h+='<dt>True odds</dt><dd>Add the other side of every leg</dd>';
o.innerHTML=h+'</dl>';}
P.addEventListener('input',function(e){var r=e.target.closest('.pc-leg');if(!r)return;var i=[].indexOf.call(P.children,r);legs[i][e.target.hasAttribute('data-a')?0:1]=e.target.value;calcP();});
P.addEventListener('click',function(e){if(!e.target.closest('[data-x]'))return;var i=[].indexOf.call(P.children,e.target.closest('.pc-leg'));legs.splice(i,1);drawP();});
document.querySelector('[data-pc-add]').addEventListener('click',function(){if(legs.length<12){legs.push(['','']);drawP();}});
document.querySelector('[data-pc-clear]').addEventListener('click',function(){legs=[['',''],['','']];drawP();});
document.querySelector('[data-pc-stake]').addEventListener('input',calcP);drawP();}
var R=document.querySelector('[data-rr-legs]');
if(R){var rl=['-110','-110','-110','-110','-110'],sz={2:1,3:1,4:1,5:1};
function combos(a,k){var out=[];(function go(s,c){if(c.length===k){out.push(c.slice());return;}for(var i=s;i<a.length;i++){c.push(a[i]);go(i+1,c);c.pop();}})(0,[]);return out;}
function drawR(){R.innerHTML=rl.map(function(p,i){return row(i,p,'',false);}).join('');var s='';for(var k=2;k<=rl.length;k++)s+='<button type="button" class="seg-btn" data-k="'+k+'" aria-pressed="'+(sz[k]?'true':'false')+'">'+(k===rl.length?'All '+k:'By '+k+'s')+'</button>';document.querySelector('[data-rr-sizes]').innerHTML=s;calcR();}
function calcR(){var st=+document.querySelector('[data-rr-stake]').value||0,ds=rl.map(dec),idx=[],o=document.querySelector('[data-rr-out]');
ds.forEach(function(d,i){if(d)idx.push(i);});if(idx.length<3){o.innerHTML='<p class="pc-note">Three legs or more.</p>';return;}
var ks=[];for(var k=2;k<=idx.length;k++)if(sz[k])ks.push(k);var tix=[];ks.forEach(function(k){tix=tix.concat(combos(idx,k));});
if(!tix.length){o.innerHTML='<p class="pc-note">Pick at least one size.</p>';return;}
function back(w){var t=0;tix.forEach(function(c){if(c.every(function(i){return w.indexOf(i)>=0;})){var d=1;c.forEach(function(i){d*=ds[i];});t+=st*d;}});return t;}
var cost=tix.length*st,h='<div class="pc-big"><b>'+tix.length+' tickets</b><span>Costs '+money(cost)+'</span></div><table class="pc-table"><thead><tr><th>Legs that win</th><th>Average return</th><th>Profit</th></tr></thead><tbody>';
for(var w=idx.length;w>=2;w--){var subs=combos(idx,w),sum=0;subs.forEach(function(s){sum+=back(s);});var avg=sum/subs.length;h+='<tr><td>'+w+' of '+idx.length+' win</td><td data-l="Average return">'+money(avg)+'</td><td data-l="Profit" class="'+(avg>=cost?'u-pos2':'u-neg2')+'">'+(avg>=cost?'+':'-')+money(Math.abs(avg-cost)).slice(0)+'</td></tr>';}
o.innerHTML=h+'</tbody></table><p class="pc-note">Average across every set of winners: which legs win changes the number.</p>';}
R.addEventListener('input',function(e){var r=e.target.closest('.pc-leg');if(!r)return;rl[[].indexOf.call(R.children,r)]=e.target.value;calcR();});
R.addEventListener('click',function(e){if(!e.target.closest('[data-x]')||rl.length<=3)return;rl.splice([].indexOf.call(R.children,e.target.closest('.pc-leg')),1);delete sz[rl.length+1];drawR();});
document.querySelector('[data-rr-add]').addEventListener('click',function(){if(rl.length<8){rl.push('');sz[rl.length]=1;drawR();}});
document.querySelector('[data-rr-sizes]').addEventListener('click',function(e){var b=e.target.closest('[data-k]');if(!b)return;var k=+b.getAttribute('data-k');sz[k]=sz[k]?0:1;b.setAttribute('aria-pressed',sz[k]?'true':'false');calcR();});
document.querySelector('[data-rr-stake]').addEventListener('input',calcR);drawR();}
})();</script>"""

TRUE_ODDS = """<section class="bb-sec pl-about" id="true-odds"><h2>True odds: what a parlay should pay</h2>
<p>Every price has the book's margin built in. A bet at -110 on both sides means you risk $110 to win $100 either way, so the two
sides add up to a 104.8% chance instead of 100%. That extra 4.8% is the vig. Take it out and each side is a true 50-50, which would
pay even money (+100).</p>
<p>A parlay multiplies the prices, and it multiplies the margin with them. Two -110 legs pay +264. The true odds of two coin flips
are +300. Three legs pay +596 against true odds of +700. By four legs the app keeps about 17% of every dollar you bet over time,
and a Vegas parlay card paying 10 to 1 keeps more than 31%.</p>
<p>To find a leg's true chance, turn both sides' prices into chances and divide one by their total. A -150 favorite (60%) against a
+130 dog (43.5%) adds up to 103.5%, so the favorite's true chance is 60 / 103.5 = 58%. Do that for every leg, multiply, and you have
the ticket's true chance. The calculator above does it for you.</p></section>
<section class="bb-sec pl-about" id="where-you-bet"><h2>Apps vs. offshore books vs. a Vegas counter</h2>
<p><b>State-regulated apps</b> (the licensed real-money books) pay a parlay at the legs' prices multiplied together, so a better price
on any leg pays more. They set a top payout per ticket, and same-game parlays are priced lower because the legs move together.</p>
<p><b>Offshore books</b> multiply the prices too, and many use the same tables, but they aren't licensed in any US state. That means no
state regulator to go to if a payout is held up. Check what's legal where you live.</p>
<p><b>A Vegas counter or parlay card</b> pays a fixed table: 13 to 5 on two teams, 6 to 1 on three, often 10 to 1 on four. The two and
three-team cards are close to the apps; from four teams up the card pays a lot less, and some cards count a tie as a loss.</p>
<p><b>Prediction markets</b> call a parlay a combo: several outcomes on one ticket, priced by the market. Many list full-game sides and
totals before 1st Quarter or 1st Half lines.</p></section>"""

FAQ = [
    ('What is a parlay?', 'One bet made of two or more bets, called legs. Every leg has to win for the parlay to win, and the payout is '
     'the legs\' prices multiplied together, so it pays more than the same bets made one at a time.'),
    ('How much does a 3-team parlay pay?', 'At -110 a leg, a 3-team parlay pays about +596: a $100 bet wins $596. A common Vegas parlay '
     'card pays 6 to 1 ($600). The true odds, with the book\'s margin taken out, are 7 to 1.'),
    ('What happens if a leg pushes?', 'At most apps the leg drops out and the parlay pays at the odds of the legs that are left: a 3-team '
     'parlay with a push becomes a 2-team parlay. Some parlay cards count a tie as a loss, so check the rules first.'),
    ('What is a round robin?', 'Every smaller parlay inside a bigger one. Five legs make 26 tickets: ten 2-team, ten 3-team, five 4-team '
     'and one 5-team. You can miss a leg and still cash the tickets without it. Our Wheel is a 5-leg round robin.'),
    ('Is a parlay a good bet?', 'Over time, straight bets cost you less: the book\'s edge grows with every leg you add. A parlay is a '
     'bigger payout for a smaller chance. If you play them, keep the legs strong and the stake small.'),
    ('Where do these parlays come from?', 'Every leg is one of our picks, and every pick comes from our trends, streaks and data. We '
     'build the parlays from them each refresh. It\'s up to you to fade or follow.'),
]


def faq_html():
    import futures_pages
    return futures_pages.faq_block(FAQ)


def body(depth, multi_sets, per_sport, now_utc):
    """(html, {pv: Premium card}). per_sport: [(sport, sets)] for the sports with parlays today."""
    items, out = {}, []
    free_done = False
    for t, *_ in parlays.TYPES:
        for c in ((multi_sets or {}).get('all') or {}).get(t) or []:
            real = parlays.card_html(None, c, '__ROOT__/')
            if t == 'anchor' and not free_done:
                free_done = True
                out.append(real)
                continue
            pv = hashlib.sha1(real.encode('utf-8')).hexdigest()[:12]
            items[pv] = real
            out.append(parlays.stub(c).replace('class="pl-card st-card pl-locked"', f'class="pl-card st-card pl-locked" data-pv="{pv}"', 1))
    multi = (f'<section class="pl-sec"><h2 class="pl-h2">Best multi-sport parlays</h2><div class="pl-grid">{"".join(out)}</div></section>'
             if out else '<section class="pl-sec"><h2 class="pl-h2">Best multi-sport parlays</h2><p class="fr-empty">They post once the day&rsquo;s lines are up.</p></section>')
    tops = ''
    for sport, sets in per_sport:
        c = (((sets or {}).get('all') or {}).get('anchor') or [None])[0]
        if not c:
            continue
        lab = sports.seo_name(sport.sp)
        link = f'<a class="pl-more" href="__ROOT__/{sport.sp["slug"]}/parlays/">All {esc(lab)} parlays</a>'
        card = parlays.card_html(sport, c, '__ROOT__/').replace('<div class="pl-h">', f'<p class="pl-spk">{esc(lab)}</p><div class="pl-h">', 1)
        tops += card[:-len('</div>')] + link + '</div>'
    top = (f'<section class="pl-sec"><h2 class="pl-h2">Top parlay in each sport</h2><div class="pl-grid">{tops}</div></section>' if tops else '')
    nav = ' '.join(f'<a class="gd-pill" href="__ROOT__/{sp["slug"]}/parlays/">{esc(sports.seo_name(sp))} parlays</a>'
                   for sp in sports.SPORTS if sp['key'] in parlays.SPORTS)
    html_ = (f'<div class="bb-hub pl-page pl-index" id="pl"><h1 class="pv-h1 bb-hub-h1">Parlay Picks Today</h1>'
             f'<p class="pl-intro">Today&rsquo;s best parlay picks across every sport we cover, the top parlay in each sport, and '
             'the tools to build your own: a parlay calculator with true odds, a round robin calculator, and what a parlay pays at '
             'an app, offshore or on a Vegas parlay card.</p>'
             '<p class="pl-jump">Jump to: <a href="#parlay-calculator">Parlay calculator</a> &middot; <a href="#round-robin-calculator">Round robin calculator</a> '
             '&middot; <a href="#payout-table">Parlay payouts</a> &middot; <a href="#true-odds">True odds</a> &middot; <a href="#where-you-bet">Apps vs. offshore vs. Vegas</a></p>'
             f'<p class="pl-src">{parlays.SOURCE}</p>{multi}{top}'
             f'<div class="gd-pills pl-nav">{nav}</div>'
             f'{parlays.how_row(attr=None)}{CALC}'
             f'<section class="bb-sec pl-about" id="payout-table"><h2>Parlay payouts: apps vs. a Vegas card vs. true odds</h2>{table_html()}</section>'
             f'{TRUE_ODDS}<section class="bb-sec pl-about">{parlays.guide_html("")}</section>{faq_html()}'
             f'<p class="pl-cav">{parlays.CAVEAT}</p><p class="dp-21">21+ only. Gambling problem? Call 1-800-GAMBLER.</p></div>')
    return html_.replace('__ROOT__/', depth), {k: v.replace('__ROOT__/', depth) for k, v in items.items()}
