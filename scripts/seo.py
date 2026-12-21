"""
Search and sharing, run last in the build (build_site.py):

  - privacy/ and terms/ pages (write_legal). Details still to come are in
    [BRACKETS] (Chris's city and state).
  - every page's <head> gets share tags (Open Graph / Twitter, with the
    share image for its arena), a canonical link and the analytics snippet
    (finish), plus Beehiiv's attribution script and the signup handler
    (signup.py), whose boxes finish also fills in. The block sits between <!--seo--> markers, so re-running
    replaces it.
  - sitemap.xml, an index of sitemap-core.xml and sitemap-matchups.xml (home, /matchups/, /odds/, /trends/, every sport in season (its Betting Guide
    included), Preview and the Betting Guides pages that aren't noindex) and robots.txt.

SITE_URL comes from the CNAME file once the domain is set up (Prompt 17),
else the GitHub Pages address. content/analytics.html holds the analytics snippet:
paste the provider's <script> tag(s) into it and the next build puts them
on every page; while it's only comments, nothing is added.

The share images (assets/share/{home,nhl,nba}.jpg, 1200x630) are drawn
once; they don't change with the data.
"""
import html
import json
import os
import re

import signup
import sports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES_URL = 'https://runtoyourbets.github.io/rtyb-betting-site/'
ANALYTICS_FILE = os.path.join(ROOT, 'content', 'analytics.html')
# The admin page's folder (Dec 4: moved off /admin/ to an unlisted address; not in robots.txt either)
ADMIN_DIR = 'ops-n2viaz'
SKIP_DIRS = {'.git', ADMIN_DIR, 'admin', 'worker', 'tests', 'content', 'scripts', 'data_admin', 'data_feed', 'data_seed', 'trends_log', '__pycache__'}
# first path segment: the home-style pages, the index pages and every sport on the site
SITEMAP_TOP = ('', 'about', 'contact', 'betting-staff', 'parlays', 'how-to-use', 'best-bets', 'run-it-back', 'column', 'betting-guides', 'matchups', 'odds', 'trends', 'stats', 'picks') + tuple(sp['slug'] for sp in sports.LAUNCHED)
SHARE = {'nhl': 'nhl', 'nba': 'nba'}                          # first segment -> image


def site_url():
    try:
        with open(os.path.join(ROOT, 'CNAME'), encoding='utf-8') as f:
            host = f.read().strip()
    except OSError:
        host = ''
    return f'https://{host}/' if host else PAGES_URL


def analytics():
    """The pasted snippet, or '' while the file is only comments."""
    try:
        with open(ANALYTICS_FILE, encoding='utf-8') as f:
            text = f.read()
    except OSError:
        return ''
    return text.strip() if re.sub(r'<!--.*?-->', '', text, flags=re.S).strip() else ''


# ------------------------------------------------------------- legal pages

PRIVACY = '''
<h1>Privacy Policy</h1>
<p class="dp-date">Last updated: December 6, 2026</p>
<p>This policy explains what Run To Your Bets (&ldquo;we&rdquo;, &ldquo;us&rdquo;) collects when you use
runtoyourbets.com, why, who helps us run it, and the choices you have.</p>
<h2>What we collect</h2>
<ul>
<li><b>Your account.</b> When you create a free account we store your email address, the name you give us and a
password (kept only as a secure hash; we can&rsquo;t read it). If you sign in with Google, Google shares your name,
email address and profile picture with us; we never see your Google password. We also keep your plan (Free,
Premium or Complimentary) and when you signed up. Accounts are stored with Supabase.</li>
<li><b>Payments.</b> Premium is paid through Stripe. Stripe collects and stores your card details; we never see or
store your full card number. Stripe tells us your plan, its price, renewal date, the card&rsquo;s brand and last four
digits (shown on your account page) and whether a payment went through.</li>
<li><b>Emails.</b> Account emails (confirming your address, resetting your password, welcome emails) are sent
through Resend. If you sign up for the Running Tab, our newsletter (in the footer, when you create an account, or from
your account), your email address is stored with Beehiiv and used to send the issues you asked for. We only add
you when you say yes. Every newsletter has an unsubscribe link. Beehiiv&rsquo;s signup form sets
cookies to record which page you signed up from and that you&rsquo;ve already signed up.</li>
<li><b>Usage data.</b> We use Google Analytics to see how the site is used: pages viewed, how you got here, device
and browser type, and approximate location (country or city, from your IP address). Google Analytics sets cookies to
tell visits apart. We also use Microsoft Clarity, which records how pages are used (clicks, taps, scrolling and
mouse movement) as heatmaps and session replays, so we can find what&rsquo;s confusing or broken. Clarity hides what
you type and other sensitive content, and sets cookies to tell visits apart. We use both to improve the site, not to
advertise to you.</li>
<li><b>Settings in your browser.</b> Your light or dark theme, the sportsbooks you picked on the Odds pages, your
sign-in session and a few display choices are saved in your own browser (local storage).</li>
</ul>
<p>We don&rsquo;t ask for your home address or betting history, and we don&rsquo;t sell or rent personal information.</p>
<h2>Who helps us run the site</h2>
<p>These services process data for us, each under its own privacy policy: Supabase (accounts and sign-in), Stripe
(payments), Resend (account emails), Beehiiv (the newsletter), Google (Google sign-in and Google Analytics), Microsoft (Clarity),
Cloudflare (the server that checks your plan and runs the site&rsquo;s background jobs) and GitHub (hosting the site).
We share data with them only so they can do that work, and with anyone the law requires us to share it with.</p>
<h2>Sportsbook links</h2>
<p>Our sportsbook links carry a partner code so the sportsbook knows you came from us. What you do on a sportsbook&rsquo;s
site is covered by its own privacy policy.</p>
<h2>How long we keep it</h2>
<p>We keep your account while it&rsquo;s open and delete it when you ask. Stripe keeps payment records as the law
requires. Your newsletter email stays until you unsubscribe or ask us to delete it. Analytics are kept for Google
Analytics&rsquo; and Microsoft Clarity&rsquo;s standard retention periods.</p>
<h2>Your choices</h2>
<ul>
<li>Change your name or email address on your account page, and cancel Premium there anytime.</li>
<li>Unsubscribe from the newsletter from any issue.</li>
<li>Block or clear cookies and local storage in your browser settings. The site still works; you may be signed out.</li>
<li>Ask us to see, correct or delete the data we hold about you, or to close your account, by writing to
<a href="mailto:info@runtoyourbets.com">info@runtoyourbets.com</a>.</li>
</ul>
<h2>Security</h2>
<p>Passwords are hashed, the site and our services use encrypted connections, and card details stay with Stripe. No
system is perfectly secure, but we only keep what we need to run the site.</p>
<h2>Age</h2>
<p>Run To Your Bets is for adults 21 and over. We don&rsquo;t knowingly collect information from anyone under 21. If you
think someone under 21 has given us information, write to us and we&rsquo;ll delete it.</p>
<h2>Changes</h2>
<p>If this policy changes, we&rsquo;ll update the date above. Big changes will be noted on the site or by email.</p>
<h2>Contact</h2>
<p><a href="mailto:info@runtoyourbets.com">info@runtoyourbets.com</a></p>
'''

TERMS = '''
<h1>Terms of Use</h1>
<p class="dp-date">Last updated: December 3, 2026</p>
<p>These terms cover your use of Run To Your Bets (runtoyourbets.com).
By using the site you agree to them.</p>
<h2>21 and over</h2>
<p>Run To Your Bets is for people 21 and over, and only where sports betting is legal for you. You&rsquo;re responsible for knowing
and following the laws where you are.</p>
<h2>Information, not advice</h2>
<p>Run To Your Bets shows odds, stats, trends and records for information and entertainment. Nothing here is betting, financial or
legal advice, and nothing guarantees a result. Past results don&rsquo;t predict future ones. Records and units are for
tracking only. Odds change quickly and can differ from what a sportsbook shows: always check the price before you bet.
Any bet you place is your own decision and your own risk.</p>
<h2>Accuracy</h2>
<p>We work to keep the numbers right, but data comes from third-party sources and can be late, incomplete or wrong.
The site is provided &ldquo;as is&rdquo;, without warranties of any kind.</p>
<h2>Sportsbooks and other sites</h2>
<p>Run To Your Bets isn&rsquo;t a sportsbook and doesn&rsquo;t take bets. Links to sportsbooks and partners take you to sites we
don&rsquo;t control; their terms apply there. Run To Your Bets isn&rsquo;t affiliated with any league or team.</p>
<h2>Affiliate disclosure</h2>
<p>Our sportsbook links carry a partner code, and Run To Your Bets may earn a commission from sportsbook links when you sign up
or bet through them. That never changes the odds, stats or trends we show.</p>
<h2>Premium subscriptions</h2>
<p>Premium is billed in advance, monthly or yearly, and renews automatically until you cancel. You can cancel anytime
from your account page; Premium stays on until the end of the period you&rsquo;ve paid for. All payments are final:
we don&rsquo;t give refunds or credits for partly used periods. Payments are processed by Stripe.</p>
<h2>Using the site</h2>
<p>Don&rsquo;t copy the site&rsquo;s content or data in bulk, scrape it, or use it to build a competing product without
our written permission.</p>
<h2>Limit of liability</h2>
<p>To the extent the law allows, Run To Your Bets and the people who run it aren&rsquo;t liable for any losses, including betting losses, that
come from using the site or relying on its information.</p>
<h2>Governing law</h2>
<p>These terms are governed by the laws of the State of Florida.</p>
<h2>Changes</h2>
<p>We may update these terms; the date above shows the latest version.</p>
<h2>Gambling problem?</h2>
<p>Call <a href="tel:18004262537">1-800-GAMBLER</a>. Help is free and confidential.</p>
<h2>Contact</h2>
<p><a href="mailto:info@runtoyourbets.com">info@runtoyourbets.com</a></p>
'''

LEGAL = {'privacy': ('Privacy Policy | Run To Your Bets', 'How Run To Your Bets handles your data.', PRIVACY),
         'terms': ('Terms of Use | Run To Your Bets', 'The terms for using Run To Your Bets.', TERMS)}


def write_legal(page, status, logo_svg):
    """privacy/ and terms/. `page` is home.page."""
    for slug, (title, desc, body) in LEGAL.items():
        out = page(title, desc, f'<article class="hp-sec dp-piece legal"><div class="dp-body">{body}</div></article>',
                   status, depth='../').replace('__LOGO_SVG__', logo_svg)
        os.makedirs(os.path.join(ROOT, slug), exist_ok=True)
        with open(os.path.join(ROOT, slug, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(out)


NF_WATCH = ('<svg class="nf-watch" viewBox="2 5.5 60 60" aria-hidden="true">'
            '<rect x="27" y="5.5" width="10" height="6.5" rx="2" fill="#A78BFA"/>'
            '<line x1="47.8" y1="21.7" x2="50.9" y2="18.6" stroke="#A78BFA" stroke-width="4" stroke-linecap="round"/>'
            '<circle cx="32" cy="37.5" r="21" fill="none" stroke="#A78BFA" stroke-width="4.5"/>'
            '<path d="M32 37.5 L32 21.5 A16 16 0 0 1 45.9 29.5 Z" fill="#A78BFA" opacity="0.85"/>'
            '<line x1="32" y1="37.5" x2="42.8" y2="28.5" stroke="#F5C542" stroke-width="4.5" stroke-linecap="round"/>'
            '<circle cx="32" cy="37.5" r="4" fill="#F5C542"/></svg>')


def write_404(page, status, logo_svg):
    """404.html at the site root (Chris, Dec 4): GitHub Pages serves it for any missing path, at
    that path, so every link is from the root ('/'). The big stopwatch, the logo, back to home."""
    body = (f'<section class="nf"><div class="nf-mark">{NF_WATCH}</div>'
            f'<a class="nf-logo" href="/" aria-label="Run To Your Bets home">{logo_svg}</a>'
            '<p class="nf-code">404</p>'
            '<h1 class="nf-h1">This page ran off.</h1>'
            '<p class="nf-p">We couldn&rsquo;t find that page. It may have moved, or the link is a little off.</p>'
            '<a class="nf-home" href="/">Back to home</a>'
            '<p class="nf-more"><a href="/picks/">Picks</a><a href="/matchups/">Matchups</a><a href="/odds/">Odds</a>'
            '<a href="/trends/">Trends</a><a href="/betting-guides/">Betting Guides</a></p></section>')
    out = page('Page not found | Run To Your Bets', 'That page isn\'t here. Head back to Run To Your Bets for picks, odds, trends and matchups.',
               body, status, depth='/', noindex=True).replace('__LOGO_SVG__', logo_svg)
    with open(os.path.join(ROOT, '404.html'), 'w', encoding='utf-8') as f:
        f.write(out)


def finish_404(base, snippet):
    """The same finishing as every page (root links, analytics, favicon), minus canonical and share tags."""
    import signup
    path = os.path.join(ROOT, '404.html')
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        out = f.read()
    out = tip_script(nowrap(signup.fill(out.replace('__ROOT__', '/'))))
    tags = (f'<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/assets/icons/favicon.svg" type="image/svg+xml">'
            f'<link rel="icon" href="/assets/icons/icon-192.png" type="image/png" sizes="192x192">'
            f'<link rel="apple-touch-icon" href="/assets/icons/apple-touch-icon.png">{snippet}')
    if 'rel="icon"' not in out:
        out = out.replace('</head>', tags + '</head>', 1)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(out)


# ------------------------------------------------- head tags, sitemap, robots

def pages():
    """Relative dirs ('' for the home page) of every built page."""
    for d, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(d, ROOT).replace(os.sep, '/')
        rel = '' if rel == '.' else rel + '/'
        dirs[:] = sorted(x for x in dirs if not (rel == '' and x in SKIP_DIRS) and not x.startswith('.'))
        if 'index.html' in files:
            yield rel


def meta(page_html, name):
    m = re.search(rf'<meta (?:name|property)="{name}" content="([^"]*)"', page_html)
    return html.unescape(m.group(1)) if m else ''


# verification tags on the home page only: [name, content]; keep them, or the owner check fails
SITE_VERIFY = [('business-profile-verification', 'hHRtX9mVkCMql1tDFmX_3QC1CULgXsQ5twa_CVc0Dk8')]   # ChatGPT Business Hub (Dec 10)


def site_name_ld(base):
    """WebSite + Organization data on the home page, so Google's results name the site "Run To Your Bets"
    (Chris, Dec 21: results read "Porkbun", the registrar's parking page Google saw first)."""
    import json as _json
    site = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebSite', '@id': base + '#website', 'name': 'Run To Your Bets', 'alternateName': ['RTYB', 'RunToYourBets'],
         'url': base, 'publisher': {'@id': base + '#org'}},
        {'@type': 'Organization', '@id': base + '#org', 'name': 'Run To Your Bets', 'alternateName': 'RTYB', 'url': base,
         'logo': {'@type': 'ImageObject', 'url': base + 'assets/icons/icon-512.png', 'width': 512, 'height': 512},
         'email': 'info@runtoyourbets.com', 'sameAs': [u for _, u in sports.SOCIALS]}]}
    return '<script type="application/ld+json">' + _json.dumps(site, separators=(',', ':')) + '</script>'


def head_block(rel, page_html, base, snippet):
    title = re.search(r'<title>(.*?)</title>', page_html, re.S)
    title = html.unescape(title.group(1).strip()) if title else 'Run To Your Bets'
    desc = meta(page_html, 'description')
    own = meta(page_html, 'rtyb:image')   # a page's own share image (Preview's image cards)
    img = base + own if own else f'{base}assets/share/{SHARE.get(rel.split("/")[0], "home")}.jpg'
    e = lambda s: html.escape(s, quote=True)
    # the stopwatch favicon (Dec 4): browser tabs, bookmarks, Google results, phone home screens
    tags = [f'<link rel="icon" href="{base}favicon.ico" sizes="48x48">',
            f'<link rel="icon" href="{base}assets/icons/favicon.svg" type="image/svg+xml">',
            f'<link rel="icon" href="{base}assets/icons/icon-192.png" type="image/png" sizes="192x192">',   # Google's results icon: a multiple of 48
            f'<link rel="apple-touch-icon" href="{base}assets/icons/apple-touch-icon.png">',
            f'<link rel="manifest" href="{base}site.webmanifest">',
            # the home-screen app (Chris, Dec 11): full screen from the icon, the RTYB name under it
            '<meta name="theme-color" content="#0B0F15">',
            '<meta name="mobile-web-app-capable" content="yes">',
            '<meta name="apple-mobile-web-app-capable" content="yes">',
            '<meta name="apple-mobile-web-app-status-bar-style" content="black">',
            '<meta name="apple-mobile-web-app-title" content="RTYB">',
            f'<meta property="og:type" content="website">',
            f'<meta property="og:site_name" content="Run To Your Bets">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            f'<meta property="og:url" content="{e(base + rel)}">',
            f'<meta property="og:image" content="{e(img)}">',
            '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:image" content="{e(img)}">']
    if rel == '':   # the home page: site ownership tags (ChatGPT Business Hub, Chris Dec 10)
        tags.extend(f'<meta name="{n}" content="{c}">' for n, c in SITE_VERIFY)
        tags.append(site_name_ld(base))
    if 'rel="canonical"' not in re.sub(r'<!--seo-->.*?<!--/seo-->', '', page_html, flags=re.S):
        tags.append(f'<link rel="canonical" href="{e(base + rel)}">')
    if sports.PRELAUNCH_NOINDEX:   # before launch: search engines stay out (sports.py)
        tags.append('<meta name="robots" content="noindex, nofollow">')
    tags.append(signup.ATTRIBUTION + signup.SIGNUP_JS)
    if snippet:
        tags.append(snippet)
    return '<!--seo-->' + ''.join(tags) + '<!--/seo-->'


RECORD = re.compile(r'(?<![\w.,-])(\d{1,3}(?:,\d{3})*(?:-\d{1,3}(?:,\d{3})*){1,2})(?![\w-])')
# the one "i" box (build_site.SHELL_JS on sport pages); finish() adds it to
# every other page with an .info-tip (home, index pages, guides)
TIP_JS = """  // ---- the one "i" box: every .info-tip on the site opens it
  // Content comes from the button's hidden .tip-bubble: .tip-t (title),
  // .tip-d (definition), .tip-c (the trend's comparison line); no link
  // out (Nov 20). An older plain bubble gets a title from
  // data-tip-title, its first <b>, or the aria-label.
  (function() {
    var box = document.createElement('div'), scrim = document.createElement('div'), cur = null, pinned = false, timer = null;
    box.className = 'tip-box'; box.hidden = true; box.setAttribute('role', 'dialog'); box.id = 'tipBox';
    scrim.className = 'tip-scrim'; scrim.hidden = true;
    document.body.appendChild(scrim); document.body.appendChild(box);
    var fine = window.matchMedia('(hover: hover) and (pointer: fine) and (min-width: 641px)');
    function content(tip) {
      var b = tip.querySelector('.tip-bubble');
      if (!b) return '';
      if (b.querySelector('.tip-t, .tip-d')) return b.innerHTML;
      var c = b.cloneNode(true), first = c.querySelector('b'), title = tip.getAttribute('data-tip-title');
      if (!title && first && c.firstChild === first) { title = first.textContent; first.remove(); var br = c.querySelector('br'); if (br && c.firstChild === br) br.remove(); }
      if (!title) title = (tip.getAttribute('aria-label') || '').replace(/^About (this )?/, '');
      title = title.charAt(0).toUpperCase() + title.slice(1);
      var t = document.createElement('span'); t.textContent = title;
      return '<span class="tip-t">' + t.innerHTML + '</span><span class="tip-d">' + c.innerHTML + '</span>';
    }
    function hide() {
      clearTimeout(timer);
      if (cur) cur.classList.remove('open');
      cur = null; pinned = false; box.hidden = true; scrim.hidden = true; box.classList.remove('tip-panel');
    }
    function place(tip) {
      var r = tip.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight, vw = document.documentElement.clientWidth, vh = window.innerHeight;
      var left = Math.max(8, Math.min(vw - w - 8, r.left + r.width / 2 - w / 2));
      var top = r.bottom + 8;
      if (top + h > vh - 8 && r.top - h - 8 >= 8) top = r.top - h - 8;
      box.style.left = left + 'px'; box.style.top = Math.max(8, Math.min(vh - h - 8, top)) + 'px';
    }
    function show(tip, pin) {
      clearTimeout(timer);
      if (cur && cur !== tip) cur.classList.remove('open');
      cur = tip; pinned = pin; tip.classList.add('open');
      var panel = !fine.matches;
      box.innerHTML = content(tip) + '<button type="button" class="tip-x" aria-label="Close">&#10005;</button>';
      box.setAttribute('aria-label', (box.querySelector('.tip-t') || {}).textContent || 'About');
      box.classList.toggle('tip-panel', panel);
      box.style.left = ''; box.style.top = '';
      box.hidden = false; scrim.hidden = !panel;
      if (!panel) place(tip);
    }
    window.rtybTipClose = hide;
    // captured, so a tip inside a sortable header or a link doesn't also act on it
    document.addEventListener('click', function(e) {
      if (e.target.closest && e.target.closest('.tip-x')) { e.preventDefault(); hide(); return; }
      var ti = e.target.closest && e.target.closest('[data-ti-n]');
      if (ti && box.contains(ti)) {   // a trend's (i): Last 5 | Last 10 (Chris, Dec 17)
        var ten = ti.getAttribute('data-ti-n') === '10';
        box.querySelectorAll('[data-ti-x]').forEach(function(r) { r.hidden = !ten; });
        box.querySelectorAll('[data-ti-n]').forEach(function(x) { x.classList.toggle('on', x === ti); });
        if (fine.matches && cur) place(cur);
        return;
      }
      if (box.contains(e.target)) return;   // links inside the box work
      var tip = e.target.closest ? e.target.closest('.info-tip') : null;
      if (!tip) { if (cur) hide(); return; }
      e.stopPropagation(); e.preventDefault();
      if (cur === tip && pinned) hide(); else show(tip, true);
    }, true);
    document.addEventListener('keydown', function(e) { if (e.key === 'Escape' && cur) hide(); });
    window.addEventListener('scroll', function() { if (cur && fine.matches) { if (pinned) place(cur); else hide(); } }, { passive: true });
    window.addEventListener('resize', function() { if (cur) hide(); });
    document.addEventListener('mouseover', function(e) {
      if (!fine.matches) return;
      var tip = e.target.closest ? e.target.closest('.info-tip') : null;
      if (tip) { if (cur !== tip && !pinned) show(tip, false); else clearTimeout(timer); return; }
      if (box.contains(e.target)) { clearTimeout(timer); return; }
      if (cur && !pinned) { clearTimeout(timer); timer = setTimeout(hide, 150); }
    });
  })();
"""


def tip_script(page_html):
    """The page with the "i" box's script before </body> when it has an
    .info-tip and no copy of the script yet."""
    if 'class="info-tip' not in page_html or "box.id = 'tipBox'" in page_html:
        return page_html
    return page_html.replace('</body>', '<script>\n' + TIP_JS + '</script>\n</body>', 1)


SKIP = re.compile(r'(<script\b.*?</script>|<style\b.*?</style>|<title>.*?</title>|<textarea\b.*?</textarea>|<[^>]+>)', re.S | re.I)


def nowrap(page_html):
    """Every record and score in the page's text (12-3-8, 2-0, 1,200-1,229)
    in a <span class="nw">, so it never wraps at the hyphen. Tags, scripts
    and styles are left alone; the page's own drawing does the same
    (build_site.SHELL_JS)."""
    parts = SKIP.split(page_html)
    for i in range(0, len(parts), 2):
        if parts[i] and not (i and parts[i - 1] == '<span class="nw">'):
            parts[i] = RECORD.sub(r'<span class="nw">\1</span>', parts[i])
    return ''.join(parts)


COUNTS = {}   # pages that got a content/seo title, description and About block (the build prints it)


# set by build_site: the folders of off-season sports whose pages weren't rewritten this run, and the run's start
KEEP, STARTED = set(), 0.0

# Two sitemaps under one index (Chris, Dec 10): sitemap-core.xml (sports, teams, conferences, guides,
# every page but the matchups) and sitemap-matchups.xml, so Search Console shows each group's
# indexing on its own. sitemap.xml (the one submitted) is the index; robots.txt points to it.
SITEMAP_FILES = ('sitemap-core.xml', 'sitemap-matchups.xml')
MATCHUP_RE = re.compile(r'/matchups/[^/]+-vs-[^/]+/$')


def write_sitemaps(base, urls):
    from datetime import date as _date
    groups = {SITEMAP_FILES[0]: [], SITEMAP_FILES[1]: []}
    for u, t in urls:
        groups[SITEMAP_FILES[1] if MATCHUP_RE.search(u) else SITEMAP_FILES[0]].append((u, t))
    today = _date.today().isoformat()
    index = []
    for name, rows in groups.items():
        with open(os.path.join(ROOT, name), 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
            f.writelines(f'  <url><loc>{html.escape(u)}</loc>' + (f'<lastmod>{t}</lastmod>' if t else '') + '</url>\n' for u, t in rows)
            f.write('</urlset>\n')
        newest = max((t for _, t in rows if t), default=today)
        index.append(f'  <sitemap><loc>{html.escape(base + name)}</loc><lastmod>{newest}</lastmod></sitemap>\n')
    with open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        f.writelines(index)
        f.write('</sitemapindex>\n')


def finish(only=None):
    """Share tags, canonical and analytics on every page; footer links;
    sitemap.xml and robots.txt. Returns the sitemap's URL count.
    only: a set of page dirs to finish (Best Bets' quick publish, Chris Dec 18): just those pages and
    sitemap-news.xml; the sitemaps, robots.txt and llms.txt wait for the next full refresh."""
    import preview
    import seo_text
    base, snippet, urls = site_url(), analytics(), []
    # matchup pages: lastmod = when the page last changed (scripts/h2h.py RENDER_LOG)
    import h2h
    from datetime import datetime as _dt, timezone as _tz
    try:
        with open(h2h.RENDER_LOG, encoding='utf-8') as f:
            lastmod = {k: _dt.fromtimestamp(v[0], _tz.utc).date().isoformat() for k, v in json.load(f).items()}
    except (OSError, ValueError):
        lastmod = {}
    import news_sitemap   # Google News basics (Chris, Dec 17): articles' lastmod, sitemap-news.xml
    for a in news_sitemap.articles():
        lastmod[a['rel'].strip('/')] = a['updated'].date().isoformat()
    rels, h1s = list(pages()), {}
    for rel in rels:
        if only is not None and rel not in only:
            continue
        with open(os.path.join(ROOT, rel, 'index.html'), encoding='utf-8') as f:
            m = re.search(r'<h1[^>]*>(.*?)</h1>', f.read(), re.S)
        if m:
            h1s[rel] = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
    text = seo_text.Pass(set(rels), h1s, preview.SEO_INFO)   # content/seo: titles, descriptions, About blocks
    for rel in rels:
        if only is not None and rel not in only:
            continue
        path = os.path.join(ROOT, rel, 'index.html')
        with open(path, encoding='utf-8') as f:
            page_html = f.read()
        if 'http-equiv="refresh"' in page_html:   # redirect stubs
            continue
        if KEEP and rel.split('/')[0] in KEEP and os.path.getmtime(path) < STARTED:
            # an off-season sport's page not rewritten this run (build_site.pages_due): already finished
            if rel.split('/')[0] in SITEMAP_TOP and 'content="noindex"' not in page_html:
                urls.append((base + rel, lastmod.get(rel.strip('/'))))
            continue
        out = tip_script(nowrap(signup.fill(text.apply(rel, page_html.replace('__ROOT__', '../' * rel.count('/'))))))
        block = head_block(rel, out, base, snippet)
        if '<!--seo-->' in out:
            out = re.sub(r'<!--seo-->.*?<!--/seo-->', lambda m: block, out, count=1, flags=re.S)
        else:
            out = out.replace('</head>', block + '</head>', 1)
        if out != page_html:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(out)
        if rel.split('/')[0] in SITEMAP_TOP and 'content="noindex"' not in out:
            urls.append((base + rel, lastmod.get(rel.strip('/'))))
    if only is not None:
        news_sitemap.write(base)
        return len(urls)
    write_sitemaps(base, urls)
    with open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(f'User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\nSitemap: {base}{news_sitemap.FILE}\n')
    news_sitemap.write(base)
    import llms   # llms.txt: the site map for AI search tools (Chris, Dec 14)
    llms.write(base)
    finish_404(base, snippet)
    COUNTS.update(text.counts)
    return len(urls)
