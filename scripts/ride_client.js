/* Let It Ride, the Bet Size Simulator and Sudden Death (Chris, Dec 28; scripts/ride_tools.py writes the pages and data).
   Copied to assets/ride.js by the build. Payouts are profit per $1: 0.91 won at -110, -1 lost, 0 a push. */
(function() {
  var apps = document.querySelectorAll('[data-lr-app]');
  if (!apps.length) return;
  function esc(s) { return String(s).replace(/[&<>"]/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function usd(n) {
    var a = Math.abs(n), s = n < 0 ? '-$' : '$';
    if (a >= 1e15) return s + '999+ trillion';
    if (a >= 1e12) return s + (a / 1e12).toFixed(1) + ' trillion';
    if (a >= 1e9) return s + (a / 1e9).toFixed(1) + ' billion';
    return s + Math.round(a).toLocaleString('en-US');
  }
  function sgn(n) { n = Math.round(n); return (n > 0 ? '+' : '') + usd(n); }
  function pay(a) { return a > 0 ? a / 100 : 100 / -a; }
  function am(w) { var v = w >= 1 ? Math.round(w * 100) : Math.round(100 / w); return (w >= 1 ? '+' : '-') + v.toLocaleString('en-US'); }
  function oneIn(p) { var n = 1 / p; return n < 1.05 ? 'Almost every time' : n > 1e12 ? 'Basically never' : '1 in ' + (n < 10 ? n.toFixed(1).replace('.0', '') : Math.round(n).toLocaleString('en-US')); }
  function guest() { return document.documentElement.getAttribute('data-access') === 'guest'; }
  function track(tool, what) { if (window.gtag) window.gtag('event', 'betting_tool', { tool: tool, view: what }); }

  apps.forEach(function(app) {
    var kind = app.getAttribute('data-lr-app'), box = app.closest('[data-lr-root]'), root = box.getAttribute('data-lr-root');
    function q(s) { return app.querySelector(s); }
    function val(n, d) { var e = q('[data-f="' + n + '"]'); if (!e) return d; var v = parseFloat(String(e.value).replace(/[^0-9.]/g, '')); return isFinite(v) ? v : d; }
    function price(n) { var b = q('[data-sg="' + n + '"]'), v = Math.max(100, val(n, 110)); return b.textContent === '-' ? -v : v; }
    function field(n, label, v, note) { return '<label class="lr-f">' + label + '<input type="text" inputmode="decimal" data-f="' + n + '" value="' + esc(v) + '" autocomplete="off">' + (note ? '<small>' + note + '</small>' : '') + '</label>'; }
    function pbox(n, a) { return '<span class="lr-pr"><button type="button" data-sg="' + n + '" aria-label="Switch between minus and plus">' + (a < 0 ? '-' : '+') + '</button><input type="text" inputmode="numeric" data-f="' + n + '" value="' + Math.abs(a) + '" autocomplete="off"></span>'; }
    function pfield(n, label, a) { return '<label class="lr-f">' + label + pbox(n, a) + '</label>'; }
    function range(n, label, lo, hi, step, v) { return '<label class="lr-f"><span class="lr-rl">' + label + '<b data-o="' + n + '"></b></span><input type="range" data-f="' + n + '" min="' + lo + '" max="' + hi + '" step="' + step + '" value="' + v + '"></label>'; }
    function out(n, t) { var e = q('[data-o="' + n + '"]'); if (e) e.textContent = t; }
    function sel(n, label, list, cur) { return '<label class="lr-f">' + label + '<select data-f="' + n + '">' + list.map(function(o) { return '<option value="' + esc(o[0]) + '"' + (String(o[0]) === String(cur) ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select></label>'; }
    function pills(attr, list, cur) { return '<div class="lr-pills" role="group">' + list.map(function(o) { return '<button type="button" class="seg-btn" data-' + attr + '="' + o[0] + '"' + (o[2] ? ' ' + o[2] : '') + ' aria-pressed="' + (String(o[0]) === String(cur)) + '">' + esc(o[1]) + '</button>'; }).join('') + '</div>'; }
    function press(attr, v) { app.querySelectorAll('[data-' + attr + ']').forEach(function(b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-' + attr) === String(v))); }); }
    function signs(fn) { app.addEventListener('click', function(e) { var b = e.target.closest('[data-sg]'); if (b) { e.preventDefault(); b.textContent = b.textContent === '-' ? '+' : '-'; fn(); } }); }
    function el(k) { return q('[data-el="' + k + '"]'); }

    /* ------------------------------------------------ a sport's file */
    var files = {};
    function load(slug, fn) {
      if (files[slug]) return fn(files[slug]);
      fetch(root + 'assets/ride/' + slug + '.json').then(function(r) { if (!r.ok) throw 0; return r.json(); }).then(function(d) { files[slug] = d; fn(d); })
        .catch(function() { var o = el('out'); if (o) o.innerHTML = '<p class="lr-lead">These games couldn\'t load. Refresh the page to try again.</p>'; });
    }
    function sportsList() { var s = box.querySelector('[data-lr-sports]'); return s ? JSON.parse(s.textContent) : []; }
    function teamList(d) { return Object.keys(d.teams).map(function(t) { return [t, d.teams[t][0]]; }).sort(function(a, b) { return a[1].localeCompare(b[1]); }); }
    function runsOf(rows, i) {
      var res = [], r = [], c = 2 + 2 * i;
      function end(z) { if (r.length) res.push({ g: r, end: z }); r = []; }
      rows.forEach(function(z) { var v = z[c]; if (v === null) end('gap'); else if (v > 0) r.push(z); else if (v < 0) end(z); });
      if (r.length) res.push({ g: r, end: null });
      return res;
    }
    function grow(g, i, n) { var a = 1; g.slice(0, n === undefined ? g.length : n).forEach(function(z) { a *= 1 + z[2 + 2 * i] / 1000; }); return a; }
    /* a book that stops at lim a bet: what doesn't fit stays in your pocket */
    function capped(start, ws, lim) {
      var m = start, hit = 0;
      ws.forEach(function(w, i) { var b = lim ? Math.min(m, lim) : m; if (lim && m > lim && !hit) hit = i + 1; m += b * w; });
      return { m: m, hit: hit };
    }

    if (kind === 'ride') rideApp();
    else if (kind === 'sim') simApp();
    else if (kind === 'next') nextApp();
    else suddenApp();

    /* ================================================= Let It Ride */
    function rideApp() {
      var SP = sportsList(), S = { mode: 'win', sp: SP.length ? SP[0][0] : '', rsp: SP.length ? SP[0][0] : '', team: null, bet: 0, cash: 0, kind: '' };
      app.innerHTML = pills('mode', [['win', 'Count wins'], ['goal', 'Hit a goal']].concat(SP.length ? [['real', 'Real streak', 'data-lr-real']] : []), 'win') +
        '<div class="lr-two"><div class="st-card lr-in" data-el="in"></div><div class="st-card lr-out" data-el="out" aria-live="polite"></div></div>' +
        (SP.length ? '<section class="lr-sec"><h2 data-el="rh"></h2><p class="lr-p">What $100 became, rolled over every game at the posted price. Tap one to play it back.</p>' +
          pills('rsp', SP, S.rsp) + '<div data-el="rk"></div><div class="lr-rolls" data-el="rolls"></div></section>' : '');
      function limits(start, ws, max, top) {   /* the gold box: what the house would let you win */
        var lim = max || 500, h = capped(start, ws, lim);
        if (!h.hit) return max ? '<div class="lr-house"><span>With your max wager</span><p>You never reach ' + usd(lim) + ' on this one.</p></div>' : '';
        return '<div class="lr-house"><span>' + (max ? 'With your ' + usd(lim) + ' max wager' : 'If the house stops you at ' + usd(lim) + ' a bet') + '</span><b>' + usd(h.m) + '</b><p>You hit the limit at bet ' + h.hit +
          '. After that it\'s ' + usd(lim) + ' a game and the rest stays in your pocket.</p>' + (max ? '' : '<small>' + top + '</small>') + '</div>';
      }
      var MAXNOTE = '0 means no limit. Your real max is probably closer to $500 on quarters and periods.';
      function inputs() {
        if (S.mode === 'real') return realInputs();
        el('in').innerHTML = field('s', 'Start with ($)', 100) + (S.mode === 'goal' ? field('g', 'I want ($)', '10,000') : '') + pfield('p', 'Price on each bet', -110) +
          (S.mode === 'win' ? range('n', 'Wins in a row', 1, 20, 1, 6) : '') + range('k', 'Pocket after each win', 0, 50, 5, 0) + field('m', 'Max wager ($)', 0, MAXNOTE);
        calc();
      }
      function calc() {
        var st = val('s', 100), p = price('p'), w = pay(p), k = val('k', 0) / 100, max = val('m', 0), goal = S.mode === 'goal' ? val('g', 10000) : 0;
        out('k', k ? Math.round(k * 100) + '% of the profit' : 'Nothing, ride it all');
        var fair = (1 / (1 + w)) / 1.0476, n = val('n', 6), ride = st, pocket = 0, rows = [], i = 0;
        function step() { var b = max ? Math.min(ride, max) : ride, pr = b * w, t = pr * k; ride += pr - t; pocket += t; i++; rows.push([i, b, ride + pocket]); }
        if (S.mode === 'win') { out('n', n); while (i < n) step(); } else { while (ride + pocket < goal && i < 2000 && st > 0) step(); n = i; }
        var tot = ride + pocket, ws = [];
        for (var j = 0; j < n; j++) ws.push(w);
        var head = S.mode === 'goal' ? (n ? '<p class="lr-lead">To turn ' + usd(st) + ' into ' + usd(goal) + ' at ' + am(w) + ' you need</p><div class="lr-big">' + n.toLocaleString('en-US') + ' straight win' + (n === 1 ? '' : 's') + '</div>' : '<p class="lr-lead">You\'re already there.</p>')
          : '<p class="lr-lead">' + usd(st) + ' on ' + n + ' straight win' + (n === 1 ? '' : 's') + ' becomes</p><div class="lr-big">' + usd(tot) + '</div>';
        if (!n) { el('out').innerHTML = head; return; }
        el('out').innerHTML = head + '<div class="lr-facts"><div><span>Odds you hit it</span><b>' + oneIn(Math.pow(fair, n)) + '</b></div><div><span>' + (S.mode === 'goal' ? 'You end with' : 'Your profit') + '</span><b>' +
          usd(S.mode === 'goal' ? tot : tot - st) + '</b></div><div><span>' + (k ? 'In your pocket' : 'Biggest bet') + '</span><b>' + usd(k ? pocket : rows[rows.length - 1][1]) + '</b></div></div>' +
          (k ? '' : limits(st, ws, max, 'Limits are different everywhere and always changing. Type yours in Max wager.')) +
          '<ol class="lr-lad">' + rows.slice(0, 60).map(function(r) { return '<li><i>' + r[0] + '</i><span>Bet ' + usd(r[1]) + '</span><b>' + usd(r[2]) + '</b></li>'; }).join('') + '</ol>' +
          '<p class="lr-note">The odds assume a fair bet at that price with the book\'s cut taken out: about ' + Math.round(fair * 100) + '% to win each one.' + (k ? ' A loss ends the ride, but the pocket money stays yours.' : ' Lose any one and the ride is over.') + '</p>';
      }
      function realInputs() {
        load(S.sp, function(d) {
          if (!S.team || !d.teams[S.team]) { var top = topOf(d, '')[0]; S.team = top ? top.t : Object.keys(d.teams)[0]; S.bet = top ? top.i : 0; S.cash = 0; }
          var who = guest() ? '<p class="lr-lead">' + esc(d.teams[S.team][0]) + ', ' + esc(d.bets[S.bet][0]) + '</p><button type="button" class="btn-primary lr-join" data-lr-real>Pick any team, free account</button>'
            : sel('sp', 'Sport', SP, S.sp) + sel('t', 'Team', teamList(d), S.team) + sel('b', 'Bet', d.bets.map(function(b, i) { return [i, b[0]]; }), S.bet);
          el('in').innerHTML = who + field('s', 'Start with ($)', 100) + range('c', 'Cash out after', 1, 2, 1, 1) + field('m', 'Max wager ($)', 0, '0 means no limit. The gold box shows what a book would really let you do.');
          real();
        });
      }
      function real() {
        var d = files[S.sp], i = S.bet, b = runsOf(d.teams[S.team][1], i).sort(function(x, y) { return grow(y.g, i) - grow(x.g, i); })[0], st = val('s', 100), c = q('[data-f="c"]');
        if (!b) { el('out').innerHTML = '<p class="lr-lead">No wins on this bet ' + d.when + '.</p>'; c.max = 1; out('c', '-'); return; }
        var N = b.g.length, died = Array.isArray(b.end), mx = N + (died ? 1 : 0);
        if (!S.cash || S.cash > mx) S.cash = N;
        c.max = mx; c.value = S.cash;
        var n = S.cash, bust = n > N, full = st * grow(b.g, i), a = st, posted = d.bets[i][2], max = val('m', 0), lim = max || posted || 1000;
        out('c', bust ? 'One more...' : 'Game ' + n + ' of ' + N);
        var rows = b.g.map(function(z, x) { var w = z[2 + 2 * i] / 1000; a *= 1 + w; return '<li class="' + (x + 1 > n ? 'off' : '') + (x + 1 === n ? ' cash' : '') + '"><i>' + (x + 1) + '</i><span>' + z[0] + ' ' + esc(z[1]) + ' <em>' + am(w) + '</em></span><b>' + usd(a) + '</b></li>'; }).join('') +
          (died ? '<li class="dead' + (bust ? ' cash' : ' off') + '"><i>' + (N + 1) + '</i><span>' + b.end[0] + ' ' + esc(b.end[1]) + '</span><b>Lost it all</b></li>' : '');
        var ws = b.g.slice(0, Math.min(n, N)).map(function(z) { return z[2 + 2 * i] / 1000; }); if (bust) ws.push(-1);
        var h = capped(st, ws, lim);
        el('out').innerHTML = '<p class="lr-lead">' + esc(d.teams[S.team][0]) + ', ' + esc(d.bets[i][0]) + ': ' + N + ' straight' + (b.end === null ? ' and <b class="lr-up">still going</b>' : '') + '</p><div class="lr-big' + (bust ? ' lr-zero' : '') + '">' + usd(bust ? 0 : st * grow(b.g, i, n)) + '</div>' +
          '<p class="lr-p">' + (bust ? 'One game too many. ' + usd(full) + ' the night before, nothing after.' : n < N ? 'You cashed out early. Riding all ' + N + ' was worth ' + usd(full) + '.' : died ? 'The top. The next game, ' + b.end[0] + ' ' + esc(b.end[1]) + ', lost.' : b.end === null ? 'Would you let it ride one more?' : 'The run stops there because the next game had no saved price.') + '</p>' +
          '<div class="lr-house"><span>What the house would let you win</span><b>' + usd(h.m) + '</b><p>' + (h.hit ? 'You hit the ' + usd(lim) + ' limit at game ' + h.hit + '. After that you\'re betting ' + usd(lim) + ' a game and banking the rest' + (bust ? ', so the loss only costs you one bet' : '') + '.' : 'You never reach the ' + usd(lim) + ' limit on this one.') + '</p><small>' +
          (max ? 'Your max wager.' : usd(lim) + ' is our estimate for this bet. Limits are different everywhere and always changing.') + '</small></div><ol class="lr-lad">' + rows + '</ol>';
      }
      function topOf(d, kind) {
        var L = [];
        Object.keys(d.teams).forEach(function(t) {
          d.bets.forEach(function(b, i) {
            if (kind && (b[1] === 'rfi' ? 'tot' : b[1]) !== kind) return;
            var r = runsOf(d.teams[t][1], i).filter(function(x) { return x.g.length > 3; }).sort(function(x, y) { return grow(y.g, i) - grow(x.g, i); })[0];
            if (r) L.push({ t: t, i: i, r: r, a: 100 * grow(r.g, i) });
          });
        });
        return L.sort(function(x, y) { return y.a - x.a; }).slice(0, 6);
      }
      function rolls() {
        if (!SP.length) return;
        load(S.rsp, function(d) {
          el('rh').textContent = 'Biggest ' + d.name + ' rides ' + d.when;
          el('rk').innerHTML = pills('rkind', [['', 'All bets'], ['su', 'Moneyline'], ['ats', S.rsp === 'nhl' ? 'Puck Line' : S.rsp === 'mlb' ? 'Run Line' : 'Spread'], ['tot', 'Totals']], S.kind);
          el('rolls').innerHTML = topOf(d, S.kind).map(function(x, n) {
            var open = !n && !S.kind;   /* the biggest one is open to everybody */
            return '<button type="button" class="lr-roll" data-roll="' + x.t + '|' + x.i + '"' + (open ? '' : ' data-lr-real') + '><b>' + usd(x.a) + '</b><strong>' + esc(d.teams[x.t][0]) + ', ' + esc(d.bets[x.i][0]) + '</strong><span>' + x.r.g.length + ' straight, ' +
              (x.r.end === null ? '<em class="lr-up">still alive</em>' : x.r.end === 'gap' ? 'ended' : '<em class="lr-dn">died ' + x.r.end[0] + '</em>') + '</span></button>';
          }).join('');
        });
      }
      app.addEventListener('click', function(e) {
        var b = e.target.closest('button');
        if (!b) return;
        if (b.hasAttribute('data-mode')) { S.mode = b.getAttribute('data-mode'); press('mode', S.mode); track('let-it-ride', S.mode); inputs(); }
        else if (b.classList.contains('lr-join')) inputs();
        else if (b.hasAttribute('data-rsp')) { S.rsp = b.getAttribute('data-rsp'); press('rsp', S.rsp); rolls(); }
        else if (b.hasAttribute('data-rkind')) { S.kind = b.getAttribute('data-rkind'); rolls(); }
        else if (b.hasAttribute('data-roll')) {
          var r = b.getAttribute('data-roll').split('|');
          S.mode = 'real'; S.sp = S.rsp; S.team = r[0]; S.bet = +r[1]; S.cash = 0;
          press('mode', 'real'); track('let-it-ride', 'roll'); inputs(); app.scrollIntoView({ block: 'start', behavior: 'smooth' });
        }
      });
      app.addEventListener('input', function(e) {
        var f = e.target.getAttribute('data-f');
        if (!f) return;
        if (S.mode !== 'real') return calc();
        if (f === 'sp') { S.sp = e.target.value; S.team = null; return inputs(); }
        if (f === 't') { S.team = e.target.value; S.cash = 0; }
        if (f === 'b') { S.bet = +e.target.value; S.cash = 0; }
        if (f === 'c') S.cash = +e.target.value;
        real();
      });
      signs(function() { if (S.mode !== 'real') calc(); });
      inputs(); rolls();
    }

    /* ========================================= Bet Size Simulator */
    function simApp() {
      var SP = sportsList(), S = { mode: 'own', sp: SP.length ? SP[0][0] : '', team: null, bet: 0, side: 0, b: 10, r: 500, cap: 4, max: 0 };
      var M = ['Flat', 'Martingale', 'Fibonacci', 'Paroli'], F = [1, 1];
      while (F.length < 40) F.push(F[F.length - 1] + F[F.length - 2]);
      app.innerHTML = pills('smode', [['own', 'Make your own']].concat(SP.length ? [['real', 'Use a real team', 'data-lr-real']] : []), 'own') +
        '<div class="lr-two"><div class="st-card lr-in" data-el="in"></div><div class="lr-out" data-el="out" aria-live="polite"></div></div><div data-el="lg"></div>';
      /* seq: payout on a win, -1 a loss, 0 a push. cap: losses in a row before a chase quits (0 = never) */
      function play(m, seq, base, roll, cap, line, lim) {
        var money = roll, low = roll, max = 0, step = 0, wins = 0, lost = 0, bust = 0, hit = 0, L = line ? [roll] : null;
        for (var i = 0; i < seq.length; i++) {
          var stake = m === 0 ? base : m === 1 ? base * Math.pow(2, step) : m === 2 ? base * F[Math.min(step, 39)] : base * Math.pow(2, wins);
          if (lim && stake > lim) { stake = lim; if (!hit) hit = i + 1; }
          if (stake > money + 1e-9) { bust = i + 1; break; }
          var r = seq[i];
          if (stake > max) max = stake;
          money += r > 0 ? stake * r : r < 0 ? -stake : 0;
          if (money < low) low = money;
          if (L) L.push(money);
          if (r > 0) { lost = 0; if (m === 1) step = 0; if (m === 2) step = Math.max(0, step - 2); if (m === 3) wins = wins >= 2 ? 0 : wins + 1; }
          else if (r < 0) { lost++; wins = 0; if (m === 1 || m === 2) { step++; if (cap && lost >= cap) { step = 0; lost = 0; } } }
        }
        return { end: money - roll, max: max, low: low, bust: bust, hit: hit, line: L };
      }
      function rng(s) { return function() { s |= 0; s = s + 0x6D2B79F5 | 0; var t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
      function mean(a) { return a.reduce(function(x, y) { return x + y; }, 0) / a.length; }
      function seqOf(d, t) { var c = 2 + 2 * S.bet + S.side; return d.teams[t][1].map(function(z) { return z[c]; }).filter(function(v) { return v !== null; }).map(function(v) { return v / 1000; }); }
      function cards(rs, rows) { return '<div class="lr-meth">' + rs.map(function(r, i) { return '<div class="lr-m lr-m' + i + '"><h3>' + M[i] + '</h3><b class="' + (r.end > 0.5 ? 'lr-up' : r.end < -0.5 ? 'lr-dn' : '') + '">' + sgn(r.end) + '</b><dl>' + rows(r).map(function(x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') + '</dl></div>'; }).join('') + '</div>'; }
      function chart(rs, n, roll) {
        var W = Math.max(260, el('out').clientWidth - 38), H = 230, X = 56, all = [0];
        rs.forEach(function(r) { all = all.concat(r.line); });
        var lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
        function x(i) { return X + (W - X - 8) * i / Math.max(1, n); }
        function y(v) { return 10 + (H - 24) * (1 - (v - lo) / ((hi - lo) || 1)); }
        return '<svg class="lr-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Bankroll after each game for the four systems"><line class="lr-base" x1="' + X + '" x2="' + (W - 8) + '" y1="' + y(roll) + '" y2="' + y(roll) + '"/><text x="0" y="' + (y(roll) + 4) + '">' + usd(roll) + '</text>' +
          (hi > roll * 1.12 ? '<text x="0" y="' + (y(hi) + 6) + '">' + usd(hi) + '</text>' : '') + '<text x="0" y="' + y(0) + '">$0</text>' +
          rs.map(function(r, i) { return '<polyline class="lr-l' + i + '" points="' + r.line.map(function(v, j) { return x(j).toFixed(1) + ',' + y(v).toFixed(1); }).join(' ') + '"/>' + (r.bust ? '<circle class="lr-l' + i + '" cx="' + x(r.line.length - 1) + '" cy="' + y(r.line[r.line.length - 1]) + '" r="4"/>' : ''); }).join('') + '</svg>';
      }
      function moneyFields() {
        return '<div class="lr-row">' + field('base', 'First bet ($)', S.b) + field('roll', 'Bankroll ($)', S.r) + '</div>' +
          sel('cap', 'When you\'re chasing, get out after', [[3, '3 losses in a row'], [4, '4 losses in a row'], [5, '5 losses in a row'], [6, '6 losses in a row'], [0, 'Never, keep chasing']], S.cap) + field('max', 'Max wager ($)', S.max, '0 means no limit. Try 500 to see what a house limit does to each system.');
      }
      function inputs() {
        el('lg').innerHTML = '';
        if (S.mode === 'own') {
          el('in').innerHTML = range('w', 'How often you win', 40, 65, 1, 50) + pfield('p', 'Price on each bet', -110) + range('n', 'Number of bets', 20, 300, 10, 100) + moneyFields();
          return draw();
        }
        load(S.sp, function(d) {
          if (!S.team || !d.teams[S.team]) {   /* opens on the team with the most wins on the first Over */
            S.bet = Math.max(0, d.bets.findIndex(function(b) { return b[1] === 'tot'; }));
            var c = 2 + 2 * S.bet;
            S.team = Object.keys(d.teams).sort(function(a, b) { function w(t) { return d.teams[t][1].reduce(function(s, z) { return s + (z[c] || 0); }, 0); } return w(b) - w(a); })[0];
          }
          el('in').innerHTML = sel('sp', 'Sport', SP, S.sp) + sel('t', 'Team', teamList(d), S.team) + sel('b', 'Bet', d.bets.map(function(b, i) { return [i, b[0]]; }), S.bet) +
            pills('side', [[0, 'Bet it every game'], [1, 'Fade it every game']], S.side) + moneyFields();
          draw();
        });
      }
      function draw() {
        var base = S.b = Math.max(1, val('base', 10)), roll = S.r = Math.max(base, val('roll', 500)), cap = S.cap = val('cap', 4), lim = S.max = val('max', 0);
        if (S.mode === 'real') return drawReal(base, roll, cap, lim);
        var wr = val('w', 50), pm = pay(price('p')), n = val('n', 100), be = 100 / (1 + pm), N = 1000, R = rng(1919), A = [[], [], [], []];
        out('w', wr + '%'); out('n', n);
        for (var k = 0; k < N; k++) {
          var s = [];
          for (var i = 0; i < n; i++) s.push(R() * 100 < wr ? pm : -1);
          for (var m = 0; m < 4; m++) A[m].push(play(m, s, base, roll, cap, false, lim));
        }
        var rs = A.map(function(a) {
          var e = a.map(function(r) { return r.end; }).sort(function(x, y) { return x - y; });
          return { end: mean(e), bust: a.filter(function(r) { return r.bust; }).length / N, ahead: e.filter(function(x) { return x > 0; }).length / N, lo: e[Math.floor(N * 0.05)], hi: e[Math.floor(N * 0.95)] };
        });
        function pc(x) { return Math.round(x * 100) + '%'; }
        el('out').innerHTML = '<p class="lr-lead">At ' + am(pm) + ' you need to win ' + be.toFixed(1) + '% to break even. You\'re at ' + wr + '%, so ' + (Math.abs(wr - be) < 0.5 ? 'it comes out about even.' : wr > be ? 'your bets make money before you size them.' : 'your bets lose money, however you size them.') + '</p>' +
          cards(rs, function(r) { return [['Finish ahead', pc(r.ahead)], ['Run out of money', pc(r.bust)], ['Bad luck', sgn(r.lo)], ['Good luck', sgn(r.hi)]]; }) +
          '<p class="lr-note">The average of 1,000 tries at ' + n + ' bets each. Bad luck and good luck are the worst and best 1 in 20.</p>';
      }
      function drawReal(base, roll, cap, lim) {
        var d = files[S.sp], seq = seqOf(d, S.team), nm = d.teams[S.team][0], lab = d.bets[S.bet][0];
        if (!seq.length) { el('out').innerHTML = '<p class="lr-lead">No saved prices for that bet.</p>'; el('lg').innerHTML = ''; return; }
        var w = seq.filter(function(x) { return x > 0; }).length, l = seq.filter(function(x) { return x < 0; }).length, p = seq.length - w - l;
        var rs = M.map(function(_, i) { return play(i, seq, base, roll, cap, true, lim); }), b = -1, top = 0;
        rs.forEach(function(r, i) { if (r.end > rs[top].end) top = i; if (r.bust && b < 0) b = i; });
        el('out').innerHTML = '<p class="lr-lead">' + (S.side ? 'Fading' : 'Betting') + ' the ' + esc(nm) + ' ' + esc(lab) + ' every game: <span class="nw">' + w + '-' + l + (p ? '-' + p : '') + '</span>. ' + (rs[top].end > 0 ? M[top] + ' did best at ' + sgn(rs[top].end) + '.' : 'Every system lost money.') + (b >= 0 ? ' ' + M[b] + ' ran out of money at game ' + rs[b].bust + '.' : '') + '</p>' +
          cards(rs, function(r) { return [['Biggest bet', usd(r.max)], ['Lowest point', usd(r.low)], r.bust ? ['Out of money', 'Game ' + r.bust] : ['Finished with', usd(roll + r.end)]].concat(lim ? [['Hit the max', r.hit ? 'Game ' + r.hit : 'Never']] : []); }) +
          '<div class="st-card">' + chart(rs, seq.length, roll) + '<p class="lr-note">Your bankroll after each game. A dot means it couldn\'t cover the next bet.</p></div>';
        var ts = Object.keys(d.teams), A = M.map(function(_, i) { return ts.map(function(t) { return play(i, seqOf(d, t), base, roll, cap, false, lim); }); });
        el('lg').innerHTML = '<section class="lr-sec"><h2>Same bet, every ' + esc(d.name) + ' team</h2><p class="lr-p">' + (S.side ? 'Fading' : 'Betting') + ' the ' + esc(lab) + ' every game ' + d.when + ', team by team, with the same first bet and bankroll.</p><div class="lr-tabw"><table class="lr-tab"><thead><tr><th scope="col">System</th><th scope="col">Teams ahead</th><th scope="col">Ran out</th><th scope="col">Average</th><th scope="col">Worst</th></tr></thead><tbody>' +
          A.map(function(a, i) { var e = a.map(function(r) { return r.end; }), m = mean(e); return '<tr><th scope="row" class="lr-t' + i + '">' + M[i] + '</th><td>' + e.filter(function(x) { return x > 0; }).length + ' of ' + ts.length + '</td><td>' + a.filter(function(r) { return r.bust; }).length + '</td><td class="' + (m > 0 ? 'lr-up' : 'lr-dn') + '">' + sgn(m) + '</td><td>' + sgn(Math.min.apply(null, e)) + '</td></tr>'; }).join('') + '</tbody></table></div></section>';
      }
      app.addEventListener('click', function(e) {
        var b = e.target.closest('button');
        if (!b) return;
        if (b.hasAttribute('data-smode')) { S.mode = b.getAttribute('data-smode'); press('smode', S.mode); track('bet-size-simulator', S.mode); inputs(); }
        else if (b.hasAttribute('data-side')) { S.side = +b.getAttribute('data-side'); press('side', S.side); draw(); }
      });
      app.addEventListener('input', function(e) {
        var f = e.target.getAttribute('data-f');
        if (!f) return;
        if (f === 'sp') { S.sp = e.target.value; S.team = null; return inputs(); }
        if (f === 't') S.team = e.target.value;
        if (f === 'b') S.bet = +e.target.value;
        draw();
      });
      signs(draw);
      var wide = 0;
      window.addEventListener('resize', function() { var w = el('out').clientWidth; if (S.mode === 'real' && w !== wide && files[S.sp]) { wide = w; draw(); } });
      inputs();
    }

    /* ================================================ Your next bet */
    function nextApp() {
      var one = app.getAttribute('data-lr-sys'), N = ['Flat', 'Martingale', 'Fibonacci', 'Paroli'], log = [], F = [1, 1];
      while (F.length < 40) F.push(F[F.length - 1] + F[F.length - 2]);
      var show = one ? [+one] : [0, 1, 2, 3];
      app.innerHTML = '<div class="lr-two"><div class="st-card lr-in">' + field('base', 'First bet ($)', 10) + pfield('p', 'Price on each bet', -110) + field('max', 'Max wager ($)', 500, 'The most your book will take. 0 means no limit.') +
        '<div class="lr-wl"><button type="button" class="lr-w" data-wl="1">Won</button><button type="button" class="lr-l" data-wl="0">Lost</button></div>' +
        '<div class="lr-pills"><button type="button" class="seg-btn" data-undo>Undo</button><button type="button" class="seg-btn" data-reset>Start over</button></div></div><div class="lr-out" data-el="out" aria-live="polite"></div></div><div data-el="tab"></div>';
      function mult(m, st) { return m === 0 ? 1 : m === 1 ? Math.pow(2, st.step) : m === 2 ? F[Math.min(st.step, 39)] : Math.pow(2, st.wins); }
      function run(m, seq, base, w, lim) {   /* st: where the system stands after these results */
        var st = { step: 0, wins: 0, net: 0, capped: 0 };
        function bet() { var b = base * mult(m, st); if (lim && b > lim) { b = lim; st.capped = 1; } return b; }
        seq.forEach(function(x) { var b = bet(); if (x) { st.net += b * w; st.step = m === 1 ? 0 : Math.max(0, st.step - 2); st.wins = st.wins >= 2 ? 0 : st.wins + 1; } else { st.net -= b; st.step++; st.wins = 0; } });
        st.capped = 0; st.next = bet();
        return st;
      }
      function draw() {
        var base = Math.max(1, val('base', 10)), w = pay(price('p')), lim = val('max', 0);
        var chips = log.length ? '<p class="lr-chips" aria-label="Your results">' + log.map(function(x) { return '<span class="' + (x ? 'lr-cw' : 'lr-cl') + '">' + (x ? 'W' : 'L') + '</span>'; }).join('') + '</p>' : '<p class="lr-p">Your first bet is ' + usd(base) + '. Tap Won or Lost after each game.</p>';
        el('out').innerHTML = (one ? '' : chips) + '<div class="lr-meth' + (one ? ' lr-one' : '') + '">' + show.map(function(m) {
          var s = run(m, log, base, w, lim), t = run(m, log.concat([1]), base, w, lim).net;
          return '<div class="lr-m lr-m' + m + '"><h3>' + (one ? 'Your next bet' : N[m]) + '</h3><b>' + usd(s.next) + '</b><dl><dt>So far</dt><dd class="' + (s.net > 0.5 ? 'lr-up' : s.net < -0.5 ? 'lr-dn' : '') + '">' + sgn(s.net) + '</dd><dt>If it wins</dt><dd>' + sgn(t) + '</dd><dt>If it loses</dt><dd>' + sgn(s.net - s.next) + '</dd></dl>' +
            (s.capped ? '<small>Your max wager stops it here.</small>' : '') + '</div>';
        }).join('') + '</div>' + (one ? chips : '');
        if (!one) return;
        var m = +one, up = m === 3, rows = '';
        for (var i = 0; i < (up ? 3 : 10); i++) {
          var seq = [];
          for (var j = 0; j < i; j++) seq.push(up ? 1 : 0);
          var s = run(m, seq, base, w, lim), a = run(m, seq.concat([1]), base, w, lim).net;
          rows += '<tr><th scope="row">' + (i + 1) + '</th><td>' + usd(s.next) + (s.capped ? ' <em class="lr-dn">max</em>' : '') + '</td><td class="' + (a > 0.5 ? 'lr-up' : a < -0.5 ? 'lr-dn' : '') + '">' + sgn(a) + '</td><td class="' + (s.net - s.next < 0 ? 'lr-dn' : 'lr-up') + '">' + sgn(s.net - s.next) + '</td></tr>';
        }
        el('tab').innerHTML = '<div class="lr-tabw"><h3>' + (up ? 'If you keep winning' : 'If you keep losing') + '</h3><p class="lr-p">' + (up ? 'Three straight wins and you take the money.' : 'Every bet on a losing streak, and where a win or a loss leaves you.') + '</p><table class="lr-tab"><thead><tr><th scope="col">Bet</th><th scope="col">Amount</th><th scope="col">If it wins</th><th scope="col">If it loses</th></tr></thead><tbody>' + rows + '</tbody></table></div>';
      }
      app.addEventListener('click', function(e) {
        var b = e.target.closest('button');
        if (!b) return;
        if (b.hasAttribute('data-wl')) { if (log.length < 60) log.push(+b.getAttribute('data-wl')); if (log.length === 1) track('next-bet', one ? N[+one] : 'all'); draw(); }
        else if (b.hasAttribute('data-undo')) { log.pop(); draw(); }
        else if (b.hasAttribute('data-reset')) { log = []; draw(); }
      });
      app.addEventListener('input', draw);
      signs(draw);
      draw();
    }

    /* ================================================ Sudden Death */
    function suddenApp() {
      var X = JSON.parse(box.querySelector('[data-sd-data]').textContent), S = { k: Object.keys(X)[0], t: 0, s: 100 };
      app.innerHTML = '<div class="lr-two"><div class="st-card lr-in" data-el="in"></div><div class="lr-out" data-el="out" aria-live="polite"></div></div>';
      function inputs() {
        var K = X[S.k], t = K.teams[S.t] || K.teams[S.t = 0];
        el('in').innerHTML = sel('t', 'Team', K.teams.map(function(v, i) { return [i, v.n]; }), S.t) + '<div class="lr-row">' + field('s', 'Your bet ($)', S.s) + pfield('f', 'Future price', t.f) + '</div><p class="lr-note">Best ' + esc(K.prize) + ' price we found today.</p>' +
          t.r.map(function(z, i) { return '<label class="lr-rd"><span><b>' + esc(z[0]) + '</b>' + (z[3] === 2 ? 'likely ' : 'vs ') + esc(z[2]) + (z[3] === 1 ? ', posted' : '') + '</span>' + pbox('r' + i, z[1]) + '</label>'; }).join('') + field('m', 'Max wager per game ($)', 0, '0 means no limit.') + '<p class="lr-note">' + esc(K.note) + '</p>';
        draw();
      }
      function draw() {
        var K = X[S.k], t = K.teams[S.t], st = S.s = val('s', 100), f = pay(price('f')), fv = st * (1 + f), ws = t.r.map(function(_, i) { return pay(price('r' + i)); }), max = val('m', 0), a = st;
        var rows = ws.map(function(w, i) { var b = max ? Math.min(a, max) : a; a += b * w; return '<li><i>' + (i + 1) + '</i><span>' + esc(t.r[i][0]) + ': bet ' + usd(b) + ' <em>' + am(w) + '</em></span><b>' + usd(a) + '</b></li>'; }).join('');
        var roll = a > fv, d = Math.abs(a - fv), who = esc(t.n), over = st > K.flim;
        el('out').innerHTML = '<p class="lr-lead">' + who + ': ' + (Math.round(d) === 0 ? 'both ways pay the same.' : (roll ? 'rolling it' : 'the future') + ' pays ' + usd(d) + ' more at these prices.') + '</p>' +
          '<div class="lr-vs"><div class="lr-box' + (roll ? '' : ' lr-win') + '"><span>Future at ' + am(f) + '</span><b>' + usd(fv) + '</b></div><div class="lr-box' + (roll ? ' lr-win' : '') + '"><span>Roll it, like ' + (a > st ? am(a / st - 1) : '-') + '</span><b>' + usd(a) + '</b></div></div>' +
          '<div class="st-card"><p class="lr-p">' + (ws.length === 1 ? 'One win to go.' : ws.length + ' wins in a row, and one loss ends it either way.') + '</p><ol class="lr-lad">' + rows + '</ol></div>' +
          '<div class="lr-house"><span>House limits</span><p>Futures limits are usually lower, often around ' + usd(K.flim) + ', against about ' + usd(K.glim) + ' on ' + esc(K.gwhat) + '.' + (over ? ' You may not get all ' + usd(st) + ' down on the future in one place.' : '') + '</p><small>Every betting shop and prediction market sets its own limits, and they are always changing.</small></div>';
      }
      app.addEventListener('input', function(e) {
        if (e.target.getAttribute('data-f') === 't') { S.t = +e.target.value; return inputs(); }
        draw();
      });
      signs(draw);
      box.addEventListener('click', function(e) {
        var k = e.target.closest('[data-sd-kind]'), r = e.target.closest('[data-sd-row]');
        if (k) {
          S.k = k.getAttribute('data-sd-kind'); S.t = 0;
          box.querySelectorAll('[data-sd-kind]').forEach(function(b) { b.setAttribute('aria-pressed', String(b === k)); });
          box.querySelectorAll('[data-sd-pane]').forEach(function(p) { p.hidden = p.getAttribute('data-sd-pane') !== S.k; });
          track('sudden-death', S.k); inputs();
        } else if (r) { S.t = +r.getAttribute('data-sd-row'); track('sudden-death', 'team'); inputs(); app.scrollIntoView({ block: 'start', behavior: 'smooth' }); }
      });
      var want = (location.hash || '').slice(1);
      if (X[want] && want !== S.k) { var b = box.querySelector('[data-sd-kind="' + want + '"]'); if (b) b.click(); else inputs(); } else inputs();
    }
  });
})();
