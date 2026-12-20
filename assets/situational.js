/*
 * Situational Results: the split table every sport's Stats page uses (and
 * NFL / NCAAF team pages). Rows come from the sport's registry
 * (assets/splits/{sport}.js, window.RTYB_SPLITS[sport]); this file builds a
 * context `c` for every team-game in a segment and counts each row's games.
 *
 *   var sit = RTYBSit.create(src)
 *   sit.render(box, view)            view = {mode: 'league'} | {mode: 'team', slug}
 *   sit.contexts(k, 'current')       [{c, r}] for the team-page game log
 *   sit.tags(c)                      registry rows a team-game counts toward
 *   sit.nextFits(k, slug, gameId)    registry rows a team's upcoming game fits
 *   sit.spots(k, slug, gameId, mkt)  those rows that are real edges (the hub's Team to Watch)
 *
 * src: {sport, segments [{key, label, tag}], teams {slug: {name, conference,
 *   division}}, seasons: [{key: 'current', label, games: {date: [game]}},
 *   {key: 'prev', label, load: () => Promise<{date: [game]}>}], conf, rivals,
 *   tz {team: utc offset}, totalCuts {k: [lo, hi]}, locked, lockHtml, url,
 *   today (ET date), comboLocked () => true when combining Splits filters is
 *   premium-locked,
 *   onSeg(k, section) (a segment change; return false to let this file redraw),
 *   ties (true: a tied segment is its own result with a Tie %; false: a push),
 *   tonightLocked () => true when "Tonight only" is premium-locked}
 * League view extras (the Splits page): view.range ({from, to} | {wk} |
 * {post: true | false} (postseason / regular season) | {none}), view.noSeg (the page has its own segment toggle), view.controls /
 * view.line (HTML for the header), view.after(box) (wire them after a redraw).
 * Rows marked leagueOnly (the rest rows the Rest strips cover) show on the
 * league table only, not in a team page's Situational Results (teamView).
 * Team view extras: view.next = {id, label} (the team's next game and how
 * to say it: "Tonight vs MTL"); its rows get a Tonight tag.
 *
 * Games are in sport.js's shape: {id, start, state, away, home, as, hs,
 * als, hls, neutral, intl, note, post, wk, fs (home full-game spread),
 * fml {away, home}, tvn, ar, hr, ag / hg (NHL starting goalies),
 * firstGoal, ot, odds {k: {...}}, res {k: {sc, su, ats, tot, btts, u}}}.
 * res is from the away side; u[market] = [away units, home units]
 * ([over, under] / [yes, no]).
 *
 * Definitions (Chris's spec): rest days = days between games minus 1;
 * back-to-back = played the previous ET calendar day; 3 games in 4 nights =
 * 3rd game within a 4-day window ending today; road trip game number =
 * consecutive away games counting this one (a home game resets it); time
 * zones crossed = previous venue's zone vs this one (venue = home team);
 * previous game = the team's last game in the same season.
 */
(function() {
  'use strict';
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function flip(r) { return { W: 'L', L: 'W' }[r] || r; }
  // a segment's result and lines: the first segments in res / odds, the Game and 2nd Half in fr / fo
  var FULL = { game: 1, '2h': 1 };
  function resOf(g, k) { return ((FULL[k] ? g.fr : g.res) || {})[k]; }
  function oddsOf(g, k) { return ((FULL[k] ? g.fo : g.odds) || {})[k]; }
  function fmtU(u) { var r = Math.round(u * 100) / 100; return (r > 0 ? '+' : '') + r.toFixed(2) + 'u'; }
  // tone: 1 / -1 colors the pill green / red (a real edge); else neutral gray
  function pill(u, n, prefix, tone) {
    if (!n) return '<span class="u-pill u-none">-</span>';
    var r = Math.round(u * 100) / 100;
    var cls = tone > 0 ? 'u-pos2' : tone < 0 ? 'u-neg2' : 'u-zero';
    return '<span class="u-pill ' + cls + '">' + (prefix || '') + fmtU(r) + '</span>';
  }
  var ET_FMT = null, DATE_FMT = null;
  function etParts(iso) {
    ET_FMT = ET_FMT || new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    var o = {};
    ET_FMT.formatToParts(new Date(iso)).forEach(function(x) { o[x.type] = x.value; });
    return { dow: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o.weekday), mins: (+o.hour % 24) * 60 + (+o.minute) };
  }
  function etDate(iso) { DATE_FMT = DATE_FMT || new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }); return DATE_FMT.format(new Date(iso)); }
  function dayDiff(a, b) { return Math.round((new Date(b + 'T12:00:00Z') - new Date(a + 'T12:00:00Z')) / 864e5); }
  function regWeek(g) { var m = /^2-(\d+)$/.exec(g.wk || ''); return m ? +m[1] : null; }
  function fbU(res) { return res === 'W' ? 0.9091 : res === 'L' ? -1 : 0; }   // -110 when only the line was saved
  function implied(p) { return p < 0 ? -p / (-p + 100) : 100 / (p + 100); }
  // favorite by a segment's own odds (moneyline, else the spread line)
  function segFav(o) {
    var ml = (o || {}).ml || {}, a = ml.away, h = ml.home;
    if (typeof a === 'number' && typeof h === 'number' && implied(a) !== implied(h)) return implied(a) > implied(h) ? 'away' : 'home';
    var line = (((o || {}).ats || {}).away || {}).line;
    if (typeof line === 'number' && line !== 0) return line < 0 ? 'away' : 'home';
    return null;
  }

  // Market definitions: how a result reads for a team-game and its units.
  var MARKETS = {
    su: { label: 'Moneyline', url: 'moneyline', head: 'W-L-T', pctHead: 'Win %' },
    // 3-way: the same games as su, but a tie is a loss; Tie % = how often the tie bet won
    ml3: { label: '3-way ML', url: '3-way', head: 'W-L', pctHead: 'Win %' },
    ats: { label: 'Spread', url: 'spread', head: 'W-L-P', pctHead: 'Cover %' },
    tot: { label: 'O/U', url: 'total', head: 'W-L-P', pctHead: 'Over %', pair: ['O', 'U'] },
    btts: { label: 'BTTS', url: 'btts', head: 'W-L', pctHead: 'Yes %', pair: ['Y', 'N'] },
    rfi: { label: 'NRFI', url: 'nrfi', head: 'N-Y', pctHead: 'NRFI %', pair: ['N', 'Y'] },
  };

  function create(src) {
    var REG = (window.RTYB_SPLITS || {})[src.sport];
    // games before a cell gets a color (Chris, Nov 30): 5 for daily sports, 3 for weekly (NFL, NCAAF)
    var MIN_EDGE = { nfl: 3, ncaaf: 3 }[src.sport] || 5;
    if (!REG) return null;
    // groups marked hidden stay off every page: the Stats page, team pages,
    // game log tags
    var HIDDEN = {};
    REG.groups.forEach(function(G) { if (G.hidden) HIDDEN[G.id] = 1; });
    if (Object.keys(HIDDEN).length) {
      REG = Object.assign({}, REG, { groups: REG.groups.filter(function(G) { return !HIDDEN[G.id]; }),
                                     rows: REG.rows.filter(function(r) { return !HIDDEN[r.group]; }) });
    }
    if (!REG.conferences && REG.rows.some(function(r) { return r.vs; })) {
      var cfs = {};
      Object.keys(src.teams || {}).forEach(function(t) { var c = (src.teams[t] || {}).conference; if (c) cfs[c] = 1; });
      if (Object.keys(cfs).length === 2) REG = Object.assign({}, REG, { conferences: Object.keys(cfs).sort() });
    }
    var C = REG.config || {};
    var markets = (REG.markets || ['su', 'ats', 'tot']).map(function(m) {
      var id = typeof m === 'string' ? m : m.id;
      var base = MARKETS[id] || {};
      var o = {}; for (var x in base) o[x] = base[x];
      if (typeof m === 'object') for (var y in m) o[y] = m[y];
      o.id = id;
      return o;
    });
    var RIVAL = {};
    (src.rivals || []).forEach(function(p) { RIVAL[p[0] + '|' + p[1]] = RIVAL[p[1] + '|' + p[0]] = 1; });
    function isRival(a, b) { return !!RIVAL[a + '|' + b]; }
    var memberOf = null;
    function confOf(slug) {
      var m = (src.conf || {}).members;
      if (m) {
        if (!memberOf) { memberOf = {}; Object.keys(m).forEach(function(c) { m[c].forEach(function(s) { memberOf[s] = c; }); }); }
        return memberOf[slug] || null;
      }
      return (src.teams[slug] || {}).conference || null;
    }
    function isP4(slug) {
      var cf = src.conf || {}, c = confOf(slug);
      return (cf.power4 || []).indexOf(c) !== -1 || (cf.power4_teams || []).indexOf(slug) !== -1;
    }
    // the other-conference rows (vs: NHL, NBA, WNBA, NFL, MLB; Chris, Dec 12 and 20): named by the
    // conference the team plays ("vs West" on an Eastern team's page, on the league board with East
    // picked), else the matchup ("East vs West")
    var VS = { conf: '' };
    function confName(c) {
      return /^east/i.test(c || '') ? 'East' : /^west/i.test(c || '') ? 'West' : /American Football/.test(c || '') ? 'AFC'
        : /National Football/.test(c || '') ? 'NFC' : c === 'American League' ? 'AL' : c === 'National League' ? 'NL' : c;
    }
    var PRO_CONFS = (function() {
      var seen = {};
      Object.keys(src.teams || {}).forEach(function(t) { var c = (src.teams[t] || {}).conference; if (c) seen[c] = 1; });
      return Object.keys(seen).sort();
    })();
    function vsLabel(row, shortForm) {
      var other = VS.conf && PRO_CONFS.length === 2 && PRO_CONFS.indexOf(VS.conf) !== -1 ? PRO_CONFS[1 - PRO_CONFS.indexOf(VS.conf)] : '';
      if (other) return 'vs ' + confName(other);
      return shortForm ? row.short : row.label;
    }
    function shortOf(row) { return row.vs ? vsLabel(row, true) : row.short; }
    function confLabel(c) { return ((src.conf || {}).short || {})[c] || (src.conf ? c : confName(c)); }
    function isPower(slug) { return ((src.conf || {}).power || []).indexOf(confOf(slug)) !== -1; }
    function fgLine(g, side) { return g.fs == null ? null : side === 'home' ? g.fs : -g.fs; }
    function mlFav(ml) {
      ml = ml || {};
      if (typeof ml.away !== 'number' || typeof ml.home !== 'number' || ml.away === ml.home) return null;
      return implied(ml.away) > implied(ml.home) ? 'away' : 'home';
    }
    // the favorite, by the registry's rule: 'seg-ml' = the segment's own
    // moneyline, else the full-game one; 'fg-ml' = the full-game moneyline
    function fullFav(g, k) {
      if (REG.favBy === 'seg-ml') return mlFav((oddsOf(g, k) || {}).ml) || mlFav(g.fml);
      if (REG.favBy === 'fg-ml') return mlFav(g.fml);
      // spread sports (Chris, Nov 30): the graded segment's own spread, else its
      // moneyline (a pick'em), else neither; never the full-game line on a segment
      var o = oddsOf(g, k) || {}, line = ((o.ats || {}).away || {}).line;
      if (typeof line === 'number' && line !== 0) return line < 0 ? 'away' : 'home';
      return mlFav(o.ml);
    }

    // Total Size rows: thirds of this season's posted totals. The build
    // writes the segment totals' cutoffs (src.totalCuts); a registry with
    // sizeTotal(g) (NHL's full-game total, MLB's F5 total) splits that line
    // instead, on every segment, cut the same way (sport_build.py)
    var SIZE = null;
    var CUTS = {};
    function cutsFor(k) {
      if (!REG.sizeTotal) {
        if ((src.totalCuts || {})[k]) return src.totalCuts[k];
        if (!(k in CUTS)) {
          var cur0 = (src.seasons || []).filter(function(s) { return s.key === 'current'; })[0] || {}, ls = [];
          Object.keys(cur0.games || {}).forEach(function(d) {
            (cur0.games[d] || []).forEach(function(g) { var t = ((oddsOf(g, k) || {}).total || {}).line; if (typeof t === 'number') ls.push(t); });
          });
          ls.sort(function(a, b) { return a - b; });
          CUTS[k] = ls.length >= 6 ? [ls[Math.floor(ls.length / 3)], ls[Math.floor(2 * ls.length / 3)]] : null;
        }
        return CUTS[k];
      }
      if (!SIZE) {
        var cur = (src.seasons || []).filter(function(s) { return s.key === 'current'; })[0] || {}, lines = [];
        Object.keys(cur.games || {}).forEach(function(d) {
          (cur.games[d] || []).forEach(function(g) { var v = REG.sizeTotal(g); if (typeof v === 'number') lines.push(v); });
        });
        lines.sort(function(a, b) { return a - b; });
        SIZE = { v: lines.length >= 6 ? [lines[Math.floor(lines.length / 3)], lines[Math.floor(2 * lines.length / 3)]] : null };
      }
      return SIZE.v;
    }
    var cache = {}, todayCtx = {}, upcoming = {};
    // [{c, r}] for one season's games in segment k
    function seasonContexts(games, k, seasonKey) {
      var dates = Object.keys(games).sort();
      var byTeam = {};
      dates.forEach(function(d) {
        games[d].forEach(function(g) {
          if (g.state === 'postponed' || g.state === 'canceled') return;
          ['away', 'home'].forEach(function(side) { (byTeam[g[side]] = byTeam[g[side]] || []).push({ g: g, side: side, date: etDate(g.start) }); });
        });
      });
      var info = {};
      Object.keys(byTeam).forEach(function(slug) {
        var list = byTeam[slug].sort(function(a, b) { return a.g.start < b.g.start ? -1 : 1; });
        var w = 0, l = 0, streak = 0, trip = 0, starts = {}, series = 0;
        list.forEach(function(e, i) {
          var p = list[i - 1], n = list[i + 1], prev = null;
          // game number in a series: consecutive games against the same opponent
          var eOpp = e.side === 'away' ? e.g.home : e.g.away, pOpp = p ? (p.side === 'away' ? p.g.home : p.g.away) : null;
          series = p && pOpp === eOpp ? series + 1 : 1;
          if (p && p.g.state === 'final' && p.g.as != null && p.g.hs != null) {
            var pf = p.side === 'away' ? p.g.as : p.g.hs, pa = p.side === 'away' ? p.g.hs : p.g.as, pe = etParts(p.g.start);
            var pr = resOf(p.g, REG.bounceSeg || k);   // MLB: the F5 on every segment
            prev = { res: pf > pa ? 'W' : pf < pa ? 'L' : 'T', pf: pf, pa: pa, side: p.side, dow: pe.dow, mins: pe.mins,
                     ot: !!p.g.ot || Math.max((p.g.als || []).length, (p.g.hls || []).length) > (REG.periods || 4),
                     otType: typeof p.g.ot === 'string' ? p.g.ot : '', neutral: !!p.g.neutral,
                     fs: fgLine(p.g, p.side), rival: isRival(p.g.away, p.g.home),
                     scoredFirst: p.g.firstGoal ? p.g.firstGoal === p.side : null,
                     segRes: pr && pr.su ? (p.side === 'away' ? pr.su : flip(pr.su)) : null,
                     venue: p.g.home };
          }
          var three = 1;
          for (var j = i - 1; j >= 0 && dayDiff(list[j].date, e.date) <= 3; j--) three++;
          var mine = e.side === 'away' ? e.g.ag : e.g.hg;
          var top = null, best = 0;
          Object.keys(starts).forEach(function(id) { if (starts[id] > best) { best = starts[id]; top = id; } });
          info[e.g.id + '|' + slug] = {
            prev: prev, days: p ? dayDiff(p.date, e.date) : null, threeIn4: three >= 3,
            nextDays: n ? dayDiff(e.date, n.date) : null, seriesG: series,
            prevWk: p ? regWeek(p.g) : null, nextWk: n ? regWeek(n.g) : null,
            next: n ? { rival: isRival(n.g.away, n.g.home), oppRank: n.side === 'away' ? n.g.hr : n.g.ar } : null,
            w: w, l: l, streak: streak,
            trip: e.side === 'away' ? trip + 1 : 0, tripEnded: e.side === 'home' ? trip : 0,
            tripLast: e.side === 'away' && !!n && n.side === 'home',
            goalie: mine ? mine.id : null, starter: mine ? (top == null || String(mine.id) === top) : null
          };
          // after this game: record, streak, road trip, goalie starts
          if (e.g.state === 'final' && e.g.as != null && e.g.hs != null) {
            var my = e.side === 'away' ? e.g.as : e.g.hs, th = e.side === 'away' ? e.g.hs : e.g.as;
            if (my > th) { w++; streak = streak > 0 ? streak + 1 : 1; } else if (my < th) { l++; streak = streak < 0 ? streak - 1 : -1; } else streak = 0;
          }
          trip = e.side === 'away' ? trip + 1 : 0;
          if (e.g.state === 'final' && mine && mine.id != null) starts[mine.id] = (starts[mine.id] || 0) + 1;   // tonight's expected goalie isn't a start yet
        });
      });
      var out = [], today = [];
      dates.forEach(function(d) {
        games[d].forEach(function(g) {
          var r = resOf(g, k);
          var pending = seasonKey === 'current' && g.state !== 'final' && g.state !== 'postponed' && g.state !== 'canceled' && !!g.start;
          var isToday = !!src.today && pending && etDate(g.start) === src.today;
          var done = r && r.sc && !r.na;
          if (!done && !pending) return;
          var fav = fullFav(g, k), et = etParts(g.start), o = oddsOf(g, k) || {}, date = etDate(g.start);
          var segTotal = REG.sizeTotal ? REG.sizeTotal(g) : (o.total || {}).line;
          ['away', 'home'].forEach(function(side) {
            var team = g[side], opp = side === 'away' ? g.home : g.away, i = side === 'away' ? 0 : 1;
            var mi = info[g.id + '|' + team] || {}, oi = info[g.id + '|' + opp] || {};
            var fml = (g.fml || {})[side];
            // the team's moneyline price: the segment's own, else the full game's
            var segMl = (o.ml || {})[side], oSide = side === 'away' ? 'home' : 'away', oFml = (g.fml || {})[oSide], oSeg = (o.ml || {})[oSide];
            var priceMl = typeof segMl === 'number' ? segMl : typeof fml === 'number' ? fml : null;
            var oppPriceMl = typeof oSeg === 'number' ? oSeg : typeof oFml === 'number' ? oFml : null;
            var tzPrev = mi.prev && src.tz ? src.tz[mi.prev.venue] : null, tzNow = src.tz ? src.tz[g.home] : null;
            var c = { g: g, season: seasonKey, side: side, team: team, opp: opp, home: side === 'home', neutral: !!g.neutral, intl: g.intl,
              ss: typeof ((o.ats || {})[side] || {}).line === 'number' ? o.ats[side].line : null,
              fav: fav ? fav === side : null, favMl: typeof fml === 'number' ? fml : null, priceMl: priceMl, oppPriceMl: oppPriceMl, seriesG: mi.seriesG || null,
              dow: et.dow, mins: et.mins, month: +date.slice(5, 7), date: date,
              ti: src.teams[team] || null, oi: src.teams[opp] || null,
              wk: regWeek(g), prevWk: mi.prevWk, nextWk: mi.nextWk, prev: mi.prev, oppPrev: oi.prev, next: mi.next,
              rest: mi.days, oppRest: oi.days,
              restDays: mi.days == null ? null : mi.days - 1, oppRestDays: oi.days == null ? null : oi.days - 1,
              b2b: mi.days === 1, b2bFirst: mi.nextDays === 1, oppB2b: oi.days === 1,
              threeIn4: !!mi.threeIn4, trip: mi.trip || 0, tripEnded: mi.tripEnded || 0, tripLast: !!mi.tripLast,
              tzCrossed: tzPrev != null && tzNow != null ? Math.abs(tzPrev - tzNow) : null, venueTz: tzNow != null ? tzNow : null,
              w: mi.w || 0, l: mi.l || 0, streak: mi.streak || 0, oppW: oi.w || 0, oppL: oi.l || 0,
              rank: side === 'away' ? g.ar : g.hr, oppRank: side === 'away' ? g.hr : g.ar,
              fs: fgLine(g, side), segTotal: typeof segTotal === 'number' ? segTotal : null, cuts: cutsFor(k),
              tvn: !!g.tvn, note: g.note || '', post: !!g.post,
              goalie: mi.goalie, starter: mi.starter,
              teamConf: confOf(team), oppConf: confOf(opp), oppFcs: !src.teams[opp], oppP4: isP4(opp),
              teamPower: isPower(team), oppPower: isPower(opp), rival: isRival(g.away, g.home) };
            if (isToday) today.push({ c: c });
            if (pending) upcoming[k + '|' + g.id + '|' + team] = c;
            if (!done) return;
            var res = { margin: r.sc[i] - r.sc[1 - i], lined: !!(o.ats || o.total || o.ml || o.btts), lg: !!src.teams[team] && !!src.teams[opp] };
            var u = r.u || {};
            if (r.su && r.su !== 'NA') {
              res.su = side === 'away' ? r.su : flip(r.su);
              if (res.su === 'P') res.su = 'T';
              res.suU = u.su ? u.su[i] : null;
              res.ml3 = res.su === 'W' ? 'W' : 'L';
              res.ml3Tie = res.su === 'T';
              res.ml3U = u.ml3 ? u.ml3[i] : null;
            }
            if (r.ats && r.ats !== 'NA') {
              res.ats = side === 'away' ? r.ats : flip(r.ats);
              res.atsU = u.ats ? u.ats[i] : fbU(res.ats === 'P' ? 'T' : res.ats);
            }
            if (r.tot && r.tot !== 'NA') {
              res.tot = r.tot;
              res.totA = u.tot ? u.tot[0] : (o.total ? fbU({ O: 'W', U: 'L' }[r.tot]) : null);
              res.totB = u.tot ? u.tot[1] : (o.total ? fbU({ O: 'L', U: 'W' }[r.tot]) : null);
            }
            if (r.btts) {
              res.btts = r.btts;
              res.bttsA = u.btts ? u.btts[0] : null;
              res.bttsB = u.btts ? u.btts[1] : null;
            }
            if (r.rfi === 'Y' || r.rfi === 'N') {   // u.rfi = [YRFI, NRFI]
              res.rfi = r.rfi;
              res.rfiA = u.rfi ? u.rfi[1] : null;
              res.rfiB = u.rfi ? u.rfi[0] : null;
            }
            out.push({ c: c, r: res });
          });
        });
      });
      if (seasonKey === 'current') todayCtx[k] = today;
      return out;
    }
    function contexts(k, mode) {
      var key = k + '|' + mode;
      if (cache[key]) return cache[key];
      var out = [];
      src.seasons.forEach(function(s) {
        if (s.key === 'prev' && mode !== 'since') return;
        if (!s.games) return;
        out = out.concat(seasonContexts(s.games, k, s.key));
      });
      return (cache[key] = out);
    }

    // the dagger: a line on fewer than 98% of the league games (one rainout doesn't trigger it)
    function lineShortSit(a) { return a.lg > 0 && a.lined < a.lg * 0.98; }
    function agg(list, ms) {
      ms = ms || markets;
      var a = { gp: 0, lined: 0, lg: 0, games: 0 }, seen = {};
      ms.forEach(function(m) { a[m.id] = { a: 0, b: 0, p: 0, d: 0, n: 0, ua: 0, ub: 0, na: 0, nb: 0 }; });
      list.forEach(function(e) {
        var r = e.r;
        a.gp++; if (r.lg) { a.lg++; if (r.lined) a.lined++; }   // college: a non-D-I / non-FBS opponent never triggers the dagger
        if (!seen[e.c.g.id]) { seen[e.c.g.id] = 1; a.games++; }
        ms.forEach(function(m) {
          var x = a[m.id], v = r[m.id];
          if (v == null) return;
          x.n++;
          if (m.pair) {
            if (v === m.pair[0]) x.a++; else if (v === m.pair[1]) x.b++; else x.p++;
            var ua = r[m.id + 'A'], ub = r[m.id + 'B'];
            if (ua != null) { x.ua += ua; x.na++; }
            if (ub != null) { x.ub += ub; x.nb++; }
          } else {
            if (v === 'W') x.a++; else if (v === 'L') x.b++; else x.p++;
            if (r[m.id + 'Tie']) x.d++;
            var u = r[m.id + 'U'];
            if (u != null) { x.ua += u; x.na++; }
          }
        });
      });
      return a;
    }
    function table(k, view, mode) {
      var all = contexts(k, mode);
      VS.conf = view.mode === 'team' ? confOf(view.slug) : (view.conf || '');
      var pool = view.mode === 'team' ? all.filter(function(e) { return e.c.team === view.slug && e.c.season === 'current'; })
        : view.conf ? all.filter(function(e) { return e.c.teamConf === view.conf; }) : all;
      // the Splits page's time filter: {from, to} dates, a league week (wk), or none
      var R = view.range;
      if (R) pool = R.none ? [] : pool.filter(function(e) {
        return R.post != null ? !!e.c.g.post === R.post : R.wk ? e.c.g.wk === R.wk : e.c.date >= R.from && e.c.date <= R.to;
      });
      return REG.groups.map(function(gr) {
        var rows = [], hidden = [];
        REG.rows.forEach(function(row) {
          if (row.group !== gr.id) return;
          if (view.mode === 'league' && row.teamOnly) return;
          if (view.mode === 'team' && row.applies && !row.applies(view.slug, C)) return;
          var list = pool.filter(function(e) {
            if (view.mode === 'league' && !row.own && !view.conf) {
              if (view.persp === 'fav' ? e.c.fav !== true : !e.c.home) return false;
            }
            return !!row.test(e.c, C);
          });
          var a = agg(list);
          // rows with fewer than 5 games stay hidden ("Not yet" on the league table)
          if (a.gp >= MIN_EDGE) rows.push({ row: row, agg: a });
          else if (a.gp && view.mode === 'league') hidden.push(row);
        });
        return { group: gr, rows: rows, hidden: hidden };
      }).filter(function(x) { return x.rows.length; });
    }
    // rows a team's upcoming game fits (the team page's "Tonight" spots)
    function nextFits(k, slug, gameId) {
      contexts(k, 'current');
      var c = upcoming[k + '|' + gameId + '|' + slug];
      if (!c) return [];
      return REG.rows.filter(function(row) {
        if (row.id === 'overall') return false;
        if (row.applies && !row.applies(slug, C)) return false;
        return !!row.test(c, C);
      });
    }
    // the rows a team's upcoming game fits (shown rows only: 5+ games) that
    // are real edges in one market -- the hub's Team to Watch: edge 1 = in
    // the team's favor, -1 = against it (the team page's 60% / 40% over 10+
    // games, or more than 5 units either way)
    // a row's name: a string, or a function of the segment's total cuts ("Low total (under 221.5)")
    function lab(row, k) { if (row.vs) return vsLabel(row); return typeof row.label === 'function' ? row.label(C, { cuts: cutsFor(k) }) : row.label; }
    function spots(k, slug, gameId, marketId) {
      var fit = {}, out = [];
      nextFits(k, slug, gameId).forEach(function(r) { fit[r.id] = 1; });
      var m = markets.filter(function(x) { return x.id === marketId; })[0] || markets[0];
      table(k, { mode: 'team', slug: slug }, 'current').forEach(function(G) {
        G.rows.forEach(function(x) {
          if (!fit[x.row.id]) return;
          var a = x.agg[m.id], d = a.a + a.b, u = m.pair ? Math.max(a.ua, a.ub) : a.ua, edge = 0;
          if ((m.pair ? a.na || a.nb : a.na) && Math.abs(u) > 5) edge = u > 0 ? 1 : -1;
          else if (d >= MIN_EDGE) edge = a.a / d >= 0.6 ? 1 : a.a / d <= 0.4 ? -1 : 0;
          if (edge) out.push({ label: lab(x.row, k), rec: a.a + '-' + a.b + (a.p ? '-' + a.p : ''), pct: d ? a.a / d : null, edge: edge });
        });
      });
      return out;
    }
    // the league table's standout row (the Stats Overview's Splits teaser and
    // the hub's Number): 10+ decided games, furthest from 50% in the first market
    function standout(k) {
      var m = markets[0], best = null;
      merged(table(k, { mode: 'league', persp: 'home' }, 'current')).forEach(function(G) {
        G.rows.forEach(function(x) {
          if (x.row.id === 'overall') return;
          var a = x.agg[m.id], d = a.a + a.b;
          if (d < 10) return;
          var sc = Math.abs(a.a / d - 0.5);
          if (!best || sc > best.sc) best = { sc: sc, label: lab(x.row, k), short: shortOf(x.row), rec: a.a + '-' + a.b + (m.pair || m.id === 'ml3' ? '' : '-' + a.p),
                                              pct: Math.round(100 * a.a / d), market: m.label, pctHead: m.pctHead, own: !!x.row.own };
        });
      });
      return best;
    }
    function tags(c) {
      var skip = { overall: 1, home: 1, away: 1 }, out = [], rows = REG.rows;
      VS.conf = confOf(c.team);
      rows.forEach(function(row, i) {
        if (skip[row.id] || row.teamOnly || !row.test(c, C)) return;
        if (row.applies && !row.applies(c.team, C)) return;
        if (!row.indent) { for (var j = i + 1; j < rows.length && rows[j].indent; j++) if (rows[j].test(c, C)) return; }
        out.push(shortOf(row));
      });
      return out;
    }

    // ---- state, URL ----
    var st = { k: null, market: null, persp: 'home', conf: '', mob: null, tonightOnly: false };
    if (src.url) {
      try {
        var q = new URLSearchParams(window.location.search);
        if (q.get('segment')) st.k = q.get('segment');
        if (q.get('market')) markets.forEach(function(m) { if (m.url === q.get('market')) st.market = m.id; });
      } catch (e) {}
    }
    function saveUrl() {
      if (!src.url) return;
      try {
        var u = new URL(window.location.href);
        if (src.segments.length > 1) u.searchParams.set('segment', st.k);
        u.searchParams.set('market', (markets.filter(function(m) { return m.id === st.market; })[0] || markets[0]).url);
        u.searchParams.delete('season');
        history.replaceState(null, '', u.toString());
      } catch (e) {}
    }

    // The Stats page's groups (Chris's spec): every registry group maps to
    // one of these, in this order; spread-size rows sit in Matchup.
    var GROUP_OF = { ha: 'Matchup', spread: 'Matchup', opp: 'Opponent', rank: 'Opponent', tip: 'Start time', drop: 'Start time',
                     ko: 'Start time', rest: 'Rest', prev: 'Previous game', goalie: 'Goalie', size: 'Total size' };
    var GROUP_ORDER = ['Matchup', 'Opponent', 'Start time', 'Rest', 'Previous game', 'Goalie', 'Total size'];
    function merged(groups) {
      var by = {}, extra = [];
      groups.forEach(function(G) {
        var name = GROUP_OF[G.group.id] || G.group.label;
        if (GROUP_ORDER.indexOf(name) === -1 && extra.indexOf(name) === -1) extra.push(name);
        var m = by[name] = by[name] || { name: name, rows: [], hidden: [], notes: [] };
        m.rows = m.rows.concat(G.rows); m.hidden = m.hidden.concat(G.hidden);
        if (G.group.note) m.notes.push(G.group.note);
      });
      return GROUP_ORDER.concat(extra).filter(function(n) { return by[n]; }).map(function(n) { return by[n]; });
    }

    function render(box, view) {
      if (!box) return;
      var k = st.k && src.segments.some(function(s) { return s.key === st.k; }) ? st.k : src.segments[0].key;
      st.k = k;
      if (!st.market || !markets.some(function(m) { return m.id === st.market; })) st.market = markets[0].id;
      var mode = 'current';
      var conf = view.mode === 'league' && REG.conferences ? st.conf : '';
      var v = view.mode === 'league' ? { mode: 'league', persp: st.persp, conf: conf, range: view.range } : view;
      var groups = merged(table(k, v, mode));
      var league = view.mode === 'league';
      // team view: the rows the team's next game fits ("Tonight")
      var FIT = {}, fits = !league && view.next ? nextFits(k, view.slug, view.next.id) : [];
      fits.forEach(function(r) { FIT[r.id] = 1; });
      var shownIds = {};
      groups.forEach(function(G) { G.rows.forEach(function(x) { shownIds[x.row.id] = 1; }); });
      if (!league && st.tonightOnly && view.next) {
        groups = groups.map(function(G) { return { name: G.name, rows: G.rows.filter(function(x) { return FIT[x.row.id]; }), hidden: [], notes: G.notes }; })
          .filter(function(G) { return G.rows.length; });
      }
      var sel = markets.filter(function(m) { return m.id === st.market; })[0];
      // the one control bar, pinned under the header: segment, market, the
      // page's time range (view.controls), then View as / conference; two
      // rows on phones
      function bar() {
        var b = '';
        if (src.segments.length > 1 && !view.noSeg) b += '<div class="seg-toggle" role="group" aria-label="Segment">' + src.segments.map(function(s) {
          return '<button class="seg-btn" data-sit-seg="' + s.key + '" aria-pressed="' + (s.key === k) + '">' + esc(s.label) + '</button>'; }).join('') + '</div>';
        if (markets.length > 1) b += '<div class="seg-toggle" role="group" aria-label="Market">' + markets.map(function(m) {
          return '<button class="seg-btn" data-sit-mk="' + m.id + '" aria-pressed="' + (m.id === st.market) + '">' + esc(m.label) + '</button>'; }).join('') + '</div>';
        var full = '';
        if (league && REG.conferences) full += '<select class="conf-select" data-sit-conf aria-label="Conference"><option value="">' + esc(REG.allLabel || 'All') + '</option>' +
          REG.conferences.map(function(c) { return '<option value="' + esc(c) + '"' + (c === conf ? ' selected' : '') + '>' + esc(confLabel(c)) + '</option>'; }).join('') + '</select>';
        if (league && !conf && REG.perspectives) full += '<div class="seg-toggle sit-persp" role="group" aria-label="View as"><span class="control-label">View as</span>' +
          REG.perspectives.map(function(p) { return '<button class="seg-btn" data-sit-persp="' + p[0] + '" aria-pressed="' + (st.persp === p[0]) + '">' + p[1] + '</button>'; }).join('') + '</div>';
        return '<div class="ob-stick sit-stick"><div class="sit-bar"><div class="sit-row1">' + b + '</div><div class="sit-full">' + (view.controls || '') + full + '</div></div></div>';
      }

      function recTxt(m, x) { return x.n ? x.a + '-' + x.b + (m.pair || m.id === 'ml3' ? (x.p ? '-' + x.p : '') : '-' + x.p) : '-'; }
      // Win % leaves ties and pushes out (2-0-4 is 100%), as in template.html /
      // sport.js winPct; Tie % is out of every game played.
      function decided(m, x) { return x.a + x.b; }
      function pctOf(m, x) { var d = decided(m, x); return d ? Math.round(100 * x.a / d) : null; }
      function tieOf(x) { var d = x.a + x.b + x.p; return d ? Math.round(100 * (x.p + (x.d || 0)) / d) : null; }
      var isSu = sel.id === 'ml3';   // Tie %: the 3-way view only
      // the units shown: the market's own, or the better side of a pair
      function unitsPick(m, x) {
        if (!m.pair) return { u: x.ua, n: x.na, pre: '' };
        if (!x.na && !x.nb) return { u: 0, n: 0, pre: '' };
        var useA = x.na && (!x.nb || x.ua >= x.ub);
        return useA ? { u: x.ua, n: x.na, pre: m.pair[0] + ' ' } : { u: x.ub, n: x.nb, pre: m.pair[1] + ' ' };
      }
      // a real edge: a 60%+ (or 40% and under) win / cover rate over 10+
      // games, ties and pushes left out, or units beyond +/-5;
      // 1 = green, -1 = red, 0 = neutral gray
      function edgeOf(m, x) {
        var d = x.a + x.b, up = unitsPick(m, x);
        if (up.n && Math.abs(up.u) > 5) return up.u > 0 ? 1 : -1;
        if (d >= MIN_EDGE) { var p = 100 * x.a / d; return p >= 60 ? 1 : p <= 40 ? -1 : 0; }
        return 0;
      }
      function unitsOf(m, x, tone) {
        if (m.pair && REG.pairUnits === 'both' && (x.na || x.nb)) return '<span class="sit-both">' + pill(x.ua, x.na, m.pair[0] + ' ', tone) + pill(x.ub, x.nb, m.pair[1] + ' ', tone) + '</span>';
        var up = unitsPick(m, x);
        return pill(up.u, up.n, up.pre, tone);
      }
      var PER_TEAM = false;
      function perTeam(a) { if (a.gp > a.games) { PER_TEAM = true; return '<sup class="st-mark">*</sup>'; } return ''; }
      var TONIGHT_TAG = '<span class="sit-tn">Tonight</span>';
      function labelCell(row, a, tone) {
        return '<td class="sit-label' + (row.indent ? ' ind' : '') + '"><span class="sit-name">' + esc(lab(row, k)) + '</span>' + (FIT[row.id] ? ' ' + TONIGHT_TAG : '') + '</td>';
      }
      function cells(row, a) {
        var x0 = a[sel.id], p = pctOf(sel, x0), tone = edgeOf(sel, x0);
        var mark = lineShortSit(a) ? '<sup class="st-mark">&dagger;</sup>' : '';
        if (lineShortSit(a)) MARKED = true;
        var h = labelCell(row, a, tone).replace(/<\/td>$/, perTeam(a) + '</td>');   // no GP column (Chris, Nov 29)
        h += '<td class="num mono sit-sel">' + recTxt(sel, x0) + mark + '</td>' +
          '<td class="num"><div class="pct-cell' + (tone > 0 ? ' edge-pos' : tone < 0 ? ' edge-neg' : '') + '"><div class="pct-bar"><span style="width:' + (p || 0) + '%"></span></div><span class="pct-num mono">' + (p == null ? '-' : p + '%') + '</span></div></td>' +
          (isSu ? '<td class="num mono">' + (tieOf(x0) == null ? '-' : tieOf(x0) + '%') + '</td>' : '') +
          '<td class="num">' + unitsOf(sel, x0, tone) + '</td>';
        return h;
      }
      var MARKED = false;
      var ncol = 4 + (isSu ? 1 : 0);
      // fixed column widths, so every group's card lines up
      var cols = '<colgroup><col class="sc-l"><col class="sc-rec"><col class="sc-pct">' + (isSu ? '<col class="sc-tie">' : '') + '<col class="sc-u"></colgroup>';
      var thead = '<tr><th class="sit-label">Split</th><th class="num">' + esc(sel.head) + '</th><th class="num">' + esc(sel.pctHead) +
        '</th>' + (isSu ? '<th class="num">Tie %</th>' : '') + '<th class="num">Units</th></tr>';
      function mobRows(G) {
        return G.rows.map(function(x) {
          var a = x.agg, x0 = a[sel.id], p = pctOf(sel, x0), tone = edgeOf(sel, x0);
          return '<details class="sit-mrow' + (FIT[x.row.id] ? ' sit-on' : '') + '" id="sit-m-' + esc(x.row.id) + '"><summary><span class="sit-mlabel' + (x.row.indent ? ' ind' : '') + '">' + esc(shortOf(x.row)) + (FIT[x.row.id] ? ' ' + TONIGHT_TAG : '') + '</span>' +
            '<span class="mono sit-mrec">' + recTxt(sel, x0) + '</span><span class="sit-mval">' + (sel.id === 'su' ? '<span class="mono">' + (p == null ? '-' : p + '%') + '</span>' : unitsOf(sel, x0, tone)) +
            '</span><span class="sit-chev" aria-hidden="true">&#9662;</span></summary>' +
            '<div class="sit-mbody"><p class="sit-mname">' + esc(lab(x.row, k)) + '</p>' +
              '<div class="pct-cell' + (tone > 0 ? ' edge-pos' : tone < 0 ? ' edge-neg' : '') + '"><div class="pct-bar"><span style="width:' + (p || 0) + '%"></span></div><span class="pct-num mono">' + (p == null ? '-' : p + '%') + '</span></div>' +
              '<div class="sit-m3">' + markets.map(function(m) { var xx = a[m.id]; return '<div><b>' + esc(m.label) + '</b><span class="mono">' + recTxt(m, xx) + '</span>' + unitsOf(m, xx, edgeOf(m, xx)) + '</div>'; }).join('') + '</div>' +
              (lineShortSit(a) ? '<div class="sit-mfoot"><sup class="st-mark">&dagger;</sup></div>' : '') + '</div></details>';
        }).join('');
      }
      var tip = esc(REG.foot || 'Records count every game; units count only games with saved closing odds, 1 unit at the closing price (spreads and totals at -110 when only the line was saved).') +
        ' Rows under ' + MIN_EDGE + ' games stay hidden. ' +
        '&ldquo;Per team&rdquo; rows count each team&rsquo;s game, so one game can count twice. Green and red mark real edges: 60%+ (or 40% and under) over ' + MIN_EDGE + '+ games, or more than 5 units either way.';
      var html = '<div class="st-sec sit"><div class="st-sec-head"><h2>Situational Results <button type="button" class="info-tip" aria-label="About Situational Results" data-tip-title="Situational Results">i<span class="tip-bubble" role="tooltip">' + tip + '</span></button></h2>' +
        '</div>' + bar() + (view.line || '') +
        (st.comboMsg ? '<p class="sit-combo">Combining filters is a Premium feature: one at a time for now.</p>' : '');
      if (!league && view.next) {
        var tonightLocked = src.tonightLocked && src.tonightLocked();
        html += '<div class="sit-spots"><p><b>' + esc(view.next.label) + ':</b> ' + (fits.length ? fits.map(function(r) {
            return shownIds[r.id] ? '<a href="#sit-r-' + esc(r.id) + '" data-sit-jump="' + esc(r.id) + '">' + esc(shortOf(r)) + '</a>' : esc(shortOf(r));
          }).join(' &middot; ') : 'no situations yet') + '</p>' +
          '<button type="button" class="seg-btn sit-tonly" data-sit-tonight aria-pressed="' + st.tonightOnly + '"' + (tonightLocked ? ' disabled title="Premium"' : '') + '>Tonight only' + (tonightLocked ? ' &#128274;' : '') + '</button></div>';
      }
      if (!groups.length) html += '<div class="sit-notyet">' + (st.tonightOnly ? 'None of tonight&rsquo;s situations has 5+ games yet.' : 'No games in these splits yet.') + '</div>';
      html += groups.map(function(G) {
        var id = 'sit-g-' + G.name.toLowerCase().replace(/[^a-z]+/g, '-');
        var tbl = '<div class="sit-desk' + (REG.mobileList ? '' : ' sit-scroll') + '"><div class="sit-wrap"><table class="sit-table">' + cols + '<thead>' + thead + '</thead><tbody>' +
          G.rows.map(function(x) { return '<tr id="sit-r-' + esc(x.row.id) + '"' + (FIT[x.row.id] ? ' class="sit-on"' : '') + '>' + cells(x.row, x.agg) + '</tr>'; }).join('') +
          (G.hidden.length ? '<tr class="sit-notyet"><td colspan="' + ncol + '">Not yet: ' + G.hidden.map(function(r) { return esc(lab(r, k)); }).join(' &middot; ') + '</td></tr>' : '') +
          '</tbody></table></div></div>';
        var mob = REG.mobileList ? '<div class="sit-mob">' + mobRows(G) +
          (G.hidden.length ? '<div class="sit-notyet">Not yet: ' + G.hidden.map(function(r) { return esc(shortOf(r)); }).join(' &middot; ') + '</div>' : '') + '</div>' : '';
        return '<section class="st-card sit-gsec" id="' + id + '"><div class="st-head"><h4>' + esc(G.name) + '</h4></div>' + tbl + mob + '</section>';
      }).join('') + (PER_TEAM ? '<p class="st-foot"><sup>*</sup> Per team: each team&rsquo;s game counts, so one game can count twice.</p>' : '') +
        (MARKED ? '<p class="st-foot"><sup>&dagger;</sup> Some games had no line for this market (books don&rsquo;t always post it, e.g. a 1H moneyline on a big favorite), so they aren&rsquo;t counted.</p>' : '') + '</div>';
      var locked = league && src.locked && src.locked();
      box.className = 'adv-section' + (locked ? ' locked' : '');
      box.innerHTML = html + (locked && src.lockHtml ? src.lockHtml() : '');
      st.comboMsg = false;
      // every bar changes every section, keeping the clicked section where it was
      function on(sel2, ev, fn) {
        box.querySelectorAll(sel2).forEach(function(el) {
          el['on' + ev] = function() {
            var sec = el.closest('.sit-gsec'), keep = sec ? { id: sec.id, top: sec.getBoundingClientRect().top } : null;
            var was = { persp: st.persp, conf: st.conf };
            var segChange = fn(el);
            // premium: one Splits filter at a time (time range, View as, conference)
            if (league && src.comboLocked && src.comboLocked() && (view.range ? 1 : 0) + (st.persp !== 'home' ? 1 : 0) + (st.conf ? 1 : 0) > 1) {
              st.persp = was.persp; st.conf = was.conf; st.comboMsg = true;
            }
            saveUrl();
            if (segChange && src.onSeg && src.onSeg(st.k, sec) !== false) return;
            render(box, view);
            var again = keep && document.getElementById(keep.id);
            if (again) window.scrollBy(0, again.getBoundingClientRect().top - keep.top);
          };
        });
      }
      on('[data-sit-seg]', 'click', function(b) { st.k = b.getAttribute('data-sit-seg'); return true; });
      on('[data-sit-mk]', 'click', function(b) { st.market = b.getAttribute('data-sit-mk'); });
      on('[data-sit-persp]', 'click', function(b) { st.persp = b.getAttribute('data-sit-persp'); });
      on('[data-sit-conf]', 'change', function(s) { st.conf = s.value; });
      on('[data-sit-tonight]', 'click', function() { st.tonightOnly = !st.tonightOnly; });
      if (view.after) view.after(box);
      // a spot link opens its row (on phones, the row's card) and scrolls to it
      box.querySelectorAll('[data-sit-jump]').forEach(function(a) {
        a.onclick = function(e) {
          var id = a.getAttribute('data-sit-jump'), m = document.getElementById('sit-m-' + id), d = document.getElementById('sit-r-' + id);
          var el = m && m.offsetParent ? m : d;
          if (!el) return;
          e.preventDefault();
          if (el.tagName === 'DETAILS') el.open = true;
          el.scrollIntoView({ block: 'center', behavior: 'smooth' });
        };
      });
    }
    // the How to read box's glossary: every group's rows and what each means
    // (the definitions live here, not under the rows)
    // defs: the Live definitions (assets/definitions.json): a row the
    // Definitions tab knows shows its Live text, or none while it isn't Live
    function glossary(k, defs) {
      var notes = [], by = {}, order = [];
      REG.groups.forEach(function(G) { if (G.note) notes.push(G.note); });
      REG.rows.forEach(function(row) {
        if (!row || !row.def || row.teamOnly) return;
        var name = GROUP_OF[row.group] || ((REG.groups.filter(function(G) { return G.id === row.group; })[0] || {}).label) || '';
        if (!by[name]) { by[name] = []; order.push(name); }
        var own = typeof row.def === 'function' ? row.def(C, { cuts: cutsFor(k) }) : row.def, id = 'split:' + row.id;
        // a row whose wording depends on the season (total cuts) keeps its own
        var said = !defs || typeof row.def === 'function' || (defs.known || []).indexOf(id) === -1 ? own : ((defs.live || {})[id] || {}).short || '';
        by[name].push('<dt>' + esc(lab(row, k)) + '</dt><dd>' + esc(said) + '</dd>');
      });
      return '<div class="htr-gloss"><h3>Glossary</h3>' + notes.map(function(n) { return '<p>' + esc(n) + '</p>'; }).join('') +
        order.map(function(n) { return '<h4>' + esc(n) + '</h4><dl>' + by[n].join('') + '</dl>'; }).join('') + '</div>';
    }
    // ---- the team page's Situational Results (Chris's Team page spec):
    // desktop one wide table, SPLIT · GP · a column per market ("54% +1.20u
    // (13-11)"), rows under MATCHUP · OPPONENT · SCHEDULE · BOUNCE-BACK, then
    // the DAY OF WEEK strip; phones: market pills, one market at a time.
    // "All splits" / "Next game" toggle: the rows the next game fits get a dot
    // and bold text, the rest dim. view = {slug, cols: [{k, id, head, short,
    // priced}], segs ([{key, label}] or null), onSeg(k), next ({id, label,
    // dow} or null), note (the line under the title, e.g. "2026 season · final")}
    var TEAM_GROUP = { ha: 'Matchup', spread: 'Matchup', size: 'Matchup', opp: 'Opponent', rank: 'Opponent',
                       tip: 'Schedule', drop: 'Schedule', ko: 'Schedule', rest: 'Schedule', prev: 'Bounce-back' };
    var TEAM_ORDER = ['Matchup', 'Opponent', 'Schedule', 'Bounce-back'];
    // DAY OF WEEK: the days the sport plays (football: its week, Thursday first), else Monday first
    var DAY_NAME = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    var PLAYS = { nfl: [4, 6, 0, 1], ncaaf: [2, 3, 4, 5, 6] }[src.sport] || [1, 2, 3, 4, 5, 6, 0];
    var DOW = PLAYS.map(function(d) { return [d, DAY_NAME[d]]; });
    var ts = { col: 0, next: false };
    // REST strips (team pages and the Splits page), per sport (Stats
    // consistency spec): football counts the days since the last game, the
    // rest the days off (rest days = days between games minus 1). One strip
    // for the team, one for the opponent, in the selected market; under 5
    // games a cell shows "-" with its record; the next game's cell (team
    // pages) gets the purple outline.
    function between(lo, hi) { return function(d) { return d >= lo && d <= hi; }; }
    var DAILY_REST = { field: 'restDays', cells: [['Back-to-back', between(0, 0)], ['1 day', between(1, 1)], ['2 days', between(2, 2)], ['3+ days', between(3, 999)]],
      def: 'Back-to-back: played the day before (0 days off) · 1 day, 2 days, 3+ days: days off since the last game.' };
    var REST = {
      nfl: { field: 'rest', cells: [['Short week', between(0, 5)], ['Normal', between(6, 7)], ['Extra rest', between(8, 999)]],
             def: 'Short week: under 6 days since the last game (e.g. Thursday after Sunday) · Normal: 6-7 days · Extra rest: 8+ days, incl. after a bye.' },
      ncaaf: { field: 'rest', cells: [['Short week', between(0, 5)], ['Normal', between(6, 8)], ['Extra rest', between(9, 999)]],
               def: 'Short week: under 6 days since the last game · Normal: 6-8 days · Extra rest: 9+ days, incl. after a bye.' },
      ncaab: { field: 'restDays', cells: [['1 day', between(-1, 1)], ['2-3 days', between(2, 3)], ['4+ days', between(4, 999)]],
               def: '1 day: 1 day off or fewer since the last game · 2-3 days · 4+ days off.' },
      mlb: { field: 'restDays', cells: [['No off day', between(-1, 0)], ['After an off day', between(1, 999)]],
             def: 'No off day: played the day before (or earlier the same day) · After an off day: 1 or more days off.' },
      ncaabase: { field: 'restDays', cells: [['No off day', between(-1, 0)], ['After an off day', between(1, 999)]],
                  def: 'No off day: played the day before (or earlier the same day) · After an off day: 1 or more days off.' },
    }[src.sport] || DAILY_REST;
    var OPP_FIELD = { rest: 'oppRest', restDays: 'oppRestDays' };
    // on team pages the strips replace these rows
    var TEAM_SKIP = { tb2b: 1, nb2b: 1, b2b2: 1 };
    // one Day of week / Rest tile: label, %, record (the sample size), units
    // (priced markets); tag: the team page's "Next game" chip
    function dayTile(label, x, p, rec, units, on, tag) {
      return '<div class="ts-day' + (on ? ' ts-today' : '') + '"><span class="ts-dl">' + esc(label) + '</span>' + (tag ? '<span class="sit-tn">' + tag + '</span>' : '') +
        '<span class="ts-dp">' + (p == null ? '-' : p + '%') + '</span><span class="ts-dr">' + (x.n ? rec : '') + '</span>' + (units || '') + '</div>';
    }
    // what the % leaves out, by market
    function pctNote(id) { return id === 'su' ? ' Ties don’t count in the %.' : id === 'ats' || id === 'tot' ? ' Pushes don’t count in the %.' : ''; }
    // the team's name for a sentence: the name on desktop, the code on phones
    function possessive(n) { return esc(n) + (/s$/i.test(n) ? '’' : '’s'); }
    function nameHtml2(nm) { return nm ? '<span class="ts-nm-d">' + possessive(nm.d) + '</span><span class="ts-nm-m">' + possessive(nm.m) + '</span> ' : ''; }
    function restHtml(pool, m, mHead, next, pctOf, recOf, unitsOf, intro) {
      function strip(label, field) {
        var nv = next ? next[field] : null;
        return '<p class="ts-rl">' + esc(label) + '</p><div class="ts-strip ts-strip-' + REST.cells.length + '">' + REST.cells.map(function(cell) {
          var a = agg(pool.filter(function(e) { return e.c[field] != null && cell[1](e.c[field]); }), [m]), x = a[m.id], p = pctOf(x);
          return dayTile(cell[0], x, a.gp >= MIN_EDGE ? p : null, recOf(m.id, x), a.gp >= MIN_EDGE && unitsOf ? unitsOf(x) : '', nv != null && cell[1](nv));
        }).join('') + '</div>';
      }
      return '<div class="ts-dow ts-rest"><div class="ts-dow-head"><span class="ts-gl">Rest</span><span class="ts-dow-m">' + esc(mHead || '') + '</span></div>' +
        (intro ? '<p class="ts-note">' + intro + '</p>' : '') +
        strip('Team rest', REST.field) + strip('Opponent rest', OPP_FIELD[REST.field]) + '<p class="ts-note">' + esc(REST.def) + ' Opponent rest: the same buckets for the other team.</p></div>';
    }
    function teamView(box, view) {
      if (!box) return;
      var cols = view.cols.filter(function(c) { return MARKETS[c.id]; });
      if (!cols.length) { box.innerHTML = ''; return; }
      if (ts.col >= cols.length) ts.col = 0;
      var ms = cols.map(function(c) { var o = {}; for (var x in MARKETS[c.id]) o[x] = MARKETS[c.id][x]; o.id = c.id; return o; });
      // the team's games, per segment
      var pools = {};
      cols.forEach(function(c) {
        if (!pools[c.k]) pools[c.k] = contexts(c.k, 'current').filter(function(e) { return e.c.team === view.slug && e.c.season === 'current'; });
      });
      var k0 = cols[0].k;
      var FIT = {};
      if (view.next) nextFits(k0, view.slug, view.next.id).forEach(function(r) { FIT[r.id] = 1; });
      // one aggregate per column: {colIndex: x}
      function aggRow(test) {
        var out = { gp: 0, x: [] };
        cols.forEach(function(c, i) {
          var a = agg(pools[c.k].filter(test), [ms[i]]);
          if (c.k === k0 && !out.gpSet) { out.gp = a.gp; out.gpSet = true; }
          out.x.push(a[c.id]);
        });
        return out;
      }
      function pctOf(x) { var d = x.a + x.b; return d ? Math.round(100 * x.a / d) : null; }
      function recOf(id, x) {
        if (!x.n) return '-';
        if (id === 'ml3') return x.a + '-' + (x.b - x.d) + '-' + x.d;
        if (id === 'su' || id === 'ats') return x.a + '-' + x.b + '-' + x.p;
        return x.a + '-' + x.b;
      }
      function unitsOf(c, x) {
        if (!c.priced || !x.na) return '';
        var r = Math.round(x.ua * 100) / 100;
        return ' <span class="ts-u ' + (r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid') + '">' + fmtU(r) + '</span>';
      }
      function cellHtml(c, x) {
        var p = pctOf(x);
        if (!x.n) return '<span class="ts-dash">-</span>';
        return '<span class="ts-pct">' + (p == null ? '-' : p + '%') + '</span>' + unitsOf(c, x) + ' <span class="ts-rec">(' + recOf(c.id, x) + ')</span>';
      }
      // the rows, in the four groups
      var groups = {};
      REG.rows.forEach(function(row) {
        // leagueOnly: the rest rows the Rest strips cover (the league Splits page keeps them)
        if (row.id === 'overall' || TEAM_SKIP[row.id] || row.leagueOnly) return;
        var name = TEAM_GROUP[row.group];
        if (!name) return;
        if (row.applies && !row.applies(view.slug, C)) return;
        var a = aggRow(function(e) { return !!row.test(e.c, C); });
        if (a.gp < MIN_EDGE) return;   // rows under MIN_EDGE games stay hidden
        (groups[name] = groups[name] || []).push({ row: row, a: a });
      });
      var names = TEAM_ORDER.filter(function(n) { return groups[n]; });
      var nextOn = ts.next && view.next;
      function rowCls(row) { return nextOn ? (FIT[row.id] ? ' ts-fit' : ' ts-dim') : ''; }
      function nameHtml(row, a) {
        return '<span class="ts-name">' + (nextOn && FIT[row.id] ? '<i class="ts-dot" aria-hidden="true"></i>' : '') + esc(lab(row, k0)) + '</span>';
      }
      var sel = cols[ts.col];
      function pills(cls) {
        return '<div class="seg-toggle ' + cls + '" role="group" aria-label="Market">' + cols.map(function(c, i) {
          return '<button class="seg-btn" data-ts-col="' + i + '" aria-pressed="' + (i === ts.col) + '">' + esc(c.short) + '</button>'; }).join('') + '</div>';
      }
      var h = '';
      var ctl = '';
      if (view.segs && view.segs.length > 1) ctl += '<div class="seg-toggle" role="group" aria-label="Segment">' + view.segs.map(function(s) {
        return '<button class="seg-btn" data-ts-seg="' + s.key + '" aria-pressed="' + (s.key === k0) + '">' + esc(s.label) + '</button>'; }).join('') + '</div>';
      if (view.next) ctl += '<div class="seg-toggle" role="group" aria-label="Which splits"><button class="seg-btn" data-ts-next="0" aria-pressed="' + !nextOn + '">All splits</button>' +
        '<button class="seg-btn" data-ts-next="1" aria-pressed="' + !!nextOn + '">' + esc(view.next.label) + '</button></div>';
      if (ctl) h += '<div class="ts-ctl">' + ctl + '</div>';
      h += pills('ts-pills-phone');
      if (!names.length) h += '<p class="ts-none">No splits with 5 or more games yet.</p>';
      // desktop: one wide table
      // no GP column (Chris, Nov 29)
      var thead = '<tr><th class="ts-l">Split</th>' + cols.map(function(c) { return '<th class="num">' + esc(c.head) + '</th>'; }).join('') + '</tr>';
      var body = names.map(function(n) {
        return '<tr class="ts-grp"><th colspan="' + (cols.length + 1) + '"><span class="ts-gl">' + esc(n) + '</span></th></tr>' + groups[n].map(function(x) {
          return '<tr class="ts-row' + rowCls(x.row) + '"><td class="ts-l">' + nameHtml(x.row, x.a) + '</td>' +
            cols.map(function(c, i) { return '<td class="num">' + cellHtml(c, x.a.x[i]) + '</td>'; }).join('') + '</tr>';
        }).join('');
      }).join('');
      if (names.length) h += '<div class="ts-desk"><table class="ts-table"><thead>' + thead + '</thead><tbody>' + body + '</tbody></table></div>';
      // phones: the selected market only
      if (names.length) h += '<div class="ts-mob">' + names.map(function(n) {
        return '<p class="ts-gl">' + esc(n) + '</p><ul class="ts-list">' + groups[n].map(function(x) {
          return '<li class="ts-row' + rowCls(x.row) + '"><span class="ts-lcell">' + nameHtml(x.row, x.a) + '</span>' +
            '<span class="ts-val">' + cellHtml(sel, x.a.x[ts.col]) + '</span></li>';
        }).join('') + '</ul>';
      }).join('') + '</div>';
      // DAY OF WEEK: the days the sport plays, the selected market; the next game's day gets the Next game tag
      var nd = view.next && view.next.dow != null ? view.next.dow : null, m0 = ms[ts.col], nm = nameHtml2(view.name);
      function tileUnits(x) { return unitsOf(sel, x).replace(/^ /, '').replace('class="ts-u', 'class="ts-u ts-du'); }
      var strip = DOW.map(function(d) {
        var x = agg(pools[sel.k].filter(function(e) { return e.c.dow === d[0]; }), [m0])[sel.id];
        return dayTile(d[1], x, pctOf(x), recOf(sel.id, x), tileUnits(x), d[0] === nd);
      }).join('');
      h += '<div class="ts-dow"><div class="ts-dow-head"><span class="ts-gl">Day of week</span>' + pills('ts-pills-desk') + '<span class="ts-dow-m">' + esc(sel.head) + '</span></div>' +
        '<p class="ts-note">' + nm + esc(sel.short) + ' record by day of the week.' + pctNote(sel.id) + '</p><div class="ts-strip ts-strip-dow">' + strip + '</div></div>';
      var nextCtx = view.next ? upcoming[sel.k + '|' + view.next.id + '|' + view.slug] : null;
      h += restHtml(pools[sel.k], m0, sel.head, nextCtx, pctOf, recOf, tileUnits, nm + esc(sel.short) + ' record by rest.' + pctNote(sel.id));
      box.innerHTML = h;
      box.querySelectorAll('[data-ts-col]').forEach(function(b) { b.onclick = function() { ts.col = +b.getAttribute('data-ts-col'); teamView(box, view); }; });
      box.querySelectorAll('[data-ts-next]').forEach(function(b) { b.onclick = function() { ts.next = b.getAttribute('data-ts-next') === '1'; teamView(box, view); }; });
      box.querySelectorAll('[data-ts-seg]').forEach(function(b) { b.onclick = function() { if (view.onSeg) view.onSeg(b.getAttribute('data-ts-seg')); }; });
    }
    // ---- the Splits page (league): the team page's layout. Desktop: one wide
    // table, every market side by side ("% (record)", units in priced
    // columns), rows under MATCHUP · OPPONENT · START TIME · REST · PREVIOUS
    // GAME, then the DAY OF WEEK strip; phones: market pills, GP · % (record)
    // · units. Team rows count each team in the spot; matchup-wide rows
    // (division game, either team off a loss...) count the home team's side.
    // view = {range, controls, line, after(box), segs, onSeg(k)}
    var LEAGUE_GROUP = { ha: 'Matchup', spread: 'Matchup', size: 'Matchup', opp: 'Opponent', rank: 'Opponent',
                         tip: 'Start time', drop: 'Start time', ko: 'Start time', rest: 'Rest', prev: 'Previous game' };
    var LEAGUE_ORDER = ['Matchup', 'Opponent', 'Start time', 'Rest', 'Previous game'];
    // the league's side rows: Home team, Favorite, Team with more rest (their
    // mirrors, Away / Underdog / Tired, say the same thing from the other side)
    var LEAGUE_NAME = { home: 'Home team', fav: 'Favorite', rested: 'Team with more rest', radv: 'Team with more rest', restadv: 'Team with more rest' };
    function leagueSkip(id) { return { away: 1, dog: 1, tired: 1, rdis: 1, restdis: 1 }[id] || /^ds?\d+$/.test(id); }
    var LEAGUE_EXTRA = [
      { id: 'better', label: 'Better record team', short: 'Better record', group: 'opp', own: true, def: 'The team with the better win % going into the game.',
        test: function(c) { var a = c.w + c.l, b = c.oppW + c.oppL; return a && b && c.w / a > c.oppW / b; } }
    ];
    var lg = { col: 0 };
    function leagueView(box, view) {
      if (!box) return;
      var k = st.k && src.segments.some(function(s) { return s.key === st.k; }) ? st.k : src.segments[0].key;
      st.k = k;
      var conf = REG.conferences ? st.conf : '';
      var pool = contexts(k, 'current');
      if (conf) pool = pool.filter(function(e) { return e.c.teamConf === conf; });
      var R = view.range;
      if (R) pool = R.none ? [] : pool.filter(function(e) {
        return R.post != null ? !!e.c.g.post === R.post : R.wk ? e.c.g.wk === R.wk : e.c.date >= R.from && e.c.date <= R.to;
      });
      var ms = markets.filter(function(m) { return m.label; });
      if (lg.col >= ms.length) lg.col = 0;
      // a market with no games in this segment (MLB's F5 markets on the 1st inning): the first one that has some
      function has(i) { return pool.some(function(e) { return e.r[ms[i].id] != null; }); }
      if (!has(lg.col)) for (var mi = 0; mi < ms.length; mi++) if (has(mi)) { lg.col = mi; break; }
      var priced = ms.map(function(m) { return pool.some(function(e) { return e.r[m.id + 'U'] != null || e.r[m.id + 'A'] != null; }); });
      function pctOf(x) { var d = x.a + x.b; return d ? Math.round(100 * x.a / d) : null; }
      function recOf(id, x) {
        if (!x.n) return '-';
        if (id === 'ml3') return x.a + '-' + (x.b - x.d) + '-' + x.d;
        if (id === 'su' || id === 'ats') return x.a + '-' + x.b + '-' + x.p;
        return x.a + '-' + x.b;
      }
      function unitsOf(i, x) {
        if (!priced[i] || !x.na) return '';
        var r = Math.round(x.ua * 100) / 100;
        return ' <span class="ts-u ' + (r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid') + '">' + fmtU(r) + '</span>';
      }
      function cellHtml(i, x) {
        if (!x.n) return '<span class="ts-dash">-</span>';
        var p = pctOf(x);
        return '<span class="ts-pct">' + (p == null ? '-' : p + '%') + '</span>' + unitsOf(i, x) + ' <span class="ts-rec">(' + recOf(ms[i].id, x) + ')</span>';
      }
      var PER = false, groups = {};
      REG.rows.concat(LEAGUE_EXTRA).forEach(function(row) {
        if (row.id === 'overall' || row.teamOnly || leagueSkip(row.id)) return;
        var name = LEAGUE_GROUP[row.group];
        if (!name) return;
        var a = agg(pool.filter(function(e) { return (row.own || e.c.home) && !!row.test(e.c, C); }), ms);
        if (a.gp < MIN_EDGE) return;
        if (a.gp > a.games) PER = true;
        (groups[name] = groups[name] || []).push({ row: row, a: a });
      });
      var names = LEAGUE_ORDER.filter(function(n) { return groups[n]; });
      function nameHtml(row, a) {
        return '<span class="ts-name">' + esc(LEAGUE_NAME[row.id] || lab(row, k)) + (a.gp > a.games ? '<sup class="st-mark">*</sup>' : '') + '</span>';
      }
      function pills(cls) {
        return '<div class="seg-toggle ' + cls + '" role="group" aria-label="Market">' + ms.map(function(m, i) {
          return '<button class="seg-btn" data-lg-col="' + i + '" aria-pressed="' + (i === lg.col) + '">' + esc(m.label) + '</button>'; }).join('') + '</div>';
      }
      var ctl = '';
      if (src.segments.length > 1) ctl += '<div class="seg-toggle" role="group" aria-label="Segment">' + src.segments.map(function(s) {
        return '<button class="seg-btn" data-lg-seg="' + s.key + '" aria-pressed="' + (s.key === k) + '">' + esc(s.label) + '</button>'; }).join('') + '</div>';
      if (REG.conferences) ctl += '<select class="conf-select" data-lg-conf aria-label="Conference"><option value="">' + esc(REG.allLabel || 'All') + '</option>' +
        REG.conferences.map(function(c) { return '<option value="' + esc(c) + '"' + (c === conf ? ' selected' : '') + '>' + esc(confLabel(c)) + '</option>'; }).join('') + '</select>';
      var h = '<div class="st-sec sit"><div class="st-sec-head"><h2>Situational Results</h2></div>' +
        '<div class="ob-stick sit-stick"><div class="sit-bar"><div class="sit-row1">' + ctl + '</div><div class="sit-full">' + (view.controls || '') + '</div></div></div>' + (view.line || '');
      h += '<div class="lg-body">' + pills('ts-pills-phone');
      if (!names.length) h += '<p class="ts-none">No splits with 5 or more games yet.</p>';
      // no GP column (Chris, Nov 29)
      var thead = '<tr><th class="ts-l">Split</th>' + ms.map(function(m) { return '<th class="num">' + esc(m.label) + '</th>'; }).join('') + '</tr>';
      if (names.length) h += '<div class="ts-desk"><table class="ts-table"><thead>' + thead + '</thead><tbody>' + names.map(function(n) {
        return '<tr class="ts-grp"><th colspan="' + (ms.length + 1) + '"><span class="ts-gl">' + esc(n) + '</span></th></tr>' + groups[n].map(function(x) {
          return '<tr class="ts-row"><td class="ts-l">' + nameHtml(x.row, x.a) + '</td>' +
            ms.map(function(m, i) { return '<td class="num">' + cellHtml(i, x.a[m.id]) + '</td>'; }).join('') + '</tr>';
        }).join('');
      }).join('') + '</tbody></table></div>';
      var sel = ms[lg.col];
      if (names.length) h += '<div class="ts-mob">' + names.map(function(n) {
        return '<p class="ts-gl">' + esc(n) + '</p><ul class="ts-list">' + groups[n].map(function(x) {
          return '<li class="ts-row"><span class="ts-lcell">' + nameHtml(x.row, x.a) + '</span>' +
            '<span class="ts-val">' + cellHtml(lg.col, x.a[sel.id]) + '</span></li>';
        }).join('') + '</ul>';
      }).join('') + '</div>';
      // DAY OF WEEK: the days the sport plays, in the selected market (home team's side); today outlined
      var td = etParts(new Date().toISOString()).dow, si = lg.col;
      function tileUnits(x) { return unitsOf(si, x).replace(/^ /, '').replace('class="ts-u', 'class="ts-u ts-du'); }
      var strip = DOW.map(function(d) {
        var x = agg(pool.filter(function(e) { return e.c.home && e.c.dow === d[0]; }), [sel])[sel.id];
        return dayTile(d[1], x, pctOf(x), recOf(sel.id, x), tileUnits(x), d[0] === td);
      }).join('');
      h += '<div class="ts-dow"><div class="ts-dow-head"><span class="ts-gl">Day of week</span>' + pills('ts-pills-desk') + '<span class="ts-dow-m">' + esc(sel.pctHead || '') + '</span></div><div class="ts-strip ts-strip-dow">' + strip + '</div></div>';
      // REST: every team's side (the team, then its opponent)
      h += restHtml(pool, sel, sel.pctHead, null, pctOf, recOf, tileUnits) + '</div>';
      h += (PER ? '<p class="st-foot"><sup>*</sup> Per team: each team&rsquo;s game counts, so one game can count twice.</p>' : '') + '<p class="st-foot">Team rows count each team in the spot; matchup-wide rows and the day strip count the home team&rsquo;s side, the rest strips every team&rsquo;s. Units count games with a saved price.</p></div>';
      var locked = src.locked && src.locked();
      box.className = 'adv-section' + (locked ? ' locked' : '');
      box.innerHTML = h + (locked && src.lockHtml ? src.lockHtml() : '');
      box.querySelectorAll('[data-lg-col]').forEach(function(b) { b.onclick = function() { lg.col = +b.getAttribute('data-lg-col'); leagueView(box, view); }; });
      box.querySelectorAll('[data-lg-seg]').forEach(function(b) { b.onclick = function() { st.k = b.getAttribute('data-lg-seg'); if (!(src.onSeg && src.onSeg(st.k, null) !== false)) leagueView(box, view); }; });
      var cs = box.querySelector('[data-lg-conf]');
      if (cs) cs.onchange = function() { st.conf = cs.value; saveUrl(); leagueView(box, view); };
      if (view.after) view.after(box);
    }
    // ---- THE BOARD: Situational Results from the shared definition
    // (assets/splits/sections.js, Chris's Splits rebuild, Nov 30). One
    // renderer for the league Splits page (view.mode 'league'), team pages
    // (view.mode 'team', view.slug) and anything that passes a filter
    // (view.filter(e) => bool: a conference, a matchup). 5 sections of
    // sub-cards; Sides (spread / moneyline / puck line / run line / 3-way) or
    // Totals (O/U, BTTS, NRFI). Every cell carries the record, the % and the
    // units; the page's % / Units pills switch them with one attribute
    // (data-sxv on any ancestor), so nothing is recomputed.
    // Counting: Sides = per team-game ("own" rows count each team in the
    // spot, game-wide rows the home team's side); Totals = each GAME once (a
    // team row counts the game once if either team fits). Team view: the
    // team's own games.
    var SX = ((window.RTYB_SECTIONS || {}).sports || {})[src.sport] || null;
    var SXGEN = (window.RTYB_SECTIONS || {}).gen;
    var ROW_BY = {};
    REG.rows.forEach(function(r) { ROW_BY[r.id] = r; });
    var sxRowCache = {};
    function sxRows(spec, k) {
      var key = spec + '|' + k;
      if (sxRowCache[key]) return sxRowCache[key];
      var out = spec.charAt(0) === '$' ? (SXGEN ? SXGEN(SX, spec, src.sport, k) : []) : ROW_BY[spec] ? [ROW_BY[spec]] : [];
      return (sxRowCache[key] = out);
    }
    // every row a mode shows, once ({row, section, card})
    function sxEach(side, fn, k) {
      if (!SX) return;
      (SX[side] || []).forEach(function(S) {
        S.cards.forEach(function(cd) { (cd.rows || []).forEach(function(spec) { sxRows(spec, k).forEach(function(row) { fn(row, S, cd); }); }); });
      });
    }
    function sxMarkets(side, pool) {
      return ((SX || {})[side + 'Markets'] || []).map(function(m) {
        var o = {}, b = MARKETS[m.id] || {};
        for (var x in b) o[x] = b[x];
        for (var y in m) o[y] = m[y];
        return o;
      }).filter(function(m) {
        // 3-way: only where 3-way prices were saved (NHL's 1st period), never a straight-up result relabeled
        if (m.id === 'ml3') return pool.some(function(e) { return e.r.ml3U != null; });
        return pool.some(function(e) { return e.r[m.id] != null; });
      });
    }
    // the rest buckets (REST, below) and the days the sport plays (DOW)
    function sxPool(k, view) {
      var pool = contexts(k, 'current').filter(function(e) { return e.c.season === 'current'; });
      VS.conf = view.mode === 'team' ? confOf(view.slug) : (view.conf || '');
      if (view.mode === 'team') pool = pool.filter(function(e) { return e.c.team === view.slug; });
      if (view.conf) pool = pool.filter(function(e) { return e.c.teamConf === view.conf; });
      if (view.filter) pool = pool.filter(view.filter);
      var R = view.range;
      if (R) pool = R.none ? [] : pool.filter(function(e) {
        return R.post != null ? !!e.c.g.post === R.post : R.wk ? e.c.g.wk === R.wk : e.c.date >= R.from && e.c.date <= R.to;
      });
      return pool;
    }
    // the entries a row counts: Sides per team-game; Totals one per game
    function sxPick(pool, side, view, test, own) {
      if (view.mode === 'team') return pool.filter(function(e) { return test(e.c); });
      if (side === 'sides') return pool.filter(function(e) { return (own || e.c.home) && test(e.c); });
      var by = {}, order = [];
      pool.forEach(function(e) { var id = e.c.g.id; if (!by[id]) { by[id] = []; order.push(id); } by[id].push(e); });
      var out = [];
      order.forEach(function(id) {
        var es = by[id], home = es.filter(function(e) { return e.c.home; })[0] || es[0];
        var fits = own ? es.some(function(e) { return test(e.c); }) : test(home.c);
        if (fits) out.push(home);
      });
      return out;
    }
    function sxPct(x) { var d = x.a + x.b; return d ? Math.round(100 * x.a / d) : null; }
    // a real edge: 60%+ (or 40% and under) over MIN_EDGE+ decided games (% view),
    // or more than 5 units either way (Units view): each view colors by its own number
    function sxEdgePct(x) { var d = x.a + x.b; if (d < MIN_EDGE) return 0; var p = 100 * x.a / d; return p >= 60 ? 1 : p <= 40 ? -1 : 0; }
    function sxEdgeU(x) { return x.na && Math.abs(x.ua) > 5 ? (x.ua > 0 ? 1 : -1) : 0; }
    function sxTone(m, e, pre) { return !e ? '' : ' ' + pre + (m.pair ? (e > 0 ? 'over' : 'under') : (e > 0 ? 'win' : 'loss')); }
    // the tie / push count of a market's tally (3-way: the tied periods)
    function sxTies(m, x) { return m.id === 'ml3' ? x.d : x.p; }
    function sxRec(m, x, ties) {
      if (!x.n) return '-';
      var t = sxTies(m, x), b = m.id === 'ml3' ? x.b - x.d : x.b;
      return x.a + '-' + b + (ties ? '-' + t : '');
    }
    function sxCell(m, x, ties, gp, small, fit) {
      if (!x || !x.n) return '<span class="sx-cell sx-none"><span class="sx-rec">-</span></span>';
      var r0 = sxRec(m, x, ties);
      if (gp < MIN_EDGE) return '<span class="sx-cell sx-thin"><span class="sx-rec nw">' + r0 + '</span></span>';
      var rec = ' <span class="sx-rec nw">(' + r0 + ')</span>';
      var p = sxPct(x), cls = sxTone(m, sxEdgePct(x), 'pe-') + sxTone(m, sxEdgeU(x), 'ue-');
      var u = x.na ? Math.round(x.ua * 100) / 100 : null;
      return '<span class="sx-cell' + cls + '"><span class="sx-pct">' + (p == null ? '-' : p + '%') + '</span>' +
        '<span class="sx-u">' + (u == null ? '-' : '<span class="ts-u ' + (u > 0.5 ? 'pos' : u < -0.5 ? 'neg' : 'mid') + '">' + (m.pair ? m.pair[0] + ' ' : '') + fmtU(u) + '</span>') + '</span>' + rec + '</span>';
    }
    function sxLabel(row, k, side, view) {
      var name = lab(row, k), over = ((SX || {}).totLabels || {})[row.id];
      if (side === 'totals' && view.mode !== 'team' && over) return over;
      if (side === 'totals' && view.mode !== 'team' && row.own) return 'Either team: ' + name.charAt(0).toLowerCase() + name.slice(1);
      return name;
    }
    // the Rest and Day-of-week strips: one tile per bucket, the first market
    function sxStrip(kind, k, side, view, pool, m, ties, fit) {
      var tiles = [], nextC = fit && fit.ctx;
      function tile(label, list, on) {
        var a = agg(list, [m]), x = a[m.id];
        if (!a.gp) return;
        var small = a.gp < MIN_EDGE;
        tiles.push('<div class="sx-tile' + (on ? ' sx-fit' : '') + '"><span class="sx-tl">' + esc(label) + '</span>' +
          (small ? '<span class="sx-cell sx-thin"><span class="sx-rec nw">' + sxRec(m, x, ties && sxTies(m, x) > 0) + '</span></span>' : sxCell(m, x, ties && sxTies(m, x) > 0, a.gp)) + '</div>');
      }
      if (kind === 'dow') {
        // the sport's usual days first, then any other day it played (NFL's holiday games)
        DOW.concat([0, 1, 2, 3, 4, 5, 6].filter(function(d) { return PLAYS.indexOf(d) === -1; }).map(function(d) { return [d, DAY_NAME[d]]; })).forEach(function(d) {
          tile(DAY_LONG[d[0]], sxPick(pool, side, view, function(c) { return c.dow === d[0]; }, false), nextC && nextC.dow === d[0]);
        });
        if (!tiles.length) return '';
        return '<div class="st-card sx-card sx-wide' + (nextC ? '' : ' sx-nofit') + '"><div class="st-head"><h4>Day of week</h4><div class="st-sub">' + esc(m.label) +
          (side === 'sides' && view.mode !== 'team' ? ', the home team&rsquo;s side' : '') + '</div></div><div class="sx-strip">' + tiles.join('') + '</div></div>';
      }
      var parts = [];
      [['Team rest', REST.field], ['Opponent rest', OPP_FIELD[REST.field]]].forEach(function(p, pi) {
        if (side === 'totals' && view.mode !== 'team' && pi === 1) return;
        tiles = [];
        REST.cells.forEach(function(cell) {
          var test = side === 'totals' && view.mode !== 'team'
            ? function(c) { return (c[REST.field] != null && cell[1](c[REST.field])) || (c[OPP_FIELD[REST.field]] != null && cell[1](c[OPP_FIELD[REST.field]])); }
            : function(c) { return c[p[1]] != null && cell[1](c[p[1]]); };
          tile(cell[0], sxPick(pool, side, view, test, true), nextC && nextC[p[1]] != null && cell[1](nextC[p[1]]));
        });
        if (tiles.length) parts.push('<div class="sx-sl">' + (side === 'totals' && view.mode !== 'team' ? 'Either team&rsquo;s rest' : p[0]) + '</div><div class="sx-strip">' + tiles.join('') + '</div>');
      });
      if (!parts.length) return '';
      return '<div class="st-card sx-card sx-wide' + (nextC ? '' : ' sx-nofit') + '"><div class="st-head"><h4>Rest</h4><div class="st-sub">' + esc(m.label) + '</div></div>' + parts.join('') +
        '<p class="sx-note">' + esc(REST.def) + '</p></div>';
    }
    var DAY_LONG = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    // the board's HTML for one segment and mode. view: {mode, slug, range,
    // conf, filter, fit: {ids: {rowId: 1}, ctx: the next game's context}
    // (team pages: the rows the next game fits get .sx-fit), small: 'record'
    // (team pages: 1-4 games show the record only; else hidden)}
    function boardHtml(k, side, view) {
      if (!SX) return '';
      var pool = sxPool(k, view), ms = sxMarkets(side, pool);
      if (!ms.length) return pool.length && side === 'sides' && sxMarkets('totals', pool).length
        ? '<p class="ts-none">This segment has no sides market: see Totals.</p>' : '';
      var fit = view.fit || null, FIT = (fit && fit.ids) || {};
      var built = [], anyTie = {};
      ms.forEach(function(m) { anyTie[m.id] = false; });
      var seen = {};
      (SX[side] || []).forEach(function(S) {
        var cards = [];
        S.cards.forEach(function(cd) {
          if (cd.strip) { if (!view.only) cards.push({ strip: cd.strip }); return; }
          var rows = [];
          cd.rows.forEach(function(spec) {
            sxRows(spec, k).forEach(function(row) {
              if (seen[row.id + '|' + S.id]) return;
              seen[row.id + '|' + S.id] = 1;
              if (view.mode === 'team' && row.applies && !row.applies(view.slug, C)) return;
              if (view.only && !FIT[row.id]) return;   // only the situations tonight's game fits (matchup Situational Spots)
              var list = sxPick(pool, side, view, function(c) { return !!row.test(c, C); }, view.mode === 'team' || !!row.own);
              var a = agg(list, ms);
              if (!a.gp || (a.gp < MIN_EDGE && view.small !== 'record')) return;
              if (a.gp >= MIN_EDGE) ms.forEach(function(m) { if (sxTies(m, a[m.id])) anyTie[m.id] = true; });
              rows.push({ row: row, a: a });
            });
          });
          if (rows.length) cards.push({ title: cd.title, rows: rows });
        });
        if (cards.some(function(c) { return c.rows; })) built.push({ S: S, cards: cards });
      });
      // the tie / push column: never for a market that can't tie in this
      // segment, and hidden whenever it's zero for the whole view
      var TIE = {};
      ms.forEach(function(m) { TIE[m.id] = anyTie[m.id] && ((SX.noTie || {})[m.id] || []).indexOf(k) === -1; });
      var n = ms.length;
      // the tie / push column per card: only when one of its rows has a tie (W-L, never 144-151-0)
      function cardTie(rows) {
        var o = {};
        ms.forEach(function(m) { o[m.id] = TIE[m.id] && rows.some(function(x) { return x.a.gp >= MIN_EDGE && sxTies(m, x.a[m.id]) > 0; }); });
        return o;
      }
      function headFor(T) {
        return '<div class="sx-row sx-colhead sx-n' + n + '"><span class="sx-lbl"></span>' + ms.map(function(m) {
          var base = m.pair ? m.pair[0] + '-' + m.pair[1] : 'W-L';
          return '<span class="sx-mh">' + esc(m.label) + '<small class="sx-mhs">' + esc(base + (T[m.id] ? (m.id === 'su' || m.id === 'ml3' ? '-T' : '-P') : '')) + '</small></span>';
        }).join('') + '</div>';
      }
      var html = built.map(function(B) {
        var grid = B.cards.map(function(cd) {
          if (cd.strip) return sxStrip(cd.strip, k, side, view, pool, ms[0], TIE[ms[0].id], fit);
          var any = false, CT = cardTie(cd.rows);
          var body = cd.rows.map(function(x) {
            var on = !!FIT[x.row.id];
            if (on) any = true;
            return '<div class="sx-row sx-n' + n + (on ? ' sx-fit' : '') + (x.a.gp < MIN_EDGE ? ' sx-small' : '') + '"><span class="sx-lbl' + (x.row.indent ? ' ind' : '') + '">' +
              esc(sxLabel(x.row, k, side, view)) + (view.mode !== 'team' && side === 'sides' && x.a.gp > x.a.games ? '<sup class="st-mark">*</sup>' : '') + '</span>' +
              ms.map(function(m) { return sxCell(m, x.a[m.id], CT[m.id], x.a.gp); }).join('') + '</div>';
          }).join('');
          return '<div class="st-card sx-card' + (any ? '' : ' sx-nofit') + '"><div class="st-head"><h4>' + esc(cd.title) + '</h4></div>' + headFor(CT) + body + '</div>';
        }).join('');
        return '<section class="sx-sec" id="sx-' + esc(B.S.id) + '"><div class="sx-sec-head"><h3 class="sx-title">' + esc(B.S.title) + '</h3><p class="sx-sub">' + esc(B.S.sub) + '</p></div>' +
          '<div class="sx-grid">' + grid + '</div></section>';
      }).join('');
      if (!html) return view.only ? '' : '<p class="ts-none">No situations with 5 or more games yet.</p>';
      var note = side === 'totals'
        ? (view.mode === 'team' ? 'Totals: each of this team&rsquo;s games counts once.' : 'Totals count each game once: a team situation (e.g. after a loss) counts the game once if either team fits.')
        : (view.mode === 'team' ? '' : '<sup>*</sup> Per team: each team&rsquo;s game counts, so one game can count twice. Game-wide rows (division, start time, day) count the home team&rsquo;s side.');
      return html + (note ? '<p class="st-foot">' + note + '</p>' : '');
    }
    // the legend: what the colors mean (league and team pages)
    function boardLegend(side) {
      var t = side === 'totals';
      return '<p class="sx-legend"><span class="sx-pct">' + (t
        ? '<span class="sx-key res-over">Over 60%+</span><span class="sx-key res-under">Over 40% or less</span>'
        : '<span class="sx-key res-win">60%+</span><span class="sx-key res-loss">40% or less</span>') + ' over ' + MIN_EDGE + '+ games</span>' +
        '<span class="sx-u">' + (t
        ? '<span class="sx-key res-over">Over +5u or better</span><span class="sx-key res-under">Over -5u or worse</span>'
        : '<span class="sx-key res-win">+5u or better</span><span class="sx-key res-loss">-5u or worse</span>') + '</span></p>';
    }
    // the segment, Sides / Totals and % / Units pills, left-aligned under the
    // heading (time frame and filters go between, from the page)
    var bs = { side: 'sides', show: 'pct' };
    function boardPills(name, opts, cur, attr) {
      return '<div class="seg-toggle st-row-pills" role="group" aria-label="' + name + '">' + opts.map(function(o) {
        return '<button type="button" class="seg-btn" ' + attr + '="' + o[0] + '" aria-pressed="' + (o[0] === cur) + '">' + o[1] + '</button>'; }).join('') + '</div>';
    }
    // the league page (browser): view = {segs [{key, label}], range, controls
    // (time frame HTML), line, after(box), onSeg(k)}
    function board(box, view) {
      if (!box || !SX) return;
      var segs = view.segs || src.segments;
      var k = st.k && segs.some(function(s) { return s.key === st.k; }) ? st.k : segs[0].key;
      st.k = k;
      var conf = REG.conferences ? st.conf : '';
      // a segment with no sides market (MLB's 1st inning: NRFI / YRFI) opens on Totals
      var pool0 = sxPool(k, { mode: 'league', range: view.range, conf: conf });
      var side = bs.side === 'sides' && pool0.length && !sxMarkets('sides', pool0).length ? 'totals' : bs.side;
      var rows = '';
      if (segs.length > 1) rows += boardPills('Segment', segs.map(function(s) { return [s.key, esc(s.label)]; }), k, 'data-sx-seg');
      rows += boardPills('Sides or totals', [['sides', 'Sides'], ['totals', 'Totals']], side, 'data-sx-side');
      rows += '<div class="st-row-range">' + (view.controls || '').replace('seg-toggle seg-sm', 'seg-toggle st-row-pills') + (REG.conferences ? '<select class="conf-select" data-sx-conf aria-label="Conference"><option value="">' + esc(REG.allLabel || 'All') + '</option>' +
        REG.conferences.map(function(c) { return '<option value="' + esc(c) + '"' + (c === conf ? ' selected' : '') + '>' + esc(confLabel(c)) + '</option>'; }).join('') + '</select>' : '') + '</div>';
      rows += boardPills('Show', [['pct', '%'], ['units', 'Units']], bs.show, 'data-sx-show');
      var body = boardHtml(k, side, { mode: 'league', range: view.range, conf: conf });
      var h = '<div class="st-sec st-sec-rows sit sx" data-sxv="' + bs.show + '"><div class="st-sec-head"><h2>Situational Results</h2></div><div class="st-rows">' + rows + '</div>' +
        (view.line || '') + boardLegend(side) + body + '</div>';
      var locked = src.locked && src.locked();
      box.className = 'adv-section' + (locked ? ' locked' : '');
      box.innerHTML = h + (locked && src.lockHtml ? src.lockHtml() : '');
      box.querySelectorAll('[data-sx-seg]').forEach(function(b) { b.onclick = function() { st.k = b.getAttribute('data-sx-seg'); saveUrl(); if (!(src.onSeg && src.onSeg(st.k, null) !== false)) board(box, view); }; });
      box.querySelectorAll('[data-sx-side]').forEach(function(b) { b.onclick = function() { bs.side = b.getAttribute('data-sx-side'); board(box, view); }; });
      box.querySelectorAll('[data-sx-show]').forEach(function(b) {
        b.onclick = function() {
          bs.show = b.getAttribute('data-sx-show');
          var root = box.querySelector('.sx');
          if (root) root.setAttribute('data-sxv', bs.show);
          box.querySelectorAll('[data-sx-show]').forEach(function(x) { x.setAttribute('aria-pressed', String(x === b)); });
        };
      });
      var cs = box.querySelector('[data-sx-conf]');
      if (cs) cs.onchange = function() { st.conf = cs.value; saveUrl(); board(box, view); };
      if (view.after) view.after(box);
    }
    // the glossary, from the same rows (every sport's own text): each
    // section's rows and what they mean, Sides then Totals, each row once
    function boardGlossary(k) {
      if (!SX) return '';
      var by = {}, order = [], done = {};
      ['sides', 'totals'].forEach(function(side) {
        sxEach(side, function(row, S) {
          if (done[row.id] || !row.def) return;
          done[row.id] = 1;
          var name = S.title;
          if (!by[name]) { by[name] = []; order.push(name); }
          var d = typeof row.def === 'function' ? row.def(C, { cuts: cutsFor(k) }) : row.def;
          by[name].push('<dt>' + esc(lab(row, k)) + '</dt><dd>' + esc(d) + '</dd>');
        }, k);
      });
      var notes = REG.groups.filter(function(G) { return G.note; }).map(function(G) { return '<p>' + esc(G.note) + '</p>'; }).join('');
      return '<div class="htr-gloss"><h3>Glossary</h3>' + notes +
        order.map(function(n) { return '<h4>' + esc(n) + '</h4><dl>' + by[n].join('') + '</dl>'; }).join('') +
        '<h4>Rest</h4><dl><dt>Rest buckets</dt><dd>' + esc(REST.def) + '</dd></dl>' +
        '<h4>Counting</h4><dl><dt>Sides</dt><dd>Each team&rsquo;s game counts (one game can count twice); game-wide rows count the home team&rsquo;s side.</dd>' +
        '<dt>Totals</dt><dd>Each game counts once; a team situation counts the game if either team fits.</dd></dl></div>';
    }
    // the rows a team's next game fits, by id (team pages' "Next game", the
    // matchup pages' Situational Spots), and that game's context
    function boardFit(k, slug, gameId) {
      contexts(k, 'current');
      var c = upcoming[k + '|' + gameId + '|' + slug];
      if (!c || !SX) return null;
      var ids = {};
      ['sides', 'totals'].forEach(function(side) {
        sxEach(side, function(row) { if (!(row.applies && !row.applies(slug, C)) && row.test(c, C)) ids[row.id] = 1; }, k);
      });
      return { ids: ids, ctx: c };
    }
    return { render: render, team: teamView, league: leagueView, glossary: glossary, contexts: function(k, mode) { return contexts(k, mode || 'current'); }, tags: tags, nextFits: nextFits, spots: spots, standout: standout,
             markets: markets, reg: REG, state: st,
             rowsFor: function(spec, k) { return sxRows(spec, k); },
             board: board, boardHtml: boardHtml, boardGlossary: boardGlossary, boardFit: boardFit, boardLegend: boardLegend, sections: SX,
             // a team's rows this season, grouped, with each market's tally (the matchup pages' Situational Spots)
             teamTable: function(k, slug) { return table(k, { mode: 'team', slug: slug }, 'current'); }, label: lab };
  }
  window.RTYBSit = { create: create, etParts: etParts };
})();
