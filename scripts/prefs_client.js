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
    if (DATA) { hints(); oddsIndex(); }
    futures();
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
  var STEPS = ['Your sports', 'Your teams', 'Your books'];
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
      // the picked list in order, with arrows to move each one and an x to drop it (Chris, Dec 12: "order your books")
      function orderList(kind, list, name) {
        if (!list.length) return '';
        return '<p class="pf-order-h">Your order</p><ol class="pf-order">' + list.map(function(k, i) {
          return '<li><span class="pf-n">' + (i + 1) + '</span><span class="pf-nm">' + esc(name(k)) + '</span>' +
            '<button type="button" class="pf-mv" data-mv="' + kind + '|' + i + '|-1" aria-label="Move ' + esc(name(k)) + ' up"' + (i ? '' : ' disabled') + '>&#9650;</button>' +
            '<button type="button" class="pf-mv" data-mv="' + kind + '|' + i + '|1" aria-label="Move ' + esc(name(k)) + ' down"' + (i < list.length - 1 ? '' : ' disabled') + '>&#9660;</button>' +
            '<button type="button" class="pf-mv" data-rm="' + kind + '|' + i + '" aria-label="Remove ' + esc(name(k)) + '">&times;</button></li>';
        }).join('') + '</ol>';
      }
      function bookName(id) { var b = D.books.filter(function(x) { return x.id === id; })[0]; return b ? b.name : id; }
      function body() {
        if (step === 0) {
          var first = pick.sports.length ? sportName(pick.sports[0]) : 'NBA';
          return '<h3 class="pf-h">Which sports do you bet?</h3>' +
            '<p class="pf-how"><b>Tap your sports in the order you want them.</b> Want ' + esc(first) + ' first? Tap it first. Your sports lead the home page, the menus and every row of sport pills; the rest follow. Use the arrows to change the order.</p>' +
            orderList('sports', pick.sports, sportName) +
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
          return '<h3 class="pf-h">Star your teams</h3>' +
            '<p class="pf-how"><b>Pick a sport, then tap your teams.</b> Their games go to the top of Matchups and Odds with a gold star, so you see them first. Optional: skip it with Next.' + (chosen ? ' <b>' + chosen + ' starred.</b>' : '') + '</p>' +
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
        return '<h3 class="pf-h">Pick and order your books</h3>' +
          '<p class="pf-how"><b>Tap the sportsbooks you have accounts at.</b> They show first on Odds in this order, the rest after them, and the best price is the best at your books. The first one you tap is first; use the arrows to change it.</p>' +
          orderList('books', pick.books, bookName) +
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
        var mv = t.closest('[data-mv]');
        if (mv) { var a = mv.getAttribute('data-mv').split('|'), L = pick[a[0]], i = +a[1], j = i + (+a[2]);
          if (j >= 0 && j < L.length) { var x = L[i]; L[i] = L[j]; L[j] = x; } draw(); return; }
        var rm = t.closest('[data-rm]');
        if (rm) { var r = rm.getAttribute('data-rm').split('|'); pick[r[0]].splice(+r[1], 1); draw(); return; }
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
    var todo = !!(p && !p.done), box = document.getElementById('acctSetup'), tag = document.getElementById('acctPrefsTag'), av = document.getElementById('acctAvatar');
    if (box) box.hidden = !todo;
    if (tag) tag.hidden = !todo;
    if (av) av.classList.toggle('pf-todo', todo);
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

  // ------------------------------------------------------------------ make it yours (Chris, Dec 12)
  // .pf-hint boxes (prefs.hint_html: the RTYB 101 page, the Odds index) ship the guest's "Join free";
  // a member gets "set it up" or their picks with Edit.
  function bookOf(id) { return DATA ? DATA.books.filter(function(b) { return b.id === id; })[0] || null : null; }
  function hints() {
    var p = get();
    document.querySelectorAll('[data-pf-hint]').forEach(function(h) {
      if (!p) return;
      var kind = h.getAttribute('data-pf-hint'), t, x, btn, step = kind === 'odds' || kind === 'futures' ? 2 : 0;
      if (kind === 'futures') {   // the futures pages (Chris, Dec 15)
        if (p.books.length) {
          t = 'Your books first';
          x = 'Your sportsbooks lead the table, in your order, and the best price among them is outlined in green. Don\'t see a book? Change books to add it.';
          btn = 'Change books';
        } else { t = 'Want to see your books?'; x = 'Pick the sportsbooks you use, and futures put your books first, with the best price among them outlined. Phones show 3 books: don\'t see yours? Pick it, and it moves to the front.'; btn = 'Pick your books'; }
      } else if (kind === 'odds') {
        if (p.books.length) {
          t = 'The best price at your books';
          x = 'Every cell below shows the best line and price at your books, with its logo. A cell in gray: none of your books has that line yet.';
          btn = 'Change books';
        } else { t = 'Want to see your books?'; x = 'Pick the sportsbooks you use, and this page shows the best price at your books. Every sport\'s Odds page puts them first.'; btn = 'Pick your books'; }
      } else if (p.done) {
        t = 'Your Run To Your Bets'; x = summary(p) + '. Change your sports, teams or books any time.'; btn = 'Edit';
      } else { t = 'Make Run To Your Bets yours'; x = 'Pick your sports, star your teams and choose your books: three quick steps.'; btn = 'Set it up'; }
      var logos = (kind === 'odds' || kind === 'futures') && p.books.length ? '<span class="pf-hint-books">' + p.books.map(function(id) {
        var b = bookOf(id); return b && b.logo ? '<img src="' + root() + esc(b.logo) + '" alt="' + esc(b.name) + '" title="' + esc(b.name) + '">' : '';
      }).join('') + '</span>' : '';
      h.innerHTML = '<div class="pf-hint-t"><b>' + esc(t) + '</b><span>' + esc(x) + '</span>' + logos + '</div>' +
        '<button type="button" class="pf-card-go" data-pf-step="' + step + '">' + esc(btn) + '</button>';
      fitBooks(h);
    });
  }
  // the member's book logos on one row (Chris, Dec 15, option A): as many as fit, then "+N" (the rest in its title)
  function fitBooks(h) {
    var row = h.querySelector('.pf-hint-books');
    if (!row) return;
    var imgs = [].slice.call(row.querySelectorAll('img')), old = row.querySelector('.pf-hint-more');
    if (old) old.remove();
    imgs.forEach(function(i) { i.hidden = false; });
    var fit = Math.floor((row.clientWidth + 6) / 30);   // 24px logos, 6px apart
    if (!fit || imgs.length <= fit) return;
    var keep = Math.max(fit - 1, 1), rest = imgs.slice(keep);
    rest.forEach(function(i) { i.hidden = true; });
    var m = document.createElement('span');
    m.className = 'pf-hint-more';
    m.textContent = '+' + rest.length;
    m.title = rest.map(function(i) { return i.alt; }).join(', ');
    row.appendChild(m);
  }
  var fitT = null;
  window.addEventListener('resize', function() {
    clearTimeout(fitT);
    fitT = setTimeout(function() { document.querySelectorAll('[data-pf-hint]').forEach(fitBooks); }, 150);
  });
  document.addEventListener('click', function(e) {
    var b = e.target.closest && e.target.closest('[data-pf-step]');
    if (b) { e.preventDefault(); open(+b.getAttribute('data-pf-step')); }
  });

  // ------------------------------------------------------------------ the Odds index at your books
  // Its cells carry data-ob (front.ob_tag): the odds file, game, segment, market, side and how it's
  // written. A member with books gets each cell redone with the best line and price at their books.
  function better(a, b) { return a > b; }   // American prices: higher is better for the bettor
  function priceTxt(p) { return typeof p !== 'number' || Math.abs(p) > 2000 ? '-' : (p > 0 ? '+' : '') + Math.round(p); }
  function signed(n) { return (n > 0 ? '+' : '') + n; }
  // the market's line (the page's own best) first; a member's books without it: the nearest line
  // (alternate lines never win on points), then the best price
  function bestAt(rows, books, m, side, main) {
    var best = null;
    books.forEach(function(id) {
      var r = rows[id]; if (!r) return;
      var line = null, price = null;
      if (m === 'total') { line = r.line; price = (r[side] || {}).price; }
      else if (m === 'ats') { line = (r[side] || {}).line; price = (r[side] || {}).price; }
      else price = (r[side] || {}).price;
      if (typeof price !== 'number' || (m !== 'ml' && typeof line !== 'number')) return;
      var c = { id: id, line: line, price: price, off: m === 'ml' || typeof main !== 'number' ? 0 : Math.abs(line - main) };
      if (!best || c.off < best.off || (c.off === best.off && better(price, best.price))) best = c;
    });
    return best;
  }
  function oddsIndex() {
    var p = get(), cells = document.querySelectorAll('.cell[data-ob]');
    if (!p || !p.books.length || !cells.length || !window.fetch) return;
    var files = {};
    cells.forEach(function(c) { var f = c.getAttribute('data-ob').split('|')[0]; (files[f] = files[f] || []).push(c); });
    Object.keys(files).forEach(function(f) {
      fetch(root() + f).then(function(r) { return r.ok ? r.json() : null; }).then(function(doc) {
        if (!doc) return;
        var games = {};
        (doc.games || []).forEach(function(g) { games[g.away + '|' + g.home] = g; });
        files[f].forEach(function(c) {
          var a = c.getAttribute('data-ob').split('|'), g = games[a[1] + '|' + a[2]], k = a[3], m = a[4], side = a[5], fmt = a[6], code = a[7];
          if (!g) return;
          var src = (k === 'game' && g.full) ? g.full : g;
          var bm = ((src.best || {})[k] || {})[m] || {}, main = m === 'total' ? bm.line : (bm[side] || {}).line;
          var b = bestAt(((src.books || {})[k] || {})[m] || {}, p.books, m, side, main);
          var ln = c.querySelector('.ob-ln'), pr = c.querySelector('.ob-pr'), at = c.querySelector('.sl-src');
          if (!b) { c.classList.add('pf-nobook'); if (at) at.style.visibility = 'hidden'; return; }
          c.classList.remove('pf-nobook'); c.setAttribute('data-pf', '1');
          if (fmt === 'ats') { ln.textContent = code + ' ' + signed(b.line); if (pr) pr.textContent = priceTxt(b.price); }
          else if (fmt === 'tot') { ln.textContent = String(b.line); if (pr) pr.textContent = 'o' + priceTxt(b.price); }
          else if (fmt === 'toti') ln.textContent = b.line + ' o' + priceTxt(b.price);
          else if (fmt === 'mlc') ln.textContent = code + ' ' + priceTxt(b.price);
          else ln.textContent = priceTxt(b.price);
          var bk = bookOf(b.id);
          if (!at) { at = document.createElement('span'); at.className = 'sl-src'; c.appendChild(at); }
          at.style.visibility = '';
          at.innerHTML = bk && bk.logo ? '<img class="sl-book" src="' + root() + esc(bk.logo) + '" alt="' + esc(bk.name) + '" title="' + esc(bk.name) + '">' : '<span class="sl-bname">' + esc(bk ? bk.name : b.id) + '</span>';
        });
      })['catch'](function() {});
    });
  }

  // the account menu's Complete your profile box and its Sports, teams & books item open the steps
  document.addEventListener('click', function(e) {
    var b = e.target.closest && e.target.closest('[data-pf-open]');
    if (!b) return;
    e.preventDefault();
    var m = document.getElementById('acctMenu'), a = document.getElementById('acctAvatar');
    if (m) m.hidden = true;
    if (a) a.setAttribute('aria-expanded', 'false');
    open(0);
  });

  // ------------------------------------------------------------------ futures at your books (Chris, Dec 15)
  // The futures tables (futures_pages.table: .fu-card, a .fu-bk cell per book with data-bid, the source id):
  // a member's books move first, in their order, and the green outline goes to the best price among them.
  // Every book still shows; data-k is renumbered so the screen-width limits drop the books after theirs.
  function futures() {
    var p = get(), mine = p && p.books.length ? p.books : null;
    document.querySelectorAll('.fu-card').forEach(function(card) {
      var rows = card.querySelectorAll('.fu-head, .fu-row');
      if (!rows.length) return;
      var ids = Array.prototype.map.call(rows[0].querySelectorAll('.fu-bk'), function(c) { return c.getAttribute('data-bid'); });
      if (!card.__fuOrig) card.__fuOrig = ids.slice();
      var base = card.__fuOrig, order = base.slice();
      if (mine) order = mine.filter(function(b) { return base.indexOf(b) !== -1; }).concat(base.filter(function(b) { return mine.indexOf(b) === -1; }));
      card.classList.toggle('fu-mine', !!mine);   // phones: every book, scrolling left and right (Chris, Dec 18)
      rows.forEach(function(row) {
        var cells = {};
        row.querySelectorAll('.fu-bk').forEach(function(c) { cells[c.getAttribute('data-bid')] = c; });
        order.forEach(function(b, i) { var c = cells[b]; if (!c) return; c.setAttribute('data-k', i + 1); row.appendChild(c); });
        if (!row.classList.contains('fu-row')) return;
        var pick = mine && mine.some(function(b) { return cells[b] && /\d/.test(cells[b].textContent); }) ? mine : base, best = null;
        pick.forEach(function(b) { var c = cells[b]; if (!c) return; var v = parseInt(c.textContent.replace('+', ''), 10); if (!isNaN(v) && (best === null || v > best)) best = v; });
        Object.keys(cells).forEach(function(b) {
          var c = cells[b], v = parseInt(c.textContent.replace('+', ''), 10);
          c.classList.toggle('fu-best', best !== null && pick.indexOf(b) !== -1 && v === best);
        });
      });
    });
  }

  // the futures pages' gear (Chris, Dec 18): the books step for a member, Join free for a guest
  document.addEventListener('click', function(e) {
    var g = e.target.closest && e.target.closest('[data-fu-books]');
    if (!g) return;
    if (sess()) open(2); else location.href = g.getAttribute('data-join');
  });
  window.RTYBPrefs = { get: get, save: save, open: open };
  function init() {
    data().then(function() {
      pull().then(function() { order(); cards(); hints(); oddsIndex(); futures(); maybeOpen(); });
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
