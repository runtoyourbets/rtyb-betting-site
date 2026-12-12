"""
Account controls in the header, shared by every page (desktop and phone):
the avatar and its menu. The Sign in / Go Premium links next to it are in
scripts/nav.py; this script switches them by state (classes on <html>):

  guest:      Sign up; always dark (no switch)
  signed in:  Go Premium · avatar (html.rtyb-signed-in)
  Premium:    avatar, plus Picks while sports.PICKS_LIVE (html.rtyb-premium)

The avatar is their initials (no photo uploads), purple for Free, gold for
Premium. The menu (layout B, Chris, Dec 3): initials, name and plan, then
ACCOUNT (Profile · Sports, teams & books, Chris Dec 12 · Plan & billing · About RTYB, Chris Dec 11;
"Complete your profile" box on top until setup is done, scripts/prefs_client.js), SETTINGS (Dark mode,
the switch #themeToggle that each page's own script wires; Daily card email and
Newsletter settings out for now, Chris Dec 10), the gold Go Premium box for free members,
then Sign out. Alerts is left out for now. Profile and Plan & billing open
/account/ (scripts/plans_pages.py; Dec 3).

There are no accounts yet, so the signed-in state comes from a small hook
the sign-in flow will call once it exists:

  window.rtybAccount.set({name: 'Jordan Lee', photo: null, premium: false})
  window.rtybAccount.set(null)          // sign out

It keeps the user in localStorage ('rtyb-user'). Preview it on any page with
?user=1 (or ?user=premium); the preview isn't saved.

Every tap target is at least 44x44. CSS lives in template.html (site.css).
"""


def account_html(root):
    """The avatar and its menu; `root` prefixes the links ('/' on sport
    pages, the relative depth on the home-style pages)."""
    import about_page
    about = f'<a class="acct-item" href="{root}about/">About RTYB</a>\n' if about_page.live() else ''
    return f'''<div class="acct" id="acctM">
      <div class="acct-user" hidden>
        <button class="acct-avatar" id="acctAvatar" type="button" aria-haspopup="true" aria-expanded="false" aria-controls="acctMenu" aria-label="Account menu"><span class="acct-face" id="acctFace"></span></button>
        <div class="acct-menu" id="acctMenu" hidden>
          <div class="acct-head"><span class="acct-face acct-face-lg" id="acctFaceL" aria-hidden="true"></span><span class="acct-who"><span class="acct-name" id="acctName"></span><span class="acct-plan" id="acctPlan"></span></span></div>
          <div class="acct-setup" id="acctSetup" hidden><b>Complete your profile</b><span>Pick your sports, teams and books, and the site puts them first.</span><button class="acct-setup-go" type="button" data-pf-open>Finish setup</button></div>
          <p class="acct-label">Account</p>
          <a class="acct-item" href="{root}account/">Profile</a>
          <button class="acct-item" id="acctPrefs" type="button" data-pf-open>Sports, teams &amp; books <span class="acct-tag" id="acctPrefsTag" hidden>Finish</span></button>
          <a class="acct-item" href="{root}account/#billing">Plan &amp; billing</a>
          {about}          <p class="acct-label">Settings</p>
          <button class="acct-item acct-dark" id="themeToggle" type="button" role="switch" aria-checked="false">Dark mode <span class="acct-switch" aria-hidden="true"></span></button>
          <button class="acct-item acct-out" id="acctSignOut" type="button">Sign out</button>
        </div>
      </div>
    </div>'''


ACCOUNT_JS = '''<script>
(function() {
  'use strict';
  var KEY = 'rtyb-user', preview = null;
  try {
    var m = /[?&]user=([^&#]*)/.exec(window.location.search);
    if (m) preview = { name: 'RTYB Member', premium: m[1] === 'premium' };   // the ?user= preview account
  } catch (e) {}
  function current() {
    if (preview) return preview;
    try { var u = JSON.parse(localStorage.getItem(KEY) || 'null'); return u && u.name ? u : null; } catch (e) { return null; }
  }
  function render() {
    var box = document.getElementById('acctM');
    if (!box) return;
    var u = current(), signedIn = !!u, root = document.documentElement;
    root.classList.toggle('rtyb-signed-in', signedIn);
    root.classList.toggle('rtyb-premium', !!(u && u.premium));
    box.querySelector('.acct-user').hidden = !signedIn;
    if (!signedIn) return;   // guests switch with the sun/moon in the top bar (scripts/nav.py)
    syncDark();
    // their initials (Chris, Dec 3: no photo uploads), purple for Free, gold for Premium (template.html .acct-face)
    ['acctFace', 'acctFaceL'].forEach(function(id) { var f = document.getElementById(id); if (f) f.textContent = initials(u.name); });
    document.getElementById('acctName').textContent = u.name;
    document.getElementById('acctPlan').textContent = u.premium ? 'Premium' : 'Free';
    var go = document.getElementById('acctGo'); if (go) go.hidden = !!u.premium;
  }
  function initials(name) {
    var p = String(name || '').trim().split(' ').filter(Boolean);
    if (!p.length) return '?';
    return ((p[0].charAt(0)) + (p.length > 1 ? p[p.length - 1].charAt(0) : '')).toUpperCase();
  }
  function isDark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function syncDark() {
    var b = document.getElementById('themeToggle');
    if (b) b.setAttribute('aria-checked', String(isDark()));
  }
  function setMenu(open) {
    var menu = document.getElementById('acctMenu'), btn = document.getElementById('acctAvatar');
    if (!menu) return;
    menu.hidden = !open;
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  window.rtybAccount = {
    get: current,
    set: function(u) {
      preview = null;
      try {
        if (u) localStorage.setItem(KEY, JSON.stringify(u));
        else {
          localStorage.removeItem(KEY);
          // signing out also ends the Supabase session (its sb-*-auth-token key; plans_pages.py)
          Object.keys(localStorage).forEach(function(k) { if (/^sb-.*-auth-token$/.test(k)) localStorage.removeItem(k); });
        }
      } catch (e) {}
      setMenu(false); render();
    }
  };
  function init() {
    render();
    var btn = document.getElementById('acctAvatar');
    if (!btn) return;
    btn.addEventListener('click', function(e) { e.stopPropagation(); setMenu(document.getElementById('acctMenu').hidden); });
    document.getElementById('acctSignOut').addEventListener('click', function() { window.rtybAccount.set(null); });
    // the page's own script flips the theme on this click; show the new state after it
    document.getElementById('themeToggle').addEventListener('click', function(e) { e.stopPropagation(); setTimeout(syncDark, 0); });
    document.addEventListener('click', function(e) { if (!e.target.closest('.acct-user')) setMenu(false); });
    document.addEventListener('keydown', function(e) { if (e.key === 'Escape') setMenu(false); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
</script>'''


# Guest / Free / Premium, test mode (Chris, Dec 1): the access helper loads right after this
import access as _access  # noqa: E402
ACCOUNT_JS = ACCOUNT_JS + _access.SCRIPT_TAG
