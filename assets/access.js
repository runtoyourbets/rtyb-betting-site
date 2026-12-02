/*
 * Guest / Free / Premium (Chris, Dec 1), TEST MODE: front end only, not secure.
 * The build writes this file to assets/access.js with config/access.json in
 * place of {"_about":"Guest / Free / Premium (Chris, Dec 1). TEST MODE: front end only, state in localStorage, not secure. The data is free; Premium is Picks, Trends and Streaks everywhere they appear; a free account (an email) unlocks more of those and the features below. Read by assets/access.js (scripts/access.py bakes this file into it at build). A limit is a number of items per list, {\"page\": n} for n across every list of that kind on the page, or null for all.","states":["guest","free","premium"],"default_state":"guest","lists":{"_rows":"Chris, Dec 2: a row of 3 cards. Home and every sport Arena: Guest - Free - Free (card 1 open, 2 and 3 with a free account). The Picks, Trends and Streaks index pages: Guest - Free - Premium (card 1 open, 2 free, 3 Premium). The Matchups, Odds and Stats index pages: open.","front.picks":{"guest":1,"free":3,"premium":null},"front.trends":{"guest":1,"free":3,"premium":null},"front.streaks":{"guest":1,"free":3,"premium":null},"index.picks":{"guest":1,"free":2,"premium":null},"index.trends":{"guest":1,"free":2,"premium":null},"index.streaks":{"guest":1,"free":2,"premium":null},"sport.picks":{"guest":{"page":1},"free":1,"premium":null,"_free":"1 per narrative; a pick unlocked under one narrative is unlocked everywhere it appears"},"_sport_streaks":"Sport Streaks pages (Chris, Dec 2): Top Streaks of the Day Guest - Free - Premium; In Play Today (All and Up Next) and Still Running Guest - Free - Free, the rest Premium; Season's Longest the same (Chris, Dec 2).","sport.streaks.top":{"guest":1,"free":2,"premium":null},"sport.streaks.inplay":{"guest":1,"free":3,"premium":null},"sport.streaks.running":{"guest":1,"free":3,"premium":null},"sport.streaks.longest":{"guest":1,"free":3,"premium":null},"sport.trends.matchup":{"guest":1,"free":3,"premium":null},"sport.trends.team":{"guest":1,"free":3,"premium":null},"sport.trends.league":{"guest":2,"free":4,"premium":null},"h2h.picks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends":{"guest":{"page":1},"free":{"page":5},"premium":null},"h2h.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.trends":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.history":{"guest":3,"free":null,"premium":null,"_about":"the full head-to-head history is a free feature: guests see the last 3 meetings"}},"phone_cards":2,"_phone_cards":"Phones show this many cards in a row section (home, the Arenas, the index pages); desktop shows 3 (Chris, Dec 2).","gating":{"_about":"v2 defaults (Chris, Dec 2): cards open to a guest and to a free account when a list sets no limits of its own. The lists above override these.","guestUnlocks":1,"freeUnlocks":2},"routes":{"_about":"Every sign-up, log-in and Premium link goes through these. The Register and Pricing pages don't exist yet: the # routes open the test-mode modals. Swap a value for the real page when it ships.","register":"#register","login":"#login","pricing":"#pricing"},"copy":{"_about":"Every word on a gated card, panel, strip and banner (Chris, Dec 2: gated content v2); {noun} is pick, trend or streak, {team} a team. Plain hyphens only.","banner":{"_once":"Shown on the first page view of a visit, once per state; x closes it for the rest of the visit. None for Premium.","guest":{"lead":"You're seeing a preview.","rest":"Join free to unlock more, or go Premium for everything."},"free":{"lead":"You're on Free.","rest":"Premium unlocks every pick, trend and streak, every day.","cta":"Go Premium →"}},"freeCard":{"label":"Free with an account","cta":"Join free"},"premGhost":{"label":"Premium"},"premCard":{"label":"Premium {noun}","cta":"Unlock"},"premStrip":{"title":"More {noun}s today","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium →"},"paywall":{"title":"More {noun}s today","perks":["Every pick, trend and streak, unlocked","Segment filters and sorting"],"cta":"Go Premium →","secondary":"Compare plans"},"stickyBar":{"text":"Unlock every {noun}","cta":"Go Premium →"},"listGuest":"See all {team} {noun}s free","listFree":"More {team} {noun}s with Premium","feature":{"due-factor":{"name":"Due Factor","title":"See Due Factor free","body":"Due Factor is free with an account."},"day-of-week":{"name":"Day of Week","title":"See Day of Week free","body":"Day of Week stats are free with an account."},"stats":{"name":"Stats","title":"See full stats free","body":"Stats are free with an account."},"past-odds":{"name":"Past Odds","title":"See past odds free","body":"Past odds are free with an account."},"past-matchups":{"name":"Past Matchups","title":"See past matchups free","body":"Past matchups are free with an account."}},"save":{"title":"Save your odds setup","body":"Create a free account to keep your books and format every time you visit.","cta":"Sign up free","dismiss":"Not now"},"signup":"Sign up free","login":"Log in","member":"Already a member?","dismiss":"Dismiss","_v1":"The v1 card copy below stays until Phase 2 replaces those cards.","joinFree":{"title":"Unlock this {noun} - free","body":"Create a free account in seconds. No payment needed.","cta":"Join for Free","login":"Already a member?","loginLink":"Log in"},"premiumGuest":{"title":"Want everything?","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium"},"premiumFree":{"title":"More {noun}s today","perks":["Every {noun}, unlocked","Every pick, trend and streak, every day"],"cta":"Go Premium"}},"pools":{"_about":"A cap across several lists on a page, counted in page order over the cards in view; past it, Premium.","trends":{"_about":"Chris, Dec 2: a free account sees 5 trend cards in all on a sport Trends page and on a matchup page.","kinds":["sport.trends.matchup","sport.trends.team","sport.trends.league","h2h.trends"],"guest":null,"free":5,"premium":null}},"count_visible":["sport.trends.team","team.trends","h2h.trends","index.trends","index.streaks","index.picks","front.trends","front.streaks","front.picks"],"_count_visible":"Lists filtered by badge pills: the limit counts the cards in view, so each badge shows its top card(s).","where":{"_about":"Which lists on which page: [list kind, CSS selector of the list; its children are the items]. Page types come from the page (see access.js pageType).","home":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"]],"hub":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"]],"_index":"index:{page} (from the address) picks the rules for one index page; index is the fallback.","index":[],"index:picks":[["index.picks",".ix-group .pk-cards"]],"index:trends":[["index.trends",".ix-group .ht-cards"]],"index:streaks":[["index.streaks",".ix-group .sl-cards"]],"_index_open":"The Matchups, Odds and Stats index pages: open to every state, nothing gated (Chris, Dec 2).","index:matchups":[],"index:odds":[],"index:stats":[],"picks":[["sport.picks",".pk-theme .pk-cards"]],"streaks":[["sport.streaks.top","#sportApp .sl-cards"],["sport.streaks.inplay","#sportApp .sk-wgrid:not(.sk-list)"],["sport.streaks.running","#sportApp .sk-list.sk-wgrid"],["sport.streaks.longest","#skRecords .sk-list"]],"trends":[["sport.trends.matchup","#matchup-trends .mt-grid"],["sport.trends.team","#team-trends .tt-cards"],["sport.trends.league","#league-trends .tr-cards"]],"team":[["team.streaks","#tp-streaks .mx-list"],["team.trends","#tp-streaks .tt-cards, #sportApp .tt-cards"]],"h2h":[["h2h.streaks","#mx-streaks .mx-list"],["h2h.history","#mx-h2h tbody"],["h2h.trends","#mx-trends .tt-cards, #mx-trends .mx-ltgrid, #mx-trends .mx-lgrid"]]},"features":{"due":"free","days":"free","odds_settings":"free","stats_recent":"free","stats_sort":"free","units":"free","games_past":"free","h2h_history":"free","daily_card":"free","teams_today":"free"},"feature_words":{"due":"Due Factor","days":"Day of Week stats","odds_settings":"saving your books","stats_recent":"Last 5 and Last 10","stats_sort":"sorting and filters","units":"units and ROI","games_past":"past dates","h2h_history":"the full head-to-head history","daily_card":"the daily card email","teams_today":"the Today filter"},"games_guest_days":2,"h2h_guest_meetings":3,"clicks":{"_about":"Controls that need a feature: [feature, CSS selector]. A click without the feature opens Sign up free.","all":[["odds_settings","#mbBtn"],["daily_card","[data-daily-card]"]],"teams":[["teams_today","#tlToday"],["stats_sort","th[data-sort]"],["stats_sort","[data-tl-side]"]],"stats":[["units","[data-ss-view=\"units\"]"]],"days":[["units","[data-ss-view=\"units\"]"]]},"hide_for_guests":{"_about":"Columns guests don't see (CSS selectors); the row's W-L record stays.","units":".tm-u, .st-u, th[data-sort=\"units\"], .dw-u, .tll-val .tm-u","stats_recent":"th[data-sort=\"l10\"], td.tl-l10, .h2h-l5h"}} (scripts/access.py). Every page loads it after
 * the account script (scripts/account.py, window.rtybAccount).
 *
 *   RTYBAccess.getState()        'guest' | 'free' | 'premium'
 *   RTYBAccess.canSee(feature)   a free feature (config "features")
 *   RTYBAccess.setState(state)   test mode: sets the fake account
 *   RTYBAccess.limit(kind)       a list's limit for the state (config "lists")
 *   RTYBAccess.apply()           re-gate the page (runs on its own on changes)
 *
 * Real accounts later: replace readUser / writeUser with Supabase (the
 * session and the user's plan) and the Go Premium modal with Stripe
 * Checkout. Nothing else changes: every gate goes through getState / canSee.
 * Picks cards stay out of the page HTML: a card's pick, line, price and
 * stats come from picks/cards.json for the cards this state unlocks (later:
 * an endpoint that checks the plan).
 */
(function() {
  'use strict';
  var CFG = {"_about":"Guest / Free / Premium (Chris, Dec 1). TEST MODE: front end only, state in localStorage, not secure. The data is free; Premium is Picks, Trends and Streaks everywhere they appear; a free account (an email) unlocks more of those and the features below. Read by assets/access.js (scripts/access.py bakes this file into it at build). A limit is a number of items per list, {\"page\": n} for n across every list of that kind on the page, or null for all.","states":["guest","free","premium"],"default_state":"guest","lists":{"_rows":"Chris, Dec 2: a row of 3 cards. Home and every sport Arena: Guest - Free - Free (card 1 open, 2 and 3 with a free account). The Picks, Trends and Streaks index pages: Guest - Free - Premium (card 1 open, 2 free, 3 Premium). The Matchups, Odds and Stats index pages: open.","front.picks":{"guest":1,"free":3,"premium":null},"front.trends":{"guest":1,"free":3,"premium":null},"front.streaks":{"guest":1,"free":3,"premium":null},"index.picks":{"guest":1,"free":2,"premium":null},"index.trends":{"guest":1,"free":2,"premium":null},"index.streaks":{"guest":1,"free":2,"premium":null},"sport.picks":{"guest":{"page":1},"free":1,"premium":null,"_free":"1 per narrative; a pick unlocked under one narrative is unlocked everywhere it appears"},"_sport_streaks":"Sport Streaks pages (Chris, Dec 2): Top Streaks of the Day Guest - Free - Premium; In Play Today (All and Up Next) and Still Running Guest - Free - Free, the rest Premium; Season's Longest the same (Chris, Dec 2).","sport.streaks.top":{"guest":1,"free":2,"premium":null},"sport.streaks.inplay":{"guest":1,"free":3,"premium":null},"sport.streaks.running":{"guest":1,"free":3,"premium":null},"sport.streaks.longest":{"guest":1,"free":3,"premium":null},"sport.trends.matchup":{"guest":1,"free":3,"premium":null},"sport.trends.team":{"guest":1,"free":3,"premium":null},"sport.trends.league":{"guest":2,"free":4,"premium":null},"h2h.picks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends":{"guest":{"page":1},"free":{"page":5},"premium":null},"h2h.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.trends":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.history":{"guest":3,"free":null,"premium":null,"_about":"the full head-to-head history is a free feature: guests see the last 3 meetings"}},"phone_cards":2,"_phone_cards":"Phones show this many cards in a row section (home, the Arenas, the index pages); desktop shows 3 (Chris, Dec 2).","gating":{"_about":"v2 defaults (Chris, Dec 2): cards open to a guest and to a free account when a list sets no limits of its own. The lists above override these.","guestUnlocks":1,"freeUnlocks":2},"routes":{"_about":"Every sign-up, log-in and Premium link goes through these. The Register and Pricing pages don't exist yet: the # routes open the test-mode modals. Swap a value for the real page when it ships.","register":"#register","login":"#login","pricing":"#pricing"},"copy":{"_about":"Every word on a gated card, panel, strip and banner (Chris, Dec 2: gated content v2); {noun} is pick, trend or streak, {team} a team. Plain hyphens only.","banner":{"_once":"Shown on the first page view of a visit, once per state; x closes it for the rest of the visit. None for Premium.","guest":{"lead":"You're seeing a preview.","rest":"Join free to unlock more, or go Premium for everything."},"free":{"lead":"You're on Free.","rest":"Premium unlocks every pick, trend and streak, every day.","cta":"Go Premium →"}},"freeCard":{"label":"Free with an account","cta":"Join free"},"premGhost":{"label":"Premium"},"premCard":{"label":"Premium {noun}","cta":"Unlock"},"premStrip":{"title":"More {noun}s today","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium →"},"paywall":{"title":"More {noun}s today","perks":["Every pick, trend and streak, unlocked","Segment filters and sorting"],"cta":"Go Premium →","secondary":"Compare plans"},"stickyBar":{"text":"Unlock every {noun}","cta":"Go Premium →"},"listGuest":"See all {team} {noun}s free","listFree":"More {team} {noun}s with Premium","feature":{"due-factor":{"name":"Due Factor","title":"See Due Factor free","body":"Due Factor is free with an account."},"day-of-week":{"name":"Day of Week","title":"See Day of Week free","body":"Day of Week stats are free with an account."},"stats":{"name":"Stats","title":"See full stats free","body":"Stats are free with an account."},"past-odds":{"name":"Past Odds","title":"See past odds free","body":"Past odds are free with an account."},"past-matchups":{"name":"Past Matchups","title":"See past matchups free","body":"Past matchups are free with an account."}},"save":{"title":"Save your odds setup","body":"Create a free account to keep your books and format every time you visit.","cta":"Sign up free","dismiss":"Not now"},"signup":"Sign up free","login":"Log in","member":"Already a member?","dismiss":"Dismiss","_v1":"The v1 card copy below stays until Phase 2 replaces those cards.","joinFree":{"title":"Unlock this {noun} - free","body":"Create a free account in seconds. No payment needed.","cta":"Join for Free","login":"Already a member?","loginLink":"Log in"},"premiumGuest":{"title":"Want everything?","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium"},"premiumFree":{"title":"More {noun}s today","perks":["Every {noun}, unlocked","Every pick, trend and streak, every day"],"cta":"Go Premium"}},"pools":{"_about":"A cap across several lists on a page, counted in page order over the cards in view; past it, Premium.","trends":{"_about":"Chris, Dec 2: a free account sees 5 trend cards in all on a sport Trends page and on a matchup page.","kinds":["sport.trends.matchup","sport.trends.team","sport.trends.league","h2h.trends"],"guest":null,"free":5,"premium":null}},"count_visible":["sport.trends.team","team.trends","h2h.trends","index.trends","index.streaks","index.picks","front.trends","front.streaks","front.picks"],"_count_visible":"Lists filtered by badge pills: the limit counts the cards in view, so each badge shows its top card(s).","where":{"_about":"Which lists on which page: [list kind, CSS selector of the list; its children are the items]. Page types come from the page (see access.js pageType).","home":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"]],"hub":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"]],"_index":"index:{page} (from the address) picks the rules for one index page; index is the fallback.","index":[],"index:picks":[["index.picks",".ix-group .pk-cards"]],"index:trends":[["index.trends",".ix-group .ht-cards"]],"index:streaks":[["index.streaks",".ix-group .sl-cards"]],"_index_open":"The Matchups, Odds and Stats index pages: open to every state, nothing gated (Chris, Dec 2).","index:matchups":[],"index:odds":[],"index:stats":[],"picks":[["sport.picks",".pk-theme .pk-cards"]],"streaks":[["sport.streaks.top","#sportApp .sl-cards"],["sport.streaks.inplay","#sportApp .sk-wgrid:not(.sk-list)"],["sport.streaks.running","#sportApp .sk-list.sk-wgrid"],["sport.streaks.longest","#skRecords .sk-list"]],"trends":[["sport.trends.matchup","#matchup-trends .mt-grid"],["sport.trends.team","#team-trends .tt-cards"],["sport.trends.league","#league-trends .tr-cards"]],"team":[["team.streaks","#tp-streaks .mx-list"],["team.trends","#tp-streaks .tt-cards, #sportApp .tt-cards"]],"h2h":[["h2h.streaks","#mx-streaks .mx-list"],["h2h.history","#mx-h2h tbody"],["h2h.trends","#mx-trends .tt-cards, #mx-trends .mx-ltgrid, #mx-trends .mx-lgrid"]]},"features":{"due":"free","days":"free","odds_settings":"free","stats_recent":"free","stats_sort":"free","units":"free","games_past":"free","h2h_history":"free","daily_card":"free","teams_today":"free"},"feature_words":{"due":"Due Factor","days":"Day of Week stats","odds_settings":"saving your books","stats_recent":"Last 5 and Last 10","stats_sort":"sorting and filters","units":"units and ROI","games_past":"past dates","h2h_history":"the full head-to-head history","daily_card":"the daily card email","teams_today":"the Today filter"},"games_guest_days":2,"h2h_guest_meetings":3,"clicks":{"_about":"Controls that need a feature: [feature, CSS selector]. A click without the feature opens Sign up free.","all":[["odds_settings","#mbBtn"],["daily_card","[data-daily-card]"]],"teams":[["teams_today","#tlToday"],["stats_sort","th[data-sort]"],["stats_sort","[data-tl-side]"]],"stats":[["units","[data-ss-view=\"units\"]"]],"days":[["units","[data-ss-view=\"units\"]"]]},"hide_for_guests":{"_about":"Columns guests don't see (CSS selectors); the row's W-L record stays.","units":".tm-u, .st-u, th[data-sort=\"units\"], .dw-u, .tll-val .tm-u","stats_recent":"th[data-sort=\"l10\"], td.tl-l10, .h2h-l5h"}};
  var RANK = { guest: 0, free: 1, premium: 2 };
  var KEY = 'rtyb-user', DEV = 'rtyb-dev';

  // ---------------------------------------------------------- state
  function readUser() {
    if (window.rtybAccount && window.rtybAccount.get) return window.rtybAccount.get();
    try { var u = JSON.parse(localStorage.getItem(KEY) || 'null'); return u && u.name ? u : null; } catch (e) { return null; }
  }
  function writeUser(u) {
    if (window.rtybAccount && window.rtybAccount.set) { window.rtybAccount.set(u); return; }
    try { if (u) localStorage.setItem(KEY, JSON.stringify(u)); else localStorage.removeItem(KEY); } catch (e) {}
  }
  function getState() {
    var u = readUser();
    return !u ? 'guest' : u.premium ? 'premium' : 'free';
  }
  function setState(s, email) {
    if (!RANK.hasOwnProperty(s)) return;
    var u = readUser();
    if (s === 'guest') writeUser(null);
    else {
      email = email || (u && u.email) || 'test@example.com';
      var name = (u && u.name) || email.split('@')[0].replace(/[._-]+/g, ' ').replace(/\b\w/g, function(c) { return c.toUpperCase(); });
      writeUser({ name: name, email: email, photo: null, premium: s === 'premium' });
    }
    refresh();
  }
  function canSee(feature) {
    var need = CFG.features[feature];
    return !need || RANK[getState()] >= RANK[need];
  }
  function limit(kind, state) {
    var x = (CFG.lists[kind] || {})[state || getState()];
    return x === undefined ? null : x;
  }
  // the state a locked item needs: the next state up whose limit lets it show.
  // i: its place in its list; pi: its place among that kind's items on the page
  function needFor(kind, i, pi) {
    var s = getState(), up = ['free', 'premium'];
    for (var j = 0; j < up.length; j++) {
      if (RANK[up[j]] <= RANK[s]) continue;
      var x = limit(kind, up[j]);
      if (x === null || (typeof x === 'object' ? pi < x.page : i < x)) return up[j];
    }
    return 'premium';
  }

  // ------------------------------------------------------------- page
  function pageType() {
    if (document.getElementById('mx-trends') || document.getElementById('mx-streaks')) return 'h2h';
    if (document.querySelector('.pk[data-pk-step]')) return 'picks';
    if (/\/teams\/[^\/]+\/$/.test(location.pathname)) return 'team';
    var app = document.getElementById('sportApp');
    if (app) return app.getAttribute('data-section');
    if (document.querySelector('.ix')) {   // each index page its own rules (Chris, Dec 2)
      var ix = (location.pathname.match(/\/(picks|trends|streaks|matchups|odds|stats)\/(?:index\.html)?$/) || [])[1];
      return ix && CFG.where['index:' + ix] ? 'index:' + ix : 'index';
    }
    if (document.getElementById('slate') || document.body.classList.contains('home')) return 'home';
    return '';
  }

  // ------------------------------------------------------------ gates
  // The gated-card system (Chris, Dec 2: the gated-cards reference). Every list on the page
  // that config "where" names is one row of cards (or rows); each item's tier comes from the
  // list's limits: open to everyone, Free, or Premium. slotFor() turns the visitor's state and
  // the item's tier into what it shows; one card a row gets the solid button and the glow.
  var busy = false;
  function cta(need, what) {   // whole views (Due Factor, Day of Week)
    var free = need === 'free';
    return '<div class="acc-cta" role="note"><p class="acc-cta-t">' + (free ? 'Sign up free to see this' : 'Go Premium to see all') + '</p>' +
      (what ? '<p class="acc-cta-d">' + what + '</p>' : '') +
      '<button type="button" class="acc-btn' + (free ? '' : ' acc-btn-gold') + '" data-acc-open="' + (free ? 'signup' : 'premium') + '">' +
      (free ? 'Sign up free' : 'Go Premium') + '</button></div>';
  }

  // SLOT-LOGIC-START (a pure function: tests/test_access.py runs it in Node)
  // state: the visitor's ('guest' | 'free' | 'premium'); tier: the item's ('guest' = open to
  // everyone, 'free', 'premium'); primaryTaken: a card in this row already has the solid button.
  // Returns {kind: 'open' | 'free-cta' | 'premium-cta', tier: null | 'free' | 'premium', emphasis}.
  function slotFor(state, tier, primaryTaken) {
    if (tier === 'guest') return { kind: 'open', tier: null, emphasis: null };
    if (state === 'premium') return { kind: 'open', tier: tier, emphasis: 'secondary' };
    if (state === 'free') {
      if (tier === 'free') return { kind: 'open', tier: 'free', emphasis: 'secondary' };
      return { kind: 'premium-cta', tier: 'premium', emphasis: primaryTaken ? 'secondary' : 'primary' };
    }
    if (tier === 'free') return { kind: 'free-cta', tier: 'free', emphasis: primaryTaken ? 'secondary' : 'primary' };
    return { kind: 'premium-cta', tier: 'premium', emphasis: 'secondary' };
  }
  // SLOT-LOGIC-END

  var SPORT_RE = /\b(NBA|NHL|NFL|NCAAB|NCAAF|MLB|WNBA)\b/;
  var SLUG_SPORT = { nba: 'NBA', nhl: 'NHL', nfl: 'NFL', mlb: 'MLB', wnba: 'WNBA', 'college-basketball': 'NCAAB', 'college-football': 'NCAAF' };
  var ARROW = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
  var CHECK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>';
  function isCard(el) {
    return el.tagName !== 'TR' && /(^|\s)(st-card|tr-card|pk-card|mt-game|mx-card|tt-card|ht-card)(\s|$)/.test(el.className);
  }
  // the sport's league icon, from any on the page that sits next to its name (nav, headings)
  var ICONS = null, LONG = { 'College Basketball': 'NCAAB', 'College Football': 'NCAAF' };
  function sportIcon(sport) {
    if (!ICONS) {
      ICONS = {};
      document.querySelectorAll('svg.sport-icon').forEach(function(svg) {
        var p = svg.parentNode, name = p ? (p.textContent || '').trim() : '';
        name = LONG[name] || name;
        if (/^[A-Z]{2,5}$/.test(name) && !ICONS[name]) ICONS[name] = svg.outerHTML;
      });
    }
    return ICONS[sport] || '';
  }
  // a team's logo by its code, from anywhere on the page it sits next to that code
  var LOGO_SEL = 'img, .tlogo, [class*="logo"], [class*="badge"]';
  var LOGOS = {};
  function findLogo(code) {
    if (LOGOS[code]) return LOGOS[code];
    var hit = '';
    document.querySelectorAll('span, b, strong, a').forEach(function(x) {
      if (hit || x.children.length || (x.textContent || '').trim() !== code || x.closest('.acc-face')) return;
      var prev = x.previousElementSibling;
      if (prev && prev.matches(LOGO_SEL)) hit = prev.outerHTML;
      else if (x.parentNode && x.parentNode.querySelector(':scope > img, :scope > .tlogo')) hit = x.parentNode.querySelector(':scope > img, :scope > .tlogo').outerHTML;
    });
    return (LOGOS[code] = hit);
  }
  function logoLine(a, b) {
    return '<span class="acc-tm">' + findLogo(a) + '<span>' + esc(a) + '</span></span><span class="acc-at">@</span>' +
      '<span class="acc-tm">' + findLogo(b) + '<span>' + esc(b) + '</span></span>';
  }
  // a locked card's header: the sport, the matchup and the time (public schedule facts only)
  function cardInfo(el) {
    if (el.__acc) return el.__acc;
    var t = (el.innerText || el.textContent || '').replace(/ /g, ' ');
    var sport = (t.match(SPORT_RE) || [])[1];
    if (!sport) {
      var slug = (location.pathname.match(/\/(nba|nhl|nfl|mlb|wnba|college-basketball|college-football)\//) || [])[1];
      var group = el.closest('.ix-group');
      sport = SLUG_SPORT[slug] || (group && group.querySelector('.ix-sport') ? LONG[group.querySelector('.ix-sport').textContent.trim()] || group.querySelector('.ix-sport').textContent.trim() : '');
    }
    var codes = t.match(/\b([A-Z][A-Z0-9&]{1,4})\s*@\s*([A-Z][A-Z0-9&]{1,4})\b/);
    var when = (t.match(/((?:Today|Tonight|Tomorrow|Mon|Tue|Wed|Thu|Fri|Sat|Sun)[^\n\d]{0,6})?\d{1,2}:\d{2}\s?[AP]M(?: ET)?/) || [''])[0].replace(/^[\s·]+|[\s·]+$/g, '');
    if (!when && /\bFINAL\b/.test(t)) when = 'Final';
    return (el.__acc = { sport: sport || '', logos: codes ? logoLine(codes[1], codes[2]) : '', when: when });
  }
  function wordOf(kind) { return /picks/.test(kind) ? 'pick' : /streaks/.test(kind) ? 'streak' : /history/.test(kind) ? 'meeting' : 'trend'; }
  function fill(s, noun) { return String(s || '').replace(/\{noun\}/g, noun); }
  // the call to action for a slot, from config "copy" (one place for every word)
  function gateHtml(slot, kind, compact) {
    var C = CFG.copy || {}, noun = wordOf(kind), h = '';
    if (slot.kind === 'free-cta') {
      var j = C.joinFree || {};
      h = '<h3 class="acc-gate-t">' + esc(fill(j.title, noun)) + '</h3>' + (compact ? '' : '<p class="acc-gate-d">' + esc(j.body) + '</p>') +
        '<button type="button" class="acc-gbtn ' + (slot.emphasis === 'primary' ? 'acc-gbtn-free' : 'acc-gbtn-free-outline') + '" data-acc-open="signup">' + esc(j.cta) + ' ' + ARROW + '</button>' +
        '<p class="acc-small">' + esc(j.login) + ' <button type="button" class="acc-link" data-acc-open="signup">' + esc(j.loginLink) + '</button></p>';
    } else if (slot.emphasis === 'primary') {   // a free account's next step: Premium
      var f = C.premiumFree || {};
      h = '<h3 class="acc-gate-t">' + esc(fill(f.title, noun)) + '</h3>' +
        (compact ? '' : '<ul class="acc-perks">' + (f.perks || []).slice(0, 2).map(function(x) { return '<li>' + CHECK + '<span>' + esc(fill(x, noun)) + '</span></li>'; }).join('') + '</ul>') +
        '<button type="button" class="acc-gbtn acc-gbtn-premium" data-acc-open="premium">' + esc(f.cta) + ' ' + ARROW + '</button>';
    } else {   // Premium, the quieter way (a guest's, or a free account's second Premium card)
      var g = C.premiumGuest || {};
      h = '<h3 class="acc-gate-t">' + esc(fill(g.title, noun)) + '</h3>' + (compact ? '' : '<p class="acc-gate-d">' + esc(fill(g.body, noun)) + '</p>') +
        '<button type="button" class="acc-gbtn acc-gbtn-premium-outline" data-acc-open="premium">' + esc(g.cta) + '</button>';
    }
    return h;
  }
  function faceHtml(el, slot, kind) {
    var i = cardInfo(el), key = slot.kind + slot.emphasis;
    var head = i.logos || i.when ? '<div class="acc-face-top"><span class="acc-face-match">' + sportIcon(i.sport) + '<span class="acc-face-logos">' + i.logos + '</span></span>' +
      (i.when ? '<span class="acc-face-time">' + esc(i.when) + '</span>' : '') + '</div>'
      : '<div class="acc-face-top"><span class="acc-sport">' + sportIcon(i.sport) + esc(i.sport) + '</span></div>';
    // the preview is placeholder bars, never the card's own content
    var preview = '<div class="acc-preview" aria-hidden="true"><span class="acc-ph-logo"></span><span class="acc-ph-lines">' +
      '<span class="acc-ph-line"></span><span class="acc-ph-line acc-ph-stat"></span><span class="acc-ph-line" style="width:55%"></span></span></div>';
    return '<div class="acc-face" data-key="' + key + '">' + head + preview + '<div class="acc-gate">' + gateHtml(slot, kind) + '</div></div>';
  }
  function bandHtml(slot, kind) {
    return '<div class="acc-band" data-key="' + slot.kind + slot.emphasis + '" data-tier="' + slot.tier + '">' + gateHtml(slot, kind, true) + '</div>';
  }
  function setTier(el, slot) {
    if (!isCard(el)) return;
    if (slot && slot.tier) { el.setAttribute('data-tier', slot.tier); el.setAttribute('data-emphasis', slot.emphasis || 'primary'); }
    else { el.removeAttribute('data-tier'); el.removeAttribute('data-emphasis'); }
  }
  function lockItem(el, slot, withCta, kind) {
    el.setAttribute('data-acc-need', slot.kind === 'free-cta' ? 'free' : 'premium');
    if (isCard(el)) {
      cardInfo(el);   // read before the card's own content is hidden
      el.classList.add('acc-lock', 'acc-card');
      setTier(el, slot);
      var f = el.querySelector(':scope > .acc-face'), key = slot.kind + slot.emphasis;
      if (f && f.getAttribute('data-key') !== key) { f.remove(); f = null; }
      if (!f) el.insertAdjacentHTML('beforeend', faceHtml(el, slot, kind));
      return;
    }
    el.classList.add('acc-lock');
    var old = el.querySelector(':scope > .acc-cta');
    if (old) old.remove();
    if (withCta && el.tagName === 'TR') {
      var pv = el.previousElementSibling, k = slot.kind + slot.emphasis;
      if (pv && pv.classList.contains('acc-cta-row') && pv.getAttribute('data-key') === k) return;
      if (pv && pv.classList.contains('acc-cta-row')) pv.remove();
      var row = document.createElement('tr');
      row.className = 'acc-cta-row';
      row.setAttribute('data-key', k);
      row.innerHTML = '<td colspan="99">' + bandHtml(slot, kind) + '</td>';
      el.parentNode.insertBefore(row, el);
    }
  }
  function unlockItem(el, slot) {
    el.classList.remove('acc-lock', 'acc-card');
    el.removeAttribute('data-acc-need');
    setTier(el, slot || null);
    var c = el.querySelector(':scope > .acc-cta');
    if (c) c.remove();
    var f = el.querySelector(':scope > .acc-face');
    if (f) f.remove();
  }
  function itemsOf(list) {
    return Array.prototype.filter.call(list.children, function(c) {
      return !c.classList.contains('acc-cta') && !c.classList.contains('acc-cta-row') && !c.classList.contains('acc-band') && !c.classList.contains('acc-face') && c.tagName !== 'BUTTON';
    });
  }
  function within(lim, i, pi) { return lim === null || lim === undefined || (typeof lim === 'object' ? pi < lim.page : i < lim); }
  function gateLists(type) {
    var page = {}, pooled = {}, state = getState();
    function poolOf(kind) {
      return Object.keys(CFG.pools || {}).filter(function(n) { return n.charAt(0) !== '_' && CFG.pools[n].kinds.indexOf(kind) !== -1; })[0];
    }
    (CFG.where[type] || []).forEach(function(w) {
      var kind = w[0];
      document.querySelectorAll(w[1]).forEach(function(list) {
        var items = itemsOf(list), first = null, firstSlot = null, primary = false;
        if (/^(front|index)\./.test(kind)) {   // phones: 2 cards a row (the 3rd stays on desktop)
          var phone = window.matchMedia('(max-width: 640px)').matches, k = 0;
          items.forEach(function(el) {
            var drop = phone && !el.hidden && ++k > (CFG.phone_cards || 2);
            el.classList.toggle('acc-phone-off', !!drop);
          });
          items = items.filter(function(el) { return !el.classList.contains('acc-phone-off'); });
        }
        if ((CFG.count_visible || []).indexOf(kind) !== -1) {   // badge-filtered lists: the cards in view
          var shown = function(el) { return !el.hidden && el.getClientRects().length > 0; };
          items.forEach(function(el) { if (!shown(el)) unlockItem(el); });
          items = items.filter(shown);
        }
        items.forEach(function(el, i) {
          var pi = (page[kind] = (page[kind] || 0) + 1) - 1;
          // the item's tier: open to everyone, Free, or Premium (a pool caps a free account across lists)
          var tier = within(limit(kind, 'guest'), i, pi) ? 'guest' : within(limit(kind, 'free'), i, pi) ? 'free' : 'premium';
          var pn = poolOf(kind), cap = pn ? CFG.pools[pn].free : null;
          if (tier !== 'premium' && cap !== null && cap !== undefined && !el.hidden && el.getClientRects().length) {
            if ((pooled[pn] || 0) >= cap) tier = 'premium';
            else pooled[pn] = (pooled[pn] || 0) + 1;
          }
          var slot = slotFor(state, tier, primary);
          if (slot.kind === 'open') { unlockItem(el, slot); return; }
          if (slot.emphasis === 'primary') primary = true;
          lockItem(el, slot, !first, kind);
          if (!first) { first = el; firstSlot = slot; }
        });
        // a table's call to action is its own row, right above the first locked row
        list.querySelectorAll(':scope > .acc-cta-row').forEach(function(r) {
          if (!first || r.nextElementSibling !== first) r.remove();
        });
        // a list of rows: one band across the section, right above the first locked row
        var band = list.querySelector(':scope > .acc-band'), rows = first && !isCard(first) && first.tagName !== 'TR';
        var key = rows ? firstSlot.kind + firstSlot.emphasis : '';
        if (band && (!rows || band.nextElementSibling !== first || band.getAttribute('data-key') !== key)) { band.remove(); band = null; }
        if (rows && !band) first.insertAdjacentHTML('beforebegin', bandHtml(firstSlot, kind));
      });
    });
    // a pick unlocked under one narrative is unlocked everywhere it appears
    // (only a pick unlocked in view counts: a hidden tab's copy is left unlocked, not opened)
    var open = {};
    document.querySelectorAll('[data-pk-id]:not(.acc-lock)').forEach(function(el) {
      if (!el.hidden && el.getClientRects().length) open[el.getAttribute('data-pk-id')] = 1;
    });
    document.querySelectorAll('[data-pk-id].acc-lock').forEach(function(el) { if (open[el.getAttribute('data-pk-id')]) unlockItem(el); });
    document.querySelectorAll('.acc-lock:not(.acc-card) > .acc-cta').forEach(function(c) { c.remove(); });
    banner();
  }
  // BANNER-LOGIC-START (a pure function: tests/test_access.py runs it in Node)
  // The tier banner shows on the first page view of a visit only, once per state (Chris, Dec 2:
  // gated content v2). store: the visit's storage (get/set); shown: this page view's memory;
  // state: 'guest' | 'free' | 'premium'. x writes 'dismissed' and clears shown[state].
  function bannerShows(store, shown, state) {
    if (state !== 'guest' && state !== 'free') return false;
    if (shown[state]) return true;                              // already up on this page view
    if (store.get('rtyb:tierBanner:' + state)) return false;    // seen or closed earlier this visit
    store.set('rtyb:tierBanner:' + state, 'seen');
    shown[state] = true;
    return true;
  }
  // BANNER-LOGIC-END
  var MEM = {}, SHOWN = {};
  var VISIT = {   // sessionStorage, or memory where storage is blocked
    get: function(k) { try { return sessionStorage.getItem(k); } catch (e) { return MEM[k] || null; } },
    set: function(k, v) { try { sessionStorage.setItem(k, v); } catch (e) { MEM[k] = v; } }
  };
  function route(name) { return ((CFG.routes || {})[name]) || '#' + name; }
  var X_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  // the banner above the first gated section (Guest: a preview; Free: you're on Free); none for Premium
  function banner() {
    var state = getState(), b = document.getElementById('accBanner'), C = CFG.copy || {}, copy = (C.banner || {})[state];
    var locked = document.querySelector('.acc-lock');
    if (!copy || !locked || !bannerShows(VISIT, SHOWN, state)) { if (b) b.remove(); return; }
    if (b && b.getAttribute('data-state') === state) return;
    if (b) b.remove();
    var end = state === 'guest'
      ? '<span>' + esc(C.member) + ' <a class="acc-banner-link" href="' + esc(route('login')) + '">' + esc(C.login) + '</a></span>'
      : '<a class="acc-b acc-b-prem" href="' + esc(route('pricing')) + '">' + esc(copy.cta) + '</a>';
    var html = '<div class="acc-banner" id="accBanner" role="region" aria-label="Account status" data-state="' + state + '" data-tier="' + (state === 'guest' ? 'free' : 'premium') + '">' +
      '<p><strong>' + esc(copy.lead) + '</strong> ' + esc(copy.rest) + '</p>' +
      '<div class="acc-banner-end">' + end + '<button type="button" class="acc-dismiss" data-acc-dismiss aria-label="' + esc(C.dismiss || 'Dismiss') + '">' + X_ICON + '</button></div></div>';
    var head = document.querySelector('.ix-head') || document.querySelector('.page-head');
    if (head) { head.insertAdjacentHTML('afterend', html); return; }
    var sec = locked.closest('section, .fr-sec') || locked.parentNode;
    sec.insertAdjacentHTML('beforebegin', html);
  }
  function dismissBanner() {
    var state = getState();
    VISIT.set('rtyb:tierBanner:' + state, 'dismissed');
    SHOWN[state] = false;
    var b = document.getElementById('accBanner');
    if (b) b.remove();
  }
  // whole views a free account unlocks (Due Factor, Day of Week)
  function gateViews(type) {
    var app = document.getElementById('sportApp');
    if (!app) return;
    var feat = { due: 'due', days: 'days' }[type];
    var box = app.parentNode.querySelector(':scope > .acc-view');
    if (feat && !canSee(feat)) {
      app.classList.add('acc-blur');
      if (!box) app.insertAdjacentHTML('beforebegin', '<div class="acc-view">' + cta('free', esc(CFG.feature_words[feat]) + ' is free with an account.') + '</div>');
    } else {
      app.classList.remove('acc-blur');
      if (box) box.remove();
    }
  }
  // picks: a card's pick, line, price and stats come in only for unlocked cards
  var BODIES = null, loading = null;
  function fillPicks() {
    var cards = document.querySelectorAll('[data-pk-id]');
    if (!cards.length) return;
    var src = (document.querySelector('[data-pk-src]') || {}).getAttribute && document.querySelector('[data-pk-src]').getAttribute('data-pk-src');
    if (!BODIES && src && !loading) {
      loading = fetch(src, { cache: 'no-store' }).then(function(r) { return r.ok ? r.json() : {}; }).catch(function() { return {}; })
        .then(function(d) { BODIES = d || {}; apply(); });
      return;
    }
    if (!BODIES) return;
    cards.forEach(function(c) {
      var slot = c.querySelector('[data-pk-slot]'), id = slot && slot.getAttribute('data-pk-key'), locked = c.classList.contains('acc-lock');
      if (!slot) return;
      var want = locked || c.hidden || !c.getClientRects().length ? 'lock' : 'open';   // only cards in view get their pick
      if (slot.getAttribute('data-pk-has') === want) return;
      slot.innerHTML = want === 'lock' || !BODIES[id] ? '<p class="pk-pick pk-hid">Pick, line and price unlock with an account</p>'
        : BODIES[id];
      slot.setAttribute('data-pk-has', want);
    });
  }
  // columns and controls
  function gateColumns() {
    document.documentElement.setAttribute('data-access', getState());
  }
  function apply() {
    if (busy) return;
    busy = true;
    try {
      var type = pageType();
      gateColumns();
      gateLists(type);
      gateViews(type);
      fillPicks();
      daily();
    } finally { busy = false; }
  }

  // Games: guests see today and yesterday; earlier dates need an account
  function gamesPastBlocked(e) {
    if (pageType() !== 'games' || canSee('games_past')) return false;
    var cal = e.target.closest('#dateCal'), prev = e.target.closest('#datePrev');
    if (cal) return true;
    if (!prev) return false;
    var lbl = document.querySelector('.date-label');
    if (!lbl) return false;
    var now = new Date(), d = new Date(lbl.textContent + ' ' + now.getFullYear() + ' 12:00');
    if (d - now > 60 * 864e5) d.setFullYear(d.getFullYear() - 1);
    var back = Math.round((new Date(now.toDateString()) - new Date(d.toDateString())) / 864e5);
    return back >= (CFG.games_guest_days || 2) - 1;
  }

  // ---------------------------------------------------------- modals
  function esc(s) { return String(s).replace(/[&<>"]/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function closeModal() { var m = document.getElementById('accModal'); if (m) m.remove(); }
  function openModal(kind, feature) {
    closeModal();
    var am = document.getElementById('acctMenu');
    if (am) { am.hidden = true; var av = document.getElementById('acctAvatar'); if (av) av.setAttribute('aria-expanded', 'false'); }
    var free = kind === 'signup', what = feature && CFG.feature_words[feature];
    var body = free
      ? '<h2 class="acc-m-h">Sign up free</h2><p class="acc-m-p">' + (what ? esc(what.charAt(0).toUpperCase() + what.slice(1)) + ' is free with an account. ' : '') +
        'More picks, trends and streaks, plus Due Factor, Day of Week and more.</p>' +
        '<form class="acc-form" id="accForm"><label class="acc-m-l" for="accEmail">Email</label>' +
        '<input class="acc-in" id="accEmail" type="email" required autocomplete="email" placeholder="you@example.com">' +
        '<button type="submit" class="acc-btn">Sign up free</button></form>' +
        '<p class="acc-m-small">Already have an account? Enter the same email to sign in.</p>'
      : '<h2 class="acc-m-h">Go Premium</h2><p class="acc-m-p">Every pick, trend and streak, on every page.</p>' +
        '<div class="acc-test">Test mode, no payment</div>' +
        '<button type="button" class="acc-btn acc-btn-gold" id="accPay">Start Premium</button>';
    document.body.insertAdjacentHTML('beforeend', '<div class="acc-modal" id="accModal" role="dialog" aria-modal="true" aria-label="' + (free ? 'Sign up free' : 'Go Premium') + '">' +
      '<div class="acc-m-card"><button type="button" class="acc-x" data-acc-close aria-label="Close">&times;</button>' + body + '</div></div>');
    var f = document.getElementById('accForm');
    if (f) {
      document.getElementById('accEmail').focus();
      f.addEventListener('submit', function(e) { e.preventDefault(); setState(getState() === 'premium' ? 'premium' : 'free', document.getElementById('accEmail').value.trim()); closeModal(); });
    }
    var pay = document.getElementById('accPay');
    if (pay) pay.addEventListener('click', function() { setState('premium'); closeModal(); });
  }

  // ------------------------------------------------- header + account menu
  function header() {
    var plan = document.getElementById('acctPlan'), s = getState();
    if (plan) { plan.className = 'acct-plan acc-plan acc-plan-' + s; plan.textContent = s === 'premium' ? 'Premium' : 'Free'; }
    var menu = document.getElementById('acctMenu');
    if (menu && !menu.querySelector('[data-acc-go]')) {
      var out = menu.querySelector('#acctSignOut');
      out.insertAdjacentHTML('beforebegin', '<button type="button" class="acct-item" data-daily-card role="switch" aria-checked="false">Daily card email <span class="acct-switch" aria-hidden="true"></span></button>' +
        '<button type="button" class="acct-item acc-go" data-acc-go data-acc-open="premium">Go Premium</button>');
    }
    var go = menu && menu.querySelector('[data-acc-go]');
    if (go) go.hidden = s === 'premium';
  }
  function daily() {
    var b = document.querySelector('[data-daily-card]');
    if (!b) return;
    var on = false;
    try { on = localStorage.getItem('rtyb-daily-card') === '1'; } catch (e) {}
    b.setAttribute('aria-checked', String(on && canSee('daily_card')));
  }

  // ------------------------------------------------------ dev switcher
  function devOn() {
    var m = /[?&]dev=([01])\b/.exec(location.search);
    try {
      if (m) { if (m[1] === '1') localStorage.setItem(DEV, '1'); else localStorage.removeItem(DEV); }
      return localStorage.getItem(DEV) === '1';
    } catch (e) { return !!(m && m[1] === '1'); }
  }
  function devBar() {
    var bar = document.getElementById('accDev');
    if (!devOn()) { if (bar) bar.remove(); return; }
    if (!bar) {
      document.body.insertAdjacentHTML('beforeend', '<div class="acc-dev" id="accDev" role="group" aria-label="Test: access state"><span class="acc-dev-l">Test</span>' +
        CFG.states.map(function(s) { return '<button type="button" class="acc-dev-b" data-acc-dev="' + s + '">' + s.charAt(0).toUpperCase() + s.slice(1) + '</button>'; }).join('') + '</div>');
      bar = document.getElementById('accDev');
    }
    bar.querySelectorAll('[data-acc-dev]').forEach(function(b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-acc-dev') === getState())); });
  }

  // ------------------------------------------------------------ wiring
  function refresh() { header(); devBar(); apply(); }
  document.addEventListener('click', function(e) {
    var t = e.target;
    var dev = t.closest('[data-acc-dev]');
    if (dev) { setState(dev.getAttribute('data-acc-dev')); return; }
    if (t.closest('[data-acc-close]') || t.id === 'accModal') { closeModal(); return; }
    var open = t.closest('[data-acc-open]');
    if (open) { e.preventDefault(); openModal(open.getAttribute('data-acc-open')); return; }
    // the header's Sign in, and every Go Premium / #premium link
    var a = t.closest('a');
    if (t.closest('[data-acc-dismiss]')) { dismissBanner(); return; }
    var r = a && routeOf(a.getAttribute('href'));
    if (r) { e.preventDefault(); openModal(r === 'pricing' ? 'premium' : 'signup'); return; }
    if (a && a.classList.contains('hn-signin')) { e.preventDefault(); openModal('signup'); return; }
    if (a && /#premium$/.test(a.getAttribute('href') || '') && !a.closest('.acct-menu')) {
      e.preventDefault(); openModal(getState() === 'guest' && !/premium/i.test(a.textContent) ? 'signup' : 'premium'); return;
    }
    var dc = t.closest('[data-daily-card]');
    if (dc && canSee('daily_card')) {
      e.stopPropagation();
      try { localStorage.setItem('rtyb-daily-card', dc.getAttribute('aria-checked') === 'true' ? '0' : '1'); } catch (x) {}
      daily(); return;
    }
  });
  // controls a free account unlocks: caught before the page's own handlers
  document.addEventListener('click', function(e) {
    var type = pageType(), rules = (CFG.clicks.all || []).concat(CFG.clicks[type] || []);
    for (var i = 0; i < rules.length; i++) {
      if (e.target.closest(rules[i][1]) && !canSee(rules[i][0])) {
        e.preventDefault(); e.stopImmediatePropagation(); openModal('signup', rules[i][0]); return;
      }
    }
    if (gamesPastBlocked(e)) { e.preventDefault(); e.stopImmediatePropagation(); openModal('signup', 'games_past'); }
  }, true);
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape') closeModal(); });
  window.addEventListener('storage', function(e) { if (e.key === KEY) refresh(); });

  // columns guests don't see
  function hideCss() {
    var css = Object.keys(CFG.hide_for_guests).filter(function(k) { return k.charAt(0) !== '_'; }).map(function(k) {
      return 'html[data-access="guest"] ' + CFG.hide_for_guests[k].split(',').join(', html[data-access="guest"] ') + ' { display: none !important; }';
    }).join('\n');
    var st = document.createElement('style');
    st.id = 'accHide';
    st.textContent = css;
    document.head.appendChild(st);
  }

  // a link to one of config "routes" that is still a # route (no page yet): which one
  function routeOf(href) {
    if (!href || href.charAt(0) !== '#') return null;
    var R = CFG.routes || {};
    for (var k in R) { if (k.charAt(0) !== '_' && R[k] === href) return k; }
    return null;
  }

  window.RTYBAccess = { getState: getState, getTier: getState, routes: CFG.routes, copy: CFG.copy, setState: setState, canSee: canSee, limit: limit, apply: apply, open: openModal };
  function init() {
    hideCss();
    // any account change (the avatar menu's Sign out too) re-gates the page
    var acct = window.rtybAccount;
    if (acct && acct.set && !acct.__acc) {
      var set = acct.set;
      acct.set = function(u) { set(u); refresh(); };
      acct.__acc = true;
    }
    refresh();
    // arriving on a # route (a link from elsewhere): open its modal
    var r0 = routeOf(location.hash);
    if (r0) openModal(r0 === 'pricing' ? 'premium' : 'signup');
    // pages draw in the browser (sport.js, matchup pages): gate whatever they add
    var t = null;
    new MutationObserver(function() {
      if (busy) return;
      if (t) cancelAnimationFrame(t);
      t = requestAnimationFrame(function() { t = null; apply(); });
    }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.matchMedia('(max-width: 640px)').addEventListener('change', function() { apply(); });
})();
