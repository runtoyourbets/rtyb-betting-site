/* Power Ratings (Chris, Dec 29; scripts/power_ratings.py -> assets/power.js): the Power | Totals switch, Show all,
   Build a total, and Make Your Own Line. */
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
      var b = e.target.closest('[data-pwr-v]'), m = e.target.closest('[data-pwr-all]');
      if (b) {
        show(b.getAttribute('data-pwr-v'));
        try { history.replaceState(null, '', b.getAttribute('data-pwr-v') === 'totals' ? '#totals' : location.pathname + location.search); } catch (x) { /* the view still switches */ }
      }
      if (m) { all('.pwr-tab tr[hidden]', page).forEach(function (r) { r.hidden = false; }); $('.pwr-tab', page).classList.add('pwr-open'); m.remove(); }
    });
    if (location.hash === '#totals') show('totals');
    var box = $('[data-pwr-build]', page);
    if (box) {
      var T = JSON.parse($('script', box).textContent), avg = +box.getAttribute('data-avg');
      box.addEventListener('change', function () {
        var sum = avg;
        all('select', box).forEach(function (s, i) {
          var v = T[s.value][1], o = $('[data-v="' + i + '"]', box);
          sum += v; o.textContent = sg(v); o.className = v > 0 ? 'pwr-ov' : 'pwr-un';
        });
        $('[data-out]', box).textContent = half(sum);
      });
    }
  }

  var tool = $('[data-pwr-line]');
  if (!tool) return;
  var D = JSON.parse($('script[data-pwr-data]', tool).textContent), keys = Object.keys(D), S = {};
  function start(k, a, h, n) {
    var d = D[k];
    S = { k: k, a: a, h: h, ra: d.teams[a][1], rh: d.teams[h][1], e: n ? 0 : d.home, ta: d.teams[a][2], th: d.teams[h][2] };
  }
  function first(k) {
    var g = D[k].games[0], t = Object.keys(D[k].teams);
    if (g) start(k, g[0], g[1], g[4]); else start(k, t[0], t[1], false);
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
    var tot = half(d.avg + S.ta + S.th), g = d.games.filter(function (g) { return g[0] === S.a && g[1] === S.h; })[0];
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
      + '<tr><th scope="row">Average game</th><td>' + d.avg.toFixed(1) + '</td></tr>'
      + '<tr><th scope="row">' + esc(A) + '</th><td>' + sg(S.ta) + '</td></tr><tr><th scope="row">' + esc(H) + '</th><td>' + sg(S.th) + '</td></tr>'
      + '<tr class="pwr-res"><th scope="row">Total</th><td>' + r1(d.avg + S.ta + S.th).toFixed(1) + '</td></tr></tbody></table>'
      + '<p>We round to the nearest half point.</p></div>';
  }
  function draw() {
    var d = D[S.k], T = d.teams;
    tool.innerHTML = '<div class="lr-pills">' + keys.map(function (k) { return '<button type="button" class="seg-btn" data-k="' + k + '" aria-pressed="' + (k === S.k) + '">' + D[k].name + '</button>'; }).join('') + '</div>'
      + '<div class="pwr-lines"><div class="st-card pwr-box">'
      + (d.games.length ? '<label class="lr-f">A game on the board<select data-game><option value="">Pick your own teams</option>' + d.games.map(function (g, i) {
        return '<option value="' + i + '"' + (g[0] === S.a && g[1] === S.h ? ' selected' : '') + '>' + esc(T[g[0]][0]) + ' at ' + esc(T[g[1]][0]) + '</option>'; }).join('') + '</select></label>' : '')
      + row('ra', sel('a', S.a), S.ra, 'Away. We have them at ' + T[S.a][1].toFixed(1), T[S.a][3])
      + row('rh', sel('h', S.h), S.rh, 'Home. We have them at ' + T[S.h][1].toFixed(1), T[S.h][3])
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
    else if (e.target.closest('[data-reset]')) { start(S.k, S.a, S.h, false); draw(); }
  });
  tool.addEventListener('change', function (e) {
    var g = e.target.closest('[data-game]'), s = e.target.closest('[data-side]');
    if (g && g.value !== '') { var x = D[S.k].games[+g.value]; start(S.k, x[0], x[1], x[4]); draw(); }
    if (s) {
      var a = s.getAttribute('data-side') === 'a' ? s.value : S.a, h = s.getAttribute('data-side') === 'h' ? s.value : S.h;
      if (a === h) { if (s.getAttribute('data-side') === 'a') h = S.a; else a = S.h; }   // the same team twice: swap them
      start(S.k, a, h, false); draw();
    }
  });
  first(D[location.hash.slice(1)] ? location.hash.slice(1) : keys[0]);
  draw();
})();
