/* Set up your Run To Your Bets (Chris, Dec 12): part of assets/access.js (scripts/access.py adds it).
 * A free or Premium member picks their sports, teams and sportsbooks once; the site puts them first.
 *  - Saved on the account: Supabase user metadata `rtyb_prefs` {sports: [key], teams: {sport: [slug]},
 *    books: [id], done, skipped, dismissed, at}, so it follows the member to every device. Cached in
 *    this browser as localStorage rtyb-prefs (removed when nobody is signed in: guests get nothing).
 *  - The setup steps (Sports, Teams, Books; a window, a sheet on phones): open on their own once per
 *    visit for a member who signed up in the last 14 days and hasn't finished or skipped; a "Finish
 *    your setup" card on the home page until it's done (its x hides it); the Account page's
 *    "Sports, teams & books" row edits them. Choices come from assets/prefs.json (scripts/prefs.py).
 *  - Sports first: every row of sport pills or sport links (data-pick buttons, the Sports menu, the
 *    footer) puts the member's sports first, in their order. Teams and books: assets/sport.js reads
 *    the cache (a star and a pin on Matchups and Odds; their books first on Odds, best price at
 *    their books). Their books also become the Odds page's My books.
 * Styles: template.html .pf-* (and the shared .cal-modal sheet and .mb-book tiles). */
(function () {
  if (window.RTYBPrefs) return;
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token', KEY = 'rtyb-prefs', MB_KEY = 'rtyb-mybooks';
  var NEW_DAYS = 14;
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} return null; }
  function ss(k, v) { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) {} return null; }
  function sess() { try { var s = JSON.parse(ls(SB_TOKEN) || 'null'); return s && s.user && s.access_token ? s : null; } catch (e) { return null; } }
  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || window.RTYB_ROOT || '/'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function clean(p) {
    p = p && typeof p === 'object' ? p : {};
    return { sports: Array.isArray(p.sports) ? p.sports : [], teams: p.teams && typeof p.teams === 'object' ? p.teams : {},
             books: Array.isArray(p.books) ? p.books : [], done: p.done || null, skipped: p.skipped || null, dismissed: p.dismissed || null, at: p.at || null };
  }
  function get() { var s = sess(); if (!s) return null; try { return clean(JSON.parse(ls(KEY) || 'null') || (s.user.user_metadata || {}).rtyb_prefs); } catch (e) { return clean(null); } }
  // the member's books also run the Odds page's My books (rtyb-mybooks), so best price is at their books
  function syncBooks(p) {
    if (!p || !p.books.length) return;
    ls(MB_KEY, JSON.stringify({ on: p.books.slice(), known: p.books.slice(), member: true }));
  }
  function put(p) {
    ls(KEY, JSON.stringify(p));
    syncBooks(p);
    try { document.dispatchEvent(new CustomEvent('rtyb-prefs', { detail: p })); } catch (e) {}
    order();
  }
  // save on the account (Supabase PUT /auth/v1/user, the member's own sign-in), then here
  function save(p) {
    var s = sess();
    if (!s) return Promise.resolve(false);
    p = clean(p); p.at = new Date().toISOString();
    put(p);
    return fetch(SB_URL + '/auth/v1/user', {
      method: 'PUT', headers: { apikey: SB_KEY, Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: { rtyb_prefs: p } })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(u) {
      if (!u || !u.id) return false;
      var cur = sess();
      if (cur) { cur.user = u; ls(SB_TOKEN, JSON.stringify(cur)); }
      return true;
    })['catch'](function() { return false; });
  }
  // the account's copy (another device may have changed it): once per visit
  function pull() {
    var s = sess();
    if (!s) { ls(KEY, null); if ((JSON.parse(ls(MB_KEY) || 'null') || {}).member) ls(MB_KEY, null); return Promise.resolve(null); }
    var meta = (s.user.user_metadata || {}).rtyb_prefs;
    if (meta && !ls(KEY)) put(clean(meta));
    if (ss('rtyb-prefs-pulled') || !(s.expires_at * 1000 > Date.now() + 60000)) return Promise.resolve(get());
    ss('rtyb-prefs-pulled', '1');
    return fetch(SB_URL + '/auth/v1/user', { headers: { apikey: SB_KEY, Authorization: 'Bearer ' + s.access_token } })
      .then(function(r) { return r.ok ? r.json() : null; }).then(function(u) {
        if (!u || !u.id) return get();
        var cur = sess(); if (cur) { cur.user = u; ls(SB_TOKEN, JSON.stringify(cur)); }
        var m = (u.user_metadata || {}).rtyb_prefs, here = get();
        if (m && (!here || !here.at || (m.at && m.at > here.at))) put(clean(m));
        return get();
      })['catch'](function() { return get(); });
  }

  // ------------------------------------------------------------------ sports first
  var SLUG = {}, SPORT_OF = {};
  function sportsOrder() { var p = get(); return p && p.sports.length ? p.sports : null; }
  function rankOf(key, list) { var i = list.indexOf(key); return i === -1 ? 999 : i; }
  function keyOfLink(a) {
    var h = a.getAttribute('href') || '';
    var m = h.replace(/^(\.\.\/)+|^\.\/|^\//, '').replace(/^https?:\/\/[^\/]+\//, '').match(/^([a-z-]+)\/(?:index\.html)?$/);
    return m ? SPORT_OF[m[1]] || null : null;
  }
  function order() {
    var list = sportsOrder();
    if (!list) return;
    var groups = new Map();
    document.querySelectorAll('[data-pick]').forEach(function(b) {
      var k = b.getAttribute('data-pick');
      if (SLUG[k] && b.parentNode) { if (!groups.has(b.parentNode)) groups.set(b.parentNode, []); groups.get(b.parentNode).push([b, k]); }
    });
    document.querySelectorAll('a[href]').forEach(function(a) {
      var k = keyOfLink(a);
      if (k && a.parentNode) { if (!groups.has(a.parentNode)) groups.set(a.parentNode, []); groups.get(a.parentNode).push([a, k]); }
    });
    groups.forEach(function(items, parent) {
      if (items.length < 2) return;
      var sorted = items.slice().sort(function(x, y) { return rankOf(x[1], list) - rankOf(y[1], list) || items.indexOf(x) - items.indexOf(y); });
      if (sorted.every(function(x, i) { return x === items[i]; })) return;
      var anchor = items[0][0];   // the first sport in the row keeps its place (All stays first)
      var marker = document.createComment('pf');
      parent.insertBefore(marker, anchor);
      sorted.forEach(function(x) { parent.insertBefore(x[0], marker); });
      marker.remove();
    });
  }

  // ------------------------------------------------------------------ the setup steps
  var DATA = null;
  function data() {
    if (DATA) return Promise.resolve(DATA);
    return fetch(root() + 'assets/prefs.json').then(function(r) { return r.json(); }).then(function(d) {
      DATA = d;
      d.sports.forEach(function(s) { SLUG[s.key] = s.slug; SPORT_OF[s.slug] = s.key; });
      return d;
    });
  }
  var STEPS = ['Sports', 'Teams', 'Books'];
  function open(startStep) {
    if (!sess() || document.querySelector('.pf-modal')) return;
    data().then(function(D) {
      var p = get() || clean(null), step = startStep || 0, tSport = null, q = '';
      var pick = { sports: p.sports.slice(), teams: JSON.parse(JSON.stringify(p.teams || {})), books: p.books.slice() };
      var wrap = document.createElement('div');
      wrap.className = 'cal-modal pf-modal';
      wrap.setAttribute('role', 'dialog'); wrap.setAttribute('aria-modal', 'true'); wrap.setAttribute('aria-label', 'Set up your Run To Your Bets');
      var opener = document.activeElement;
      function close() { document.removeEventListener('keydown', onKey); wrap.remove(); if (opener && opener.focus) opener.focus(); }
      function onKey(e) { if (e.key === 'Escape') { skip(); } }
      function toggle(list, x) { var i = list.indexOf(x); if (i === -1) list.push(x); else list.splice(i, 1); }
      function sportName(k) { var s = D.sports.filter(function(x) { return x.key === k; })[0]; return s ? s.name : k; }
      function body() {
        if (step === 0) {
          return '<p class="pf-lead">Pick the sports you bet. They show first across the site, in the order you pick them.</p>' +
            '<div class="pf-chips">' + D.sports.map(function(s) {
              var n = pick.sports.indexOf(s.key);
              return '<button type="button" class="pf-chip" data-sp="' + esc(s.key) + '" aria-pressed="' + (n !== -1) + '">' +
                (n !== -1 ? '<span class="pf-n">' + (n + 1) + '</span>' : '') + esc(s.name) + (s.season ? '' : '<span class="pf-off">off-season</span>') + '</button>';
            }).join('') + '</div>';
        }
        if (step === 1) {
          var sps = pick.sports.length ? pick.sports : D.sports.filter(function(s) { return s.season; }).map(function(s) { return s.key; });
          if (!tSport || sps.indexOf(tSport) === -1) tSport = sps[0];
          var all = D.teams[tSport] || [], mine = pick.teams[tSport] || [];
          var shown = all.filter(function(t) { return !q || (t[1] + ' ' + t[2] + ' ' + t[3]).toLowerCase().indexOf(q.toLowerCase()) !== -1; });
          var chosen = Object.keys(pick.teams).reduce(function(n, k) { return n + (pick.teams[k] || []).length; }, 0);
          return '<p class="pf-lead">Optional: star your teams. Their games go to the top of Matchups and Odds.' + (chosen ? ' <b>' + chosen + ' starred.</b>' : '') + '</p>' +
            '<div class="pf-chips pf-tabs" role="tablist">' + sps.map(function(k) {
              var c = (pick.teams[k] || []).length;
              return '<button type="button" class="pf-chip" role="tab" data-ts="' + esc(k) + '" aria-selected="' + (k === tSport) + '" aria-pressed="' + (k === tSport) + '">' + esc(sportName(k)) + (c ? '<span class="pf-n">' + c + '</span>' : '') + '</button>';
            }).join('') + '</div>' +
            (all.length > 40 ? '<input type="search" class="pl-in pf-q" placeholder="Search teams or conferences" aria-label="Search teams" value="' + esc(q) + '">' : '') +
            '<div class="pf-teams">' + (shown.length ? shown.slice(0, 120).map(function(t) {
              var on = mine.indexOf(t[0]) !== -1;
              return '<label class="mb-book pf-team"><input type="checkbox" data-team="' + esc(t[0]) + '"' + (on ? ' checked' : '') + '><span class="mb-bname">' + esc(t[1]) + '</span>' +
                (t[3] ? '<span class="pf-conf">' + esc(t[3].replace(/ Conference$/, '')) + '</span>' : '') + '</label>';
            }).join('') : '<p class="pf-lead">No teams match.</p>') + '</div>';
        }
        var groups = [['Sportsbook', 'Sportsbooks'], ['Offshore', 'Offshore'], ['Exchange', 'Exchanges & prediction markets']];
        return '<p class="pf-lead">Pick the books you use. They go first on Odds, and the best price is the best at your books.</p>' +
          groups.map(function(g) {
            var bs = D.books.filter(function(b) { return b.g === g[0]; });
            if (!bs.length) return '';
            return '<div class="mb-group"><div class="mb-gh"><span class="t-label">' + esc(g[1]) + '</span></div><div class="mb-list">' + bs.map(function(b) {
              var n = pick.books.indexOf(b.id);
              return '<label class="mb-book"><input type="checkbox" data-book="' + esc(b.id) + '"' + (n !== -1 ? ' checked' : '') + '>' +
                (b.logo ? '<img class="mb-logo" src="' + root() + esc(b.logo) + '" alt="" loading="lazy">' : '') + '<span class="mb-bname">' + esc(b.name) + '</span>' +
                (n !== -1 ? '<span class="pf-n">' + (n + 1) + '</span>' : '') + '</label>';
            }).join('') + '</div></div>';
          }).join('');
      }
      function draw(keepFocus) {
        var foc = keepFocus && document.activeElement && document.activeElement.className === 'pl-in pf-q';
        wrap.innerHTML = '<div class="cal-back"></div><div class="cal-sheet pf-sheet">' +
          '<div class="cal-head"><b>Set up your Run To Your Bets</b><button type="button" class="cal-x" data-skip aria-label="Close">&times;</button></div>' +
          '<ol class="pf-steps">' + STEPS.map(function(s, i) { return '<li' + (i === step ? ' aria-current="step"' : '') + (i < step ? ' class="pf-done"' : '') + '><span>' + (i + 1) + '</span>' + s + '</li>'; }).join('') + '</ol>' +
          '<div class="pf-body">' + body() + '</div>' +
          '<div class="pf-foot">' + (step ? '<button type="button" class="pl-btn pl-btn-ghost" data-back>Back</button>' : '<button type="button" class="pl-btn pl-btn-ghost" data-skip>Skip for now</button>') +
          '<button type="button" class="pl-btn pl-btn-free" data-next>' + (step < 2 ? 'Next' : 'Finish') + '</button></div></div>';
        if (foc) { var qi = wrap.querySelector('.pf-q'); if (qi) { qi.focus(); qi.setSelectionRange(qi.value.length, qi.value.length); } }
      }
      function finish() {
        var out = clean(get()); out.sports = pick.sports; out.teams = pick.teams; out.books = pick.books; out.done = new Date().toISOString();
        save(out).then(function() { if (document.getElementById('sportApp')) location.reload(); });
        close();
        cards();
      }
      function skip() {
        var out = clean(get());
        out.sports = pick.sports; out.teams = pick.teams; out.books = pick.books;
        if (!out.done) out.skipped = new Date().toISOString();
        save(out);
        close();
        cards();
      }
      wrap.addEventListener('click', function(e) {
        var t = e.target;
        if (t.closest('[data-skip]')) { skip(); return; }
        if (t.closest('[data-back]')) { step = Math.max(0, step - 1); draw(); return; }
        if (t.closest('[data-next]')) { if (step < 2) { step++; q = ''; draw(); } else finish(); return; }
        var sp = t.closest('[data-sp]'); if (sp) { toggle(pick.sports, sp.getAttribute('data-sp')); draw(); return; }
        var ts = t.closest('[data-ts]'); if (ts) { tSport = ts.getAttribute('data-ts'); q = ''; draw(); return; }
      });
      wrap.addEventListener('change', function(e) {
        var t = e.target;
        if (t.hasAttribute('data-team')) { var l = pick.teams[tSport] = pick.teams[tSport] || []; toggle(l, t.getAttribute('data-team')); draw(); }
        if (t.hasAttribute('data-book')) { toggle(pick.books, t.getAttribute('data-book')); draw(); }
      });
      wrap.addEventListener('input', function(e) { if (e.target.classList.contains('pf-q')) { q = e.target.value; draw(true); } });
      document.addEventListener('keydown', onKey);
      draw();
      document.body.appendChild(wrap);
      var f = wrap.querySelector('.pf-chip, [data-next]'); if (f) f.focus();
    });
  }

  // ------------------------------------------------------------------ the home card and the Account row
  function summary(p) {
    if (!p || !(p.sports.length || p.books.length)) return 'Not set up yet';
    var nT = Object.keys(p.teams || {}).reduce(function(n, k) { return n + (p.teams[k] || []).length; }, 0);
    var names = (DATA ? p.sports.map(function(k) { var s = DATA.sports.filter(function(x) { return x.key === k; })[0]; return s ? s.name : k; }) : p.sports).join(', ');
    return (names || 'No sports') + ' · ' + nT + ' team' + (nT === 1 ? '' : 's') + ' · ' + p.books.length + ' book' + (p.books.length === 1 ? '' : 's');
  }
  function cards() {
    var p = get();
    var card = document.getElementById('pfCard');
    var home = document.querySelector('.hero, #r101Intro, [data-home]') && /\/(index\.html)?$/.test(location.pathname) && !document.querySelector('[data-plans-page], #sportApp');
    if (p && home && !p.done && !p.dismissed) {
      if (!card) {
        card = document.createElement('div');
        card.className = 'pf-card'; card.id = 'pfCard';
        card.innerHTML = '<p><b>Finish your setup.</b> Pick your sports, teams and books, and the site puts them first.</p>' +
          '<button type="button" class="pf-card-go">Set up</button><button type="button" class="pf-card-x" aria-label="Close">&times;</button>';
        var at = document.getElementById('r101Intro') || (document.querySelector('h1') || {}).parentNode;
        if (at && at.parentNode) at.parentNode.insertBefore(card, at.nextSibling); else card = null;
        if (card) {
          card.querySelector('.pf-card-go').addEventListener('click', function() { open(0); });
          card.querySelector('.pf-card-x').addEventListener('click', function() { var q = clean(get()); q.dismissed = new Date().toISOString(); save(q); card.remove(); });
        }
      }
    } else if (card) card.remove();
    var row = document.getElementById('acPrefV');
    if (row) {
      data().then(function() { row.textContent = summary(get()); });
      var b = document.getElementById('acPrefEdit');
      if (b && !b.__pf) { b.__pf = true; b.addEventListener('click', function() { open(0); }); }
    }
  }
  function maybeOpen() {
    var s = sess(), p = get();
    if (!s || !p || p.done || p.skipped || document.querySelector('[data-plans-page]')) return;
    var made = Date.parse(s.user.created_at || '') || 0;
    if (!made || Date.now() - made > NEW_DAYS * 864e5 || ss('rtyb-setup-shown')) return;
    ss('rtyb-setup-shown', '1');
    setTimeout(function() { open(0); }, 900);
  }

  window.RTYBPrefs = { get: get, save: save, open: open };
  function init() {
    data().then(function() {
      pull().then(function() { order(); cards(); maybeOpen(); });
      order();
    })['catch'](function() {});
    if (/[?&#]setup\b/.test(location.search + location.hash) && sess()) open(0);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  // pages that draw their pills in the browser: put the sports in order again after they draw
  var t = null;
  document.addEventListener('DOMContentLoaded', function() {
    if (!window.MutationObserver) return;
    new MutationObserver(function() { if (t) return; t = setTimeout(function() { t = null; if (DATA) order(); }, 120); })
      .observe(document.body, { childList: true, subtree: true });
  });
})();
