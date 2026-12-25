"""
/register/ and /pricing/ (Chris, Dec 2): the free account and the Premium
plans. Plan names and prices come from config/access.json "plans" (the one
place); every sign-up and Premium link on the site reaches these pages
through config "routes" (assets/access.js adds ?next=, the page the visitor
was on, and these pages send them back there).

Real accounts (Dec 3): /register/ and /login/ use Supabase Auth (email and
password, supabase-js from jsDelivr, the project's publishable key below).
Every account gets a row in Supabase's profiles table (plan free/premium) by
a database trigger, so members are listed there. After signing in, the page
reads that row and calls RTYBAccess.setState with the plan, so the rest of
the site (access.js) keeps working from localStorage as before.

Checkout: Start Premium opens the plan's live Stripe Payment Link (config
plans.{monthly,yearly}.checkout) with the member's email and id
(client_reference_id). Stripe tells the Worker (POST /stripe/webhook), which
marks the profile premium; Stripe sends the buyer back to /pricing/?paid=,
which waits for that and then sets Premium. Sign out (scripts/account.py)
also clears the Supabase session.

  /register/  guest: the form. Signed in, Free: on to /pricing/ (next kept). Premium: home.
  /login/     the same form, Sign in.
  /account/   signed in: Profile, Plan & billing (Stripe's customer portal to cancel,
              switch plans, update the card), password, Sign out. Signed out: Log in.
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

FREE_PERKS = ['Odds, Matchups &amp; Line Moves', 'Best Bets articles', 'Free Picks, Trends and Streaks',
              'The top 5 of every ranking', 'The Running Tab newsletter']

# (feature, Free, Premium): True = a check, None = a dash, text = what that plan gets (Chris, Dec 14: the page brought
# up to date: Best Bets, Line Check, the top 5 rankings; Picks & Parlays, parlays coming)
INCLUDED = [('Odds, Matchups &amp; Line Moves', True, True),
            ('Best Bets articles', True, True),
            ('1st Quarter, 1st Half, 2nd Half &amp; Full Game lines', True, True),
            ('Team pages: game logs, splits &amp; head-to-head', True, True),
            ('Picks &amp; Parlays', '4 a day per sport', 'Every pick &amp; parlay'),
            ('Trends &amp; Streaks', 'The first cards on each slate', 'Every card'),
            ('Rankings: Teams, Conferences &amp; Combos', 'Every team in one market, top 5 in the rest', 'Every team, sorted your way'),
            ('Day of Week', 'First segment, top 5 teams', 'Every segment &amp; team'),
            ('Due Factor', 'First segment', 'Every segment'),
            ('Past seasons', None, True),
            ('The Running Tab newsletter', True, True)]

UNLOCKS = ('Every pick and parlay, every trend and streak, every row of every ranking, Day of Week and Due Factor '
           'for every segment, and past seasons, across every sport.')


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
            ('Can I cancel anytime?', 'Yes. Cancel anytime from your account page (Plan &amp; billing). Premium stays on until the end '
             'of the period you&rsquo;ve paid for, then your account goes back to Free. All payments are final: there are '
             'no refunds or credits for partly used months or years.'),
            ('How do I pay?', 'Checkout is through Stripe: card, Apple Pay, Cash App Pay, Klarna and Amazon Pay. RTYB never sees '
             'or stores your card details. Monthly renews every month and Yearly every year until you cancel.'),
            ('Does RTYB take bets?', 'No. RTYB is information only. You place bets with your own sportsbook. 21+.')]


# ------------------------------------------------------------------ /register/
def register_body():
    P = plans()
    lo = P['monthly']['price']   # "Premium from $9.99/mo": the monthly plan
    perks = ''.join(f'<li>{CHECK}<span>{p}</span></li>' for p in FREE_PERKS)
    return f'''<div class="pl pl-reg" data-plans-page="register">
  <div class="pl-reg-copy">
    <p class="pl-eyebrow pl-eyebrow-lg pl-eyebrow-free">{WATCH}<span>Free account</span></p>
    <h1 class="pl-h1">See more of every list.<br><span class="pl-free">Free.</span></h1>
    <p class="pl-lede">First quarter, first period, first half. Create an account and unlock more of the bets that settle first.</p>
    <ul class="pl-checks">{perks}</ul>
  </div>
  <div class="pl-reg-side">
    <form class="pl-form" id="plReg" aria-labelledby="plRegT">
      <h2 class="pl-form-t" id="plRegT">Create your free account</h2>
      {oauth_buttons()}
      <label class="pl-l" for="plEmail">Email</label>
      <input class="pl-in" id="plEmail" name="email" type="email" required autocomplete="email" placeholder="you@example.com">
      <label class="pl-l" for="plPass">Password</label>
      <input class="pl-in" id="plPass" name="password" type="password" required minlength="8" autocomplete="new-password" placeholder="8+ characters">
      <label class="pl-news"><input type="checkbox" id="plNews" checked> <span>Send me the Running Tab, the free Run To Your Bets newsletter. Unsubscribe anytime.</span></label>
      <button class="pl-btn pl-btn-free pl-btn-block" type="submit">Sign up free</button>
      <p class="pl-small" id="plMsg" role="status" aria-live="polite" hidden></p>
      <div class="pl-exists" id="plExists" role="alert" hidden>
        <p class="pl-exists-t"><strong id="plExistsTo">That email</strong> already has an account.</p>
        <a class="pl-btn pl-btn-free pl-btn-block" id="plExistsIn" href="../login/">Sign in instead</a>
        <p class="pl-exists-s">Signed up with Google? Use Continue with Google above. Forgot your password? Reset it on the Sign in page.</p>
      </div>
      <p class="pl-small">By signing up you confirm you're 21+ and agree to the <a href="../terms/">Terms</a> and <a href="../privacy/">Privacy Policy</a>. No card needed.</p>
      <p class="pl-alt">Already have an account? <a href="../login/" data-pl-next>Sign in</a></p>
    </form>
    <a class="pl-up" href="../pricing/" data-pl-next>
      <span>Want everything? <strong>{esc(P['premium']['name'])} from {money(lo)}/mo</strong>, auto-renews, cancel anytime</span>
      <span class="pl-btn pl-btn-gold pl-btn-join pl-up-go">{WATCH}<span>See plans</span></span>
    </a>
  </div>
</div>
{mail_modal()}'''


# "Check your email" (Dec 4, Chris: the one-line note was easy to miss): a popup after sign-up,
# and on Sign in when the account isn't confirmed yet. Open-your-inbox button, Resend, Change email.
MAIL_ICON = ('<svg class="pl-mail-i" width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M3.5 6.5l8.5 6.5 8.5-6.5"/></svg>')


# Sign in with Google (Dec 4): Supabase's Google provider; the button follows Google's branding
# (white, the four-color G). Colors are --g-* tokens in template.html.
G_LOGO = ('<svg class="pl-g-i" width="20" height="20" viewBox="0 0 48 48" aria-hidden="true">'
          '<path class="gg-r" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.7 13.2l7.9 6.2C12.5 13.6 17.8 9.5 24 9.5z"/>'
          '<path class="gg-b" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.7 6c4.5-4.2 6.9-10.3 6.9-17.7z"/>'
          '<path class="gg-y" d="M10.6 28.6c-.5-1.4-.8-3-.8-4.6s.3-3.2.8-4.6l-7.9-6.2C1 16.5 0 20.1 0 24s1 7.5 2.7 10.8l7.9-6.2z"/>'
          '<path class="gg-g" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.7-6c-2.1 1.4-4.9 2.3-8.2 2.3-6.2 0-11.5-4.1-13.4-9.9l-7.9 6.2C6.6 42.6 14.6 48 24 48z"/></svg>')


def oauth_buttons():
    return (f'<button type="button" class="pl-btn pl-btn-block pl-oauth" data-pl-oauth="google">{G_LOGO}<span>Continue with Google</span></button>'
            '<p class="pl-or"><span>or use your email</span></p>')


def mail_modal():
    return f'''<div class="pl-co pl-mail" id="plMail" role="dialog" aria-modal="true" aria-labelledby="plMailT" hidden>
  <div class="pl-co-card pl-mail-card">
    {MAIL_ICON}
    <h2 class="pl-co-t" id="plMailT">Check your email</h2>
    <p class="pl-mail-p">We sent a link to <strong id="plMailTo">your email</strong>. Tap it to confirm your account, and you&rsquo;re in.</p>
    <p class="pl-mail-s">It can take a minute. Not there? Check Spam or Promotions.</p>
    <a class="pl-btn pl-btn-free pl-btn-block" id="plMailOpen" href="#" target="_blank" rel="noopener" hidden>Open Gmail</a>
    <button type="button" class="pl-btn pl-btn-ghost pl-btn-block" id="plMailResend">Resend the email</button>
    <p class="pl-mail-s pl-mail-msg" id="plMailMsg" role="status" aria-live="polite"></p>
    <button type="button" class="pl-mail-x" data-pl-mail-x>Use a different email</button>
  </div>
</div>'''


# --------------------------------------------------------------------- /login/
def login_body():
    return f'''<div class="pl pl-reg" data-plans-page="login">
  <div class="pl-reg-copy">
    <p class="pl-eyebrow pl-eyebrow-free">Welcome back</p>
    <h1 class="pl-h1">Sign in to <span class="pl-free">RTYB.</span></h1>
    <p class="pl-lede">Your picks, trends and streaks, on any device.</p>
  </div>
  <div class="pl-reg-side">
    <form class="pl-form" id="plLogin" aria-labelledby="plLoginT">
      <h2 class="pl-form-t" id="plLoginT">Sign in</h2>
      {oauth_buttons()}
      <label class="pl-l" for="plEmail">Email</label>
      <input class="pl-in" id="plEmail" name="email" type="email" required autocomplete="email" placeholder="you@example.com">
      <label class="pl-l" for="plPass">Password</label>
      <input class="pl-in" id="plPass" name="password" type="password" required autocomplete="current-password" placeholder="Your password">
      <button class="pl-btn pl-btn-free pl-btn-block" type="submit">Sign in</button>
      <p class="pl-small" id="plMsg" role="status" aria-live="polite" hidden></p>
      <p class="pl-alt"><a href="#" id="plForgot">Forgot your password?</a></p>
      <p class="pl-alt">New here? <a href="../register/" data-pl-next>Create a free account</a></p>
    </form>
  </div>
</div>
{mail_modal()}'''


# ------------------------------------------------------------------- /account/
AC_CHEV = '<svg class="ac-chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'


def account_body():
    """Dec 4 (Chris: cleaner, tighter): the plan card, then one settings list (a row per thing:
    label, value, a small action on the right; Name and Password open in place), then Sign out."""
    P = plans()
    mo, yr = P['monthly'], P['yearly']
    save = money(mo['price'] * 12 - yr['price'])
    return f'''<div class="pl ac" data-plans-page="account">
  <header class="ac-head">
    <h1 class="pl-h1">Account</h1>
    <p class="ac-hi" id="acHello">Signed in as <span id="acEmailTop">-</span></p>
  </header>
  <section class="ac-card ac-plan" id="billing" aria-labelledby="acTag">
    <span class="ac-tag" id="acTag">-</span>
    <p class="ac-price"><span class="ac-amt" id="acAmt">-</span><span class="ac-per" id="acPer"></span></p>
    <p class="ac-meta" id="acMeta" hidden><span id="acRenewL">Renews</span> <span id="acRenew">-</span><span id="acCardBit" hidden> &middot; <span id="acCard">-</span></span></p>
    <p class="ac-warn" id="acWarn" role="status" hidden></p>
    <a class="pl-btn pl-btn-gold pl-btn-join pl-btn-block" id="acGo" href="../pricing/" hidden>{WATCH}<span>Go {esc(P['premium']['name'])}</span></a>
    <p class="ac-sub" id="acGoNote" hidden>{money(mo['price'])}/month or {money(yr['price'])}/year, auto-renewing until you cancel. Cancel anytime.</p>
    <button type="button" class="pl-btn pl-btn-gold pl-btn-block" id="acSwitch" data-flow="switch" hidden>Go Yearly, save {save}</button>
    <button type="button" class="pl-btn pl-btn-gold-line pl-btn-block" id="acResume" data-flow="manage" hidden>Keep {esc(P['premium']['name'])}</button>
  </section>
  <section class="ac-card ac-list" aria-label="Your account">
    <form class="ac-item" id="acProf">
      <span class="ac-k">Name</span>
      <span class="ac-v" id="acNameV">-</span>
      <button type="button" class="ac-act" id="acNameEdit">Edit</button>
      <div class="ac-open" id="acNameBox" hidden>
        <input class="pl-in" id="acName" name="name" type="text" maxlength="80" autocomplete="name" placeholder="Your name" aria-label="Name">
        <button class="pl-btn pl-btn-free" type="submit">Save</button>
      </div>
      <p class="ac-msg" id="acProfMsg" role="status" aria-live="polite" hidden></p>
    </form>
    <form class="ac-item" id="acMail">
      <span class="ac-k">Email</span>
      <span class="ac-v" id="acEmail">-</span>
      <button type="button" class="ac-act" id="acMailEdit">Edit</button>
      <div class="ac-open" id="acMailBox" hidden>
        <input class="pl-in" id="acMailIn" name="email" type="email" required maxlength="120" autocomplete="email" placeholder="New email" aria-label="New email">
        <button class="pl-btn pl-btn-free" type="submit">Save</button>
      </div>
      <p class="ac-msg" id="acMailMsg" role="status" aria-live="polite" hidden></p>
    </form>
    <div class="ac-item"><span class="ac-k">Sports, teams &amp; books</span><span class="ac-v" id="acPrefV">-</span>
      <button type="button" class="ac-act" id="acPrefEdit">Edit</button></div>
    <div class="ac-item"><span class="ac-k">Member since</span><span class="ac-v" id="acSince">-</span></div>
    <form class="ac-item" id="acPass" data-id="password">
      <span class="ac-k">Password</span>
      <span class="ac-v">&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;</span>
      <button type="button" class="ac-act" id="acPassEdit">Change</button>
      <div class="ac-open" id="acPassBox" hidden>
        <input class="pl-in" id="plPass" name="password" type="password" required minlength="8" autocomplete="new-password" placeholder="New password, 8+ characters" aria-label="New password">
        <button class="pl-btn pl-btn-free" type="submit">Save</button>
      </div>
      <p class="ac-msg" id="plMsg" role="status" aria-live="polite" hidden></p>
    </form>
    <button type="button" class="ac-item ac-btnrow" id="acPortal" data-flow="manage" data-href="{BILLING_PORTAL}" hidden>
      <span class="ac-k">Billing</span><span class="ac-v">Payment method &amp; receipts</span>{AC_CHEV}</button>
    <button type="button" class="ac-item ac-btnrow ac-quiet" id="acCancel" data-flow="cancel" hidden>
      <span class="ac-k">Cancel plan</span><span class="ac-v"></span>{AC_CHEV}</button>
  </section>
  <button type="button" class="pl-btn pl-btn-ghost pl-btn-block" id="acOut">Sign out</button>
</div>'''


# ------------------------------------------------------------------- /pricing/
def plan_card(key, p):
    hi = p.get('highlight')
    badge = f'<span class="pl-badge">{esc(p["badge"])}</span>' if p.get('badge') else ''
    note = p['note'] if p.get('note') else f'Works out to <strong>{money(per_month(p))}/month</strong>.'   # config text (may hold <strong>)
    cta = f'Get Premium {p["name"]}'
    btn = (f'<a class="pl-btn pl-btn-gold pl-btn-join pl-btn-block" href="../register/" data-pl-buy="{key}">'
           f'{WATCH}<span>{esc(cta)}</span></a>')   # Dec 4 (Chris): both plans get the locked card's JOIN RTYB look
    return (f'<div class="pl-plan{" pl-plan-hi" if hi else ""}">{badge}'
            f'<p class="pl-plan-n">{esc(p["name"])}</p>'
            f'<p class="pl-price"><span class="pl-amt">{money(p["price"])}</span><span class="pl-per">/{esc(p["per"])}</span></p>'
            f'<p class="pl-note">{note}</p>{btn}</div>')


def pricing_body():
    P = plans()
    order = sorted(('monthly', 'yearly'), key=lambda k: bool(P[k].get('highlight')))   # the highlighted plan on the right
    cards = ''.join(plan_card(k, P[k]) for k in order)
    hi = next((k for k in order if P[k].get('highlight')), order[-1])
    def cell(v, cls):
        if v is True:
            return f'<td class="{cls}">{CHECK}<span class="pl-sr">Included</span></td>'
        if v is None:
            return f'<td class="{cls}">{DASH}<span class="pl-sr">Not included</span></td>'
        return f'<td class="{cls} pl-c-txt">{v}</td>'
    rows = ''.join(f'<tr><th scope="row">{name}</th>{cell(free, "pl-c-free")}{cell(prem, "pl-c-prem")}</tr>' for name, free, prem in INCLUDED)
    qs = ''.join(f'<details class="pl-q"{" open" if i == 0 else ""}><summary><span>{esc(q)}</span><span class="pl-q-i" aria-hidden="true"></span></summary>'
                 f'<p>{a}</p></details>' for i, (q, a) in enumerate(faq()))
    return f'''<div class="pl pl-pri" data-plans-page="pricing">
  <header class="pl-hero">
    <p class="pl-eyebrow pl-eyebrow-lg pl-eyebrow-prem">{WATCH}<span>RTYB {esc(P['premium']['name'])}</span></p>
    <h1 class="pl-h1">Every pick. Every list.<br><span class="pl-gold">Every sport.</span></h1>
    <p class="pl-lede">Free gets you the odds, Best Bets, Line Moves and the top of every list. Premium unlocks every pick, every trend, every streak and every board, sorted your way.</p>
  </header>
  <div class="pl-plans" data-pl-up>{cards}</div>
  <p class="pl-under" data-pl-up>Both plans unlock everything below.<span data-pl-guest> <a href="../register/" data-pl-next>Not ready? Sign up free &rarr;</a></span></p>
  <div class="pl-you" data-pl-you>
    <p class="pl-you-t">You're {esc(P['premium']['name'])}</p>
    <p class="pl-note">Everything below is unlocked. Your plan and billing are on your account page.</p>
    <a class="pl-btn pl-btn-gold-line" href="../account/#billing">Manage your plan</a>
  </div>
  <section class="pl-sec" aria-labelledby="plIncT">
    <h2 class="pl-h2" id="plIncT">What's <span class="pl-gold">included</span></h2>
    <div class="pl-tbl-wrap"><table class="pl-tbl">
      <thead><tr><th scope="col">Feature</th><th scope="col" class="pl-c-free">{esc(P['free']['name'])}</th><th scope="col" class="pl-c-prem">{esc(P['premium']['name'])}</th></tr></thead>
      <tbody>{rows}</tbody>
    </table></div>
  </section>
  <section class="pl-sec pl-hero pl-free-sec" data-pl-guest aria-labelledby="plFreeT">
    <p class="pl-eyebrow pl-eyebrow-lg pl-eyebrow-free">{WATCH}<span>Free account</span></p>
    <h2 class="pl-h1" id="plFreeT">See more of every list.<br><span class="pl-free">Free.</span></h2>
    <p class="pl-lede">First quarter, first period, first half. Create an account and unlock more of the bets that settle first. No card needed.</p>
    <a class="pl-btn pl-btn-free" href="../register/" data-pl-next>Sign up free</a>
  </section>
  <section class="pl-sec pl-faq" aria-labelledby="plFaqT">
    <h2 class="pl-h2" id="plFaqT">Questions</h2>
    {qs}
  </section>
  <section class="pl-close" data-pl-up aria-labelledby="plCloseT">
    <h2 class="pl-h2" id="plCloseT">Start free. Go Premium when you're ready.</h2>
    <div class="pl-close-b">
      <a class="pl-btn pl-btn-free" href="../register/" data-pl-guest data-pl-next>Sign up free</a>
      {''.join(f'<a class="pl-btn pl-btn-gold pl-btn-join" href="../register/" data-pl-buy="{k}">{WATCH}<span>{esc(P[k]["name"])} &middot; {money(P[k]["price"])}</span></a>' for k in ('monthly', 'yearly'))}
    </div>
  </section>
</div>
<div class="pl-co" id="plCo" role="dialog" aria-modal="true" aria-labelledby="plCoT" hidden>
  <div class="pl-co-card">
    <p class="pl-eyebrow pl-eyebrow-prem">Checkout</p>
    <h2 class="pl-co-t" id="plCoT"></h2>
    <p class="pl-price"><span class="pl-amt" id="plCoAmt"></span><span class="pl-per" id="plCoPer"></span></p>
    <p class="pl-co-renew" id="plCoRenew"></p>
    <p class="pl-co-test">Secure checkout with Stripe. You&rsquo;ll come back here when it&rsquo;s done.</p>
    <button type="button" class="pl-btn pl-btn-gold pl-btn-join pl-btn-block" id="plCoGo">{WATCH}<span>Start Premium</span></button>
    <button type="button" class="pl-btn pl-btn-ghost pl-btn-block" data-pl-co-x>Cancel</button>
  </div>
</div>'''


SUPABASE_URL = 'https://hctywjnsetqknxnysfpk.supabase.co'
SUPABASE_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs'   # publishable: made to be public (browser key)
BILLING_PORTAL = 'https://billing.stripe.com/p/login/4gM7sN3OHa8X37C06E77O00'   # Stripe's customer portal (cancel, card, invoices)
WORKER_URL = 'https://rtyb-admin.cdavid1919.workers.dev'   # /account/summary and /account/portal (Dec 4)
SUPABASE_JS = '<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>'


def plans_js():
    P = plans()
    data = {k: {'name': f'{P["premium"]["name"]} {P[k]["name"]}', 'amt': money(P[k]['price']), 'per': '/' + P[k]['per'],
                'url': P[k].get('checkout', ''), 'renew': P[k].get('renew', ''), 'price': P[k]['price']}
            for k in ('monthly', 'yearly')}
    import json
    return SUPABASE_JS + '''<script>
(function() {
  'use strict';
  // access.js loads after the page body: start once it has run
  function start() {
  var A = window.RTYBAccess, page = document.querySelector('[data-plans-page]');
  if (!A || !page) return;
  var PLANS = ''' + json.dumps(data) + ''', kind = page.getAttribute('data-plans-page'), ROOT = A.root || '/';
  var sb = window.supabase ? window.supabase.createClient(''' + json.dumps(SUPABASE_URL) + ', ' + json.dumps(SUPABASE_KEY) + ''') : null;
  function param(k) { var m = new RegExp('[?&]' + k + '=([^&#]*)').exec(location.search); try { return m ? decodeURIComponent(m[1]) : ''; } catch (e) { return ''; } }
  // Google Analytics events (content/analytics.html defines window.rtybTrack; nothing happens without it)
  function track(name, params) { try { if (window.rtybTrack) window.rtybTrack(name, params); } catch (e) {} }
  function item(k) {
    var pl = PLANS[k] || {};
    return { currency: 'USD', value: pl.price || 0, items: [{ item_id: 'premium_' + k, item_name: pl.name || k, price: pl.price || 0, quantity: 1 }] };
  }
  // where to send the visitor afterwards: a path on this site only
  function safe(p) { return /^\\/(?!\\/)/.test(p || '') && p.indexOf('\\\\') === -1 ? p : ''; }
  function next() { return safe(param('next')); }
  function go(p) { location.href = p || ROOT; }
  function withNext(url, n) { return n ? url + (url.indexOf('?') === -1 ? '?' : '&') + 'next=' + encodeURIComponent(n) : url; }
  var n = next();
  // links that pass next along (Sign up free, Sign in, See plans)
  document.querySelectorAll('[data-pl-next]').forEach(function(a) { a.href = withNext(a.getAttribute('href').split('?')[0], n); });
  var msg = document.getElementById('plMsg');
  var ERR = false;   // the next message is an error (errText): it shows as a callout (Chris, Dec 11)
  function say(t) { if (msg) { msg.textContent = t; msg.hidden = !t; msg.classList.toggle('pl-err', ERR && !!t); msg.setAttribute('role', ERR ? 'alert' : 'status'); } ERR = false; }

  // the signed-in member, or null
  function session() {
    if (!sb) return Promise.resolve(null);
    return sb.auth.getSession().then(function(r) { return (r && r.data && r.data.session) || null; }, function() { return null; });
  }
  // read the member's plan from Supabase and set the site's account to it
  function sync(s) {
    return sb.from('profiles').select('plan').eq('id', s.user.id).maybeSingle().then(function(r) {
      var plan = r && r.data && r.data.plan === 'premium' ? 'premium' : 'free';
      A.setState(plan, s.user.email);
      return plan;
    }, function() { A.setState('free', s.user.email); return 'free'; });
  }
  // signed in: a new free member goes where they were headed (the plans if nowhere); landing on
  // Register while already signed in sends a free member to the plans, Premium home
  function signedIn(s, justNow) {
    // a new account made with Google (Chris, Dec 14): sign_up once, when it lands back here within 15 minutes of being made
    try {
      var us = s && s.user, prov = us && us.app_metadata && us.app_metadata.provider;
      if (prov && prov !== 'email' && us.created_at && Date.now() - new Date(us.created_at).getTime() < 9e5 && !localStorage.getItem('rtyb-su-' + us.id)) {
        localStorage.setItem('rtyb-su-' + us.id, '1');
        track('sign_up', { method: prov });
      }
    } catch (e) {}
    return sync(s).then(function(plan) {
      if (kind === 'login') go(n);
      else if (justNow) go(n || (plan === 'premium' ? ROOT : ROOT + 'pricing/'));
      else if (plan === 'premium') location.replace(ROOT);
      else location.replace(withNext(ROOT + 'pricing/', n));
    });
  }
  function errText(e) {
    ERR = true;
    var m = (e && e.message) || '';
    if (/already registered|already exists/i.test(m)) return 'That email already has an account. Sign in instead.';
    if (/invalid login|invalid credentials/i.test(m)) return 'That email and password don\\'t match.';
    if (/not confirmed/i.test(m)) return 'Confirm your email first: check your inbox for the link, then sign in.';
    if (/rate limit|too many/i.test(m)) return 'Too many tries right now. Wait a minute and try again.';
    return m || 'Something went wrong. Try again.';
  }

  if (kind === 'account') {
    // .pl-btn sets display, so hidden alone doesn't hide it
    function show(id, on) { var el = document.getElementById(id); if (el) { el.hidden = !on; el.style.display = on ? '' : 'none'; } }
    function txt(id, t) { var el = document.getElementById(id); if (el) el.textContent = t; }
    function day(iso) { try { var d = new Date(iso); return isNaN(d) ? '-' : d.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }); } catch (e) { return '-'; } }
    var PRICE = { month: PLANS.monthly, year: PLANS.yearly };
    ['acGo', 'acGoNote', 'acSwitch', 'acResume', 'acPortal', 'acCancel', 'acMeta', 'acWarn'].forEach(function(id) { show(id, false); });
    if (!sb) { say('Your account is unavailable right now. Try again in a minute.'); return; }
    var email = '', token = '';
    function worker(path, body) {
      return fetch(''' + json.dumps(WORKER_URL) + ''' + path, { method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
        body: JSON.stringify(body || {}) }).then(function(r) { return r.json(); });
    }
    // the plan box: from the profile first, then live from Stripe (renewal, card, a cancel in progress)
    function drawPlan(p, sub) {
      var prem = p.plan === 'premium', iv = (sub && sub.interval) || p.billing_interval || 'month';
      var comp = prem && (p.subscription_status === 'comp' || p.subscription_status === 'manual');   // Premium at no charge (admin)
      var tag = document.getElementById('acTag');
      tag.textContent = comp ? 'Premium' : prem ? 'Premium ' + (iv === 'year' ? 'Yearly' : 'Monthly') : 'Free';
      tag.className = 'ac-tag ' + (prem ? 'ac-tag-prem' : 'ac-tag-free');
      document.getElementById('billing').classList.toggle('ac-plan-prem', prem);
      document.getElementById('billing').classList.toggle('ac-plan-comp', comp);
      var pr = PRICE[iv] || PRICE.month;
      txt('acAmt', prem ? (sub && sub.amount != null ? '$' + sub.amount.toFixed(2) : pr.amt) : '$0');
      txt('acPer', comp ? ' Complimentary' : prem ? '/' + iv : ' Free forever');
      if (comp) { txt('acAmt', '$0'); sub = null; }
      var end = (sub && sub.current_period_end) || p.current_period_end, ending = !!(sub && sub.cancel_at_period_end);
      if (prem && !comp && end) { txt('acRenewL', ending ? 'Premium ends' : 'Renews'); txt('acRenew', day(end)); show('acMeta', true); }
      else show('acMeta', false);
      if (sub && sub.card && sub.card.last4) {
        var b = sub.card.brand ? sub.card.brand.charAt(0).toUpperCase() + sub.card.brand.slice(1) : 'Card';
        txt('acCard', b + ' ' + sub.card.last4); document.getElementById('acCardBit').hidden = false;
      }
      var st = (sub && sub.status) || p.subscription_status;
      var warn = ending ? 'Your plan is canceled. Premium stays on until ' + day(end) + ', then your account goes back to Free.'
        : st === 'past_due' || st === 'unpaid' ? 'Your last payment didn\\'t go through. Update your card to keep Premium.' : '';
      txt('acWarn', warn); show('acWarn', !!warn);
      show('acGo', !prem); show('acGoNote', !prem);
      show('acSwitch', prem && !comp && iv === 'month' && !ending);
      show('acResume', prem && ending);
      show('acPortal', !comp && (prem || !!p.stripe_customer_id || !!(sub)));
      show('acCancel', prem && !comp && !ending);
    }
    session().then(function(s) {
      if (!s) { location.replace(ROOT + 'login/?next=' + encodeURIComponent(location.pathname + location.hash)); return; }
      email = s.user.email; token = s.access_token;
      txt('acEmail', email); txt('acEmailTop', email);
      txt('acSince', day(s.user.created_at));
      sb.from('profiles').select('*')
        .eq('id', s.user.id).maybeSingle().then(function(r) {
          var p = (r && r.data) || {}, prem = p.plan === 'premium';
          A.setState(prem ? 'premium' : 'free', email);
          document.getElementById('acName').value = p.full_name || '';
          txt('acNameV', p.full_name || 'Add your name');
          if (p.email !== undefined && email && (p.email || '').toLowerCase() !== email.toLowerCase()) {
            sb.from('profiles').update({ email: email }).eq('id', s.user.id).then(function() {}, function() {});
          }
          showName(p.full_name);
          drawPlan(p, null);
          if ((prem || p.stripe_customer_id) && p.subscription_status !== 'comp' && p.subscription_status !== 'manual') {
            worker('/account/summary').then(function(j) { if (j && j.ok && j.sub) drawPlan(p, j.sub); }, function() {});
          }
        });
    });
    // Cancel, switch to Yearly, payment: a Stripe page opened for this member (the Worker); the
    // plain Stripe sign-in page if the Worker can't
    document.querySelector('.ac').addEventListener('click', function(e) {
      var b = e.target.closest('[data-flow]'); if (!b || b.disabled) return;
      var label = b.innerHTML; b.disabled = true; b.style.opacity = '0.6';
      var plain = document.getElementById('acPortal').getAttribute('data-href') + '?prefilled_email=' + encodeURIComponent(email);
      worker('/account/portal', { flow: b.getAttribute('data-flow'), return_url: location.origin + ROOT + 'account/' })
        .then(function(j) { location.href = j && j.ok && j.url ? j.url : plain; }, function() { location.href = plain; })
        .then(function() { setTimeout(function() { b.disabled = false; b.style.opacity = ''; b.innerHTML = label; }, 4000); });
    });
    // the account menu shows the member's name (initials) once they've given one
    function showName(name) {
      if (!name) return;
      txt('acHello', 'Hi, ' + name.split(' ')[0] + '.');
      if (!window.rtybAccount || !window.rtybAccount.get) return;
      var u = window.rtybAccount.get();
      if (u && u.name !== name) { u.name = name; window.rtybAccount.set(u); }
    }
    // Name and Password open in place: Edit / Change shows the field, Cancel closes it
    function toggle(btn, box, field, label) {
      document.getElementById(btn).addEventListener('click', function() {
        var bx = document.getElementById(box), open = bx.hidden;
        bx.hidden = !open; this.textContent = open ? 'Cancel' : label;
        if (open) document.getElementById(field).focus();
      });
    }
    toggle('acNameEdit', 'acNameBox', 'acName', 'Edit');
    toggle('acPassEdit', 'acPassBox', 'plPass', 'Change');
    toggle('acMailEdit', 'acMailBox', 'acMailIn', 'Edit');
    // a new email: Supabase sends a confirmation link to it; the email changes once it's clicked
    var mf = document.getElementById('acMail'), mmsg = document.getElementById('acMailMsg');
    function msay(t) { mmsg.textContent = t; mmsg.hidden = !t; }
    mf.addEventListener('submit', function(e) {
      e.preventDefault();
      var ne = document.getElementById('acMailIn').value.trim().toLowerCase();
      if (!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(ne)) { msay('Enter a valid email.'); return; }
      if (ne === (email || '').toLowerCase()) { msay('That is already your email.'); return; }
      msay('Saving...');
      sb.auth.updateUser({ email: ne }, { emailRedirectTo: location.origin + ROOT + 'account/' }).then(function(r) {
        if (r.error) { msay(errText(r.error)); return; }
        closeBox('acMailEdit', 'acMailBox', 'Edit');
        msay('Almost done: we sent a link to ' + ne + '. Open it to confirm, and your email changes then.');
      }, function(err) { msay(errText(err)); });
    });
    function closeBox(btn, box, label) { document.getElementById(box).hidden = true; document.getElementById(btn).textContent = label; }
    var prof = document.getElementById('acProf'), pmsg = document.getElementById('acProfMsg');
    function psay(t) { pmsg.textContent = t; pmsg.hidden = !t; }
    prof.addEventListener('submit', function(e) {
      e.preventDefault();
      var name = document.getElementById('acName').value.trim().replace(/\\s+/g, ' ').slice(0, 80);
      psay('Saving...');
      session().then(function(s) {
        if (!s) { psay('Your session ended. Sign in again.'); return; }
        sb.from('profiles').update({ full_name: name || null }).eq('id', s.user.id).then(function(r) {
          if (r.error) { psay(errText(r.error)); return; }
          psay(''); txt('acNameV', name || 'Add your name'); closeBox('acNameEdit', 'acNameBox', 'Edit'); showName(name);
        });
      });
    });
    if (param('reset')) {   // back from the reset-password email: set a new one
      document.getElementById('acPassBox').hidden = false; txt('acPassEdit', 'Cancel');
      say('Set your new password below.');
      setTimeout(function() { document.getElementById('plPass').focus(); }, 300);
    }
    var pf = document.getElementById('acPass'), pw = document.getElementById('plPass');
    pw.addEventListener('input', function() { this.setCustomValidity(''); });
    pf.addEventListener('submit', function(e) {
      e.preventDefault();
      pw.setCustomValidity(pw.value.length < 8 ? 'Use 8 or more characters.' : '');
      if (!pf.checkValidity()) { pf.reportValidity(); return; }
      say('Updating your password...');
      sb.auth.updateUser({ password: pw.value }).then(function(r) {
        if (r.error) { say(errText(r.error)); return; }
        pw.value = ''; closeBox('acPassEdit', 'acPassBox', 'Change'); say('Your password is updated.');
      }, function(err) { say(errText(err)); });
    });
    document.getElementById('acOut').addEventListener('click', function() {
      sb.auth.signOut().then(null, function() {}).then(function() {
        if (window.rtybAccount) window.rtybAccount.set(null); else A.setState('guest');
        go(ROOT);
      });
    });
    return;
  }

  if (kind === 'register' || kind === 'login') {
    var f = document.getElementById(kind === 'register' ? 'plReg' : 'plLogin');
    var pw = document.getElementById('plPass'), btn = f.querySelector('button[type="submit"]');
    if (!sb) { say('Sign-in is unavailable right now. Try again in a minute.'); btn.disabled = true; return; }
    // already signed in (or just back from the confirmation email): on to where they were going
    session().then(function(s) {
      if (s) { signedIn(s); return; }
      if (A.getState() !== 'guest') A.setState('guest');   // an old test account on this browser: not a real one
    });
    pw.addEventListener('input', function() { this.setCustomValidity(''); });
    // the "Check your email" popup
    var mail = document.getElementById('plMail'), mailTo = '';
    var INBOX = { 'gmail.com': ['Open Gmail', 'https://mail.google.com/mail/u/0/#search/from%3Aruntoyourbets.com'],
      'googlemail.com': ['Open Gmail', 'https://mail.google.com/'], 'yahoo.com': ['Open Yahoo Mail', 'https://mail.yahoo.com/'],
      'outlook.com': ['Open Outlook', 'https://outlook.live.com/mail/'], 'hotmail.com': ['Open Outlook', 'https://outlook.live.com/mail/'],
      'live.com': ['Open Outlook', 'https://outlook.live.com/mail/'], 'icloud.com': ['Open iCloud Mail', 'https://www.icloud.com/mail/'],
      'me.com': ['Open iCloud Mail', 'https://www.icloud.com/mail/'], 'aol.com': ['Open AOL Mail', 'https://mail.aol.com/'] };
    function openMail(em) {
      mailTo = em;
      document.getElementById('plMailTo').textContent = em;
      document.getElementById('plMailMsg').textContent = '';
      var box = INBOX[(em.split('@')[1] || '').toLowerCase()], open = document.getElementById('plMailOpen');
      if (box) { open.textContent = box[0]; open.href = box[1]; }
      open.hidden = !box; open.style.display = box ? '' : 'none';
      mail.hidden = false;
      (box ? open : document.getElementById('plMailResend')).focus();
    }
    function closeMail() { mail.hidden = true; var em = document.getElementById('plEmail'); em.focus(); em.select(); }
    mail.addEventListener('click', function(e) {
      if (e.target === mail || e.target.closest('[data-pl-mail-x]')) closeMail();
    });
    document.addEventListener('keydown', function(e) { if (e.key === 'Escape' && !mail.hidden) closeMail(); });
    document.getElementById('plMailResend').addEventListener('click', function() {
      var b = this, m = document.getElementById('plMailMsg');
      b.disabled = true; m.textContent = 'Sending...';
      sb.auth.resend({ type: 'signup', email: mailTo, options: { emailRedirectTo: location.origin + ROOT + 'login/' } }).then(function(r) {
        m.textContent = r.error ? errText(r.error) : 'Sent again. Give it a minute.';
        setTimeout(function() { b.disabled = false; }, 30000);   // one resend every 30 seconds
      }, function(err) { m.textContent = errText(err); b.disabled = false; });
    });
    // Continue with Google: Supabase sends them to Google and back to this page, signed in
    document.querySelectorAll('[data-pl-oauth]').forEach(function(b) {
      b.addEventListener('click', function() {
        b.disabled = true; say('Opening Google...');
        sb.auth.signInWithOAuth({ provider: b.getAttribute('data-pl-oauth'),
          options: { redirectTo: location.origin + ROOT + kind + '/' + (n ? '?next=' + encodeURIComponent(n) : '') } })
          .then(function(r) { if (r && r.error) { b.disabled = false; say(errText(r.error)); } },
                function(err) { b.disabled = false; say(errText(err)); });
      });
    });
    if (param('email')) document.getElementById('plEmail').value = param('email');
    var forgot = document.getElementById('plForgot');
    if (forgot) forgot.addEventListener('click', function(e) {
      e.preventDefault();
      var em = document.getElementById('plEmail');
      if (!em.value.trim() || !em.checkValidity()) { say('Enter your email above, then tap Forgot your password? again.'); em.focus(); return; }
      say('Sending a reset link...');
      sb.auth.resetPasswordForEmail(em.value.trim(), { redirectTo: location.origin + ROOT + 'account/?reset=1' }).then(function(r) {
        say(r.error ? errText(r.error) : 'If that email has an account, a reset link is on its way. Open it on this device to set a new password.');
      }, function(err) { say(errText(err)); });
    });
    f.addEventListener('submit', function(e) {
      e.preventDefault();
      if (kind === 'register') pw.setCustomValidity(pw.value.length < 8 ? 'Use 8 or more characters.' : '');
      if (!f.checkValidity()) { f.reportValidity(); return; }
      var email = document.getElementById('plEmail').value.trim(), pass = pw.value;
      var ex0 = document.getElementById('plExists'); if (ex0) ex0.hidden = true;
      btn.disabled = true; say(kind === 'register' ? 'Creating your account...' : 'Signing you in...');
      var call = kind === 'register'
        ? sb.auth.signUp({ email: email, password: pass, options: { emailRedirectTo: location.origin + ROOT + 'login/',
            data: { rtyb_news: (document.getElementById('plNews') || {}).checked ? 'want' : 'no' } } })   // the Running Tab (scripts/news_client.js)
        : sb.auth.signInWithPassword({ email: email, password: pass });
      call.then(function(r) {
        btn.disabled = false;
        if (r.error) {
          // signing in before confirming: the same popup, with Resend
          if (kind === 'login' && /not confirmed/i.test(r.error.message || '')) { say(''); openMail(email); return; }
          say(errText(r.error)); return;
        }
        var newAcct = kind === 'register' && !(r.data && r.data.user && Array.isArray(r.data.user.identities) && !r.data.user.identities.length);
        if (newAcct) track('sign_up', { method: 'email' });   // Google Analytics (content/analytics.html)
        if (r.data && r.data.session) { say(''); signedIn(r.data.session, true); return; }
        // an email that already has an account: Supabase answers like a new sign-up (no error, for
        // privacy) but with no identities; say so, and point to Sign in, Google and the reset link
        if (kind === 'register' && r.data && r.data.user && Array.isArray(r.data.user.identities) && !r.data.user.identities.length) {
          say('');
          var ex = document.getElementById('plExists');
          document.getElementById('plExistsTo').textContent = email;
          document.getElementById('plExistsIn').href = withNext(ROOT + 'login/', n) + (n ? '&' : '?') + 'email=' + encodeURIComponent(email);
          ex.hidden = false; document.getElementById('plExistsIn').focus();
          return;
        }
        // the project asks new members to confirm their email first
        say(''); openMail(email);
      }, function(err) { btn.disabled = false; say(errText(err)); });
    });
    return;
  }

  // ------------------------------------------------------------- pricing
  var co = document.getElementById('plCo'), plan = null, back = null, member = null;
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
    document.getElementById('plCoRenew').textContent = PLANS[k].renew || '';
    co.hidden = false;
    document.getElementById('plCoGo').focus();
  }
  function closeCo() { co.hidden = true; plan = null; if (back) back.focus(); }
  // a status note in the checkout box (back from Stripe)
  function status(title, text) {
    document.getElementById('plCoT').textContent = title;
    document.getElementById('plCoAmt').textContent = ''; document.getElementById('plCoPer').textContent = '';
    document.getElementById('plCoRenew').textContent = '';
    co.querySelector('.pl-co-test').textContent = text;
    document.getElementById('plCoGo').style.display = 'none';   // .pl-btn sets display, so hidden alone doesn't hide it
    co.hidden = false;
  }
  document.addEventListener('click', function(e) {
    var b = e.target.closest('[data-pl-buy]');
    if (b && A.getState() === 'free') { e.preventDefault(); openCo(b.getAttribute('data-pl-buy'), b); return; }
    if (e.target.closest('[data-pl-co-x]') || e.target === co) { closeCo(); return; }
    if (e.target.closest('#plCoGo') && plan) {
      if (!member) { go(ROOT + 'login/?next=' + encodeURIComponent(here(plan))); return; }
      // one plan at a time (Chris, Dec 4): check the member's profile (not this browser) first; anyone
      // already Premium (paying or Comp) goes to their account to switch or cancel instead of a second checkout
      var go2 = document.getElementById('plCoGo'), want = plan;
      go2.disabled = true;
      sb.from('profiles').select('plan, subscription_status').eq('id', member.user.id).maybeSingle().then(function(r) {
        go2.disabled = false;
        var p = (r && r.data) || {};
        if (p.plan === 'premium') {
          A.setState('premium', member.user.email);
          status('You already have Premium', p.subscription_status === 'comp'
            ? 'Your Premium is on the house, so there is nothing to buy.'
            : 'To switch between Monthly and Yearly, or to cancel, use your account page. Taking you there...');
          if (p.subscription_status !== 'comp') setTimeout(function() { go(ROOT + 'account/#billing'); }, 1800);
          return;
        }
        // the plan's Stripe Payment Link with the member's email and id; Stripe tells the Worker, then sends them back with ?paid=
        try { if (n) sessionStorage.setItem('rtyb-paid-next', n); } catch (err) {}
        track('begin_checkout', item(want));
        location.href = PLANS[want].url + '?prefilled_email=' + encodeURIComponent(member.user.email) +
          '&client_reference_id=' + encodeURIComponent(member.user.id);
      }, function() { go2.disabled = false; });
      return;
    }
    if (e.target.closest('[data-pl-manage]')) {
      var av = document.getElementById('acctAvatar');
      if (av) { window.scrollTo(0, 0); av.click(); }
    }
  });
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape' && !co.hidden) closeCo(); });
  new MutationObserver(links).observe(document.documentElement, { attributes: true, attributeFilter: ['data-access'] });

  session().then(function(s) {
    member = s;
    if (!s && A.getState() !== 'guest') A.setState('guest');   // an old test account on this browser: not a real one
    links();
    if (!s) return;
    var paid = param('paid');
    if (PLANS[paid]) {
      // back from Stripe: wait for the Worker to mark the profile premium
      status('Payment received', 'Turning on Premium...');
      var tries = 0;
      (function check() {
        sync(s).then(function(p) {
          if (p === 'premium') {
            // Google Analytics purchase, once per member, plan and day (GA also drops a repeated transaction_id)
            var tid = s.user.id + '-' + paid + '-' + new Date().toISOString().slice(0, 10), seen = '';
            try { seen = localStorage.getItem('rtyb-ga-purchase') || ''; } catch (err) {}
            if (seen !== tid) {
              var ev = item(paid); ev.transaction_id = tid;
              track('purchase', ev);
              try { localStorage.setItem('rtyb-ga-purchase', tid); } catch (err) {}
            }
            var to = '';
            try { to = safe(sessionStorage.getItem('rtyb-paid-next') || ''); sessionStorage.removeItem('rtyb-paid-next'); } catch (err) {}
            status('You\\'re Premium', 'Everything is unlocked. Taking you back...');
            setTimeout(function() { go(to || n); }, 1200);
          } else if (++tries < 15) setTimeout(check, 2000);
          else status('Payment received', 'Premium is taking a little longer than usual. Refresh this page in a minute, or write to info@runtoyourbets.com.');
        });
      })();
      return;
    }
    sync(s).then(function() {
      links();
      // back from sign-up with a plan picked: on to checkout
      var want = param('checkout');
      if (want && A.getState() === 'free') openCo(want);
    });
  });
  }
  if (window.RTYBAccess) start(); else document.addEventListener('DOMContentLoaded', start);
})();
</script>'''



PAGES = {
    'register': ('Sign Up Free | Run To Your Bets',
                 'Create a free Run To Your Bets account: more first quarter, first period and first half picks, trends and streaks, plus units, ROI and team stats.',
                 register_body, True),
    'login': ('Sign In | Run To Your Bets',
              'Sign in to your Run To Your Bets account to see your picks, trends, streaks and stats on any device.',
              login_body, True),
    'account': ('Your Account | Run To Your Bets',
                'Your Run To Your Bets account: your profile, your plan, billing and password, and a link to manage or cancel Premium.',
                account_body, True),
    'pricing': ('Premium Plans and Pricing | Run To Your Bets',
                'Run To Your Bets Premium: every pick, trend and streak in every sport, plus Due Factor, Day of Week stats and season archives. Monthly or yearly.',
                pricing_body, False),
}


def write(page, status, logo_svg):
    """register/, login/, account/ and pricing/. `page` is home.page."""
    for slug, (title, desc, body, noindex) in PAGES.items():
        out = page(title, desc, body() + plans_js(), status, depth='../', noindex=noindex).replace('__LOGO_SVG__', logo_svg)
        os.makedirs(os.path.join(ROOT, slug), exist_ok=True)
        with open(os.path.join(ROOT, slug, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)
