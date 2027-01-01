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

  // the chance to win for a gap this big, and the fair moneyline for a chance (power_ratings.chance / fair; Chris, Dec 31)
  function erf(x) {
    var t = 1 / (1 + 0.3275911 * Math.abs(x)), y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return x >= 0 ? y : -y;
  }
  function chance(d, m) { return d.ml ? 1 / (1 + Math.exp(-m / d.ml)) : 0.5 * (1 + erf(m / d.sd / Math.SQRT2)); }
  function fair(p) {
    p = Math.min(0.999, Math.max(0.001, p));
    var v = Math.round(p >= 0.5 ? 100 * p / (1 - p) : 100 * (1 - p) / p);
    return v === 100 ? 'Even' : (p > 0.5 ? '-' : '+') + v;
  }
  function px(v) { return v > 0 ? '+' + v : String(v); }

  var page = $('[data-pwr]');
  if (page) {
    var show = function (v) {
      all('[data-pwr-v]', page).forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-pwr-v') === v)); });
      all('[data-pwr-p]', page).forEach(function (p) { p.hidden = p.getAttribute('data-pwr-p') !== v; });
    };
    // college: the conference, the search and 25 rows, then 10 more, on both tables (Chris, Dec 31)
    var cols = all('[data-pwr-col]', page), cSel = $('[data-pwr-conf]', page), cQ = $('[data-pwr-q]', page);
    var first = function () { return window.matchMedia && matchMedia('(max-width: 640px)').matches ? 10 : 25; };
    var draw = function (tab) {
      var cf = cSel ? cSel.value : '', q = cQ ? cQ.value.trim().toLowerCase() : '', main = tab.closest('.pwr-main');
      var cap = cf && cf.slice(0, 2) !== 'g:' && !q ? 999 : tab._n || (tab._n = first()), hit = 0;
      all('tbody tr', tab).forEach(function (r) {
        var ok = (!cf || (r.getAttribute('data-cf') || '').indexOf('|' + cf + '|') > -1) && (!q || (r.getAttribute('data-tm') || '').indexOf(q) > -1);
        if (ok) hit++;
        r.hidden = !ok || hit > cap;
      });
      $('[data-pwr-ten]', main).hidden = hit <= cap; $('[data-pwr-none]', main).hidden = hit > 0;
    };
    var redraw = function () { cols.forEach(function (t) { t._n = first(); draw(t); }); };
    cols.forEach(function (t) { t.classList.add('pwr-open'); draw(t); });
    if (cSel) cSel.addEventListener('change', redraw);
    if (cQ) cQ.addEventListener('input', redraw);
    page.addEventListener('click', function (e) {
      var ten = e.target.closest('[data-pwr-ten]');
      if (ten) { var ct = $('.pwr-tab', ten.closest('.pwr-main')); ct._n += 10; draw(ct); return; }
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
      var gp = e.target.closest('[data-pwr-g]');
      if (gp) {   // the day's matchups: Spread | Total
        pane = gp.closest('.pwr-box');
        all('[data-pwr-g]', pane).forEach(function (x) { x.setAttribute('aria-pressed', String(x === gp)); });
        all('[data-g]', pane).forEach(function (x) { x.hidden = x.getAttribute('data-g') !== gp.getAttribute('data-pwr-g'); });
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
        if (tab.hasAttribute('data-pwr-col')) draw(tab);
      }
    });
    if (location.hash === '#totals') show('totals');
  }

  /* Series Price (scripts/series_price.py; Chris, Dec 31): H is the team with home court. */
  (function () {
    var box = $('[data-pwr-series]');
    if (!box) return;
    var D = JSON.parse($('script[data-pwr-sdata]', box).textContent), keys = Object.keys(D), ORDER = { 7: 'HHAAHAH', 5: 'HHAAH', 3: 'HAH' }, S = {};
    function pick(k, a, b) {
      var T = D[k].teams;
      S = { k: k, a: a, b: b, ra: T[a][1], rb: T[b][1], home: T[b][2] > T[a][2] ? 'b' : 'a', n: S.n || 7, wa: 0, wb: 0 };
    }
    function play(ph, pr, n, w0, l0) {   // every way it can end: {'4-2': chance}
      var need = (n + 1) / 2, st = {}, end = {};
      st[w0 + '-' + l0] = 1;
      ORDER[n].slice(w0 + l0).split('').forEach(function (g) {
        var p = g === 'H' ? ph : pr, nx = {};
        Object.keys(st).forEach(function (s) {
          var w = +s.split('-')[0], l = +s.split('-')[1];
          [[w + 1, l, p], [w, l + 1, 1 - p]].forEach(function (x) {
            var t = x[0] === need || x[1] === need ? end : nx, key = x[0] + '-' + x[1];
            t[key] = (t[key] || 0) + st[s] * x[2];
          });
        });
        st = nx;
      });
      return end;
    }
    function sel(side, cur) {
      var T = D[S.k].teams;
      return '<select data-s="' + side + '" aria-label="' + (side === 'a' ? 'First' : 'Second') + ' team">' + Object.keys(T).sort(function (x, y) { return T[x][0].localeCompare(T[y][0]); }).map(function (t) {
        return '<option value="' + t + '"' + (t === cur ? ' selected' : '') + '>' + esc(T[t][0]) + '</option>'; }).join('') + '</select>';
    }
    function step(f, name, v, sub, logo, d) {
      return '<div class="pwr-stp">' + (logo || '') + '<div class="pwr-sl">' + name + (sub ? '<small>' + sub + '</small>' : '') + '</div><div class="pwr-st"><button type="button" data-f="' + f + '" data-d="-' + d + '" aria-label="Down">-</button><b data-v="' + f + '">'
        + (d < 1 ? v.toFixed(1) : v) + '</b><button type="button" data-f="' + f + '" data-d="' + d + '" aria-label="Up">+</button></div></div>';
    }
    function seg(attr, items, cur) {
      return '<div class="seg-toggle">' + items.map(function (x) { return '<button type="button" class="seg-btn" ' + attr + '="' + x[0] + '" aria-pressed="' + (String(x[0]) === String(cur)) + '">' + x[1] + '</button>'; }).join('') + '</div>';
    }
    function out() {
      var d = D[S.k], T = d.teams, A = esc(T[S.a][0]), B = esc(T[S.b][0]), hA = S.home === 'a';
      var gap = r1((hA ? S.ra - S.rb : S.rb - S.ra)), H = hA ? A : B, V = hA ? B : A, ph = chance(d, r1(gap + d.home)), pr = chance(d, r1(gap - d.home));
      var w = hA ? S.wa : S.wb, l = hA ? S.wb : S.wa, end = play(ph, pr, S.n, w, l), need = (S.n + 1) / 2, win = 0;
      Object.keys(end).forEach(function (k) { if (+k.split('-')[0] === need) win += end[k]; });
      var fav = win >= 0.5 ? H : V, q = Math.max(win, 1 - win), dog = fav === H ? V : H;
      var lg = function (t) { return T[t][3]; };
      var bx = function (n, v, s) { return '<div class="lr-box"><span>' + n + '</span><b>' + v + '</b><span>' + s + '</span></div>'; };
      var len = {};
      Object.keys(end).forEach(function (k) { var g = +k.split('-')[0] + +k.split('-')[1]; len[g] = len[g] || [0, 0]; len[g][+k.split('-')[0] === need ? 0 : 1] += end[k]; });
      var one = function (p) { return p >= 0.5 ? H + ' ' + fair(p) : V + ' ' + fair(1 - p); };
      $('[data-sout]', box).innerHTML = '<div class="lr-vs">' + bx('Projected series price', lg(fav === A ? S.a : S.b) + fav + ' ' + fair(q), Math.round(100 * q) + '% to win the series') + bx('The other side', lg(dog === A ? S.a : S.b) + dog + ' ' + fair(1 - q), Math.round(100 * (1 - q)) + '% to win the series') + '</div>'
        + '<div class="st-card pwr-box"><h2>One game</h2><table class="pwr-mini"><tbody><tr><th scope="row">At the ' + H + '</th><td>' + one(ph) + '</td></tr><tr><th scope="row">At the ' + V + '</th><td>' + one(pr) + '</td></tr></tbody></table>'
        + '<p>Home ' + d.edge + ' is worth ' + d.home.toFixed(1) + ' points. ' + (w + l ? 'The series is ' + S.wa + '-' + S.wb + ', ' + A + ' first.' : 'The ' + H + ' have home ' + d.edge + '.') + '</p></div>'
        + '<div class="st-card pwr-box"><h2>How long will it go?</h2><table class="pwr-mini"><thead><tr><th scope="col">Ends in</th><th scope="col">' + H + '</th><th scope="col">' + V + '</th><th scope="col">Either</th></tr></thead><tbody>'
        + Object.keys(len).sort().map(function (g) { return '<tr><th scope="row">' + g + ' games</th><td>' + Math.round(100 * len[g][0]) + '%</td><td>' + Math.round(100 * len[g][1]) + '%</td><td>' + Math.round(100 * (len[g][0] + len[g][1])) + '%</td></tr>'; }).join('') + '</tbody></table></div>';
    }
    function draw() {
      var d = D[S.k], T = d.teams;
      box.innerHTML = '';
      box.insertAdjacentHTML('beforeend', '<div class="lr-pills">' + keys.map(function (k) { return '<button type="button" class="seg-btn" data-sk="' + k + '" aria-pressed="' + (k === S.k) + '">' + D[k].name + '</button>'; }).join('') + '</div>'
        + '<div class="pwr-lines"><div class="st-card pwr-box">' + step('ra', sel('a', S.a), S.ra, '', T[S.a][3], 0.5) + step('rb', sel('b', S.b), S.rb, '', T[S.b][3], 0.5)
        + '<div class="pwr-stp pwr-opt"><div class="pwr-sl"><b>Home ' + d.edge + '</b><small>The better record, unless you change it</small></div>' + seg('data-sh', [['a', esc(T[S.a][0])], ['b', esc(T[S.b][0])]], S.home) + '</div>'
        + '<div class="pwr-stp pwr-opt"><div class="pwr-sl"><b>Best of</b><small>' + d.round + '</small></div>' + seg('data-sn', [[3, '3'], [5, '5'], [7, '7']], S.n) + '</div>'
        + step('wa', '<b>' + esc(T[S.a][0]) + ' wins</b>', S.wa, 'So far in the series', '', 1) + step('wb', '<b>' + esc(T[S.b][0]) + ' wins</b>', S.wb, 'So far in the series', '', 1)
        + '<button type="button" class="seg-btn pwr-rst" data-sreset>Reset to our ratings</button></div><div data-sout data-res aria-live="polite"></div></div>');
      out();
    }
    function first(k) { S.n = 7; pick(k, D[k].open[0], D[k].open[1]); }
    box.addEventListener('click', function (e) {
      var b = e.target.closest('button');
      if (!b) return;
      if (b.hasAttribute('data-sk')) first(b.getAttribute('data-sk'));
      else if (b.hasAttribute('data-sh')) S.home = b.getAttribute('data-sh');
      else if (b.hasAttribute('data-sn')) { S.n = +b.getAttribute('data-sn'); S.wa = S.wb = 0; }
      else if (b.hasAttribute('data-sreset')) { var n = S.n; pick(S.k, S.a, S.b); S.n = n; }
      else if (b.hasAttribute('data-f')) {
        var f = b.getAttribute('data-f');
        S[f] = r1(S[f] + +b.getAttribute('data-d'));
        if (f === 'wa' || f === 'wb') S[f] = Math.max(0, Math.min((S.n - 1) / 2, S[f]));
        $('[data-v="' + f + '"]', box).textContent = f.charAt(0) === 'r' ? S[f].toFixed(1) : S[f];
        out();
        return;
      }
      draw();
    });
    box.addEventListener('change', function (e) {
      var s = e.target.closest('[data-s]');
      if (!s) return;
      var a = s.getAttribute('data-s') === 'a' ? s.value : S.a, b = s.getAttribute('data-s') === 'b' ? s.value : S.b;
      if (a === b) { if (s.getAttribute('data-s') === 'a') b = S.a; else a = S.b; }
      pick(S.k, a, b); draw();
    });
    function open() {   // #nhl, or #nba:sa:ny
      var p = location.hash.slice(1).split(':'), k = D[p[0]] ? p[0] : keys[0], T = D[k].teams;
      if (T[p[1]] && T[p[2]] && p[1] !== p[2]) { S.n = 7; pick(k, p[1], p[2]); } else first(k);
      draw();
    }
    window.addEventListener('hashchange', open);
    open();
  })();

  var tool = $('[data-pwr-line]');
  if (!tool) return;
  var D = JSON.parse($('script[data-pwr-data]', tool).textContent), keys = Object.keys(D), S = {};
  function find(k, a, h) { return D[k].games.filter(function (g) { return g[0] === a && g[1] === h; })[0]; }
  function start(k, a, h) {   // a game on the board opens on the numbers it was rated at
    var d = D[k], g = find(k, a, h);
    S = g ? { k: k, a: a, h: h, ra: g[4], rh: g[5], e: g[6] || d.home, ta: g[7], th: g[8], avg: g[9] }
      : { k: k, a: a, h: h, ra: d.teams[a][1], rh: d.teams[h][1], e: d.home, ta: d.teams[a][2], th: d.teams[h][2], avg: d.avg };
    S.at = S.at0 = g && !g[6] ? 'n' : 'h';   // who's at home: a, h or n (a neutral site)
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
    return '<div class="pwr-stp">' + (logo || '') + '<div class="pwr-sl">' + name + (sub ? '<small>' + sub + '</small>' : '') + '</div>'
      + '<div class="pwr-st"><button type="button" data-m="' + k + '" data-d="-0.5" aria-label="Down half a point">-</button><b data-val="' + k + '">' + v.toFixed(1) + '</b>'
      + '<button type="button" data-m="' + k + '" data-d="0.5" aria-label="Up half a point">+</button></div></div>';
  }
  function sel(side, cur) { return '<select data-side="' + side + '" aria-label="' + (side === 'a' ? 'First' : 'Second') + ' team">' + opts(cur) + '</select>'; }
  function out() {
    var d = D[S.k], T = d.teams, the = /^ncaa/.test(S.k) ? '' : 'the ', edge = S.at === 'n' ? 0 : S.at === 'h' ? S.e : -S.e;
    var m = r1(S.rh - S.ra + edge), x = half(Math.abs(m)), F = m >= 0 ? S.h : S.a, O = F === S.h ? S.a : S.h, k = F === S.h ? 1 : -1;
    var n = function (t) { return esc(T[t][0]); }, lg = function (t) { return T[t][3]; }, fav = lg(F) + n(F);
    var tot = half(r1(S.avg + S.ta + S.th)), g = S.at === S.at0 ? find(S.k, S.a, S.h) : null, bs = '', bt = '', bm = '', pl = '';
    if (g) {
      bs = 'The books: ' + (g[2] === 0 ? 'pick&rsquo;em' : n(g[2] < 0 ? S.h : S.a) + ' -' + Math.abs(g[2]));
      bt = g[3] != null ? 'The books: ' + g[3] : '';
      if (g[10] != null) bm = 'The books: ' + (g[11] <= g[10] ? n(S.h) + ' ' + px(g[11]) : n(S.a) + ' ' + px(g[10]));
    }
    var q = chance(d, Math.abs(m));
    if (d.ml) pl = 1 / (1 + Math.exp(-(d.puck[0] + d.puck[1] * Math.log(q / (1 - q)))));
    var box = function (h, v, sub) { return '<div class="lr-box"><span>' + h + '</span><b>' + v + '</b><span>' + sub + '</span></div>'; };
    var tr = function (h, v, big) { return '<tr' + (big ? ' class="pwr-res"' : '') + '><th scope="row">' + h + '</th><td>' + v + '</td></tr>'; };
    var money = box('Projected moneyline', fav + ' ' + fair(q), bm);
    $('[data-res]', tool).innerHTML = '<div class="lr-vs pwr-three">' + (d.ml ? money + box('Projected ' + d.w.line, fav + ' -1.5 (' + fair(pl) + ')', 'Wins by 2 or more ' + Math.round(100 * pl) + '%')
      : box('Projected spread', x ? fav + ' -' + x : 'Pick&rsquo;em', bs) + money) + box('Projected total', tot, bt) + '</div>'
      + '<div class="st-card pwr-box"><h2>How we got there</h2><table class="pwr-mini"><tbody>'
      + tr(n(F) + ' rating minus ' + n(O), sg(k * (S.rh - S.ra)))
      + tr(S.at === 'n' ? 'Neutral ' + d.court + ', no home edge' : 'Home ' + d.edge + ' edge for ' + the + n(S.at === 'h' ? S.h : S.a), sg(k * edge))
      + tr(d.ml ? 'Total gap' : m ? n(F) + ' by' : 'Even', Math.abs(m).toFixed(1), 1)
      + tr(n(F) + ' chance to win', (100 * q).toFixed(1) + '%') + tr('Projected moneyline', fair(q), 1)
      + tr('Average game', S.avg.toFixed(1)) + tr(n(S.a), sg(S.ta)) + tr(n(S.h), sg(S.th)) + tr('Total', r1(S.avg + S.ta + S.th).toFixed(1), 1) + '</tbody></table>'
      + '<p>' + (d.ml ? 'We don&rsquo;t rate the ' + d.w.who + '. If a weaker one is starting, take some points off that team.' : 'We round the spread and the total to the nearest half point.') + ' The projected moneyline has no cut in it, so the books&rsquo; favorite usually costs a little more.</p></div>';
  }
  function draw() {
    var d = D[S.k], T = d.teams, at = function (v, t) { return '<button type="button" class="seg-btn" data-at="' + v + '" aria-pressed="' + (S.at === v) + '">' + t + '</button>'; };
    tool.innerHTML = '<div class="lr-pills">' + keys.map(function (k) { return '<button type="button" class="seg-btn" data-k="' + k + '" aria-pressed="' + (k === S.k) + '">' + D[k].name + '</button>'; }).join('') + '</div>'
      + '<div class="pwr-lines"><div class="st-card pwr-box">'
      + (d.games.length ? '<label class="lr-f">Start with a real game<select data-game><option value="">Choose a game</option>' + d.games.map(function (g, i) {
        return '<option value="' + i + '"' + (g[0] === S.a && g[1] === S.h ? ' selected' : '') + '>' + esc(T[g[0]][0]) + (g[6] ? ' at ' : ' vs ') + esc(T[g[1]][0]) + '</option>'; }).join('') + '</select><small>Or pick any two teams below.</small></label>' : '')
      + row('ra', sel('a', S.a), S.ra, '', T[S.a][3]) + row('rh', sel('h', S.h), S.rh, '', T[S.h][3])
      + '<div class="pwr-stp pwr-opt"><div class="pwr-sl"><b>Who&rsquo;s at home?</b></div><div class="seg-toggle" role="group" aria-label="Who is at home">' + at('a', esc(T[S.a][0])) + at('h', esc(T[S.h][0])) + at('n', 'Neutral') + '</div></div>'
      + (S.at === 'n' ? '' : row('e', '<b>Home ' + d.edge + ' edge</b>', S.e, 'Points for the home team', ''))
      + '<button type="button" class="seg-btn pwr-rst" data-reset>Reset to our ratings</button></div><div data-res aria-live="polite"></div></div>';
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
    } else if (e.target.closest('[data-at]')) { S.at = e.target.closest('[data-at]').getAttribute('data-at'); draw(); }
    else if (k) { first(k.getAttribute('data-k')); draw(); }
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
