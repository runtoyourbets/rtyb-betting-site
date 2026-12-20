/*
 * Situational Results: the ONE shared definition (Chris's Splits rebuild,
 * Nov 30). Per sport: the 5 sections in Sides mode and in Totals mode, each
 * section's title and one-line subtitle, its sub-cards and their rows, the
 * market columns, and the tier cutoffs. The league Splits page, the team
 * pages and the matchup pages' Situational Spots all render from this
 * (assets/situational.js board / boardHtml); Trends and conference pages can
 * pass a team or a filter the same way.
 *
 * Rows are ids from the sport's registry (assets/splits/{sport}.js: the
 * row's test, name and definition) or generated here ('$...' specs, from the
 * tiers below). A row id the registry doesn't have is skipped, so a sport
 * lists only rows its data supports. Every definition in the page's glossary
 * comes from these rows, so text and rows can't drift.
 *
 * Editable settings (never hard-coded in the renderer):
 *   tiers.spread  favorite / underdog tiers by each SEGMENT's own closing
 *                 spread, per segment {1q, 1h, game, 2h: [[low, high]]} in
 *                 points (high null = no top); the Full-game line card uses game's
 *   tiers.ml      moneyline price tiers, [label, low, high] in American odds
 *   tiers.total   null = thirds of this season's posted totals, or fixed
 *                 cutoffs [a, b] (low under a, middle a to b - 0.5, high b+)
 *   totalsFavBy   'spread' or 'ml': how Totals mode's favorite tiers split games
 *   high          "high-scoring game": the team scored at least this many
 *   noTie         markets that can never tie, by segment (no tie column)
 *   strips        the Rest and Day-of-week strips (sub-cards)
 */
(function() {
  'use strict';
  // ---- shared section text --------------------------------------------------
  var T = {
    market: ['Market & Line Position', 'Home or away, the size of the spread and the posted total.'],
    price: ['Market & Price Tier', 'Home or away, and how big a favorite or underdog by the moneyline.'],
    rest: ['Rest, Fatigue & Travel', 'Back-to-backs, rest edges and time on the road.'],
    opp: ['Opponent & Alignment', 'Who they played: division, conference and the opponent’s record.'],
    series: ['Opponent & Series Context', 'Division, league and where the game falls in the series.'],
    mom: ['Momentum & Previous Game', 'How teams did coming off their last game, and on streaks.'],
    env: ['Posted Total & Environment', 'The size of the posted total, the size of the favorite and the venue.'],
    form: ['Previous Game & Scoring Form', 'Games after a shutout, a big scoring night or overtime.'],
    restT: ['Rest, Fatigue & Travel', 'Games where either team was tired or on the road.'],
    oppT: ['Opponent & Alignment', 'Division and conference games, and the teams’ records.'],
    sched: ['Schedule, Start Time & Day', 'Start time, day of the week and the calendar.'],
  };
  function sec(key, cards, title) { return { id: key, title: title || T[key][0], sub: T[key][1], cards: cards }; }
  function card(title, rows) { return { title: title, rows: rows }; }
  var REST = { strip: 'rest' }, DOW = { strip: 'dow' };

  // ---- spread sports ---------------------------------------------------------
  function spread(o) {
    return {
      family: 'spread',
      tiers: { spread: o.spread, total: null },
      totalsFavBy: 'spread',
      high: o.high, streak: 3,
      noTie: o.noTie || { su: ['game'] },
      // Totals mode names for team rows that are really about the venue
      totLabels: { alt: 'Game in Denver or Utah', altden: 'Game in Denver', neutral: 'Neutral-site game' },
      sidesMarkets: [{ id: 'ats', label: 'Spread' }, { id: 'su', label: 'Moneyline' }],
      totalsMarkets: [{ id: 'tot', label: 'O/U' }],
      sides: [
        sec('market', [card('Home / Away', ['home', 'away', 'neutral']), card('Favorite', ['fav', '$favSpread']), card('Underdog', ['dog', '$dogSpread']),
          card('Posted total', ['tlow', 'tmid', 'thigh']), card('Full-game line', ['$fgFav', '$fgDog'])]),
        sec('rest', [REST].concat(o.rest)),
        sec('opp', o.opp),
        sec('mom', o.mom),
        sec('sched', [card('Start time', o.times), DOW].concat(o.cal ? [card('Calendar', o.cal)] : []), o.schedTitle),
      ],
      totals: [
        sec('env', [card('Posted total', ['tlow', 'tmid', 'thigh']), card('Favorite size', ['$gameFavSpread'])].concat(o.venue ? [card('Venue', o.venue)] : [])),
        sec('restT', [REST].concat(o.restT)),
        sec('form', [card('Last game', o.formT), card('Streaks', ['$ws', '$ls'])]),
        sec('oppT', o.oppT),
        sec('sched', [card('Start time', o.times), DOW].concat(o.cal ? [card('Calendar', o.cal)] : []), o.schedTitle),
      ],
    };
  }
  var BASKET = {
    rest: [card('Back-to-backs', ['b2b1', 'ob2b', 'three']), card('Rest edge', ['radv', 'rdis', 'reven']), card('Travel', ['trip3', 'homeback', 'tz', 'alt'])],
    restT: [card('Fatigue', ['$eitherB2b', 'three']), card('Travel', ['trip3', 'tz', 'alt'])],
    opp: [card('Alignment', ['div', 'conf', 'ew']), card('Opponent record', ['v500', 'vsub', '$better', '$worse'])],
    oppT: [card('Alignment', ['div', 'conf', 'ew']), card('Records', ['v500', 'vsub'])],
    mom: [card('Last game', ['pw', 'pl', 'pl15', 'pot', 'pseg']), card('Streaks', ['ws', 'ls'])],
    formT: ['pw', 'pl', 'pl15', 'pot', '$phigh'],
    times: ['aft', 'early', 'late'],
    venue: ['alt'],
    schedTitle: 'Schedule, Tip-Off & Calendar',
  };
  function basket(extra) { var o = {}; for (var x in BASKET) o[x] = BASKET[x]; for (var y in extra) o[y] = extra[y]; return spread(o); }

  var S = {};
  // spread tiers, per segment (Chris, Nov 30: a 1st quarter is never 8 points):
  // set from this season's real lines; a row counts the segment's OWN spread
  var BASKET_TIERS = { '1q': [[0.5, 1], [1.5, 2.5], [3, null]], '1h': [[0.5, 2.5], [3, 4.5], [5, null]], '2h': [[0.5, 2.5], [3, 4.5], [5, null]], game: [[0.5, 3.5], [4, 7.5], [8, null]] };
  S.nba = basket({ spread: BASKET_TIERS, high: 125, cal: ['tv', 'cup'] });
  S.wnba = basket({ spread: BASKET_TIERS, high: 95, cal: ['tv', 'cup'] });
  S.ncaab = spread({
    spread: { '1h': [[0.5, 2.5], [3, 7.5], [8, null]], '2h': [[0.5, 2.5], [3, 7.5], [8, null]], game: [[0.5, 4.5], [5, 9.5], [10, 14.5], [15, null]] }, high: 85,
    rest: [card('Schedule', ['g2in3', 'r4'])],
    restT: [card('Schedule', ['g2in3', 'r4'])],
    opp: [card('Alignment', ['conf', 'nonconf', 'pvm', 'mvp']), card('Rankings', ['rvu', 'uvr', 'rvr']), card('Opponent record', ['vo500', 'vu500', '$better', '$worse'])],
    oppT: [card('Alignment', ['conf', 'nonconf', 'pvm']), card('Rankings', ['rvu', 'rvr']), card('Records', ['vo500', 'vu500'])],
    mom: [card('Last game', ['pw', 'pl', 'pl15', 'pseg']), card('Streaks', ['ws', 'ls'])],
    formT: ['pw', 'pl', 'pl15', '$phigh'],
    times: ['aft', 'night'], cal: ['nov', 'ctour', 'march'], venue: ['neutral'],
    schedTitle: 'Schedule, Tip-Off & Calendar',
  });
  S.nfl = spread({
    spread: { '1q': [[0.5, 0.5], [1, 1.5], [2, null]], '1h': [[0.5, 2.5], [3, 3.5], [4, null]], '2h': [[0.5, 2.5], [3, 3.5], [4, null]], game: [[0.5, 3], [3.5, 6.5], [7, null]] }, high: 30, noTie: {},
    rest: [card('Week', ['short', 'aftermnf', 'prebye', 'postbye']), card('Rest edge', ['restadv', 'restdis']), card('Travel', ['road2', 'tz', 'altden', 'west1'])],
    restT: [card('Week', ['short', 'postbye']), card('Travel', ['road2', 'tz', 'altden'])],
    opp: [card('Alignment', ['div', 'conf', 'nonconf']), card('Opponent record', ['vo500', 'vu500', '$better', '$worse'])],
    oppT: [card('Alignment', ['div', 'conf', 'nonconf']), card('Records', ['vo500', 'vu500'])],
    mom: [card('Last game', ['pwin', 'ploss', 'pl14', 'pblowl', 'pbloww', 'pclose', 'pot', 'plow', 'pshut', 'pseg']), card('Streaks', ['$ws', '$ls'])],
    formT: ['pwin', 'ploss', 'pot', 'pshut', 'plow', '$phigh'],
    times: ['early', 'late', 'prime'], cal: ['tnf', 'snf', 'mnf', 'intl'], venue: ['altden', 'intl'],
    schedTitle: 'Schedule, Kickoff & Calendar',
  });
  S.ncaaf = spread({
    spread: { '1q': [[0.5, 1.5], [2, 3.5], [4, null]], '1h': [[0.5, 3.5], [4, 8.5], [9, null]], '2h': [[0.5, 3.5], [4, 7.5], [8, null]], game: [[0.5, 6.5], [7, 13.5], [14, 20.5], [21, null]] }, high: 40,
    rest: [card('Week', ['prebye', 'postbye', 'look', 'letdown']), card('Rest edge', ['restadv', 'restdis']), card('Travel', ['road2'])],
    restT: [card('Week', ['postbye']), card('Travel', ['road2'])],
    opp: [card('Alignment', ['conf', 'nonconf', 'vp4', 'vg5', 'vfcs']), card('Rankings', ['asrk', 'asur', 'vrk', 'vur', 'rvr', 'uvr', 'vt10']),
      card('Opponent record', ['vo500', 'vu500', '$better', '$worse'])],
    oppT: [card('Alignment', ['conf', 'nonconf', 'vp4', 'vg5']), card('Rankings', ['vrk', 'rvr']), card('Records', ['vo500', 'vu500'])],
    mom: [card('Last game', ['pwin', 'ploss', 'pl14', 'pblowl', 'pbloww', 'pupl', 'pupw', 'pclose', 'pot', 'pseg']), card('Streaks', ['$ws', '$ls'])],
    formT: ['pwin', 'ploss', 'pot', '$phigh'],
    times: ['noon', 'aft', 'night', 'late', 'westnoon'], cal: ['wkday'], venue: ['neutral'],
    schedTitle: 'Schedule, Kickoff & Calendar',
  });

  // ---- moneyline sports --------------------------------------------------------
  S.nhl = {
    family: 'ml',
    tiers: { ml: [['Heavy favorite', null, -200], ['Small favorite', -199, -101], ['Small underdog', 100, 149], ['Big underdog', 150, null]], spread: null, total: null },
    totalsFavBy: 'ml', high: 5, streak: 3,
    noTie: { su: ['game'] },
    // 1st period: Moneyline (a tie is a push) and 3-way; Game: Moneyline and Puck Line
    sidesMarkets: [{ id: 'su', label: 'Moneyline' }, { id: 'ats', label: 'Puck Line' }, { id: 'ml3', label: '3-Way' }],
    totalsMarkets: [{ id: 'tot', label: 'O/U' }, { id: 'btts', label: 'BTTS' }],
    sides: [
      sec('rest', [REST, card('Back-to-backs', ['b2b', 'ob2b', 'three']), card('Rest edge', ['rested', 'tired', 'even']), card('Travel', ['trip3', 'homeback', 'tz'])]),
      sec('price', [card('Home / Away', ['home', 'away']), card('Favorite', ['fav', '$mlFav']), card('Underdog', ['dog', '$mlDog'])]),
      sec('series', [card('Alignment', ['div', 'conf', 'nonconf']), card('Opponent record', ['vo500', 'vu500', '$better', '$worse']), card('Series', ['$ser1', '$ser2'])],
        'Opponent & Series Context'),
      sec('sched', [card('Start time', ['mat', 'early', 'late', 'west']), DOW], 'Schedule, Start Time & Day'),
      sec('mom', [card('Last game', ['pw', 'pl', 'pl3', 'pot', 'pshut', 'pshutw', 'pseg1p', 'pfirst', 'pfirsta']), card('Streaks', ['$ws', '$ls']), card('Goalie', ['starter', 'backup'])]),
    ],
    totals: [
      sec('env', [card('Posted total', ['tlow', 'tmid', 'thigh']), card('Favorite size', ['$gameFavMl'])]),
      sec('restT', [REST, card('Fatigue', ['anyb2b', 'nob2b', 'three']), card('Travel', ['trip3', 'tz'])]),
      sec('form', [card('Last game', ['eloss', 'eloss3', 'pot', 'p5', 'pa5', 'pshut']), card('Streaks', ['$ws', '$ls'])]),
      sec('oppT', [card('Alignment', ['div', 'conf', 'nonconf']), card('Records', ['vo500', 'vu500'])]),
      sec('sched', [card('Start time', ['mat', 'early', 'late', 'west']), DOW], 'Schedule, Start Time & Day'),
    ],
  };
  S.mlb = {
    family: 'ml',
    tiers: { ml: [['Heavy favorite', null, -175], ['Small favorite', -174, -101], ['Small underdog', 100, 149], ['Big underdog', 150, null]], spread: null, total: null },
    totalsFavBy: 'ml', high: 8, streak: 3,
    noTie: { su: ['game'] },
    sidesMarkets: [{ id: 'su', label: 'Moneyline' }, { id: 'ats', label: 'Run Line' }],
    // the 1st inning: NRFI / YRFI only
    totalsMarkets: [{ id: 'tot', label: 'O/U' }, { id: 'rfi', label: 'NRFI' }],
    sides: [
      sec('rest', [REST, card('Schedule', ['offday', 'dh2', 'dan']), card('Travel', ['tripl', 'hometrip', 'tz'])]),
      sec('price', [card('Home / Away', ['home', 'away']), card('Favorite', ['fav', '$mlFav']), card('Underdog', ['dog', '$mlDog'])]),
      sec('series', [card('Alignment', ['div', '$interleague']), card('Opponent record', ['vo500', 'vu500', '$better', '$worse']), card('Series', ['$ser1', '$ser2', '$ser3'])],
        'Opponent & Series Context'),
      sec('sched', [card('Start time', ['dayg', 'nightg', 'dan']), DOW], 'Schedule, Start Time & Day'),
      sec('mom', [card('Last game', ['pw', 'pl', 'pl3', 'pshut', 'psegf5', '$pxtra']), card('Streaks', ['$ws', '$ls'])]),
    ],
    totals: [
      sec('env', [card('Posted total', ['tlow', 'tmid', 'thigh']), card('Favorite size', ['$gameFavMl']), card('Venue', ['$coorsGame'])]),
      sec('restT', [REST, card('Schedule', ['dh2', 'dan']), card('Travel', ['tripl', 'tz'])]),
      sec('form', [card('Last game', ['pw', 'pl', 'pshut', '$phigh', '$pxtra']), card('Streaks', ['$ws', '$ls'])]),
      sec('oppT', [card('Alignment', ['div', '$interleague']), card('Records', ['vo500', 'vu500'])]),
      sec('sched', [card('Start time', ['dayg', 'nightg']), DOW], 'Schedule, Start Time & Day'),
    ],
  };

  // ---- generated rows ('$' specs), built from a sport's settings ---------------
  function num(x) { return String(x); }
  function spreadName(lo, hi) { return hi == null ? lo + '+' : lo === hi ? num(lo) : num(lo) + '-' + num(hi); }
  function mlName(lo, hi) { return lo == null ? hi + ' or shorter' : hi == null ? '+' + lo + ' or longer' : (lo > 0 ? '+' + lo : lo) + ' to ' + (hi > 0 ? '+' + hi : hi); }
  function inMl(p, lo, hi) { return p != null && (lo == null || p >= lo) && (hi == null || p <= hi); }
  function gen(cfg, spec, sport, k) {
    var noun = { nhl: 'goals', mlb: 'runs' }[sport] || 'points';
    // spread tiers: the segment's own (game's for the Full-game line card); a
    // tier runs from just above the one before it to its top, so no line falls between
    function tiersFor(seg) { var t = cfg.tiers.spread || {}; return Array.isArray(t) ? t : (t[seg] || t.game || []); }
    function inTier(list, i, v) { var lo = i ? list[i - 1][1] : 0, hi = list[i][1]; return v > lo && (hi == null || v <= hi); }
    if (spec === '$favSpread' || spec === '$dogSpread' || spec === '$gameFavSpread') {
      var tl = tiersFor(k);
      return tl.map(function(t, i) {
        var name = spreadName(t[0], t[1]);
        if (spec === '$gameFavSpread') return { id: 'gfs' + i, label: 'Favorite by ' + name, short: 'Fav ' + name, indent: 0, game: true,
          def: 'Games with a favorite of ' + name + ' points on this segment’s own spread.',
          test: function(c) { return c.ss != null && c.ss !== 0 && inTier(tl, i, Math.abs(c.ss)); } };
        var fav = spec === '$favSpread';
        return { id: (fav ? 'xf' : 'xd') + i, label: (fav ? 'Favorite by ' : 'Underdog by ') + name, short: (fav ? 'Fav ' : 'Dog ') + name, indent: 1, own: true,
          def: (fav ? 'Favored by ' : 'Getting ') + name + ' points on this segment’s own spread.',
          test: function(c) { if (c.ss == null) return false; var v = fav ? -c.ss : c.ss; return v > 0 && inTier(tl, i, v); } };
      });
    }
    // the Full-game line card (not on the Game itself): how game favorites and dogs do in this segment
    if (spec === '$fgFav' || spec === '$fgDog') {
      if (k === 'game') return [];
      var gl = tiersFor('game'), fv = spec === '$fgFav';
      return gl.map(function(t, i) {
        var name = spreadName(t[0], t[1]);
        return { id: (fv ? 'gf' : 'gd') + i, label: (fv ? 'Game favorite by ' : 'Game underdog by ') + name, short: (fv ? 'Game fav ' : 'Game dog ') + name, own: true,
          def: (fv ? 'Favored by ' : 'Getting ') + name + ' points on the FULL-GAME spread (not this segment’s line).',
          test: function(c) { if (c.fs == null) return false; var v = fv ? -c.fs : c.fs; return v > 0 && inTier(gl, i, v); } };
      });
    }
    if (spec === '$mlFav' || spec === '$mlDog' || spec === '$gameFavMl') {
      return (cfg.tiers.ml || []).filter(function(t) {
        var fav = (t[2] != null && t[2] < 0) || (t[1] != null && t[1] < 0);
        return spec === '$mlDog' ? !fav : fav;
      }).map(function(t, i) {
        var lo = t[1], hi = t[2], name = t[0] + ' (' + mlName(lo, hi) + ')';
        if (spec === '$gameFavMl') return { id: 'gfm' + i, label: t[0].replace(/ favorite$/, '') + ' favorite in the game (' + mlName(lo, hi) + ')', short: t[0], game: true,
          def: 'Games with a favorite at a closing moneyline of ' + mlName(lo, hi) + '.',
          test: function(c) { var a = c.priceMl, b = c.oppPriceMl; return inMl(a, lo, hi) || inMl(b, lo, hi); } };
        return { id: (spec === '$mlFav' ? 'mf' : 'md') + i, label: name, short: t[0], indent: 1, own: true,
          def: 'Closing moneyline of ' + mlName(lo, hi) + ' (the segment’s own price, else the full game’s).',
          test: function(c) { return inMl(c.priceMl, lo, hi); } };
      });
    }
    var n = cfg.streak || 3;
    var G = {
      $ws: { id: 'ws', label: 'On a ' + n + '+ game win streak', short: 'W streak ' + n + '+', own: true, def: 'Won its last ' + n + ' or more games.', test: function(c) { return c.streak >= n; } },
      $ls: { id: 'ls', label: 'On a ' + n + '+ game losing streak', short: 'L streak ' + n + '+', own: true, def: 'Lost its last ' + n + ' or more games.', test: function(c) { return c.streak <= -n; } },
      $better: { id: 'better', label: 'Better-record team', short: 'Better record', own: true, def: 'The team with the better win % going into the game.',
        test: function(c) { var a = c.w + c.l, b = c.oppW + c.oppL; return a && b && c.w / a > c.oppW / b; } },
      $worse: { id: 'worse', label: 'Worse-record team', short: 'Worse record', own: true, def: 'The team with the worse win % going into the game.',
        test: function(c) { var a = c.w + c.l, b = c.oppW + c.oppL; return a && b && c.w / a < c.oppW / b; } },
      $phigh: { id: 'phigh', label: 'After scoring ' + cfg.high + '+', short: 'Off ' + cfg.high + '+', own: true,
        def: 'Scored ' + cfg.high + ' or more ' + noun + ' in its previous game.', test: function(c) { return c.prev && c.prev.pf >= cfg.high; } },
      $eitherB2b: { id: 'eb2b', label: 'Either team on a back-to-back', short: 'Any B2B', def: 'At least one team played the day before.',
        test: function(c) { return c.b2b || c.oppB2b; } },
      $interleague: { id: 'inter', label: 'Interleague', short: 'Interleague', vs: 1, def: 'American League vs. National League.',
        test: function(c) { return c.ti && c.oi && c.ti.conference && c.oi.conference && c.ti.conference !== c.oi.conference; } },
      $ser1: { id: 'ser1', label: 'Game 1 of a series', short: 'Series G1', own: true, def: 'The first game in a row against this opponent.', test: function(c) { return c.seriesG === 1; } },
      $ser2: { id: 'ser2', label: 'Game 2 of a series', short: 'Series G2', own: true, def: 'The second straight game against this opponent.', test: function(c) { return c.seriesG === 2; } },
      $ser3: { id: 'ser3', label: 'Game 3+ of a series', short: 'Series G3+', own: true, def: 'The third (or later) straight game against this opponent.', test: function(c) { return c.seriesG >= 3; } },
      $pxtra: { id: 'pxtra', label: 'After an extra-innings game', short: 'Off extras', own: true, def: 'Its previous game went past nine innings.', test: function(c) { return c.prev && c.prev.ot; } },
      $coorsGame: { id: 'coorsg', label: 'At Coors Field', short: 'Coors', def: 'Games in Denver.', test: function(c) { return c.g.home === 'col'; } },
    };
    return G[spec] ? [G[spec]] : [];
  }

  window.RTYB_SECTIONS = { sports: S, gen: gen };
})();
