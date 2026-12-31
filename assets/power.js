/* Power Ratings (Chris, Dec 29; scripts/power_ratings.py -> assets/power.js): the Spread | Totals switch, Show all,
   the totals table's order, and Make Your Own Line. */
(function () {
  'use strict';
  function $(s, r) { return (r || document).querySelector(s); }
  function all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function r1(v) { return Math.round(v * 10) / 10; }
  function half(v) { return Math.round(v * 2) / 2; }
  function sg(v) { v = r1(v); return v > 0 ? '+' + v.toFixed(1) : v < 0 ? v.toFixed(1) : '0.0'; }

  var page = $('[data-pwr]');
  if (page) {
    var show = function (v) {
      all('[data-pwr-v]', page).forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-pwr-v') === v)); });
      all('[data-pwr-p]', page).forEach(function (p) { p.hidden = p.getAttribute('data-pwr-p') !== v; });
    };
    page.addEventListener('click', function (e) {
      var b = e.target.closest('[data-pwr-v]'), m = e.target.closest('[data-pwr-all]'), w = e.target.closest('[data-pwr-rows]'), u = e.target.closest('[data-pwr-ud]'), f = e.target.closest('[data-pwr-f]'), pane, tab, rows;
      if (b) {
        show(b.getAttribute('data-pwr-v'));
        try { history.replaceState(null, '', b.getAttribute('data-pwr-v') === 'totals' ? '#totals' : location.pathname + location.search); } catch (x) { /* the view still switches */ }
      }
      if (m) {
        tab = $('.pwr-tab', m.closest('.pwr-main')); tab.classList.add('pwr-open');
        all('tr[hidden]', tab).forEach(function (r) { r.hidden = false; }); m.remove();
      }
      if (w) {   // every game, or every mover of the pill that's on
        pane = w.closest('.pwr-box'); pane.classList.add('pwr-open');
        all('tbody tr[hidden]', pane).forEach(function (r) { r.hidden = false; }); w.remove();
      }
      if (u) {   // Biggest movers: Up | Down
        pane = u.closest('.pwr-box');
        all('[data-pwr-ud]', pane).forEach(function (x) { x.setAttribute('aria-pressed', String(x === u)); });
        all('[data-pwr-m]', pane).forEach(function (b) { b.hidden = b.getAttribute('data-pwr-m') !== u.getAttribute('data-pwr-ud'); });
      }
      if (f && f.getAttribute('aria-pressed') !== 'true') {   // totals: most points added, or most taken off
        pane = f.closest('.pwr-main'); tab = $('.pwr-tab', pane); rows = all('tbody tr', tab).reverse();
        var btn = $('[data-pwr-all]', pane), top = btn ? +btn.getAttribute('data-top') : rows.length;
        all('[data-pwr-f]', pane).forEach(function (x) { x.setAttribute('aria-pressed', String(x === f)); });
        rows.forEach(function (r, i) {
          r.parentNode.appendChild(r); $('.pwr-n', r).textContent = i + 1; r.hidden = !tab.classList.contains('pwr-open') && i >= top;
        });
      }
    });
    if (location.hash === '#totals') show('totals');
  }

  var tool = $('[data-pwr-line]');
  if (!tool) return;
  var D = JSON.parse($('script[data-pwr-data]', tool).textContent), keys = Object.keys(D), S = {};
  function find(k, a, h) { return D[k].games.filter(function (g) { return g[0] === a && g[1] === h; })[0]; }
  function start(k, a, h) {   // a game on the board opens on the numbers it was rated at
    var d = D[k], g = find(k, a, h);
    S = g ? { k: k, a: a, h: h, ra: g[4], rh: g[5], e: g[6], ta: g[7], th: g[8], avg: g[9] }
      : { k: k, a: a, h: h, ra: d.teams[a][1], rh: d.teams[h][1], e: d.home, ta: d.teams[a][2], th: d.teams[h][2], avg: d.avg };
    S.oa = S.ra; S.oh = S.rh;
  }
  function first(k) {
    var g = D[k].games[0], t = Object.keys(D[k].teams);
    if (g) start(k, g[0], g[1]); else start(k, t[0], t[1]);
  }
  function opts(cur) {
    var T = D[S.k].teams;
    return Object.keys(T).sort(function (x, y) { return T[x][0].localeCompare(T[y][0]); }).map(function (t) {
      return '<option value="' + t + '"' + (t === cur ? ' selected' : '') + '>' + esc(T[t][0]) + '</option>';
    }).join('');
  }
  function row(k, name, v, sub, logo) {
    return '<div class="pwr-stp">' + (logo || '') + '<div class="pwr-sl">' + name + '<small>' + sub + '</small></div>'
      + '<div class="pwr-st"><button type="button" data-m="' + k + '" data-d="-0.5" aria-label="Down half a point">-</button><b data-val="' + k + '">' + v.toFixed(1) + '</b>'
      + '<button type="button" data-m="' + k + '" data-d="0.5" aria-label="Up half a point">+</button></div></div>';
  }
  function sel(side, cur) { return '<select data-side="' + side + '" aria-label="' + (side === 'a' ? 'Away' : 'Home') + ' team">' + opts(cur) + '</select>'; }
  function out() {
    var d = D[S.k], T = d.teams, A = T[S.a][0], H = T[S.h][0], m = r1(S.rh - S.ra + S.e), x = half(Math.abs(m)), fav = m >= 0 ? H : A;
    var tot = half(r1(S.avg + S.ta + S.th)), g = find(S.k, S.a, S.h);
    var bs = '', bt = '';
    if (g) {
      bs = 'The books: ' + (g[2] === 0 ? 'pick&rsquo;em' : esc(g[2] < 0 ? H : A) + ' -' + Math.abs(g[2]));
      bt = g[3] != null ? 'The books: ' + g[3] : '';
    }
    $('[data-res]', tool).innerHTML = '<div class="lr-vs"><div class="lr-box"><span>Your spread</span><b>' + (x ? esc(fav) + ' -' + x : 'Pick&rsquo;em') + '</b><span>' + bs + '</span></div>'
      + '<div class="lr-box"><span>The total</span><b>' + tot + '</b><span>' + bt + '</span></div></div>'
      + '<div class="st-card pwr-box"><h2>How we got there</h2><table class="pwr-mini"><tbody>'
      + '<tr><th scope="row">' + esc(H) + ' minus ' + esc(A) + '</th><td>' + sg(S.rh - S.ra) + '</td></tr>'
      + '<tr><th scope="row">Home ' + d.court + ' edge for the ' + esc(H) + '</th><td>' + sg(S.e) + '</td></tr>'
      + '<tr class="pwr-res"><th scope="row">' + (m ? esc(fav) + ' by' : 'Even') + '</th><td>' + Math.abs(m).toFixed(1) + '</td></tr>'
      + '<tr><th scope="row">Average game</th><td>' + S.avg.toFixed(1) + '</td></tr>'
      + '<tr><th scope="row">' + esc(A) + '</th><td>' + sg(S.ta) + '</td></tr><tr><th scope="row">' + esc(H) + '</th><td>' + sg(S.th) + '</td></tr>'
      + '<tr class="pwr-res"><th scope="row">Total</th><td>' + r1(S.avg + S.ta + S.th).toFixed(1) + '</td></tr></tbody></table>'
      + '<p>We round to the nearest half point.</p></div>';
  }
  function draw() {
    var d = D[S.k], T = d.teams;
    tool.innerHTML = '<div class="lr-pills">' + keys.map(function (k) { return '<button type="button" class="seg-btn" data-k="' + k + '" aria-pressed="' + (k === S.k) + '">' + D[k].name + '</button>'; }).join('') + '</div>'
      + '<div class="pwr-lines"><div class="st-card pwr-box">'
      + (d.games.length ? '<label class="lr-f">A game on the board<select data-game><option value="">Pick your own teams</option>' + d.games.map(function (g, i) {
        return '<option value="' + i + '"' + (g[0] === S.a && g[1] === S.h ? ' selected' : '') + '>' + esc(T[g[0]][0]) + ' at ' + esc(T[g[1]][0]) + '</option>'; }).join('') + '</select></label>' : '')
      + row('ra', sel('a', S.a), S.ra, 'Away. We have them at ' + S.oa.toFixed(1), T[S.a][3])
      + row('rh', sel('h', S.h), S.rh, 'Home. We have them at ' + S.oh.toFixed(1), T[S.h][3])
      + row('e', '<b>Home ' + d.court + ' edge</b>', S.e, 'Set it to 0 for a neutral ' + d.court)
      + '<button type="button" class="seg-btn pwr-rst" data-reset>Back to our ratings</button></div><div data-res aria-live="polite"></div></div>';
    out();
  }
  tool.addEventListener('click', function (e) {
    var b = e.target.closest('[data-m]'), k = e.target.closest('[data-k]');
    if (b) {
      var f = b.getAttribute('data-m');
      S[f] = r1(S[f] + (+b.getAttribute('data-d')));
      if (f === 'e') S.e = Math.max(0, S.e);
      $('[data-val="' + f + '"]', tool).textContent = S[f].toFixed(1);
      out();
    } else if (k) { first(k.getAttribute('data-k')); draw(); }
    else if (e.target.closest('[data-reset]')) { start(S.k, S.a, S.h); draw(); }
  });
  tool.addEventListener('change', function (e) {
    var g = e.target.closest('[data-game]'), s = e.target.closest('[data-side]');
    if (g && g.value !== '') { var x = D[S.k].games[+g.value]; start(S.k, x[0], x[1]); draw(); }
    if (s) {
      var a = s.getAttribute('data-side') === 'a' ? s.value : S.a, h = s.getAttribute('data-side') === 'h' ? s.value : S.h;
      if (a === h) { if (s.getAttribute('data-side') === 'a') h = S.a; else a = S.h; }   // the same team twice: swap them
      start(S.k, a, h); draw();
    }
  });
  function open() {   // #nba, or #nba:hou:lal from a game on the ratings page
    var p = location.hash.slice(1).split(':'), k = D[p[0]] ? p[0] : keys[0], T = D[k].teams;
    if (T[p[1]] && T[p[2]] && p[1] !== p[2]) start(k, p[1], p[2]); else first(k);
    draw();
  }
  window.addEventListener('hashchange', open);
  open();
})();
