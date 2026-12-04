"""
/register/ and /pricing/ (Chris, Dec 2): the free account and the Premium
plans. Plan names and prices come from config/access.json "plans" (the one
place); every sign-up and Premium link on the site reaches these pages
through config "routes" (assets/access.js adds ?next=, the page the visitor
was on, and these pages send them back there).

TEST MODE accounts, like the rest of access.js: signing up sets the fake
account (RTYBAccess.setState, the email only: the password is never kept).
Checkout is real (Dec 3): Start Premium opens the plan's live Stripe Payment
Link (config plans.{monthly,yearly}.checkout) with the account's email filled
in; Stripe sends the buyer back to /pricing/?paid={plan}, which marks the
browser Premium. That return step is still front end only (anyone can type
the address) until real accounts and the Worker's Stripe check replace it.

  /register/  guest: the form. Free: on to /pricing/ (next kept). Premium: home.
  /pricing/   guest: a plan button signs up free first, then comes back to
              checkout. Free: straight to checkout. Premium: "You're
              Premium" instead of the plan cards, no upgrade buttons.

Visible text: RTYB in the page bodies (Chris, Dec 2: the pricing page, then
the register page's RTYB Newsletter). Titles and descriptions keep the full
name. CSS: template.html
(.pl-*).
"""
import html
import os

import access
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
esc = html.escape

LONG = {'NCAAB': 'College Basketball', 'NCAAF': 'College Football'}

CHECK = ('<svg class="pl-ck" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
DASH = '<span class="pl-no" aria-hidden="true"></span>'
WATCH = ('<svg class="pl-watch" width="22" height="22" viewBox="3 19 54 58" fill="none" stroke="currentColor" aria-hidden="true">'
         '<rect x="25" y="21" width="10" height="6" rx="2" fill="currentColor" stroke="none"/><line x1="45.8" y1="36.2" x2="48.9" y2="33.1" stroke-width="4" stroke-linecap="round"/>'
         '<circle cx="30" cy="52" r="22" stroke-width="4.5"/><path d="M30 52 L30 36 A16 16 0 0 1 43.9 44.0 Z" fill="currentColor" stroke="none" opacity=".4"/>'
         '<line x1="30" y1="52" x2="40.8" y2="43" stroke-width="4" stroke-linecap="round"/><circle cx="30" cy="52" r="3.5" fill="currentColor" stroke="none"/></svg>')

FREE_PERKS = ['Free Picks, Trends and Streaks', 'Full Game &amp; 2nd Half Lines', 'Units, ROI &amp; Recent Form',
              'Head-to-Head History &amp; Team Stats', 'The RTYB Newsletter']

# (feature, in Free) - Premium has every row
INCLUDED = [('Free Picks, Trends &amp; Streaks', True), ('Full Game &amp; 2nd Half Lines', True),
            ('Units, ROI &amp; Recent Form', True), ('Head-to-Head History', True), ('Team Stats &amp; Splits', True),
            ('RTYB Newsletter', True), ('Premium Picks &amp; Parlays', False),
            ('Premium Streaks &amp; Trends', False), ('Due Factor &amp; Day Stats', False),
            ('Season Archives', False), ('Everything Unlocked', False)]

UNLOCKS = 'Premium adds Premium Picks, Trends, Streaks and Parlays, Due Factor &amp; Day Stats, and Season Archives.'


def plans():
    return access.config()['plans']


def money(x):
    return f'${x:,.2f}'


def per_month(p):
    return p['price'] if p['per'] == 'month' else p['price'] / 12


def sport_list():
    names = [LONG.get(s['label'], s['label']) for s in sports.SPORTS]
    return f'{len(names)} sports: ' + ', '.join(names[:-1]) + ' and ' + names[-1] + '.'


def faq():
    return [('What does Premium unlock?', UNLOCKS),
            ('Which sports are covered?', esc(sport_list())),
            ('Can I cancel anytime?', '[CANCELLATION / REFUND POLICY]'),
            ('How do I pay?', '[PAYMENT METHODS]'),
            ('Does RTYB take bets?', 'No. RTYB is information only. You place bets with your own sportsbook. 21+.')]


# ------------------------------------------------------------------ /register/
def register_body():
    P = plans()
    lo = P['monthly']['price']   # "Premium from $9.99/mo": the monthly plan
    perks = ''.join(f'<li>{CHECK}<span>{p}</span></li>' for p in FREE_PERKS)
    return f'''<div class="pl pl-reg" data-plans-page="register">
  <div class="pl-reg-copy">
    <p class="pl-eyebrow pl-eyebrow-free">Free account</p>
    <h1 class="pl-h1">See more of every list.<br><span class="pl-free">Free.</span></h1>
    <p class="pl-lede">First quarter, first period, first half. Create an account and unlock more of the bets that settle first.</p>
    <ul class="pl-checks">{perks}</ul>
  </div>
  <div class="pl-reg-side">
    <form class="pl-form" id="plReg" aria-labelledby="plRegT">
      <h2 class="pl-form-t" id="plRegT">Create your free account</h2>
      <label class="pl-l" for="plEmail">Email</label>
      <input class="pl-in" id="plEmail" name="email" type="email" required autocomplete="email" placeholder="you@example.com">
      <label class="pl-l" for="plPass">Password</label>
      <input class="pl-in" id="plPass" name="password" type="password" required minlength="8" autocomplete="new-password" placeholder="8+ characters">
      <button class="pl-btn pl-btn-free pl-btn-block" type="submit">Sign up free</button>
      <p class="pl-small">By signing up you confirm you're 21+ and agree to the <a href="../terms/">Terms</a> and <a href="../privacy/">Privacy Policy</a>. No card needed.</p>
      <p class="pl-alt">Already have an account? <a href="#login">Sign in</a></p>
    </form>
    <a class="pl-up" href="../pricing/" data-pl-next>
      <span>Want everything? <strong>{esc(P['premium']['name'])} from {money(lo)}/mo</strong></span>
      <span class="pl-up-go">See plans &rarr;</span>
    </a>
  </div>
</div>'''


# ------------------------------------------------------------------- /pricing/
def plan_card(key, p):
    hi = p.get('highlight')
    badge = f'<span class="pl-badge">{esc(p["badge"])}</span>' if p.get('badge') else ''
    note = esc(p['note']) if p.get('note') else f'Works out to <strong>{money(per_month(p))}/month</strong>.'
    cta = f'Get Premium {p["name"]}'
    btn = (f'<a class="pl-btn {"pl-btn-gold" if hi else "pl-btn-gold-line"} pl-btn-block" href="../register/" data-pl-buy="{key}">'
           f'{WATCH if hi else ""}<span>{esc(cta)}</span></a>')
    return (f'<div class="pl-plan{" pl-plan-hi" if hi else ""}">{badge}'
            f'<p class="pl-plan-n">{esc(p["name"])}</p>'
            f'<p class="pl-price"><span class="pl-amt">{money(p["price"])}</span><span class="pl-per">/{esc(p["per"])}</span></p>'
            f'<p class="pl-note">{note}</p>{btn}</div>')


def pricing_body():
    P = plans()
    order = sorted(('monthly', 'yearly'), key=lambda k: bool(P[k].get('highlight')))   # the highlighted plan on the right
    cards = ''.join(plan_card(k, P[k]) for k in order)
    hi = next((k for k in order if P[k].get('highlight')), order[-1])
    rows = ''.join(f'<tr><th scope="row">{name}</th>'
                   f'<td class="pl-c-free">{CHECK if free else DASH}<span class="pl-sr">{"Included" if free else "Not included"}</span></td>'
                   f'<td class="pl-c-prem">{CHECK}<span class="pl-sr">Included</span></td></tr>' for name, free in INCLUDED)
    qs = ''.join(f'<details class="pl-q"{" open" if i == 0 else ""}><summary><span>{esc(q)}</span><span class="pl-q-i" aria-hidden="true"></span></summary>'
                 f'<p>{a}</p></details>' for i, (q, a) in enumerate(faq()))
    return f'''<div class="pl pl-pri" data-plans-page="pricing">
  <header class="pl-hero">
    <p class="pl-eyebrow pl-eyebrow-prem">RTYB {esc(P['premium']['name'])}</p>
    <h1 class="pl-h1">Every pick. Every list.<br><span class="pl-gold">Every sport.</span></h1>
    <p class="pl-lede">Free gets you Free Picks, Trends and Streaks. Premium adds Premium Picks, Trends, Streaks and Parlays, plus Due Factor &amp; Day Stats and Season Archives.</p>
  </header>
  <div class="pl-plans" data-pl-up>{cards}</div>
  <p class="pl-under" data-pl-up>Both plans unlock everything below.<span data-pl-guest> <a href="../register/" data-pl-next>Not ready? Sign up free &rarr;</a></span></p>
  <div class="pl-you" data-pl-you>
    <p class="pl-you-t">You're {esc(P['premium']['name'])}</p>
    <p class="pl-note">Everything below is unlocked. Your plan and billing are in your account menu.</p>
    <button type="button" class="pl-btn pl-btn-gold-line" data-pl-manage>Manage your plan</button>
  </div>
  <section class="pl-sec" aria-labelledby="plIncT">
    <h2 class="pl-h2" id="plIncT">What's <span class="pl-gold">included</span></h2>
    <div class="pl-tbl-wrap"><table class="pl-tbl">
      <thead><tr><th scope="col">Feature</th><th scope="col" class="pl-c-free">{esc(P['free']['name'])}</th><th scope="col" class="pl-c-prem">{esc(P['premium']['name'])}</th></tr></thead>
      <tbody>{rows}</tbody>
    </table></div>
  </section>
  <section class="pl-sec pl-faq" aria-labelledby="plFaqT">
    <h2 class="pl-h2" id="plFaqT">Questions</h2>
    {qs}
  </section>
  <section class="pl-close" data-pl-up aria-labelledby="plCloseT">
    <h2 class="pl-h2" id="plCloseT">Start free. Go Premium when you're ready.</h2>
    <div class="pl-close-b">
      <a class="pl-btn pl-btn-free" href="../register/" data-pl-guest data-pl-next>Sign up free</a>
      <a class="pl-btn pl-btn-gold" href="../register/" data-pl-buy="{hi}">{WATCH}<span>Get Premium</span></a>
    </div>
  </section>
</div>
<div class="pl-co" id="plCo" role="dialog" aria-modal="true" aria-labelledby="plCoT" hidden>
  <div class="pl-co-card">
    <p class="pl-eyebrow pl-eyebrow-prem">Checkout</p>
    <h2 class="pl-co-t" id="plCoT"></h2>
    <p class="pl-price"><span class="pl-amt" id="plCoAmt"></span><span class="pl-per" id="plCoPer"></span></p>
    <p class="pl-co-test">Secure checkout with Stripe. You&rsquo;ll come back here when it&rsquo;s done.</p>
    <button type="button" class="pl-btn pl-btn-gold pl-btn-block" id="plCoGo">{WATCH}<span>Start Premium</span></button>
    <button type="button" class="pl-btn pl-btn-ghost pl-btn-block" data-pl-co-x>Cancel</button>
  </div>
</div>'''


def plans_js():
    P = plans()
    data = {k: {'name': f'{P["premium"]["name"]} {P[k]["name"]}', 'amt': money(P[k]['price']), 'per': '/' + P[k]['per'],
                'url': P[k].get('checkout', '')}
            for k in ('monthly', 'yearly')}
    import json
    return '''<script>
(function() {
  'use strict';
  // access.js loads after the page body: start once it has run
  function start() {
  var A = window.RTYBAccess, page = document.querySelector('[data-plans-page]');
  if (!A || !page) return;
  var PLANS = ''' + json.dumps(data) + ''', kind = page.getAttribute('data-plans-page'), ROOT = A.root || '/';
  function param(k) { var m = new RegExp('[?&]' + k + '=([^&#]*)').exec(location.search); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } }
  // where to send the visitor afterwards: a path on this site only
  function next() { var p = param('next'); return /^\\/(?!\\/)/.test(p) && p.indexOf('\\\\') === -1 ? p : ''; }
  function go(p) { location.href = p || ROOT; }
  function withNext(url, n) { return n ? url + (url.indexOf('?') === -1 ? '?' : '&') + 'next=' + encodeURIComponent(n) : url; }
  var n = next(), state = A.getState();
  // links that pass next along (Sign up free, See plans)
  document.querySelectorAll('[data-pl-next]').forEach(function(a) { a.href = withNext(a.getAttribute('href').split('?')[0], n); });

  if (kind === 'register') {
    if (state === 'free') { location.replace(withNext(ROOT + 'pricing/', n)); return; }
    if (state === 'premium') { location.replace(ROOT); return; }
    var f = document.getElementById('plReg');
    document.getElementById('plPass').addEventListener('input', function() { this.setCustomValidity(''); });
    f.addEventListener('submit', function(e) {
      e.preventDefault();
      var pw = document.getElementById('plPass');
      pw.setCustomValidity(pw.value.length < 8 ? 'Use 8 or more characters.' : '');
      if (!f.checkValidity()) { f.reportValidity(); return; }
      // TEST MODE: the email only; the password is never kept. Real accounts replace this call.
      A.setState('free', document.getElementById('plEmail').value.trim());
      go(n);
    });
    // signed in from the Sign in modal: back where they came from
    new MutationObserver(function() { if (A.getState() !== 'guest') go(n); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ['data-access'] });
    return;
  }

  // ------------------------------------------------------------- pricing
  var co = document.getElementById('plCo'), plan = null, back = null;
  function here(k) { return location.pathname + '?checkout=' + k + (n ? '&next=' + encodeURIComponent(n) : ''); }
  function links() {
    var s = A.getState();
    document.querySelectorAll('[data-pl-buy]').forEach(function(a) {
      var k = a.getAttribute('data-pl-buy');
      // a guest signs up free first, then comes back here to checkout
      a.href = s === 'guest' ? ROOT + 'register/?next=' + encodeURIComponent(here(k)) : here(k);
    });
  }
  function openCo(k, from) {
    if (!PLANS[k]) return;
    plan = k; back = from || null;
    document.getElementById('plCoT').textContent = PLANS[k].name;
    document.getElementById('plCoAmt').textContent = PLANS[k].amt;
    document.getElementById('plCoPer').textContent = PLANS[k].per;
    co.hidden = false;
    document.getElementById('plCoGo').focus();
  }
  function closeCo() { co.hidden = true; plan = null; if (back) back.focus(); }
  document.addEventListener('click', function(e) {
    var b = e.target.closest('[data-pl-buy]');
    if (b && A.getState() === 'free') { e.preventDefault(); openCo(b.getAttribute('data-pl-buy'), b); return; }
    if (e.target.closest('[data-pl-co-x]') || e.target === co) { closeCo(); return; }
    if (e.target.closest('#plCoGo') && plan) {
      // the plan's Stripe Payment Link, the account's email filled in; Stripe sends the buyer back with ?paid=
      var url = PLANS[plan].url, email = '';
      try { email = (JSON.parse(localStorage.getItem('rtyb-user') || 'null') || {}).email || ''; } catch (err) {}
      try { if (n) sessionStorage.setItem('rtyb-paid-next', n); } catch (err) {}
      if (!url) { A.setState('premium'); go(n); return; }
      location.href = url + (email ? '?prefilled_email=' + encodeURIComponent(email) : '');
      return;
    }
    if (e.target.closest('[data-pl-manage]')) {
      var av = document.getElementById('acctAvatar');
      if (av) { window.scrollTo(0, 0); av.click(); }
    }
  });
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape' && !co.hidden) closeCo(); });
  new MutationObserver(links).observe(document.documentElement, { attributes: true, attributeFilter: ['data-access'] });
  links();
  // back from Stripe after paying: Premium on this browser, then where they were
  var paid = param('paid');
  if (PLANS[paid]) {
    var back2 = '';
    try { back2 = sessionStorage.getItem('rtyb-paid-next') || ''; sessionStorage.removeItem('rtyb-paid-next'); } catch (err) {}
    A.setState('premium');
    go(/^\\/(?!\\/)/.test(back2) ? back2 : n);
    return;
  }
  // back from sign-up with a plan picked: on to checkout
  var want = param('checkout');
  if (want && state === 'free') openCo(want);
  }
  if (window.RTYBAccess) start(); else document.addEventListener('DOMContentLoaded', start);
})();
</script>'''


PAGES = {
    'register': ('Sign Up Free | Run To Your Bets',
                 'Create a free Run To Your Bets account: more first quarter, first period and first half picks, trends and streaks, plus units, ROI and team stats.',
                 register_body, True),
    'pricing': ('Premium Plans and Pricing | Run To Your Bets',
                'Run To Your Bets Premium: every pick, trend and streak in every sport, plus Due Factor, Day of Week stats and season archives. Monthly or yearly.',
                pricing_body, False),
}


def write(page, status, logo_svg):
    """register/ and pricing/. `page` is home.page."""
    for slug, (title, desc, body, noindex) in PAGES.items():
        out = page(title, desc, body() + plans_js(), status, depth='../', noindex=noindex).replace('__LOGO_SVG__', logo_svg)
        os.makedirs(os.path.join(ROOT, slug), exist_ok=True)
        with open(os.path.join(ROOT, slug, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
