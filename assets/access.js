/*
 * Guest / Free / Premium (Chris, Dec 1), TEST MODE: front end only, not secure.
 * The build writes this file to assets/access.js with config/access.json in
 * place of {"_about":"Guest / Free / Premium (Chris, Dec 1). TEST MODE: front end only, state in localStorage, not secure. The data is free; Premium is Picks, Trends and Streaks everywhere they appear; a free account (an email) unlocks more of those and the features below. Read by assets/access.js (scripts/access.py bakes this file into it at build). A limit is a number of items per list, {\"page\": n} for n across every list of that kind on the page, or null for all.","states":["guest","free","premium"],"default_state":"guest","lists":{"_rows":"Chris, Dec 2: a row of 3 cards. Home and every sport Arena: Guest - Free - Free (card 1 open, 2 and 3 with a free account). The Picks, Trends and Streaks index pages: Guest - Free - Premium (card 1 open, 2 free, 3 Premium). The Matchups, Odds and Stats index pages: open.","front.picks":{"guest":1,"free":3,"premium":null},"front.trends":{"guest":1,"free":3,"premium":null},"front.streaks":{"guest":1,"free":3,"premium":null},"index.picks":{"guest":1,"free":2,"premium":null},"index.trends":{"guest":1,"free":2,"premium":null},"index.streaks":{"guest":1,"free":2,"premium":null},"sport.picks":{"guest":1,"free":3,"premium":null,"_free":"Chris, Dec 15: the Trends rule (1 open, 3 with a free account, the rest Premium) for the whole page, a total across every narrative (budget). Was 4 (Dec 2)."},"_sport_streaks":"Sport Streaks pages (Chris, Dec 2; Dec 15: the Trends rule): each section 1 open, up to its free count with a free account, the rest Premium, a total across every pill and sort (budget), not per view.","sport.streaks.top":{"guest":1,"free":2,"premium":null},"sport.streaks.inplay":{"guest":1,"free":3,"premium":null},"sport.streaks.running":{"guest":1,"free":3,"premium":null},"sport.streaks.longest":{"guest":1,"free":3,"premium":null},"_sport_trends":"Sport Trends pages (Chris, Dec 2): each section 1 open, 2 more with a free account, the rest Premium; in total across every badge, segment and sort (see \"budget\").","sport.trends.matchup":{"guest":1,"free":3,"premium":null},"sport.trends.team":{"guest":1,"free":3,"premium":null},"sport.trends.league":{"guest":1,"free":3,"premium":null},"h2h.picks":{"guest":{"page":1},"free":{"page":3},"premium":null},"_h2h_trends":"Matchup pages (Chris, Dec 3): one Matchup Trend, one Team Trend and one League Trend open to a guest; a free account 3 of each (the sport Trends pages' rule); the rest Premium.","h2h.trends.matchup":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends.team":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends.league":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.trends":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.history":{"guest":3,"free":null,"premium":null,"_about":"the full head-to-head history is a free feature: guests see the last 3 meetings"},"bb.trends":{"guest":1,"free":2,"premium":null,"_about":"Best Bets articles (Chris, Dec 14): Trends & Streaks rows, 1 open to guests, 2 with a free account, the rest Premium."},"_parlays":"Parlays (Chris, Dec 18): the Picks look. The build marks the day's random open cards (data-acc-tier): a sport page 1 for guests, 2 with a free account; the Parlays index 2 and 5; every other card a Premium stand-in.","sport.parlays":{"guest":{"page":1},"free":{"page":2},"premium":null},"hub.parlays":{"guest":{"page":2},"free":{"page":5},"premium":null},"multi.parlays":{"guest":{"page":1},"free":{"page":2}},"front.parlays":{"guest":{"page":1},"free":{"page":2},"premium":null}},"phone_cards":2,"_phone_cards":"Phones show this many cards in a row section (home, the Arenas, the index pages); desktop shows 3 (Chris, Dec 2).","gating":{"_about":"v2 defaults (Chris, Dec 2): cards open to a guest and to a free account when a list sets no limits of its own. The lists above override these.","guestUnlocks":1,"freeUnlocks":2},"routes":{"_about":"Every sign-up, log-in and Premium link goes through these: a path from the site root (the page adds ?next= with where the visitor was), or a # route that opens a test-mode modal (none left: Log in is login/, Dec 3). Register and Pricing: Chris, Dec 2.","register":"register/","login":"login/","pricing":"pricing/"},"plans":{"_about":"Plan names and prices, the one place (Chris, Dec 2): /register/ and /pricing/ (scripts/plans_pages.py) read them at build. checkout: the plan's live Stripe Payment Link (Dec 3); Stripe sends the buyer back to /pricing/?paid={plan}, which marks the browser Premium (still the front-end account, not secure, until the Worker checks Stripe).","free":{"name":"Free"},"premium":{"name":"Premium"},"monthly":{"name":"Monthly","price":9.99,"per":"month","note":"Auto-renews every month at $9.99 until you cancel. Cancel anytime.","checkout":"https://buy.stripe.com/4gM7sN3OHa8X37C06E77O00","renew":"Renews automatically every month at $9.99 until you cancel. Cancel anytime from your account."},"yearly":{"name":"Yearly","price":99.99,"per":"year","badge":"2 months free","checkout":"https://buy.stripe.com/bJe28tbh994T9w08Da77O01","highlight":true,"note":"Billed $99.99 a year, auto-renews every year until you cancel. Works out to <strong>$8.33/month</strong>.","renew":"Renews automatically every year at $99.99 until you cancel. Cancel anytime from your account."},"_recurring":"Chris, Dec 4: say everywhere that both plans are recurring (auto-renew) until canceled: plan cards (note), the checkout box (renew), the account page."},"copy":{"_about":"Every word on a gated card, panel, strip and banner (Chris, Dec 2: gated content v2); {noun} is pick, trend or streak, {team} a team. Plain hyphens only.","banner":{"_once":"Shown on the first page view of a visit, once per state; x closes it for the rest of the visit. None for Premium.","guest":{"lead":"You're seeing a preview.","leadTeam":"You're seeing a preview of {team}.","leadMatchup":"You're seeing a preview of this matchup.","rest":"Join free to unlock more, or go Premium for everything."},"free":{"lead":"You're on Free.","rest":"Premium unlocks every pick, trend and streak, every day.","cta":"Go Premium →"}},"freeCard":{"label":"Free with an account","cta":"Join free"},"premGhost":{"label":"Premium"},"premCard":{"label":"Premium {noun}","cta":"Unlock"},"premJoin":{"_about":"The locked Premium card's button, guest and free (Chris, Dec 2). JOIN RTYB is the one approved exception to writing the full name; the aria-label says it in full. Guests go to register, free accounts to pricing.","cta":"JOIN RTYB","aria":"Join Run To Your Bets"},"premStrip":{"title":"More {noun}s today","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium →"},"paywall":{"title":"More {noun}s today","perks":["Every pick, trend and streak, unlocked","Segment filters and sorting"],"cta":"Go Premium →","secondary":"Compare plans"},"stickyBar":{"text":"Unlock every {noun}","cta":"Go Premium →"},"listGuest":"See all {team} {noun}s free","listFree":"More {team} {noun}s with Premium","feature":{"due-factor":{"name":"Due Factor","title":"See Due Factor free","body":"Due Factor is free with an account."},"day-of-week":{"name":"Day of Week","title":"See Day of Week free","body":"Day of Week stats are free with an account."},"stats":{"name":"Stats","title":"See full stats free","body":"Stats are free with an account."},"past-odds":{"name":"Past Odds","title":"See past odds free","body":"Odds older than 2 days are free with an account."},"past-matchups":{"name":"Past Matchups","title":"See past matchups free","body":"Matchups older than 2 days are free with an account."},"next-game":{"name":"Next Game","title":"Next Game is Premium","body":"Next Game comes with Premium."}},"featurePremium":{"title":"{feature} is Premium","cta":"Go Premium →"},"statsGuest":{"title":"See every segment free","body":"The first segment is open to everyone. Every other segment is free with an account.","cta":"Sign up free","dismiss":"Not now"},"rideGuest":{"title":"Ride any team's streak free","body":"Every team, every bet and every streak this season is free with an account.","cta":"Sign up free","dismiss":"Not now"},"segGuest2h":{"title":"See 2nd Half results free","body":"2nd Half results are free with an account.","cta":"Sign up free","dismiss":"Not now"},"segGuest":{"title":"See Game and 2nd Half free","body":"Game and 2nd Half odds and results are free with an account.","cta":"Sign up free","dismiss":"Not now"},"teamsGuest":{"title":"See more with a free account","body":"This view is free for every team. A free account opens the top 5 in every other segment, market and Home / Away. Premium opens every team.","cta":"Sign up free","dismiss":"Not now"},"streakGuest":{"title":"See every streak free","body":"Each team's current streak is free with an account.","cta":"Sign up free","dismiss":"Not now"},"todayGuest":{"title":"Today is Premium","body":"The Today filter comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"todayPremium":{"tier":"premium","title":"Today is Premium","body":"The Today filter comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"seasonGuest":{"title":"Past seasons are Premium","body":"Last season's numbers come with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"seasonPremium":{"tier":"premium","title":"Past seasons are Premium","body":"Last season's numbers come with Premium.","cta":"Go Premium →","dismiss":"Not now"},"dueGuest":{"title":"Unlock every segment","body":"The first segment is open to everyone. Every other segment comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"duePremium":{"tier":"premium","title":"Every segment is Premium","body":"Due Factor for every other segment comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"daysGuest":{"title":"Unlock every segment","body":"The first segment is open to everyone. Day of Week for every other segment comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"daysPremium":{"tier":"premium","title":"Every segment is Premium","body":"Day of Week for every other segment comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"save":{"title":"Save your odds setup","body":"Create a free account to keep your books and format every time you visit.","cta":"Sign up free","dismiss":"Not now"},"signup":"Sign up free","login":"Log in","member":"Already a member?","dismiss":"Dismiss","secondHalfGuest":{"title":"See the 2nd Half free","body":"2nd Half odds, results and records are free with an account.","cta":"Sign up free","dismiss":"Not now"}},"pools":{"_about":"A cap across several lists on a page, counted in page order over the cards in view; past it, Premium. (The 5-trend cap on sport Trends pages is gone: Chris, Dec 2, the budget below.)"},"budget":{"_about":"Lists whose limits are a total for the day, not per view (Chris, Dec 2: 'Total Badges...not each Badge'). The cards a visitor sees first are the open ones (1 for everyone, up to the free limit with an account); once they're used, every other card in every badge, segment or sort is Premium. Kept for the visit, per page and date.","kinds":["sport.trends.matchup","sport.trends.team","sport.trends.league","sport.picks","sport.streaks.top","sport.streaks.inplay","sport.streaks.running","sport.streaks.longest"],"per_list":{"sport.picks":2}},"count_visible":["team.trends","h2h.trends.matchup","h2h.trends.team","h2h.trends.league","index.trends","index.streaks","index.picks","front.trends","front.streaks","front.picks"],"_count_visible":"Lists filtered by badge pills: the limit counts the cards in view, so each badge shows its top card(s).","where":{"_about":"Which lists on which page: [list kind, CSS selector of the list; its children are the items]. Page types come from the page (see access.js pageType).","home":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"],["front.parlays","#fv-parlays .pl-grid"]],"hub":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"],["front.parlays","#fv-parlays .pl-grid"]],"_index":"index:{page} (from the address) picks the rules for one index page; index is the fallback.","index":[],"index:picks":[["index.picks",".ix-group .pk-cards"]],"index:trends":[["index.trends",".ix-group .ht-cards"]],"index:streaks":[["index.streaks",".ix-group .sl-cards"]],"_index_open":"The Matchups, Odds and Stats index pages: open to every state, nothing gated (Chris, Dec 2).","index:matchups":[],"index:odds":[],"index:stats":[],"picks":[["sport.picks",".pk-theme .pk-cards"]],"streaks":[["sport.streaks.top","#sportApp .sl-cards"],["sport.streaks.inplay","#sportApp .sk-wgrid:not(.sk-list)"],["sport.streaks.running","#sportApp .sk-list.sk-wgrid"],["sport.streaks.longest","#skRecords .sk-list"]],"trends":[["sport.trends.matchup","#matchup-trends .mt-grid"],["sport.trends.team","#team-trends .tt-cards"],["sport.trends.league","#league-trends .tr-cards"]],"team":[["team.streaks","#tp-streaks .mx-list"],["team.trends","#tp-streaks .tt-cards, #sportApp .tt-cards"]],"h2h":[["h2h.streaks","#mx-streaks .mx-list"],["h2h.trends.matchup","#mx-trends .mx-lgrid:not(.mx-ltgrid)"],["h2h.trends.team","#mx-trends .tt-cards"],["h2h.trends.league","#mx-trends .mx-ltgrid"]],"bestbets":[["bb.trends",".bb-art .bb-tsl"]],"parlays":[["sport.parlays","#pl .pl-set .pl-grid"]],"parlays-hub":[["hub.parlays","#pl .pl-hsec .pl-grid"]],"parlays-multi":[["multi.parlays","#pl .pl-mrow .pl-grid"]]},"content_gates":{"_about":"Whole sections a state needs (gated content v2, Chris, Dec 2): [copy.feature key, the state it needs, the box it covers, CSS of controls to hide with it]. The box shows a placeholder skeleton behind one panel.","h2h":[["past-matchups","free","#mx-h2h .mx-card","#mx-h2h .mx-pillbar"]],"_team":"The team page's Next Game card is open to everyone (Chris, Dec 2, reversing the earlier Premium gate).","team":[]},"pager":{"_about":"Every list of trends, streaks and picks (Chris, Dec 2): 3 at a time in the list's own order (% or units), More for the next 3, Less to fold back to 3. A new filter or sort starts at 3 again. [CSS of the list; its children are the items].","first":3,"step":3,"lists":["#matchup-trends .mt-grid",".tt-box .tt-cards","#league-trends .tr-cards","#mx-trends .mx-lgrid","#mx-streaks .mx-list","#tp-streaks .mx-list","#sportApp .sk-wgrid","#skRecords .sk-list",".pk-theme .pk-cards"],"list_first":5,"list_step":5,"_list":"Cards | List (Chris, Dec 9): the List view shows 5 at a time, More for the next 5, Less back to 5."},"features":{"due":"free","days":"free","odds_settings":"free","stats_recent":"free","stats_sort":"free","units":"free","games_past":"free","h2h_history":"free","daily_card":"free","teams_today":"premium"},"feature_words":{"due":"Due Factor","days":"Day of Week stats","odds_settings":"saving your books","stats_recent":"Last 5 and Last 10","stats_sort":"sorting and filters","units":"units and ROI","games_past":"past dates","h2h_history":"the full head-to-head history","daily_card":"the daily card email","teams_today":"the Today filter"},"games_guest_days":2,"h2h_guest_meetings":3,"actions":{"second-half":{"_about":"The 2nd Half (Chris, Dec 9): free with an account everywhere but the Odds page (today and the last 2 days stay open to guests there; older days are locked whole). A guest's click on any 2nd Half pill or tab opens Sign up free; team pages hide their 2nd Half rows from guests (hide_for_guests.second_half).","need":"free","not_pages":["odds"],"selector":"[data-seg=\"2h\"], [data-ss-seg=\"2h\"], [data-tl-seg=\"2h\"], [data-sx-seg=\"2h\"], [data-sit-seg=\"2h\"], [data-lg-seg=\"2h\"], [data-h2-seg=\"2h\"], [data-sk-seg=\"2h\"], [data-ts-seg=\"2h\"], [data-tm-seg=\"2h\"], [data-ps-seg=\"2h\"], [data-log-seg=\"2h\"], [data-cb-seg=\"2h\"], [data-skr-seg=\"2h\"], [data-bn-seg=\"2h\"], [data-tt-seg=\"2h\"], [data-pk-seg=\"2h\"], [data-lt-seg=\"2h\"], [data-pick=\"2h\"]","copy":"secondHalfGuest"},"_about":"Actions that need an account (gated content v2, Phase 5): {intent: {feature, CSS of the control, copy key}}. A guest's click opens a popover by the control (a bottom sheet on phones) with Sign up free; once signed up, the action runs. Odds saves your books as you pick them, so the gate sits on the Settings gear that opens them.","save-odds":{"feature":"odds_settings","selector":"#mbBtn","copy":"save"},"due-segment":{"_about":"Due Factor (Chris, Dec 2): Guest and Free see the first segment (1st Quarter, 1st Period...) with every pill; any other segment is Premium. A guest is asked to sign up free, a free account to go Premium.","need":"premium","pages":["due"],"selector":"#sportApp [data-df-seg]:not(:first-child)","copy":{"guest":"dueGuest","free":"duePremium"}},"results-2h":{"_about":"Yesterday's Results on home and every sport page (Chris, Dec 2): the 2nd Half tab (spread sports) is free with an account; a guest sees every other tab. NHL has no 2nd Half: all open.","need":"free","pages":["home","hub"],"selector":"#results [data-pick=\"2h\"]","copy":"segGuest2h"},"games-segment":{"_about":"Matchups (Chris, Dec 3; Dec 9): every segment and market is open on today's and upcoming slates; on a past date (a past week for NFL / NCAAF) Game asks a guest to sign up free (sport.js marks #pageSeg data-past). The 2nd Half is free-account everywhere but Odds (second-half). Odds: today and the last 2 days open to guests, every segment; older days locked whole (sport.js lockPast). Free and Premium see everything.","need":"free","pages":["games"],"selector":"#pageSeg[data-past] [data-seg=\"game\"], #pageSeg[data-past] [data-seg=\"2h\"]","copy":"segGuest"},"ride-real":{"_about":"Let It Ride and the Bet Size Simulator (Chris, Dec 28): the calculators are open to everyone; a real team's streak or season takes a free account (scripts/ride_client.js marks the controls data-lr-real). The biggest ride stays open to guests.","need":"free","selector":"[data-lr-real]","copy":"rideGuest"},"teams-pills":{"_about":"Teams index (Chris, Dec 2): a guest sees the first segment, first market and All, with the Streak column blurred behind locks; any other pill or Today asks them to sign up free. Free and Premium see everything.","need":"free","pages":["teams"],"selector":"[data-tl-seg]:not([data-tl-free]), [data-tm-pill]:not([data-tl-free]), [data-tl-side]:not([data-tl-free])","copy":"teamsGuest"},"teams-streak":{"_about":"Teams index, a guest (Chris, Dec 2): the blurred Streak cell opens the sign-up popover, never the team page.","need":"free","pages":["teams"],"selector":"#leagueTable td:has(> .tl-streak), .tlm-sub .tl-streak","copy":"streakGuest"},"today-premium":{"_about":"The Teams index Today filter is Premium (Chris, Dec 2). The team page's Next Game card is open to everyone (Chris, Dec 2).","need":"premium","pages":["teams"],"selector":"#tlToday","copy":{"guest":"todayGuest","free":"todayPremium"}},"season-premium":{"_about":"Past seasons are Premium (Chris, Dec 2): Last season on team pages and on the early-season Hottest Trends (home and hubs). Dec 6: three seasons kept, so every past season on the team page, Stats and Teams season pickers. Dec 7: the team page's season pills sit under each section's header ([data-tps-file]).","need":"premium","pages":["team","home","hub","stats","splits","teams"],"selector":"[data-tp-season=\"last\"], [data-tp-season^=\"old\"], [data-tps-file]:not([data-tps-file=\"\"]), [data-season-pills] [data-pick=\"last\"], [data-sp-season]:not([data-sp-season=\"this\"])","copy":{"guest":"seasonGuest","free":"seasonPremium"}},"stats-segment":{"_about":"Stats: Overview, Splits, Day of Week (Chris, Dec 2): a guest sees the first segment (1st Quarter, 1st Period...) with every pill; any other segment asks them to sign up free. Free and Premium see everything.","need":"free","pages":["stats","splits"],"selector":"[data-ss-seg]:not(:first-child), [data-sit-seg]:not(:first-child), [data-lg-seg]:not(:first-child), [data-sx-seg]:not(:first-child)","copy":"statsGuest"},"days-segment":{"_about":"Day of Week (Chris, Dec 2): the same rule as Due Factor. Guest and Free see the first segment with every pill; any other segment is Premium. A guest is asked to sign up free, a free account to go Premium. Overview and Splits keep every segment for Free (stats-segment). All Games view (Dec 3): the first segment row is open, the rest blurred behind Unlock every segment.","need":"premium","pages":["days"],"selector":"#sportApp [data-ss-seg]:not(:first-child), #sportApp [data-dw-unlock]","copy":{"guest":"daysGuest","free":"daysPremium"}}},"clicks":{"_about":"Controls that need a feature: [feature, CSS selector]. A click without the feature opens Sign up free.","all":[["daily_card","[data-daily-card]"]],"teams":[["stats_sort","th[data-sort]"]],"stats":[["units","[data-ss-view=\"units\"]"]],"days":[["units","[data-ss-view=\"units\"]"]]},"hide_for_guests":{"_about":"Columns guests don't see (CSS selectors); the row's W-L record stays.","units":".tm-u, .st-u, th[data-sort=\"units\"], .dw-u, .tll-val .tm-u, .cf-units-pill, .rc-ubtn, .rc-vt, .bb-rec .ds-col-units","stats_recent":"th[data-sort=\"l10\"], td.tl-l10, .h2h-l5h","second_half":"[data-seg-row=\"2h\"]"},"_games_guest_days":"Chris, Dec 9: guests see Matchups and Odds for today and the last 2 days (football: this week and last); an older day shows a sign-up card (sport.js guestPastLocked / lockPast).","trim":{"_about":"Chris, Dec 18 ('too many Join RTYB cards'): on these lists a guest or free account sees the open cards, this many locked Premium teasers, then one panel counting the rest ('14 more NBA parlays today' with counts by kind or persona). The rest leave the page. The hub's sport rows: 0 teasers (the open card, the Join Free card, the panel: one row).","sport.parlays":1,"hub.parlays":0,"multi.parlays":1,"sport.picks":1,"index.picks":1},"google_one_tap":{"_note":"Google One Tap for guests (Chris, Dec 18; scripts/onetap_client.js): the Google OAuth web client ID that Supabase's Google provider uses. Empty: off.","client_id":"1010913413517-uih5qmepfuauc4jceo86huvkerd0f83e.apps.googleusercontent.com"}} (scripts/access.py). Every page loads it after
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
  var CFG = {"_about":"Guest / Free / Premium (Chris, Dec 1). TEST MODE: front end only, state in localStorage, not secure. The data is free; Premium is Picks, Trends and Streaks everywhere they appear; a free account (an email) unlocks more of those and the features below. Read by assets/access.js (scripts/access.py bakes this file into it at build). A limit is a number of items per list, {\"page\": n} for n across every list of that kind on the page, or null for all.","states":["guest","free","premium"],"default_state":"guest","lists":{"_rows":"Chris, Dec 2: a row of 3 cards. Home and every sport Arena: Guest - Free - Free (card 1 open, 2 and 3 with a free account). The Picks, Trends and Streaks index pages: Guest - Free - Premium (card 1 open, 2 free, 3 Premium). The Matchups, Odds and Stats index pages: open.","front.picks":{"guest":1,"free":3,"premium":null},"front.trends":{"guest":1,"free":3,"premium":null},"front.streaks":{"guest":1,"free":3,"premium":null},"index.picks":{"guest":1,"free":2,"premium":null},"index.trends":{"guest":1,"free":2,"premium":null},"index.streaks":{"guest":1,"free":2,"premium":null},"sport.picks":{"guest":1,"free":3,"premium":null,"_free":"Chris, Dec 15: the Trends rule (1 open, 3 with a free account, the rest Premium) for the whole page, a total across every narrative (budget). Was 4 (Dec 2)."},"_sport_streaks":"Sport Streaks pages (Chris, Dec 2; Dec 15: the Trends rule): each section 1 open, up to its free count with a free account, the rest Premium, a total across every pill and sort (budget), not per view.","sport.streaks.top":{"guest":1,"free":2,"premium":null},"sport.streaks.inplay":{"guest":1,"free":3,"premium":null},"sport.streaks.running":{"guest":1,"free":3,"premium":null},"sport.streaks.longest":{"guest":1,"free":3,"premium":null},"_sport_trends":"Sport Trends pages (Chris, Dec 2): each section 1 open, 2 more with a free account, the rest Premium; in total across every badge, segment and sort (see \"budget\").","sport.trends.matchup":{"guest":1,"free":3,"premium":null},"sport.trends.team":{"guest":1,"free":3,"premium":null},"sport.trends.league":{"guest":1,"free":3,"premium":null},"h2h.picks":{"guest":{"page":1},"free":{"page":3},"premium":null},"_h2h_trends":"Matchup pages (Chris, Dec 3): one Matchup Trend, one Team Trend and one League Trend open to a guest; a free account 3 of each (the sport Trends pages' rule); the rest Premium.","h2h.trends.matchup":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends.team":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.trends.league":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.trends":{"guest":{"page":1},"free":{"page":3},"premium":null},"team.streaks":{"guest":{"page":1},"free":{"page":3},"premium":null},"h2h.history":{"guest":3,"free":null,"premium":null,"_about":"the full head-to-head history is a free feature: guests see the last 3 meetings"},"bb.trends":{"guest":1,"free":2,"premium":null,"_about":"Best Bets articles (Chris, Dec 14): Trends & Streaks rows, 1 open to guests, 2 with a free account, the rest Premium."},"_parlays":"Parlays (Chris, Dec 18): the Picks look. The build marks the day's random open cards (data-acc-tier): a sport page 1 for guests, 2 with a free account; the Parlays index 2 and 5; every other card a Premium stand-in.","sport.parlays":{"guest":{"page":1},"free":{"page":2},"premium":null},"hub.parlays":{"guest":{"page":2},"free":{"page":5},"premium":null},"multi.parlays":{"guest":{"page":1},"free":{"page":2}},"front.parlays":{"guest":{"page":1},"free":{"page":2},"premium":null}},"phone_cards":2,"_phone_cards":"Phones show this many cards in a row section (home, the Arenas, the index pages); desktop shows 3 (Chris, Dec 2).","gating":{"_about":"v2 defaults (Chris, Dec 2): cards open to a guest and to a free account when a list sets no limits of its own. The lists above override these.","guestUnlocks":1,"freeUnlocks":2},"routes":{"_about":"Every sign-up, log-in and Premium link goes through these: a path from the site root (the page adds ?next= with where the visitor was), or a # route that opens a test-mode modal (none left: Log in is login/, Dec 3). Register and Pricing: Chris, Dec 2.","register":"register/","login":"login/","pricing":"pricing/"},"plans":{"_about":"Plan names and prices, the one place (Chris, Dec 2): /register/ and /pricing/ (scripts/plans_pages.py) read them at build. checkout: the plan's live Stripe Payment Link (Dec 3); Stripe sends the buyer back to /pricing/?paid={plan}, which marks the browser Premium (still the front-end account, not secure, until the Worker checks Stripe).","free":{"name":"Free"},"premium":{"name":"Premium"},"monthly":{"name":"Monthly","price":9.99,"per":"month","note":"Auto-renews every month at $9.99 until you cancel. Cancel anytime.","checkout":"https://buy.stripe.com/4gM7sN3OHa8X37C06E77O00","renew":"Renews automatically every month at $9.99 until you cancel. Cancel anytime from your account."},"yearly":{"name":"Yearly","price":99.99,"per":"year","badge":"2 months free","checkout":"https://buy.stripe.com/bJe28tbh994T9w08Da77O01","highlight":true,"note":"Billed $99.99 a year, auto-renews every year until you cancel. Works out to <strong>$8.33/month</strong>.","renew":"Renews automatically every year at $99.99 until you cancel. Cancel anytime from your account."},"_recurring":"Chris, Dec 4: say everywhere that both plans are recurring (auto-renew) until canceled: plan cards (note), the checkout box (renew), the account page."},"copy":{"_about":"Every word on a gated card, panel, strip and banner (Chris, Dec 2: gated content v2); {noun} is pick, trend or streak, {team} a team. Plain hyphens only.","banner":{"_once":"Shown on the first page view of a visit, once per state; x closes it for the rest of the visit. None for Premium.","guest":{"lead":"You're seeing a preview.","leadTeam":"You're seeing a preview of {team}.","leadMatchup":"You're seeing a preview of this matchup.","rest":"Join free to unlock more, or go Premium for everything."},"free":{"lead":"You're on Free.","rest":"Premium unlocks every pick, trend and streak, every day.","cta":"Go Premium →"}},"freeCard":{"label":"Free with an account","cta":"Join free"},"premGhost":{"label":"Premium"},"premCard":{"label":"Premium {noun}","cta":"Unlock"},"premJoin":{"_about":"The locked Premium card's button, guest and free (Chris, Dec 2). JOIN RTYB is the one approved exception to writing the full name; the aria-label says it in full. Guests go to register, free accounts to pricing.","cta":"JOIN RTYB","aria":"Join Run To Your Bets"},"premStrip":{"title":"More {noun}s today","body":"Premium unlocks every {noun}, every day.","cta":"Check out Premium →"},"paywall":{"title":"More {noun}s today","perks":["Every pick, trend and streak, unlocked","Segment filters and sorting"],"cta":"Go Premium →","secondary":"Compare plans"},"stickyBar":{"text":"Unlock every {noun}","cta":"Go Premium →"},"listGuest":"See all {team} {noun}s free","listFree":"More {team} {noun}s with Premium","feature":{"due-factor":{"name":"Due Factor","title":"See Due Factor free","body":"Due Factor is free with an account."},"day-of-week":{"name":"Day of Week","title":"See Day of Week free","body":"Day of Week stats are free with an account."},"stats":{"name":"Stats","title":"See full stats free","body":"Stats are free with an account."},"past-odds":{"name":"Past Odds","title":"See past odds free","body":"Odds older than 2 days are free with an account."},"past-matchups":{"name":"Past Matchups","title":"See past matchups free","body":"Matchups older than 2 days are free with an account."},"next-game":{"name":"Next Game","title":"Next Game is Premium","body":"Next Game comes with Premium."}},"featurePremium":{"title":"{feature} is Premium","cta":"Go Premium →"},"statsGuest":{"title":"See every segment free","body":"The first segment is open to everyone. Every other segment is free with an account.","cta":"Sign up free","dismiss":"Not now"},"rideGuest":{"title":"Ride any team's streak free","body":"Every team, every bet and every streak this season is free with an account.","cta":"Sign up free","dismiss":"Not now"},"segGuest2h":{"title":"See 2nd Half results free","body":"2nd Half results are free with an account.","cta":"Sign up free","dismiss":"Not now"},"segGuest":{"title":"See Game and 2nd Half free","body":"Game and 2nd Half odds and results are free with an account.","cta":"Sign up free","dismiss":"Not now"},"teamsGuest":{"title":"See more with a free account","body":"This view is free for every team. A free account opens the top 5 in every other segment, market and Home / Away. Premium opens every team.","cta":"Sign up free","dismiss":"Not now"},"streakGuest":{"title":"See every streak free","body":"Each team's current streak is free with an account.","cta":"Sign up free","dismiss":"Not now"},"todayGuest":{"title":"Today is Premium","body":"The Today filter comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"todayPremium":{"tier":"premium","title":"Today is Premium","body":"The Today filter comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"seasonGuest":{"title":"Past seasons are Premium","body":"Last season's numbers come with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"seasonPremium":{"tier":"premium","title":"Past seasons are Premium","body":"Last season's numbers come with Premium.","cta":"Go Premium →","dismiss":"Not now"},"dueGuest":{"title":"Unlock every segment","body":"The first segment is open to everyone. Every other segment comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"duePremium":{"tier":"premium","title":"Every segment is Premium","body":"Due Factor for every other segment comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"daysGuest":{"title":"Unlock every segment","body":"The first segment is open to everyone. Day of Week for every other segment comes with Premium: start with a free account.","cta":"Sign up free","dismiss":"Not now"},"daysPremium":{"tier":"premium","title":"Every segment is Premium","body":"Day of Week for every other segment comes with Premium.","cta":"Go Premium →","dismiss":"Not now"},"save":{"title":"Save your odds setup","body":"Create a free account to keep your books and format every time you visit.","cta":"Sign up free","dismiss":"Not now"},"signup":"Sign up free","login":"Log in","member":"Already a member?","dismiss":"Dismiss","secondHalfGuest":{"title":"See the 2nd Half free","body":"2nd Half odds, results and records are free with an account.","cta":"Sign up free","dismiss":"Not now"}},"pools":{"_about":"A cap across several lists on a page, counted in page order over the cards in view; past it, Premium. (The 5-trend cap on sport Trends pages is gone: Chris, Dec 2, the budget below.)"},"budget":{"_about":"Lists whose limits are a total for the day, not per view (Chris, Dec 2: 'Total Badges...not each Badge'). The cards a visitor sees first are the open ones (1 for everyone, up to the free limit with an account); once they're used, every other card in every badge, segment or sort is Premium. Kept for the visit, per page and date.","kinds":["sport.trends.matchup","sport.trends.team","sport.trends.league","sport.picks","sport.streaks.top","sport.streaks.inplay","sport.streaks.running","sport.streaks.longest"],"per_list":{"sport.picks":2}},"count_visible":["team.trends","h2h.trends.matchup","h2h.trends.team","h2h.trends.league","index.trends","index.streaks","index.picks","front.trends","front.streaks","front.picks"],"_count_visible":"Lists filtered by badge pills: the limit counts the cards in view, so each badge shows its top card(s).","where":{"_about":"Which lists on which page: [list kind, CSS selector of the list; its children are the items]. Page types come from the page (see access.js pageType).","home":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"],["front.parlays","#fv-parlays .pl-grid"]],"hub":[["front.streaks","#team-watch .sl-cards"],["front.trends","#trends .ht-cards"],["front.picks","#picks .pk-cards"],["front.parlays","#fv-parlays .pl-grid"]],"_index":"index:{page} (from the address) picks the rules for one index page; index is the fallback.","index":[],"index:picks":[["index.picks",".ix-group .pk-cards"]],"index:trends":[["index.trends",".ix-group .ht-cards"]],"index:streaks":[["index.streaks",".ix-group .sl-cards"]],"_index_open":"The Matchups, Odds and Stats index pages: open to every state, nothing gated (Chris, Dec 2).","index:matchups":[],"index:odds":[],"index:stats":[],"picks":[["sport.picks",".pk-theme .pk-cards"]],"streaks":[["sport.streaks.top","#sportApp .sl-cards"],["sport.streaks.inplay","#sportApp .sk-wgrid:not(.sk-list)"],["sport.streaks.running","#sportApp .sk-list.sk-wgrid"],["sport.streaks.longest","#skRecords .sk-list"]],"trends":[["sport.trends.matchup","#matchup-trends .mt-grid"],["sport.trends.team","#team-trends .tt-cards"],["sport.trends.league","#league-trends .tr-cards"]],"team":[["team.streaks","#tp-streaks .mx-list"],["team.trends","#tp-streaks .tt-cards, #sportApp .tt-cards"]],"h2h":[["h2h.streaks","#mx-streaks .mx-list"],["h2h.trends.matchup","#mx-trends .mx-lgrid:not(.mx-ltgrid)"],["h2h.trends.team","#mx-trends .tt-cards"],["h2h.trends.league","#mx-trends .mx-ltgrid"]],"bestbets":[["bb.trends",".bb-art .bb-tsl"]],"parlays":[["sport.parlays","#pl .pl-set .pl-grid"]],"parlays-hub":[["hub.parlays","#pl .pl-hsec .pl-grid"]],"parlays-multi":[["multi.parlays","#pl .pl-mrow .pl-grid"]]},"content_gates":{"_about":"Whole sections a state needs (gated content v2, Chris, Dec 2): [copy.feature key, the state it needs, the box it covers, CSS of controls to hide with it]. The box shows a placeholder skeleton behind one panel.","h2h":[["past-matchups","free","#mx-h2h .mx-card","#mx-h2h .mx-pillbar"]],"_team":"The team page's Next Game card is open to everyone (Chris, Dec 2, reversing the earlier Premium gate).","team":[]},"pager":{"_about":"Every list of trends, streaks and picks (Chris, Dec 2): 3 at a time in the list's own order (% or units), More for the next 3, Less to fold back to 3. A new filter or sort starts at 3 again. [CSS of the list; its children are the items].","first":3,"step":3,"lists":["#matchup-trends .mt-grid",".tt-box .tt-cards","#league-trends .tr-cards","#mx-trends .mx-lgrid","#mx-streaks .mx-list","#tp-streaks .mx-list","#sportApp .sk-wgrid","#skRecords .sk-list",".pk-theme .pk-cards"],"list_first":5,"list_step":5,"_list":"Cards | List (Chris, Dec 9): the List view shows 5 at a time, More for the next 5, Less back to 5."},"features":{"due":"free","days":"free","odds_settings":"free","stats_recent":"free","stats_sort":"free","units":"free","games_past":"free","h2h_history":"free","daily_card":"free","teams_today":"premium"},"feature_words":{"due":"Due Factor","days":"Day of Week stats","odds_settings":"saving your books","stats_recent":"Last 5 and Last 10","stats_sort":"sorting and filters","units":"units and ROI","games_past":"past dates","h2h_history":"the full head-to-head history","daily_card":"the daily card email","teams_today":"the Today filter"},"games_guest_days":2,"h2h_guest_meetings":3,"actions":{"second-half":{"_about":"The 2nd Half (Chris, Dec 9): free with an account everywhere but the Odds page (today and the last 2 days stay open to guests there; older days are locked whole). A guest's click on any 2nd Half pill or tab opens Sign up free; team pages hide their 2nd Half rows from guests (hide_for_guests.second_half).","need":"free","not_pages":["odds"],"selector":"[data-seg=\"2h\"], [data-ss-seg=\"2h\"], [data-tl-seg=\"2h\"], [data-sx-seg=\"2h\"], [data-sit-seg=\"2h\"], [data-lg-seg=\"2h\"], [data-h2-seg=\"2h\"], [data-sk-seg=\"2h\"], [data-ts-seg=\"2h\"], [data-tm-seg=\"2h\"], [data-ps-seg=\"2h\"], [data-log-seg=\"2h\"], [data-cb-seg=\"2h\"], [data-skr-seg=\"2h\"], [data-bn-seg=\"2h\"], [data-tt-seg=\"2h\"], [data-pk-seg=\"2h\"], [data-lt-seg=\"2h\"], [data-pick=\"2h\"]","copy":"secondHalfGuest"},"_about":"Actions that need an account (gated content v2, Phase 5): {intent: {feature, CSS of the control, copy key}}. A guest's click opens a popover by the control (a bottom sheet on phones) with Sign up free; once signed up, the action runs. Odds saves your books as you pick them, so the gate sits on the Settings gear that opens them.","save-odds":{"feature":"odds_settings","selector":"#mbBtn","copy":"save"},"due-segment":{"_about":"Due Factor (Chris, Dec 2): Guest and Free see the first segment (1st Quarter, 1st Period...) with every pill; any other segment is Premium. A guest is asked to sign up free, a free account to go Premium.","need":"premium","pages":["due"],"selector":"#sportApp [data-df-seg]:not(:first-child)","copy":{"guest":"dueGuest","free":"duePremium"}},"results-2h":{"_about":"Yesterday's Results on home and every sport page (Chris, Dec 2): the 2nd Half tab (spread sports) is free with an account; a guest sees every other tab. NHL has no 2nd Half: all open.","need":"free","pages":["home","hub"],"selector":"#results [data-pick=\"2h\"]","copy":"segGuest2h"},"games-segment":{"_about":"Matchups (Chris, Dec 3; Dec 9): every segment and market is open on today's and upcoming slates; on a past date (a past week for NFL / NCAAF) Game asks a guest to sign up free (sport.js marks #pageSeg data-past). The 2nd Half is free-account everywhere but Odds (second-half). Odds: today and the last 2 days open to guests, every segment; older days locked whole (sport.js lockPast). Free and Premium see everything.","need":"free","pages":["games"],"selector":"#pageSeg[data-past] [data-seg=\"game\"], #pageSeg[data-past] [data-seg=\"2h\"]","copy":"segGuest"},"ride-real":{"_about":"Let It Ride and the Bet Size Simulator (Chris, Dec 28): the calculators are open to everyone; a real team's streak or season takes a free account (scripts/ride_client.js marks the controls data-lr-real). The biggest ride stays open to guests.","need":"free","selector":"[data-lr-real]","copy":"rideGuest"},"teams-pills":{"_about":"Teams index (Chris, Dec 2): a guest sees the first segment, first market and All, with the Streak column blurred behind locks; any other pill or Today asks them to sign up free. Free and Premium see everything.","need":"free","pages":["teams"],"selector":"[data-tl-seg]:not([data-tl-free]), [data-tm-pill]:not([data-tl-free]), [data-tl-side]:not([data-tl-free])","copy":"teamsGuest"},"teams-streak":{"_about":"Teams index, a guest (Chris, Dec 2): the blurred Streak cell opens the sign-up popover, never the team page.","need":"free","pages":["teams"],"selector":"#leagueTable td:has(> .tl-streak), .tlm-sub .tl-streak","copy":"streakGuest"},"today-premium":{"_about":"The Teams index Today filter is Premium (Chris, Dec 2). The team page's Next Game card is open to everyone (Chris, Dec 2).","need":"premium","pages":["teams"],"selector":"#tlToday","copy":{"guest":"todayGuest","free":"todayPremium"}},"season-premium":{"_about":"Past seasons are Premium (Chris, Dec 2): Last season on team pages and on the early-season Hottest Trends (home and hubs). Dec 6: three seasons kept, so every past season on the team page, Stats and Teams season pickers. Dec 7: the team page's season pills sit under each section's header ([data-tps-file]).","need":"premium","pages":["team","home","hub","stats","splits","teams"],"selector":"[data-tp-season=\"last\"], [data-tp-season^=\"old\"], [data-tps-file]:not([data-tps-file=\"\"]), [data-season-pills] [data-pick=\"last\"], [data-sp-season]:not([data-sp-season=\"this\"])","copy":{"guest":"seasonGuest","free":"seasonPremium"}},"stats-segment":{"_about":"Stats: Overview, Splits, Day of Week (Chris, Dec 2): a guest sees the first segment (1st Quarter, 1st Period...) with every pill; any other segment asks them to sign up free. Free and Premium see everything.","need":"free","pages":["stats","splits"],"selector":"[data-ss-seg]:not(:first-child), [data-sit-seg]:not(:first-child), [data-lg-seg]:not(:first-child), [data-sx-seg]:not(:first-child)","copy":"statsGuest"},"days-segment":{"_about":"Day of Week (Chris, Dec 2): the same rule as Due Factor. Guest and Free see the first segment with every pill; any other segment is Premium. A guest is asked to sign up free, a free account to go Premium. Overview and Splits keep every segment for Free (stats-segment). All Games view (Dec 3): the first segment row is open, the rest blurred behind Unlock every segment.","need":"premium","pages":["days"],"selector":"#sportApp [data-ss-seg]:not(:first-child), #sportApp [data-dw-unlock]","copy":{"guest":"daysGuest","free":"daysPremium"}}},"clicks":{"_about":"Controls that need a feature: [feature, CSS selector]. A click without the feature opens Sign up free.","all":[["daily_card","[data-daily-card]"]],"teams":[["stats_sort","th[data-sort]"]],"stats":[["units","[data-ss-view=\"units\"]"]],"days":[["units","[data-ss-view=\"units\"]"]]},"hide_for_guests":{"_about":"Columns guests don't see (CSS selectors); the row's W-L record stays.","units":".tm-u, .st-u, th[data-sort=\"units\"], .dw-u, .tll-val .tm-u, .cf-units-pill, .rc-ubtn, .rc-vt, .bb-rec .ds-col-units","stats_recent":"th[data-sort=\"l10\"], td.tl-l10, .h2h-l5h","second_half":"[data-seg-row=\"2h\"]"},"_games_guest_days":"Chris, Dec 9: guests see Matchups and Odds for today and the last 2 days (football: this week and last); an older day shows a sign-up card (sport.js guestPastLocked / lockPast).","trim":{"_about":"Chris, Dec 18 ('too many Join RTYB cards'): on these lists a guest or free account sees the open cards, this many locked Premium teasers, then one panel counting the rest ('14 more NBA parlays today' with counts by kind or persona). The rest leave the page. The hub's sport rows: 0 teasers (the open card, the Join Free card, the panel: one row).","sport.parlays":1,"hub.parlays":0,"multi.parlays":1,"sport.picks":1,"index.picks":1},"google_one_tap":{"_note":"Google One Tap for guests (Chris, Dec 18; scripts/onetap_client.js): the Google OAuth web client ID that Supabase's Google provider uses. Empty: off.","client_id":"1010913413517-uih5qmepfuauc4jceo86huvkerd0f83e.apps.googleusercontent.com"}};
  var RANK = { guest: 0, free: 1, premium: 2 };
  var KEY = 'rtyb-user', DEV = 'rtyb-dev';
  // the site root (this script is ROOT + assets/access.js): config "routes" are paths from it
  var ROOT = (function() {
    var s = document.currentScript || document.querySelector('script[src*="assets/access.js"]');
    try { return new URL(s.src, location.href).pathname.replace(/assets\/access\.js$/, ''); } catch (e) { return '/'; }
  })();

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
  function sessName() {
    try {
      var ss = JSON.parse(localStorage.getItem('sb-hctywjnsetqknxnysfpk-auth-token') || 'null');
      var md = ss && ss.user && ss.user.user_metadata || {};
      return String(md.full_name || md.name || '').trim();
    } catch (e) { return ''; }
  }
  function setState(s, email) {
    if (!RANK.hasOwnProperty(s)) return;
    if (s !== getState()) { BODIES = null; loading = null; BODIES_SRC = null; }   // another plan: the picks' bodies again (Dec 11)
    var u = readUser();
    if (s === 'guest') writeUser(null);
    else {
      email = email || (u && u.email) || 'test@example.com';
      // the real name first (Chris, Dec 18: a fresh Google sign-in showed "C", not "CD"): the profile's, Google's, then the email's
      var fromMail = email.split('@')[0].replace(/[._-]+/g, ' ').replace(/\b\w/g, function(c) { return c.toUpperCase(); });
      var name = (u && u.name && u.name !== fromMail ? u.name : '') || sessName() || (u && u.name) || fromMail;
      writeUser({ name: name, email: email, photo: null, premium: s === 'premium' });   // the test account's name comes from its email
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
    if (document.querySelector('[data-plans-page]')) return 'plans';   // Register and Pricing: nothing gated
    if (document.getElementById('mx-trends') || document.getElementById('mx-streaks')) return 'h2h';
    if (document.querySelector('.bb-art .bb-tsl')) return 'bestbets';   // Best Bets articles' Trends & Streaks (Dec 14)
    if (document.querySelector('.pk[data-pk-step]')) return 'picks';
    if (document.querySelector('.pl-multi')) return 'parlays-multi';   // /parlays/multi-sport/ (Chris, Dec 18)
    if (document.querySelector('.pl-index')) return 'parlays-hub';   // Parlays (Chris, Dec 18): the Picks look and rules
    if (document.querySelector('.pl-page')) return 'parlays';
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

  // ------------------------------------------------------------ pager
  // Every list of trends, streaks and picks (config "pager"; Chris, Dec 2): 3 at a time in
  // the list's own order, More for the next 3, Less to fold back to 3. The page's own filters
  // and sorts hide items with [hidden]; the pager pages what they leave, and starts over at 3
  // when that changes. Gating then sees only the cards in view.
  var PG_ID = 0;
  function pageLists() {
    var P = CFG.pager || {}, lv = document.documentElement.classList.contains('lv-list');
    var first = (lv && P.list_first) || P.first || 3, step = (lv && P.list_step) || P.step || 3;   // List view: 5 at a time (Chris, Dec 9)
    (P.lists || []).forEach(function(sel) {
      document.querySelectorAll(sel).forEach(function(list) {
        var items = Array.prototype.filter.call(list.children, function(c) {
          return c.tagName !== 'BUTTON' && !c.hasAttribute('data-acc-part') && !c.classList.contains('acc-li') && !c.classList.contains('acc-phone-off') && !c.hidden;
        });
        var sig = items.map(function(c) { return c.__pgi || (c.__pgi = ++PG_ID); }).join(',');
        var st = list.__pg || (list.__pg = { n: first, sig: sig });
        if (st.sig !== sig || st.lv !== lv) { st.sig = sig; st.lv = lv; st.n = first; }   // a new filter, sort or view: back to the first page
        items.forEach(function(c, i) {
          var off = i >= st.n;
          if (off !== c.hasAttribute('data-pg-off')) { if (off) c.setAttribute('data-pg-off', ''); else c.removeAttribute('data-pg-off'); }
        });
        // a paywall or an inline gate already stands for the rest (all locked): no More past it
        var walled = !!list.querySelector(':scope > [data-acc-part="acc-paywall"], :scope > [data-acc-part="acc-inline"], :scope > .acc-li > .acc-inline');
        var more = items.length > st.n && !walled, less = st.n > first && items.length > first;
        var bar = list.nextElementSibling && list.nextElementSibling.classList.contains('pg-bar') ? list.nextElementSibling : null;
        if (!more && !less) { if (bar) bar.remove(); return; }
        if (!bar) {
          list.insertAdjacentHTML('afterend', '<div class="pg-bar"><button type="button" class="tr-more pg-more" data-pg="more">More</button>' +
            '<button type="button" class="tr-more pg-less" data-pg="less">Less</button></div>');
          bar = list.nextElementSibling;
        }
        bar.__list = list;
        var m = bar.querySelector('[data-pg="more"]'), l = bar.querySelector('[data-pg="less"]');
        if (m.hidden !== !more) m.hidden = !more;
        if (l.hidden !== !less) l.hidden = !less;
      });
    });
  }
  document.addEventListener('click', function(e) {
    var b = e.target.closest && e.target.closest('.pg-bar [data-pg]');
    if (!b) return;
    var bar = b.parentNode, list = bar.__list, P = CFG.pager || {};
    if (!list || !list.__pg) return;
    var lv = document.documentElement.classList.contains('lv-list');
    if (b.getAttribute('data-pg') === 'more') list.__pg.n += (lv && P.list_step) || P.step || 3;
    else {
      list.__pg.n = (lv && P.list_first) || P.first || 3;
      var top = list.getBoundingClientRect().top;
      if (top < 0) window.scrollBy(0, top - 90);   // back to the top of the list when it folds
    }
    apply();
  });

  // ------------------------------------------------------------ gates
  // The gated-card system (Chris, Dec 2: the gated-cards reference). Every list on the page
  // that config "where" names is one row of cards (or rows); each item's tier comes from the
  // list's limits: open to everyone, Free, or Premium. slotFor() turns the visitor's state and
  // the item's tier into what it shows; one card a row gets the solid button and the glow.
  var busy = false;
  // SLOT-LOGIC-START (a pure function: tests/test_access.py runs it in Node)
  // Gated content v2 (Chris, Dec 2). state: the visitor's ('guest' | 'free' | 'premium');
  // tier: the item's ('guest' = open to everyone, 'free', 'premium'); seen: what this grid
  // already shows ({freeCta: count, premCard: bool}). Returns {kind, tier, emphasis}:
  //   open       the card itself (Free's free-tier cards get a purple border; Premium sees plain cards)
  //   free-cta   a guest's Join free card: the first in a grid solid with the glow, the rest outline
  //   prem-ghost a guest's quiet Premium card (the whole card links to pricing)
  //   prem-card  a free account's one Premium card a grid: market shown, result blurred, Unlock
  //   paywall    a free account's other Premium cards: behind the grid's one paywall panel
  function slotFor(state, tier, seen) {
    seen = seen || {};
    if (tier === 'guest') return { kind: 'open', tier: null, emphasis: null };
    if (state === 'premium') return { kind: 'open', tier: null, emphasis: null };   // Premium: plain cards, no tier borders (Chris, Dec 2)
    if (state === 'free') {
      if (tier === 'free') return { kind: 'open', tier: 'free', emphasis: 'secondary' };
      return seen.premCard ? { kind: 'paywall', tier: 'premium', emphasis: null } : { kind: 'prem-card', tier: 'premium', emphasis: 'primary' };
    }
    if (tier === 'free') return { kind: 'free-cta', tier: 'free', emphasis: seen.freeCta ? 'secondary' : 'primary' };
    return { kind: 'prem-ghost', tier: 'premium', emphasis: 'secondary' };
  }
  // SLOT-LOGIC-END

  var SPORT_RE = /\b(NBA|NHL|NFL|NCAAB|NCAAF|MLB|WNBA)\b/;
  var SLUG_SPORT = { nba: 'NBA', nhl: 'NHL', nfl: 'NFL', mlb: 'MLB', wnba: 'WNBA', 'college-basketball': 'NCAAB', 'college-football': 'NCAAF', 'college-baseball': 'College Baseball' };
  var CHECK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>';
  var LOCK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>';
  var BLUR = '<span class="acc-blur-bar" aria-hidden="true"></span>';
  // the stopwatch from the logo, one colour (currentColor) for the JOIN RTYB button
  var WATCH = '<svg class="acc-watch" width="24" height="24" viewBox="3 19 54 58" fill="none" stroke="currentColor" aria-hidden="true">' +
    '<rect x="25" y="21" width="10" height="6" rx="2" fill="currentColor" stroke="none"/><line x1="45.8" y1="36.2" x2="48.9" y2="33.1" stroke-width="4" stroke-linecap="round"/>' +
    '<circle cx="30" cy="52" r="22" stroke-width="4.5"/><path d="M30 52 L30 36 A16 16 0 0 1 43.9 44.0 Z" fill="currentColor" stroke="none" opacity=".4"/>' +
    '<line x1="30" y1="52" x2="40.8" y2="43" stroke-width="4" stroke-linecap="round"/><circle cx="30" cy="52" r="3.5" fill="currentColor" stroke="none"/></svg>';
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
      if (hit || (x.textContent || '').trim() !== code || x.closest('.acc-face, .acc-paywall')) return;
      if (x.children.length) { var own = x.matches('a') && x.querySelector(LOGO_SEL); if (own) hit = own.outerHTML; return; }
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
  function spaced(el) {
    var out = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, { acceptNode: function(n) {
      return n.parentNode.closest('.nm-full, .tn-full, .acc-face, .tip-bubble') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (w.nextNode()) out.push(w.currentNode.nodeValue);
    return out.join(' ').replace(/\u00a0/g, ' ').replace(/[ \t]+/g, ' ');
  }
  // a Team Trend's one team: the team the trend is about
  function trendTeam(el) {
    var x = el.querySelector('.tt-team, .ht-body .gm-team, .tr-top .gm-team, .tw-name');
    if (!x) return '';
    var ab = x.querySelector('.nm-abbr');
    return ((ab || x).textContent || '').trim().match(/^[A-Z][A-Z0-9&]{1,4}$/) ? ((ab || x).textContent || '').trim() : '';
  }
  function cardInfo(el) {
    if (el.__acc) return el.__acc;
    var t = spaced(el);
    var sport = (t.match(SPORT_RE) || [])[1];
    if (!sport) {
      var slug = (location.pathname.match(/\/(nba|nhl|nfl|mlb|wnba|college-basketball|college-football)\//) || [])[1];
      var group = el.closest('.ix-group');
      sport = SLUG_SPORT[slug] || (group && group.querySelector('.ix-sport') ? LONG[group.querySelector('.ix-sport').textContent.trim()] || group.querySelector('.ix-sport').textContent.trim() : '');
    }
    var codes = t.match(/\b([A-Z][A-Z0-9&]{1,4})\s*@\s*([A-Z][A-Z0-9&]{1,4})\b/);
    // "Tue, Dec 22 · 5:00 PM ET" keeps its date (a game days or weeks out, Chris, Dec 7)
    var when = (t.match(/((?:Today|Tonight|Tomorrow|Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:, [A-Z][a-z]{2} \d{1,2})?[^\n\d]{0,6})?\d{1,2}:\d{2}\s?[AP]M(?: ET)?/) || [''])[0].replace(/^[\s·]+|[\s·]+$/g, '');
    if (!when && /\bFINAL\b/.test(t)) when = 'Final';
    return (el.__acc = { sport: sport || '', logos: codes ? logoLine(codes[1], codes[2]) : '', plain: codes ? codes[1] + ' @ ' + codes[2] : (sport || ''), when: when, market: marketOf(el, t), team: trendTeam(el) });
  }
  // the market a Premium card shows (segment and bet type, never the side): "1H O/U", "1Q ATS"
  var SEG = { '1p': '1P', '1q': '1Q', '1h': '1H', '2h': '2H', f5: 'F5', '1i': '1st Inn', game: 'Game', fg: 'Game' };
  var MKT = { total: 'O/U', ou: 'O/U', ats: 'ATS', spread: 'ATS', ml: 'ML', btts: 'BTTS', nrfi: 'NRFI', puck: 'Puck Line', run: 'Run Line' };
  function marketOf(el, t) {
    var seg = SEG[(el.getAttribute('data-seg') || '').toLowerCase()], mk = MKT[(el.getAttribute('data-mk') || '').toLowerCase()];
    if (seg && mk) return seg + ' ' + mk;
    var lab = el.querySelector('.tt-mkt, .mt-ghead .t-label, .lt-tag');
    if (lab && lab.textContent.trim()) return lab.textContent.trim();
    var m = String(t || '').match(/(1P|1Q|1H|2H|F5|Game)\b\s*(Over|Under|Total|O\/U|ATS|Cover|No cover|Spread|Puck Line|Run Line|ML|Win|BTTS)?/i);   // case-blind: some labels are upper case on screen
    if (!m) return '';
    var w = (m[2] || '').toLowerCase();
    return (/game/i.test(m[1]) ? 'Game' : m[1].toUpperCase()) + (/over|under|total|o\/u/.test(w) ? ' O/U' : /ats|cover|spread/.test(w) ? ' ATS' : /puck line/.test(w) ? ' Puck Line' : /run line/.test(w) ? ' Run Line' : /ml|win/.test(w) ? ' ML' : w === 'btts' ? ' BTTS' : '');
  }
  // a locked card's time with its day, always: "Sun · 1:00 PM ET" (Chris, Dec 2)
  var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function dayOf(off) {
    var q = (location.search.match(/[?&]date=(\d{4})-(\d{2})-(\d{2})/) || []), d;
    if (q[1]) d = new Date(Date.UTC(+q[1], +q[2] - 1, +q[3]));
    else { var et = new Date().toLocaleDateString('en-US', { timeZone: 'America/New_York' }).split('/'); d = new Date(Date.UTC(+et[2], +et[0] - 1, +et[1])); }
    return DAYS[(d.getUTCDay() + (off || 0)) % 7];
  }
  function whenLine(w) {
    w = String(w || '').trim();
    var t = (w.match(/\d{1,2}:\d{2}\s?[AP]M/) || [])[0];
    if (!t) return w;
    var dated = w.match(/\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun), ([A-Z][a-z]{2} \d{1,2})\b/);
    var day = dated ? dated[1] + ', ' + dated[2] : (w.match(/\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b/) || [])[1] || dayOf(/Tomorrow/.test(w) ? 1 : 0);
    return day + ' · ' + t.replace(/\s?([AP]M)/, ' $1') + ' ET';
  }
  // the market chip: the segment and the bet type in words ("1H SPREAD", "TOTAL", "MONEYLINE")
  var CHIP = { 'O/U': 'Total', ATS: 'Spread', ML: 'Moneyline' };
  function chipOf(m) {
    var p = String(m || '').split(' '), last = p[p.length - 1];
    if (CHIP[last]) p[p.length - 1] = CHIP[last];
    if (p[0] === 'Game' && p.length > 1) p.shift();
    return p.join(' ');
  }
  function wordOf(kind) { return /parlays/.test(kind) ? 'parlay' : /picks/.test(kind) ? 'pick' : /streaks/.test(kind) ? 'streak' : /history/.test(kind) ? 'meeting' : 'trend'; }
  function fill(s, noun, team) {
    return String(s || '').replace(/\{noun\}/g, noun).replace(/\{team\}/g, team || '').replace(/\s{2,}/g, ' ').trim();
  }
  // a locked card's layout (Chris, Dec 2): streaks and League Trends show the market top left;
  // Team Trends the one team; picks and Matchup Trends the matchup, the market under it
  function layoutOf(el, kind) {
    var dk = el.getAttribute('data-kind');
    if (/streaks/.test(kind) || kind === 'sport.trends.league' || dk === 'league') return 'mk';
    if (kind === 'sport.trends.team' || dk === 'team' || el.classList.contains('tt-card')) return 'team';
    return 'match';
  }
  function chipHtml(c) { return c ? '<span class="acc-chip">' + esc(c) + '</span>' : ''; }
  // header (left: market, team or matchup; right: day and time), then the teaser
  function headHtml(el, kind) {
    var ph = el.__plh || (el.__plh = (el.querySelector('.pl-h') || {}).innerHTML || '');
    if (el.hasAttribute('data-pl') && ph) {   // a parlay: its kind (icon and name) and how many legs, never a leg
      var nl = el.__pln || (el.__pln = el.querySelectorAll('.pl-leg').length || ((el.querySelector('.pl-pay span') || {}).textContent || '').replace(/\D/g, ''));
      return '<div class="acc-hd"><span class="acc-hd-match acc-plh">' + ph.replace(/<span class="pl-tag[^]*$/, '') + '</span><span class="acc-hd-end">' +
        (nl ? esc(nl + ' legs') : '') + '</span></div>' + BLUR;
    }
    var i = cardInfo(el), lay = layoutOf(el, kind), chip = chipOf(i.market), left = '', top = false;
    if (lay === 'team' && i.team) left = '<span class="acc-tm">' + findLogo(i.team) + '<span>' + esc(i.team) + '</span></span>';
    else if (lay !== 'mk') left = i.logos;
    if (!left) { left = chipHtml(chip); top = true; }   // no matchup to show: the market goes top left
    return '<div class="acc-hd"><span class="acc-hd-match">' + left + '</span><span class="acc-hd-end">' + esc(whenLine(i.when)) + '</span></div>' +
      (top || !chip ? BLUR : '<div class="acc-mk">' + chipHtml(chip) + BLUR + '</div>');
  }
  // a locked card's face, from config "copy" (one place for every word); no real locked content
  function faceHtml(el, slot, kind) {
    var C = CFG.copy || {}, body;
    if (slot.kind === 'free-cta') {
      body = headHtml(el, kind) + '<div class="acc-act"><span class="acc-act-l">' + esc(C.freeCard.label) + '</span>' +
        '<a class="acc-b ' + (slot.emphasis === 'primary' ? 'acc-b-free' : 'acc-b-free-outline') + '" rel="nofollow" href="' + esc(route('register')) + '">' + esc(C.freeCard.cta) + '</a></div>';
    } else {   // a locked Premium card, guest (prem-ghost) or free (prem-card): one design (Chris, Dec 2)
      var J = C.premJoin || {};
      body = headHtml(el, kind) + '<div class="acc-act"><span class="acc-act-l acc-prem-l">' + LOCK + esc(C.premGhost.label) + '</span>' +
        '<a class="acc-b acc-b-join" rel="nofollow" href="' + esc(route(slot.kind === 'prem-ghost' ? 'register' : 'pricing')) + '" aria-label="' + esc(J.aria) + '">' + WATCH + '<span>' + esc(J.cta) + '</span></a></div>';
    }
    return '<div class="acc-face" data-key="' + slot.kind + slot.emphasis + '">' + body + '</div>';
  }
  var CTA_ATTR = { 'free-ctaprimary': 'free', 'free-ctasecondary': 'free-quiet', 'prem-cardprimary': 'premium', 'prem-ghostsecondary': 'premium-ghost' };
  function setTier(el, slot) {
    if (!isCard(el)) return;
    if (slot && slot.tier) el.setAttribute('data-tier', slot.tier); else el.removeAttribute('data-tier');
    el.removeAttribute('data-emphasis');
  }
  function lockCard(el, slot, kind) {
    cardInfo(el);   // read before the card's own content is hidden
    el.classList.remove('acc-rest', 'acc-row');
    el.classList.add('acc-lock', 'acc-card');
    el.setAttribute('data-acc-need', slot.kind === 'free-cta' ? 'free' : 'premium');
    el.setAttribute('data-cta', CTA_ATTR[slot.kind + slot.emphasis]);
    el.removeAttribute('data-tier');
    var f = el.querySelector(':scope > .acc-face'), key = slot.kind + slot.emphasis;
    if (f && f.getAttribute('data-key') !== key) { f.remove(); f = null; }
    if (!f) el.insertAdjacentHTML('beforeend', faceHtml(el, slot, kind));
  }
  function lockRest(el) {   // behind the paywall: out of the page, the panel stands in
    cardInfo(el);
    unlockFace(el);
    el.classList.add('acc-lock', 'acc-rest');
    el.setAttribute('data-acc-need', 'premium');
  }
  function lockRow(el, need) {   // a row of a list: a placeholder bar, not the row
    el.classList.add('acc-lock', 'acc-row');
    el.setAttribute('data-acc-need', need);
    if (!el.inert) { el.inert = true; el.setAttribute('data-acc-inert', ''); }
  }
  function unlockFace(el) {
    el.classList.remove('acc-card');
    el.removeAttribute('data-cta');
    var f = el.querySelector(':scope > .acc-face');
    if (f) f.remove();
  }
  function unlockItem(el, slot) {
    unlockFace(el);
    el.classList.remove('acc-lock', 'acc-rest', 'acc-row');
    el.removeAttribute('data-acc-need');
    if (el.hasAttribute('data-acc-inert')) { el.inert = false; el.removeAttribute('data-acc-inert'); }
    setTier(el, slot || null);
    var c = el.querySelector(':scope > .acc-cta');
    if (c) c.remove();
  }
  var EXTRA = ['acc-cta', 'acc-cta-row', 'acc-band', 'acc-face', 'acc-inline', 'acc-strip', 'acc-paywall', 'acc-cnt'];
  function itemsOf(list) {
    return Array.prototype.filter.call(list.children, function(c) {
      return c.tagName !== 'BUTTON' && !c.hasAttribute('data-acc-part') && !EXTRA.some(function(x) { return c.classList.contains(x); });
    });
  }
  // a piece after a list (inline gate, strip, paywall): drawn once, redrawn only when it changes
  // or when an item has come in after it
  function onlyExtrasAfter(el) {
    for (var n = el.nextElementSibling; n; n = n.nextElementSibling) {
      if (!n.hasAttribute('data-acc-part')) return false;
    }
    return true;
  }
  function place(list, part, html) {
    var old = list.querySelector(':scope > [data-acc-part="' + part + '"]');
    if (old && html && old.__h === html && onlyExtrasAfter(old)) return;
    if (old) old.remove();
    if (!html) return;
    var out = list.tagName === 'TBODY' ? '<tr class="acc-cta-row"><td colspan="99">' + html + '</td></tr>'
      : /^(UL|OL)$/.test(list.tagName) ? '<li class="acc-li">' + html + '</li>' : html;
    list.insertAdjacentHTML('beforeend', out);
    list.lastElementChild.setAttribute('data-acc-part', part);
    list.lastElementChild.__h = html;
  }
  function inlineHtml(state, kind, team) {
    var C = CFG.copy || {}, noun = wordOf(kind);
    if (state === 'guest') return '<div class="acc-inline" data-tier="free"><span>' + esc(fill(C.listGuest, noun, team)) + '</span>' +
      '<a class="acc-b acc-b-free" rel="nofollow" href="' + esc(route('register')) + '">' + esc(C.freeCard.cta) + '</a></div>';
    return '<div class="acc-inline" data-tier="premium"><span>' + LOCK + esc(fill(C.listFree, noun, team)) + '</span>' +
      '<a class="acc-b acc-b-prem" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(C.premCard.cta) + '</a></div>';
  }
  function stripHtml(kind) {
    var s = (CFG.copy || {}).premStrip || {}, noun = wordOf(kind);
    return '<div class="acc-strip"><div><h3 class="acc-strip-t">' + esc(fill(s.title, noun)) + '</h3><p class="acc-strip-d">' + esc(fill(s.body, noun)) + '</p></div>' +
      '<a class="acc-b acc-b-prem" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(s.cta) + '</a></div>';
  }
  function paywallHtml(rest, kind) {
    var p = (CFG.copy || {}).paywall || {}, noun = wordOf(kind);
    var behind = rest.slice(0, 3).map(function(el) { return '<div class="st-card acc-ph-card">' + headHtml(el, '') + BLUR + '</div>'; }).join('');
    return '<div class="acc-paywall"><div class="acc-paywall-behind" aria-hidden="true" inert>' + behind + '</div>' +
      '<div class="acc-paywall-front"><div class="acc-panel" data-tier="premium"><h3 class="acc-panel-t">' + esc(fill(p.title, noun)) + '</h3>' +
      '<ul class="acc-perks">' + (p.perks || []).map(function(x) { return '<li>' + CHECK + '<span>' + esc(fill(x, noun)) + '</span></li>'; }).join('') + '</ul>' +
      '<a class="acc-b acc-b-prem acc-b-lg acc-b-block" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(p.cta) + '</a>' +
      '<a class="acc-panel-link" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(p.secondary) + '</a></div></div>' +
      '<a class="acc-pw-more" rel="nofollow" href="' + esc(route('pricing')) + '">More with Premium →</a></div>';
  }
  // the trim panel (Chris, Dec 18): "14 more NBA parlays today", the counts by kind (parlays) or persona (picks), one button
  var PL_NAMES = { anchor: ['Anchor', 'Anchors'], trifecta: ['Trifecta', 'Trifectas'], '10xer': ['10xer', '10xers'], wheel: ['Wheel', 'Wheels'], script: ['Game Script', 'Game Scripts'] };
  var PER_NAMES = { stacked: 'Stacked', momentum: 'Momentum', contrarian: 'Contrarian', situational: 'Situational', matchup: 'Matchup', analytical: 'Analytical', market: 'Market', season: 'Season' };
  function countHtml(list, gone, kind, state) {
    var by = {}, n = 0, noun = wordOf(kind), parl = noun === 'parlay';
    var extra = {}; try { extra = JSON.parse(list.getAttribute('data-acc-extra') || '{}'); } catch (e) { extra = {}; }
    gone.forEach(function(el) {
      n++;
      if (parl) { var k = el.getAttribute('data-pl'); if (k) by[k] = (by[k] || 0) + 1; return; }
      (el.getAttribute('data-per') || '').split(' ').forEach(function(k) { if (PER_NAMES[k]) by[k] = (by[k] || 0) + 1; });
    });
    Object.keys(extra).forEach(function(k) { n += extra[k]; if (parl) by[k] = (by[k] || 0) + extra[k]; });
    if (!n) return '';
    var keys = parl ? Object.keys(PL_NAMES).filter(function(k) { return by[k]; })
      : Object.keys(by).sort(function(a, b) { return (b === 'stacked') - (a === 'stacked') || by[b] - by[a]; }).slice(0, 4);
    var chips = keys.map(function(k) { var c = by[k]; return '<span class="acc-cnt-ch">' + c + ' ' + esc(parl ? PL_NAMES[k][c === 1 ? 0 : 1] : PER_NAMES[k]) + '</span>'; }).join('');
    var sp = list.getAttribute('data-acc-sport') || '', what = (sp ? sp + ' ' : '') + noun + (n === 1 ? '' : 's');
    var guest = state === 'guest';
    return '<div class="acc-cnt" data-tier="premium"><span class="acc-cnt-k">Premium</span><h3 class="acc-cnt-t">' + n + ' more ' + esc(what) + ' today</h3>' +
      (chips ? '<div class="acc-cnt-chs">' + chips + '</div>' : '') +
      '<div class="acc-cnt-go"><a class="acc-b acc-b-prem" rel="nofollow" href="' + esc(route('pricing')) + '">' + WATCH + 'JOIN RTYB</a>' +
      (guest ? '<a class="acc-cnt-free" rel="nofollow" href="' + esc(route('register')) + '">Free account: more open</a>' : '') + '</div></div>';
  }
  // the team a list belongs to, for "See all Nuggets streaks free": a matchup page's streak
  // tab (its team code), or a team page's team (the name the page shows)
  function teamOf(list) {
    var pane = list && list.closest && list.closest('[data-mx-pane^="stk:"]');
    if (pane) {
      var b = document.querySelector('[data-mx-pills="stk"] [data-v="' + pane.getAttribute('data-mx-pane').slice(4) + '"] .mx-ptm');
      if (b) return b.textContent.trim();
    }
    return pageTeam();
  }
  function pageTeam() {
    if (pageType() !== 'team') return '';
    var n = document.querySelector('.tp-pick > summary .nm-full');
    return n ? n.textContent.trim() : '';
  }
  // BUDGET lists (config "budget"): a fixed allowance across every view of a list. A card is
  // known by its own text; the first cards seen take the open places, kept for the visit.
  function cardKey(el) {
    if (!el.__acck) {
      el.__acck = el.getAttribute('data-pk-id') ||   // a pick is the same pick under every narrative
        Array.prototype.filter.call(el.childNodes, function(n) { return !(n.classList && n.classList.contains('acc-face')); })
        .map(function(n) { return n.textContent; }).join('|').replace(/\s+/g, ' ').trim().slice(0, 300);
    }
    return el.__acck;
  }
  function budgetTier(kind, el, i) {
    var cap = ((CFG.budget || {}).per_list || {})[kind];
    var store = 'rtyb-budget:' + location.pathname + location.search + ':' + kind, b;
    try { b = JSON.parse(VISIT.get(store) || '{}'); } catch (e) { b = {}; }
    var k = cardKey(el);
    if (b[k]) return b[k];
    if (cap !== undefined && i >= cap) return 'premium';   // at most this many open in one list (a narrative)
    var n = Object.keys(b).length, g = limit(kind, 'guest'), f = limit(kind, 'free');
    var tier = n < (g || 0) ? 'guest' : n < (f || 0) ? 'free' : 'premium';
    if (tier !== 'premium') { b[k] = tier; VISIT.set(store, JSON.stringify(b)); }
    return tier;
  }
  function within(lim, i, pi) { return lim === null || lim === undefined || (typeof lim === 'object' ? pi < lim.page : i < lim); }
  // one big Premium panel a page, whatever the lists (Chris, Dec 15): the first one in view shows; every other
  // list gets the one-line "More with Premium →" in its place (Chris, Dec 16)
  function onePaywall() {
    var shown = false;
    document.querySelectorAll('[data-acc-part="acc-paywall"]').forEach(function(w) {
      var list = w.parentElement, on = !!(list && list.getClientRects().length) && !shown;
      if (on) shown = true;
      var pw = w.querySelector('.acc-paywall');
      if (pw) pw.classList.toggle('acc-pw-mini', !on);
    });
  }
  function gateLists(type) {
    var page = {}, pooled = {}, state = getState(), stripDone = {}, nouns = [];
    function poolOf(kind) {
      return Object.keys(CFG.pools || {}).filter(function(n) { return n.charAt(0) !== '_' && CFG.pools[n].kinds.indexOf(kind) !== -1; })[0];
    }
    (CFG.where[type] || []).forEach(function(w) {
      var kind = w[0];
      document.querySelectorAll(w[1]).forEach(function(list) {
        var items = itemsOf(list), seen = { freeCta: 0, premCard: false }, rows = 0, ghosts = false, rest = [];
        if (/^(front|index)\./.test(kind)) {   // phones: 2 cards a row (the 3rd stays on desktop)
          var phone = window.matchMedia('(max-width: 640px)').matches, k = 0;
          items.forEach(function(el) {
            var drop = phone && !el.hidden && ++k > (CFG.phone_cards || 2);
            el.classList.toggle('acc-phone-off', !!drop);
          });
          items = items.filter(function(el) { return !el.classList.contains('acc-phone-off'); });
        }
        var budget = ((CFG.budget || {}).kinds || []).indexOf(kind) !== -1;
        if (budget || (CFG.count_visible || []).indexOf(kind) !== -1) {   // badge-filtered lists: the cards in view
          var shown = function(el) { return !el.hidden && !el.hasAttribute('data-pg-off') && (el.classList.contains('acc-rest') || el.getClientRects().length > 0); };
          items.forEach(function(el) { if (!shown(el)) unlockItem(el); });
          items = items.filter(shown);
        }
        items.forEach(function(el, i) {
          var pi = (page[kind] = (page[kind] || 0) + 1) - 1;
          // the item's tier: open to everyone, Free, or Premium (a pool caps a free account across lists)
          var pv = el.hasAttribute('data-pv') || el.hasAttribute('data-pk-prem');   // a stand-in never spends the free budget
          var at = el.getAttribute('data-acc-tier');   // the build chose this card's tier (Parlays: the day's random open cards)
          var tier = pv ? 'premium' : at ? at : budget ? budgetTier(kind, el, i) : within(limit(kind, 'guest'), i, pi) ? 'guest' : within(limit(kind, 'free'), i, pi) ? 'free' : 'premium';
          var pn = poolOf(kind), cap = pn ? CFG.pools[pn].free : null;
          if (tier !== 'premium' && cap !== null && cap !== undefined && !el.hidden && !el.hasAttribute('data-pg-off') && (el.classList.contains('acc-rest') || el.getClientRects().length)) {
            if ((pooled[pn] || 0) >= cap) tier = 'premium';
            else pooled[pn] = (pooled[pn] || 0) + 1;
          }
          if (el.hasAttribute('data-pv') || el.hasAttribute('data-pk-prem')) tier = 'premium';   // Premium lockdown (Dec 11): a stand-in, or a pick whose body only Premium gets
          var slot = slotFor(state, tier, seen);
          if (slot.kind === 'open') { unlockItem(el, slot); return; }
          if (nouns.indexOf(wordOf(kind)) === -1) nouns.push(wordOf(kind));
          if (!isCard(el)) { lockRow(el, slot.kind === 'free-cta' ? 'free' : 'premium'); rows++; return; }
          if (slot.kind === 'free-cta') seen.freeCta++;
          if (slot.kind === 'prem-card') seen.premCard = true;
          if (slot.kind === 'prem-ghost') ghosts = true;
          if (slot.kind === 'paywall') { lockRest(el); rest.push(el); return; }
          lockCard(el, slot, kind);
        });
        // Parlays and Picks (Chris, Dec 18: "too many Join RTYB cards"): a few locked teasers, then one panel that counts
        // what's behind the lock (config trim: teasers a list); the rest leave the page
        var T = (CFG.trim || {})[kind];
        if (T !== undefined && state !== 'premium') {
          var teased = 0, keep = [];
          items.forEach(function(el) {
            if (!el.classList.contains('acc-lock') || el.getAttribute('data-acc-need') === 'free') { keep.push(el); return; }
            if (el.classList.contains('acc-rest')) return;
            if (teased < T) { teased++; keep.push(el); return; }
            lockRest(el);
          });
          // what the panel counts: every card in the list the visitor can't open here (beyond the pager too)
          var gone = itemsOf(list).filter(function(el) { return keep.indexOf(el) === -1 && !el.classList.contains('acc-phone-off'); });
          place(list, 'acc-inline', rows ? inlineHtml(state, kind, teamOf(list)) : '');
          place(list, 'acc-strip', '');
          place(list, 'acc-paywall', '');
          place(list, 'acc-count', countHtml(list, gone, kind, state));
          return;
        }
        place(list, 'acc-count', '');
        // after the list: one inline gate (rows), one Premium strip (a guest; once a kind a page),
        // one paywall panel (a free account)
        place(list, 'acc-inline', rows ? inlineHtml(state, kind, teamOf(list)) : '');
        place(list, 'acc-strip', ghosts && !stripDone[kind] ? stripHtml(kind) : '');
        if (ghosts) stripDone[kind] = true;
        place(list, 'acc-paywall', rest.length ? paywallHtml(rest, kind) : '');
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
    sticky(state === 'free' && document.querySelector('[data-cta="premium"], .acc-rest, .acc-inline[data-tier="premium"]') ? nouns : null);
    banner();
  }
  // CONTENT GATE: a whole section a state needs. The box is out of view; a placeholder
  // skeleton (never the real rows) sits behind one panel from config "copy".
  var LOCK_LG = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>';
  function registerUrl() { return route('register'); }   // the sign-up page returns the visitor here
  function contentGateHtml(fk, need) {
    var C = CFG.copy || {}, f = (C.feature || {})[fk] || {}, P = C.featurePremium || {};
    var sk = '<div class="acc-cg-behind" aria-hidden="true">' + new Array(7).join('<div class="acc-sk"></div>') + '</div>';
    var panel = need === 'free'
      ? '<div class="acc-panel" data-tier="free"><span class="acc-panel-icon">' + LOCK_LG + '</span><h3 class="acc-panel-t">' + esc(f.title) + '</h3>' +
        '<p class="acc-panel-d">' + esc(f.body) + '</p>' +
        '<a class="acc-b acc-b-free acc-b-lg acc-b-block" rel="nofollow" href="' + esc(registerUrl()) + '">' + esc(C.signup) + '</a>' +
        '<p class="acc-panel-d" data-acc-login>' + esc(C.member) + ' <a class="acc-banner-link" rel="nofollow" href="' + esc(route('login')) + '">' + esc(C.login) + '</a></p></div>'
      : '<div class="acc-panel" data-tier="premium"><span class="acc-panel-icon">' + LOCK_LG + '</span><h3 class="acc-panel-t">' + esc(String(P.title || '').replace('{feature}', f.name || '')) + '</h3>' +
        '<a class="acc-b acc-b-prem acc-b-lg acc-b-block" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(P.cta) + '</a></div>';
    return '<div class="acc-cg" data-for="' + esc(fk) + '"><div class="acc-cg-wrap">' + sk + '<div class="acc-paywall-front">' + panel + '</div></div></div>';
  }
  function gateContent(type) {
    ((CFG.content_gates || {})[type] || []).forEach(function(g) {
      var fk = g[0], need = g[1], box = document.querySelector(g[2]);
      if (!box) return;
      var locked = RANK[getState()] < RANK[need];
      var old = box.parentNode.querySelector(':scope > .acc-cg[data-for="' + fk + '"]');
      box.classList.toggle('acc-cg-off', locked);
      if (g[3]) document.querySelectorAll(g[3]).forEach(function(h) { h.classList.toggle('acc-cg-off', locked); });
      if (locked && !old) box.insertAdjacentHTML('afterend', contentGateHtml(fk, need));
      if (!locked && old) old.remove();
    });
  }
  // a free account on a phone: one sticky Go Premium bar (CSS shows it at 640px and under)
  function sticky(nouns) {
    var s = (CFG.copy || {}).stickyBar || {}, b = document.getElementById('accSticky');
    if (!nouns || !nouns.length) { if (b) b.remove(); return; }
    var noun = nouns.length === 1 ? nouns[0] : nouns.slice(0, -1).join(', ') + ' and ' + nouns[nouns.length - 1];
    var html = '<div class="acc-sticky" id="accSticky"><span>' + esc(fill(s.text, noun)) + '</span><a class="acc-b acc-b-prem" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(s.cta) + '</a></div>';
    if (b && b.__h === html) return;
    if (b) b.remove();
    document.body.insertAdjacentHTML('beforeend', html);
    document.getElementById('accSticky').__h = html;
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
  // a sign-up, log-in or Premium link: a # route as it is (a test-mode modal), a page with
  // ?next= the page the visitor is on, so the page sends them back here afterwards
  function route(name) {
    var r = ((CFG.routes || {})[name]) || '#' + name;
    return r.charAt(0) === '#' ? r : ROOT + r + '?next=' + encodeURIComponent(location.pathname);
  }
  var X_ICON = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  // the banner above the first gated section (Guest: a preview; Free: you're on Free); none for Premium
  function banner() {
    var state = getState(), b = document.getElementById('accBanner'), C = CFG.copy || {}, copy = (C.banner || {})[state];
    var locked = document.querySelector('.acc-lock, .acc-cg');
    if (!copy || !locked || !bannerShows(VISIT, SHOWN, state)) { if (b) b.remove(); return; }
    if (b && b.getAttribute('data-state') === state) return;
    if (b) b.remove();
    var type = pageType(), team = pageTeam();
    var lead = state !== 'guest' ? copy.lead : type === 'team' && team && copy.leadTeam ? fill(copy.leadTeam, '', (/\/college-/.test(location.pathname) ? '' : 'the ') + team)
      : type === 'h2h' && copy.leadMatchup ? copy.leadMatchup : copy.lead;
    var end = state === 'guest'
      ? (document.querySelector('[data-acc-login]') ? '' : '<span>' + esc(C.member) + ' <a class="acc-banner-link" rel="nofollow" href="' + esc(route('login')) + '">' + esc(C.login) + '</a></span>')
      : '<a class="acc-b acc-b-prem" rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(copy.cta) + '</a>';
    var html = '<div class="acc-banner" id="accBanner" role="region" aria-label="Account status" data-state="' + state + '" data-tier="' + (state === 'guest' ? 'free' : 'premium') + '">' +
      '<p><strong>' + esc(lead) + '</strong> ' + esc(copy.rest) + '</p>' +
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
  // picks: a card's pick, line, price and stats come in only for unlocked cards
  var BODIES = null, loading = null, BODIES_SRC = null;
  function fillPicks() {
    var cards = document.querySelectorAll('[data-pk-id]');
    if (!cards.length) return;
    var src = (document.querySelector('[data-pk-src]') || {}).getAttribute && document.querySelector('[data-pk-src]').getAttribute('data-pk-src');
    if (!BODIES && src && !loading) {
      var pub = function() { return fetch(src, { cache: 'no-store' }).then(function(r) { return r.ok ? r.json() : {}; }).catch(function() { return {}; }); };
      // Premium lockdown (Dec 11): the public file has the free cards' picks only; a Premium or Comp
      // member's come from the Worker (every card's), the public file if that fails
      loading = (getState() === 'premium' ? premiumFile('picks/cards.json').then(function(d) { if (d) BODIES_SRC = 'premium'; return d || pub(); }) : pub())
        .then(function(d) { BODIES = d || {}; apply(); });
      return;
    }
    if (!BODIES) return;
    var missing = 0;
    cards.forEach(function(c) {
      var slot = c.querySelector('[data-pk-slot]'), id = slot && slot.getAttribute('data-pk-key'), locked = c.classList.contains('acc-lock');
      if (!slot) return;
      var want = locked || c.hidden || !c.getClientRects().length ? 'lock' : 'open';   // only cards in view get their pick
      if (want === 'open' && !BODIES[id]) {
        // An open card whose pick isn't in the file (Dec 22, Chris: an empty card "every now and then"): the
        // refresh pushes the picks file a few minutes before the pages go out, so for those minutes the page's
        // cards and the file disagree. Say so, and fetch the file again.
        missing++;
        if (slot.getAttribute('data-pk-has') !== 'wait') {
          slot.innerHTML = '<p class="pk-pick pk-wait">This pick was just updated. Refresh the page to see it.</p>';
          slot.setAttribute('data-pk-has', 'wait');
        }
        return;
      }
      if (slot.getAttribute('data-pk-has') === want) return;
      slot.innerHTML = want === 'lock' ? '<p class="pk-pick pk-hid">Pick, line and price unlock with an account</p>' : BODIES[id];
      slot.setAttribute('data-pk-has', want);
    });
    if (missing && RETRY < 3) {   // the newer file: try again in 30, 60 and 120 seconds
      RETRY++;
      setTimeout(function() { BODIES = null; loading = null; fillPicks(); }, 30000 * Math.pow(2, RETRY - 1));
    }
  }
  var RETRY = 0;
  // columns and controls
  function gateColumns() {
    document.documentElement.setAttribute('data-access', getState());
  }
  function apply() {
    if (busy) return;
    busy = true;
    try {
      var type = pageType();
      premiumFill();
      gateColumns();
      pageLists();
      gateContent(type);
      gateLists(type);
      onePaywall();
      fillPicks();
      daily();
      resumeIntent();
    } finally { busy = false; }
    resetBlocked(pageType());
  }

  // ----------------------------------------------------------- action gate
  // Actions that need an account (config "actions"; gated content v2, Phase 5): a guest's
  // click doesn't run the action. A popover next to the control opens (a bottom sheet on
  // phones) with Sign up free; the intent waits in the visit, and once the visitor has an
  // account the action runs (the control is clicked again). A new action is one config entry.
  var INTENT_KEY = 'rtyb-intent';
  function actionFor(el) {
    var A = CFG.actions || {};
    for (var k in A) {
      if (k.charAt(0) === '_' || !A[k].selector || !el.closest) continue;
      if (A[k].pages && A[k].pages.indexOf(pageType()) === -1) continue;
      if (A[k].not_pages && A[k].not_pages.indexOf(pageType()) !== -1) continue;
      if (el.closest(A[k].selector)) return k;
    }
    return null;
  }
  function blocked(A) { return A.need ? RANK[getState()] < RANK[A.need] : !canSee(A.feature); }
  function copyKey(A) { return A.copy && typeof A.copy === 'object' ? A.copy[getState()] : A.copy; }
  function intentUrl(name, intent) {   // the real Register / Log in pages get next + intent
    var r = route(name);
    return r.charAt(0) === '#' ? r : r + '&intent=' + encodeURIComponent(intent);
  }
  function closeGate(keepIntent) {
    var g = document.getElementById('accGate');
    if (!g) return;
    if (!keepIntent) VISIT.set(INTENT_KEY, '');
    var back = g.__anchor;
    g.remove();
    var s = document.getElementById('accGateScrim');
    if (s) s.remove();
    document.removeEventListener('keydown', gateKey, true);
    if (back && document.contains(back) && !keepIntent) back.focus();
  }
  function gateKey(e) { if (e.key === 'Escape') { e.stopPropagation(); closeGate(); } }
  function openGate(intent, anchor) {
    closeGate();
    var A = CFG.actions[intent], C = CFG.copy || {}, k = (C[copyKey(A)] || {}), prem = k.tier === 'premium';
    var phone = window.matchMedia && window.matchMedia('(max-width: 640px)').matches;
    VISIT.set(INTENT_KEY, JSON.stringify({ intent: intent, path: location.pathname }));
    var html = '<div class="acc-ag' + (phone ? ' acc-ag-sheet' : '') + '"' + (prem ? ' data-tier="premium"' : '') + ' id="accGate" role="dialog" aria-modal="' + (phone ? 'true' : 'false') + '" aria-labelledby="accGateT">' +
      (phone ? '<span class="acc-ag-grab" aria-hidden="true"></span>' : '') +
      '<button type="button" class="acc-dismiss acc-ag-x" data-acc-gate-close aria-label="' + esc(C.dismiss || 'Dismiss') + '">' + X_ICON + '</button>' +
      '<h2 class="acc-ag-t" id="accGateT">' + esc(k.title) + '</h2>' +
      '<p class="acc-panel-d">' + esc(k.body) + '</p>' +
      (prem ? '<a class="acc-b acc-b-prem acc-b-lg acc-b-block" data-acc-gate-go rel="nofollow" href="' + esc(route('pricing')) + '">' + esc(k.cta) + '</a>'
        : '<a class="acc-b acc-b-free acc-b-lg acc-b-block" data-acc-gate-go rel="nofollow" href="' + esc(intentUrl('register', intent)) + '">' + esc(k.cta || C.signup) + '</a>' +
          '<p class="acc-panel-d">' + esc(C.member) + ' <a class="acc-banner-link" data-acc-gate-go rel="nofollow" href="' + esc(intentUrl('login', intent)) + '">' + esc(C.login) + '</a></p>') +
      (phone && k.dismiss ? '<button type="button" class="acc-ag-later" data-acc-gate-close>' + esc(k.dismiss) + '</button>' : '') + '</div>';
    if (phone) document.body.insertAdjacentHTML('beforeend', '<div class="acc-ag-scrim" id="accGateScrim" data-acc-gate-close></div>');
    document.body.insertAdjacentHTML('beforeend', html);
    var g = document.getElementById('accGate');
    g.__anchor = anchor;
    if (!phone && anchor) {   // under the control, kept inside the window
      var r = anchor.getBoundingClientRect(), w = g.offsetWidth;
      var left = Math.max(12, Math.min(r.right - w, document.documentElement.clientWidth - w - 12));
      g.style.top = (r.bottom + window.scrollY + 8) + 'px';
      g.style.left = (left + window.scrollX) + 'px';
    }
    document.addEventListener('keydown', gateKey, true);
    var first = g.querySelector('[data-acc-gate-go]');
    if (first) first.focus();
  }
  // a blocked pill can't stay picked (a segment remembered from before, a sign-out): back to
  // the open one, the group's first (a toggle like Today switches itself off)
  var resetting = false;
  function resetBlocked(type) {
    var A = CFG.actions || {};
    Object.keys(A).forEach(function(k) {
      var a = A[k];
      if (k.charAt(0) === '_' || !a.pages || a.pages.indexOf(type) === -1 || !blocked(a)) return;
      document.querySelectorAll(a.selector).forEach(function(el) {
        if (el.getAttribute('aria-pressed') !== 'true') return;
        var first = el.parentNode && (el.parentNode.querySelector('[data-tl-free]') || el.parentNode.firstElementChild);   // the Teams list's free pill (Chris, Dec 24)
        var target = first && first !== el && first.getAttribute('aria-pressed') !== 'true' ? first : el;
        resetting = true;
        try { target.click(); } finally { resetting = false; }
      });
    });
  }
  // back with an account: run the action the visitor asked for
  function resumeIntent() {
    var raw = VISIT.get(INTENT_KEY);
    if (!raw) return;
    var it; try { it = JSON.parse(raw); } catch (e) { it = null; }
    var A = it && (CFG.actions || {})[it.intent];
    if (!A || it.path !== location.pathname || blocked(A)) return;
    var el = document.querySelector(A.selector);
    if (!el) return;   // the control isn't drawn yet: the next apply tries again
    VISIT.set(INTENT_KEY, '');
    closeGate(true);
    setTimeout(function() { el.click(); }, 0);
  }
  document.addEventListener('click', function(e) {
    var t = e.target;
    if (!t.closest) return;
    if (t.closest('[data-acc-gate-close]')) { closeGate(); return; }
    if (t.closest('[data-acc-gate-go]')) { closeGate(true); return; }   // on to sign-up, the intent kept
    var g = document.getElementById('accGate');
    if (g && !g.contains(t) && !(g.__anchor && g.__anchor.contains(t))) closeGate();
  });



  // ---------------------------------------------------------- modals
  function esc(s) { return String(s).replace(/[&<>"]/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function closeModal() { var m = document.getElementById('accModal'); if (m) m.remove(); }
  function openModal(kind, feature) {
    // real accounts and real payments (Dec 3): the old test pop-ups (a free account from an email alone,
    // Premium with no payment) are gone; every ask goes to the Register or Pricing page
    var dest = route(kind === 'premium' ? 'pricing' : 'register');
    if (dest.charAt(0) !== '#') { location.href = dest; return; }
    closeModal();
    var am = document.getElementById('acctMenu');
    if (am) { am.hidden = true; var av = document.getElementById('acctAvatar'); if (av) av.setAttribute('aria-expanded', 'false'); }
    var free = kind === 'signup', what = feature && CFG.feature_words[feature];
    var body = free
      ? '<h2 class="acc-m-h">Sign up free</h2><p class="acc-m-p">' + (what ? esc(what.charAt(0).toUpperCase() + what.slice(1)) + ' is free with an account. ' : '') +
        'More picks, trends and streaks, plus every stat and more.</p>' +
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

  // a route's page (or its modal while it is still a # route)
  function goTo(name) {
    var r = route(name);
    if (r.charAt(0) === '#') openModal(name === 'pricing' ? 'premium' : 'signup'); else location.href = r;
  }

  // ------------------------------------------------- header + account menu
  function header() {
    var si = document.querySelector('.hn-signin');
    if (si) { si.setAttribute('href', route('register')); si.setAttribute('rel', 'nofollow'); }   // ?next= pages are noindex: don't send Google there (Search Console, Dec 6)
    document.querySelectorAll('.hn-login, .hm-login').forEach(function(x) { x.setAttribute('href', route('login')); x.setAttribute('rel', 'nofollow'); });   // Dec 4: LOG IN + JOIN FREE
    var plan = document.getElementById('acctPlan'), s = getState();
    if (plan) { plan.className = 'acct-plan acc-plan acc-plan-' + s; plan.textContent = s === 'premium' ? 'Premium' : 'Free'; }
    var menu = document.getElementById('acctMenu');
    if (menu && !menu.querySelector('[data-acc-go]')) {
      var out = menu.querySelector('#acctSignOut');
      // Go Premium just above Sign out (Chris, Dec 10: no Daily card email or Newsletter settings for now)
      out.insertAdjacentHTML('beforebegin', '<button type="button" class="acct-item acc-go" data-acc-go data-acc-open="premium">Go Premium</button>');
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
  // Off for good (Chris, Dec 4, launch): ?dev=1 no longer shows the Guest / Free / Premium
  // test bar, and a browser that had it on forgets it. Test states with real test accounts.
  function devOn() {
    try { localStorage.removeItem(DEV); } catch (e) {}
    return false;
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
  function refresh() {
    header(); devBar(); apply();
    // pages that draw by account (Day of Week's Premium segments) redraw on this
    try { document.dispatchEvent(new CustomEvent('rtyb-access', { detail: { state: getState() } })); } catch (e) {}
  }
  document.addEventListener('click', function(e) {
    var t = e.target;
    if (t.closest('[data-acc-close]') || t.id === 'accModal') { closeModal(); return; }
    // the header's Sign in, the account menu's Go Premium and every #premium link go to the
    // Register / Pricing pages (Chris, Dec 2); a # route still opens its test-mode modal
    var open = t.closest('[data-acc-open]');
    if (open) { e.preventDefault(); goTo(open.getAttribute('data-acc-open') === 'premium' ? 'pricing' : 'register'); return; }
    var a = t.closest('a');
    if (t.closest('[data-acc-dismiss]')) { dismissBanner(); return; }
    var r = a && routeOf(a.getAttribute('href'));
    if (r) { e.preventDefault(); openModal(r === 'pricing' ? 'premium' : 'signup'); return; }
    if (a && a.classList.contains('hn-signin')) { e.preventDefault(); goTo('register'); return; }
    if (a && /#premium$/.test(a.getAttribute('href') || '') && !a.closest('.acct-menu')) {
      e.preventDefault(); goTo(getState() === 'guest' && !/premium/i.test(a.textContent) ? 'register' : 'pricing'); return;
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
    var act = !resetting && actionFor(e.target);
    if (act && blocked(CFG.actions[act])) {
      e.preventDefault(); e.stopImmediatePropagation(); openGate(act, e.target.closest(CFG.actions[act].selector)); return;
    }
    var type = pageType(), rules = (CFG.clicks.all || []).concat(CFG.clicks[type] || []);
    for (var i = 0; i < rules.length; i++) {
      if (e.target.closest(rules[i][1]) && !canSee(rules[i][0])) {
        e.preventDefault(); e.stopImmediatePropagation(); openModal('signup', rules[i][0]); return;
      }
    }
  }, true);
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape') closeModal(); });
  window.addEventListener('storage', function(e) { if (e.key === KEY) refresh(); });

  // columns guests don't see
  function hideCss() {
    var css = Object.keys(CFG.hide_for_guests).filter(function(k) { return k.charAt(0) !== '_'; }).map(function(k) {
      return 'html[data-access="guest"] ' + CFG.hide_for_guests[k].split(',').join(', html[data-access="guest"] ') + ' { display: none !important; }';
    }).join('\n') + '\nhtml[data-access="premium"] [data-pv] { display: none !important; }';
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

  window.RTYBAccess = { onetap: CFG.google_one_tap || null, premiumBundle: function(p) { return premiumBundle(p); }, premiumFile: function(p) { return premiumFile(p); }, guestDays: CFG.games_guest_days, root: ROOT, getState: getState, getTier: getState, routes: CFG.routes, copy: CFG.copy, setState: setState, canSee: canSee, limit: limit, apply: apply, open: openModal };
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
    syncPlan();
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
  // ------------------------------------------- real accounts (Supabase, Dec 3)
  // Every page checks the signed-in member's plan, so a payment or a cancellation shows everywhere,
  // not only on the pages that load supabase-js (Register, Log in, Pricing, Account: they sync
  // themselves, so this skips them). No session: not signed in, so a leftover account is signed out.
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token';
  // ------------------------------------------- Premium lockdown (Chris, Dec 11)
  // A matchup page ships its Premium cards as stand-ins ([data-pv]: the filters' attributes and
  // public facts only). A Premium or Comp member's browser asks the Worker for the real cards
  // (its sign-in token; the Worker checks the plan) and puts them in place; nobody else gets them.
  var SESS = null, PV_STATE = 0;   // 0: not asked, 1: asking, 2: done
  function readSess() { try { return JSON.parse(localStorage.getItem(SB_TOKEN) || 'null'); } catch (e) { return null; } }
  function premiumFile(path) {   // a private file's contents for a Premium member (Worker /premium/file), else null
    if (!window.fetch) return Promise.resolve(null);
    return Promise.resolve(SESS).then(function(s) {
      s = s || readSess();
      if (!s || !s.access_token) return null;
      return fetch(WORKER + '/premium/file', {
        method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + s.access_token },
        body: JSON.stringify({ path: path })
      }).then(function(r) { return r.ok ? r.json() : null; }).then(function(j) { return j && j.ok ? j.data : null; });
    })['catch'](function() { return null; });
  }
  // a private bundle for a Premium member (Worker /premium/h2h): a team page's past season, {html}
  function premiumBundle(path) {
    if (!window.fetch || getState() !== 'premium') return Promise.resolve(null);
    return Promise.resolve(SESS).then(function(s) {
      s = s || readSess();
      if (!s || !s.access_token) return null;
      return fetch(WORKER + '/premium/h2h', {
        method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + s.access_token },
        body: JSON.stringify({ path: path })
      }).then(function(r) { return r.ok ? r.json() : null; });
    })['catch'](function() { return null; });
  }
  function premiumFill() {
    if (PV_STATE || getState() !== 'premium' || !window.fetch || !document.querySelector('[data-pv]')) return;
    var m = location.pathname.match(/([a-z0-9-]+\/(?:matchups\/[a-z0-9-]+-vs-[a-z0-9-]+|teams\/[a-z0-9-]+))\/?(?:index\.html)?$/);   // matchup and team pages (stage 3)
    var pl = location.pathname.match(/([a-z0-9-]+)\/parlays\/?(?:index\.html)?$/);
    if (!m && pl) m = [0, pl[1] + '/teams/parlays'];   // Parlays (Dec 17): the bundle rides the team pages' route, no Worker change
    if (!m && /^\/parlays\/multi-sport\/?(?:index\.html)?$/.test(location.pathname)) m = [0, 'multi/teams/parlays'];   // the multi-sport page (Chris, Dec 18)
    if (!m && /^\/parlays\/?(?:index\.html)?$/.test(location.pathname)) m = [0, 'hub/teams/parlays'];   // the Parlays index: each sport's few
    var ar = location.pathname.match(/^\/([a-z0-9-]+)\/?(?:index\.html)?$/);
    if (!m && ar && document.getElementById('fv-parlays')) m = [0, ar[1] + '/teams/hubparlays'];   // an arena's Today's Parlays (Chris, Dec 18)
    if (!m && /^\/(?:index\.html)?$/.test(location.pathname) && document.getElementById('fv-parlays')) m = [0, 'home/teams/hubparlays'];   // Home's Today's Parlays (Chris, Dec 22)
    if (!m) return;
    var st = readSess();
    if (!SESS && (!st || !st.expires_at || st.expires_at * 1000 < Date.now() + 60000)) return;   // syncPlan refreshes the sign-in first, then calls again
    PV_STATE = 1;
    Promise.resolve(SESS).then(function(s) {
      s = s || readSess();
      if (!s || !s.access_token) throw new Error('no session');
      return fetch(WORKER + '/premium/h2h', {
        method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + s.access_token },
        body: JSON.stringify({ path: m[1] })
      });
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(j) {
      PV_STATE = 2;
      if (!j || !j.ok || !j.items) return;
      document.querySelectorAll('[data-pv]').forEach(function(el) {
        var h = j.items[el.getAttribute('data-pv')];
        if (h) el.outerHTML = h;
      });
      try { document.dispatchEvent(new CustomEvent('rtyb-premium-filled')); } catch (e) {}   // the lists sort and count again
      apply();
    })['catch'](function() { PV_STATE = 2; });
  }
  function syncPlan() {
    if (document.querySelector('[data-plans-page]') || devOn() || !window.fetch) return;
    var sess = null;
    try { sess = JSON.parse(localStorage.getItem(SB_TOKEN) || 'null'); } catch (e) {}
    if (!sess || !sess.access_token || !sess.user) { if (getState() !== 'guest') setState('guest'); return; }
    var fresh = SESS = sess.expires_at && sess.expires_at * 1000 > Date.now() + 60000
      ? Promise.resolve(sess)
      : fetch(SB_URL + '/auth/v1/token?grant_type=refresh_token', {
          method: 'POST', headers: { apikey: SB_KEY, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: sess.refresh_token })
        }).then(function(r) {
          if (r.status === 400 || r.status === 401) {   // the session is over (signed out elsewhere, expired)
            try { localStorage.removeItem(SB_TOKEN); } catch (e) {}
            setState('guest');
            return null;
          }
          if (!r.ok) return null;
          return r.json().then(function(n) {
            if (!n.expires_at && n.expires_in) n.expires_at = Math.floor(Date.now() / 1000) + n.expires_in;
            try { localStorage.setItem(SB_TOKEN, JSON.stringify(n)); } catch (e) {}
            return n;
          });
        });
    fresh.then(function(s) {
      if (!s) return;
      premiumFill();
      if (getState() === 'premium' && BODIES && BODIES_SRC !== 'premium') { BODIES = null; loading = null; apply(); }   // the sign-in is fresh now: Premium's picks
      return checkDevice(s).then(function(bumped) {
        if (bumped) return null;   // signed out here: no plan to show
        return fetch(SB_URL + '/rest/v1/profiles?select=plan,full_name&id=eq.' + encodeURIComponent(s.user.id), {
          headers: { apikey: SB_KEY, Authorization: 'Bearer ' + s.access_token }
        }).then(function(r) { return r.ok ? r.json() : null; });
      }).then(function(rows) {
        if (!rows || !rows.length) return;
        var plan = rows[0].plan === 'premium' ? 'premium' : 'free';
        var nm = String(rows[0].full_name || '').trim(), u = readUser();
        if (nm && u && u.name !== nm) { u.name = nm; writeUser(u); }   // the profile's name wins (the account page edits it)
        if (plan !== getState()) setState(plan, s.user.email);
      });
    })['catch'](function() {});
  }

  // ------------------------------------------- 2 devices per account (Dec 4)
  // Each browser has its own device id. Signed in here for the first time: it checks in as new, and
  // the Worker signs out the account's least recently used device beyond 2. Signed in before: it
  // checks in (every few minutes), and if a newer sign-in elsewhere bumped it, it signs out here.
  var WORKER = 'https://rtyb-admin.cdavid1919.workers.dev';
  var DEV_ID = 'rtyb-device', DEV_USER = 'rtyb-device-user', DEV_AT = 'rtyb-device-at';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} return null; }
  function deviceId() {
    var id = ls(DEV_ID);
    if (!id) {
      var a = new Uint8Array(16); (window.crypto || {}).getRandomValues ? crypto.getRandomValues(a) : a.forEach(function(_, i) { a[i] = Math.random() * 256; });
      id = Array.prototype.map.call(a, function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      ls(DEV_ID, id);
    }
    return id;
  }
  function deviceLabel() {
    var u = navigator.userAgent || '';
    var os = /iPhone|iPad/.test(u) ? 'iPhone/iPad' : /Android/.test(u) ? 'Android' : /Mac OS/.test(u) ? 'Mac' : /Windows/.test(u) ? 'Windows' : 'Other';
    var br = /Edg\//.test(u) ? 'Edge' : /CriOS|Chrome\//.test(u) ? 'Chrome' : /FxiOS|Firefox\//.test(u) ? 'Firefox' : /Safari\//.test(u) ? 'Safari' : 'Browser';
    return os + ' ' + br;
  }
  function checkDevice(s) {
    var known = ls(DEV_USER) === s.user.id, at = +(ls(DEV_AT) || 0);
    if (known && Date.now() - at < 5 * 60000) return Promise.resolve(false);   // checked in a few minutes ago
    ls(DEV_AT, String(Date.now()));
    return fetch(WORKER + '/account/device', {
      method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + s.access_token },
      body: JSON.stringify({ device: deviceId(), fresh: !known, label: deviceLabel() })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(j) {
      if (!j || !j.ok) return false;
      if (j.active) { ls(DEV_USER, s.user.id); return false; }
      // signed in on 2 newer devices since: sign out here
      ls(SB_TOKEN, null); ls(DEV_USER, null);
      setState('guest');
      bumpedNote();
      return true;
    })['catch'](function() { return false; });
  }
  function bumpedNote() {
    var d = document.createElement('div');
    d.className = 'acc-bump'; d.setAttribute('role', 'alert');
    d.innerHTML = '<p><strong>You were signed out.</strong> Your account is signed in on 2 other devices. Each account works on up to 2 at a time.</p>' +
      '<a class="acc-bump-in" href="' + (window.RTYB_ROOT || '/') + 'login/">Sign in again</a><button type="button" class="acc-bump-x" aria-label="Close">&times;</button>';
    d.querySelector('.acc-bump-x').addEventListener('click', function() { d.remove(); });
    document.body.appendChild(d);
  }

  gateColumns();   // before the page draws, so a guest's Join free box is in from the start instead of pushing the page down (Dec 30)
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
  window.matchMedia('(max-width: 640px)').addEventListener('change', function() { apply(); });
})();


/* Line Moves badge: Market Up / Market Down (Chris, Dec 19; was Line Check, Dec 9): part of assets/access.js (scripts/access.py adds it).
 * Any element with data-lc="slug|gameId|seg|market|pick" gets the badge:
 * Line Check · Agree (the line moved the same way as the bet) or Disagree (the
 * other way), from {slug}/linecheck.json; no real move, no badge (Chris, Dec 9)
 * (scripts/linecheck.py). pick: home | away (spread, moneyline), over | under
 * (total), home-over / away-under... (team total). Hover: one line. Click or
 * tap: the popover (phones: a sheet from the bottom). Pages that draw cards
 * later are covered by a watcher; RTYBLineCheck.scan() runs it by hand. */
(function () {
  if (window.RTYBLineCheck) return;
  var SEG = { '1q': '1st Quarter', '2q': '2nd Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period',
              '1i': '1st Inning', 'f5': 'First 5', 'f3': 'First 3', 'game': 'Game' };
  var LINE_WORD = { nhl: 'Puck Line', mlb: 'Run Line', 'college-baseball': 'Run Line' };
  var VERDICT = { agree: 'Market Up', disagree: 'Market Down', steady: 'Steady' };   // Chris, Dec 19: stock-style, up / down for the bet
  var LABEL = { nba: 'NBA', wnba: 'WNBA', nhl: 'NHL', nfl: 'NFL', mlb: 'MLB', ncaab: 'College Basketball', ncaaf: 'College Football', ncaabase: 'College Baseball' };
  var cache = {}, pop = null, openChip = null;
  // one stock-style trend arrow (Chris, Dec 19): up green (the market moved toward the bet), down red; words only where there's room
  var IC = {
    agree: '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 12l4-4 3 3 6-6.5M10.5 4.5h4v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    disagree: '<svg class="lc-ic lc-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 4l4 4 3-3 6 6.5M10.5 11.5h4v-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
  };
  function chipInner(v) { return (IC[v] || '') + '<span class="lc-v">' + VERDICT[v] + '</span>'; }

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function guest() { try { return window.RTYBAccess && window.RTYBAccess.getState() === 'guest'; } catch (e) { return false; } }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function load(slug) {
    if (!cache[slug]) {
      cache[slug] = fetch(root() + slug + '/linecheck.json', { cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    }
    return cache[slug];
  }
  function num(n) { return n > 0 ? '+' + n : String(n); }
  function price(p) { return typeof p === 'number' ? num(p) : ''; }
  function pts(n) { return n + (n === 1 ? ' point' : ' points'); }
  function market(slug, m) { return m === 'ats' ? (LINE_WORD[slug] || 'Spread') : m === 'ml' ? 'Moneyline' : m === 'total' ? 'Total' : 'Team Total'; }

  // the card's bet in the file: {g, x (the market's move), pick, side}
  function find(doc, id, seg, m, pick) {
    var g = doc && doc.games && doc.games[id], s = g && g.m[seg], x = s && s[m], side = null;
    if (!x) return null;
    if (m === 'tt') {
      var p = String(pick).split('-'); side = p[0]; pick = p[1]; x = x[side];
      if (!x || (pick !== 'over' && pick !== 'under')) return null;
    }
    return { g: g, x: x, pick: pick, side: side, doc: doc, id: id };
  }
  function verdict(m, pick, d) {
    if (!d) return 'steady';
    var want = (m === 'ats' || m === 'ml') ? (pick === 'home' ? 1 : -1) : (pick === 'over' ? 1 : -1);
    return d === want ? 'agree' : 'disagree';
  }
  // the line from the bet's side: [open, now] strings
  function nick(doc, slug, code) { return (doc && doc.names && doc.names[slug]) || code; }
  function lines(m, e) {
    var x = e.x, p = e.pick;
    if (m === 'ats') {
      var sgn = p === 'home' ? 1 : -1;
      var code = p === 'home' ? e.g.h : e.g.a;
      var f = function (r) { return code + ' ' + num(r[0] * sgn) + (p === 'home' && r[1] != null ? ' ' + price(r[1]) : ''); };
      return [f(x.o), f(x.n)];
    }
    if (m === 'ml') { var i = p === 'home' ? 1 : 0, cd = p === 'home' ? e.g.h : e.g.a; return [cd + ' ' + price(x.o[i]), cd + ' ' + price(x.n[i])]; }
    var j = p === 'over' ? 1 : 2, w = p === 'over' ? 'o' : 'u';
    var t = function (r) { return w + r[0] + (r[j] != null ? ' ' + price(r[j]) : ''); };
    return [t(x.o), t(x.n)];
  }
  function moveText(m, e) {
    var x = e.x, g = e.g, team = 'the ' + (x.d > 0 ? nick(e.doc, g.hs, g.h) : nick(e.doc, g.as, g.a));
    if (!x.d) return 'No real move yet';
    if (m === 'ats') return x.kind === 'line' ? pts(x.pts) + ' toward ' + team : x.pct + '% in price toward ' + team;
    if (m === 'ml') return x.pct + '% toward ' + team;
    var who = m === 'tt' ? (e.side === 'home' ? g.h : g.a) + ' ' : '';
    if (x.kind === 'line') return who + (x.d > 0 ? 'Up ' : 'Down ') + pts(x.pts);
    return who + x.pct + '% in price to the ' + (x.d > 0 ? 'Over' : 'Under');
  }
  function oneLine(v, what, mv) {
    if (v === 'steady') return what + ': no real move since it opened.';
    return VERDICT[v] + ': ' + what + ' moved ' + mv.charAt(0).toLowerCase() + mv.slice(1) + ' since the open.';
  }
  function unitsHtml(u) {
    var r = Math.round(u * 100) / 100, t = r > 0.5 ? 'pos' : r < -0.5 ? 'neg' : 'mid';
    return '<span class="lc-u ' + t + '">' + (r > 0 ? '+' : '') + r.toFixed(2) + 'u</span>';
  }

  function chipFor(el, doc) {
    var a = (el.getAttribute('data-lc') || '').split('|');
    if (a.length < 5) return;
    var slug = a[0], id = a[1], seg = a[2], m = a[3], e = find(doc, id, seg, m, a[4]);
    if (!e) return;
    if (!e.x.d) return;   // no real move: no badge (Chris, Dec 9: no Steady)
    var v = verdict(m, e.pick, e.x.d), what = (SEG[seg] || seg) + ' ' + market(slug, m), mv = moveText(m, e);
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'lc-chip lc-' + v;
    b.setAttribute('aria-haspopup', 'dialog');
    b.setAttribute('aria-expanded', 'false');
    b.title = oneLine(v, what, mv);
    b.setAttribute('aria-label', b.title);
    b.innerHTML = chipInner(v);
    b._lc = { slug: slug, seg: seg, m: m, e: e, v: v, what: what, mv: mv };
    el.appendChild(b);
  }

  function scan(scope) {
    var els = (scope || document).querySelectorAll('[data-lc]:not([data-lc-done])');
    var by = {};
    for (var i = 0; i < els.length; i++) {
      els[i].setAttribute('data-lc-done', '');
      var slug = (els[i].getAttribute('data-lc') || '').split('|')[0];
      if (slug) (by[slug] = by[slug] || []).push(els[i]);
    }
    Object.keys(by).forEach(function (slug) {
      load(slug).then(function (doc) {
        if (!doc) return;
        by[slug].forEach(function (el) { chipFor(el, doc); });
      });
    });
  }

  // ---- the popover
  function close() {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (openChip) { openChip.setAttribute('aria-expanded', 'false'); openChip.focus(); openChip = null; }
  }
  function show(chip) {
    var c = chip._lc, x = c.e.x, ln = lines(c.m, c.e);
    if (!pop) {
      pop = document.createElement('div');
      pop.className = 'lc-pop';
      pop.setAttribute('role', 'dialog');
      pop.hidden = true;
      document.body.appendChild(pop);
      pop.addEventListener('click', function (ev) { if (ev.target.closest('[data-lc-x]')) close(); });
    }
    var rec = '';
    if (x.r) {
      rec = '<div class="lc-row lc-rec"><span>Moves like this</span><span class="nw">' + x.r[0] + '-' + x.r[1] +
            (x.r[2] ? '-' + x.r[2] : '') + (guest() ? '' : ' &middot; ' + unitsHtml(x.r[3])) + '</span></div>';
    }
    var lab = LABEL[(c.e.doc && c.e.doc.sport) || ''] || '';
    pop.innerHTML =
      '<div class="lc-head"><span class="lc-chip lc-' + c.v + ' lc-static">' + chipInner(c.v) + '</span>' +
      '<button type="button" class="lc-x" data-lc-x aria-label="Close">&times;</button></div>' +
      '<div class="lc-body">' +
      '<p class="lc-what">' + esc(c.e.g.a + ' @ ' + c.e.g.h) + ' &middot; ' + esc(c.what) + '</p>' +
      '<div class="lc-row"><span>Open</span><span class="nw">' + esc(ln[0]) + '</span></div>' +
      '<div class="lc-row"><span>Now</span><span class="nw">' + esc(ln[1]) + '</span></div>' +
      '<div class="lc-row"><span>Move</span><span class="lc-mv lc-mv-' + c.v + '">' + esc(c.mv) + '</span></div>' +
      rec +
      '<a class="lc-more" href="' + root() + esc(c.slug) + '/line-moves/#g-' + esc(c.e.id) + '">See all ' + esc(lab) + ' line moves &rarr;</a>' +
      '</div>';
    pop.setAttribute('aria-label', VERDICT[c.v] + ', ' + c.what);
    pop.hidden = false;
    if (openChip) openChip.setAttribute('aria-expanded', 'false');
    openChip = chip;
    chip.setAttribute('aria-expanded', 'true');
    var phone = window.matchMedia('(max-width: 720px)').matches;
    pop.classList.toggle('lc-sheet', phone);
    if (phone) { pop.style.left = pop.style.top = ''; }
    else {
      var r = chip.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
      var left = Math.max(8, Math.min(r.left, document.documentElement.clientWidth - w - 8));
      var top = r.bottom + 8 + h > window.innerHeight && r.top - h - 8 > 0 ? r.top - h - 8 : r.bottom + 8;
      pop.style.left = (left + window.scrollX) + 'px';
      pop.style.top = (top + window.scrollY) + 'px';
    }
    var x0 = pop.querySelector('.lc-x');
    if (x0) x0.focus();
  }

  document.addEventListener('click', function (ev) {
    var chip = ev.target.closest && ev.target.closest('.lc-chip:not(.lc-static)');
    if (chip && chip._lc) {
      ev.preventDefault(); ev.stopPropagation();
      if (openChip === chip && pop && !pop.hidden) close(); else show(chip);
      return;
    }
    if (pop && !pop.hidden && !pop.contains(ev.target)) close();
  }, true);
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') close(); });
  window.addEventListener('resize', close);

  var queued = false;
  function soon() {
    if (queued) return;
    queued = true;
    (window.requestAnimationFrame || setTimeout)(function () { queued = false; scan(); });
  }
  function start() {
    scan();
    if (window.MutationObserver) new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
  }
  window.RTYBLineCheck = { scan: scan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

/* Cards | List (Chris, Dec 9): part of assets/access.js (scripts/access.py adds it).
 * On a sport's own Picks, Streaks and Trends pages only (Chris, Dec 9: never Home, the arenas,
 * the index or conference pages), every card grid gets a Cards | List switch at the right of
 * its section's header (Picks: its filters). The choice is
 * one site-wide setting, remembered in this browser (localStorage rtyb-view), Cards
 * by default. List is the same cards drawn as rows by template.html's .lv-list rules,
 * so every lock (assets/access.js), Line Check badge and link works the same in both.
 * A trend row shows its first game and "+2 more"; a click on the row opens the rest.
 * The sport chip shows only where a grid mixes sports (the All pills). List pages 5 at a time
 * (config pager list_first / list_step), Cards 3. Matchup Trends (.mt-grid) too. */
(function () {
  if (window.RTYBListView) return;
  var KEY = 'rtyb-view', html = document.documentElement;
  var IC_CARDS = '<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="1" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="1" width="5" height="5" rx="1" fill="currentColor"/><rect x="1" y="8" width="5" height="5" rx="1" fill="currentColor"/><rect x="8" y="8" width="5" height="5" rx="1" fill="currentColor"/></svg>';
  var IC_LIST = '<svg viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="2" width="12" height="2" rx="1" fill="currentColor"/><rect x="1" y="6" width="12" height="2" rx="1" fill="currentColor"/><rect x="1" y="10" width="12" height="2" rx="1" fill="currentColor"/></svg>';
  function get() { try { return localStorage.getItem(KEY) === 'list' ? 'list' : 'cards'; } catch (e) { return 'cards'; } }
  // only a sport's own Picks, Streaks and Trends pages (Chris, Dec 9): never Home, the arenas,
  // the index pages or the conference pages, which keep their cards
  function allowed() {
    return !!document.querySelector('#sportApp[data-section="trends"], #sportApp[data-section="streaks"], .pk[data-pk-src]');
  }
  function apply(v) {
    html.classList.toggle('lv-list', v === 'list' && allowed());
    document.querySelectorAll('.lv-sw [data-lv]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-lv') === v)); });
  }
  function set(v) {
    try { localStorage.setItem(KEY, v); } catch (e) {}
    apply(v);
    if (window.RTYBAccess && window.RTYBAccess.apply) window.RTYBAccess.apply();   // the pager: 5 at a time in List, 3 in Cards
  }
  function kind(g) {
    if (g.querySelector(':scope > .pk-card')) return 'picks';
    if (g.querySelector(':scope > .tr-card')) return 'trends';
    if (g.querySelector(':scope > .gt-card')) return 'goalies';   // Goalie / Pitcher Trends (Chris, Dec 10)
    if (g.querySelector(':scope > .ixs-card')) return 'streaks';
    if (g.querySelector(':scope > .mt-game')) return 'matchups';
    return '';
  }
  function sw() {
    return '<div class="lv-sw" role="group" aria-label="View">' +
      '<button type="button" class="seg-btn" data-lv="cards" aria-pressed="false">' + IC_CARDS + '<span>Cards</span></button>' +
      '<button type="button" class="seg-btn" data-lv="list" aria-pressed="false">' + IC_LIST + '<span>List</span></button></div>';
  }
  // where the switch goes: the page head on index pages, the Picks filters on a sport's Picks page,
  // else the section's own header (or a bar right above the grid)
  function home(g) {
    var ix = g.closest('.ix');
    if (ix) return { scope: ix, head: ix.querySelector('.ix-head') };
    var pk = g.closest('.pk');
    if (pk) return { scope: pk, head: pk.querySelector('.pk-filters') };
    var sec = g.closest('section') || g.parentNode;
    return { scope: sec, head: sec.querySelector(':scope > .fr-head, :scope > .tph, :scope > h2') };
  }
  function place(g) {
    if (g.closest('.ht-blur')) return;   // the locked rest under a grid: styled, no switch of its own
    var h = home(g);
    if (!h.scope || h.scope.querySelector('.lv-sw')) return;
    // Picks: on the All | Segment row, at its right (Chris, Dec 15: it sat alone on its own row)
    var pkRow = h.head && h.head.querySelector('[data-pkf="mode"]');
    if (pkRow) { h.head.classList.add('lv-head'); pkRow.classList.add('pk-moderow'); pkRow.insertAdjacentHTML('beforeend', sw()); }
    else if (h.head) { h.head.classList.add('lv-head'); h.head.insertAdjacentHTML('beforeend', sw()); }
    else g.insertAdjacentHTML('beforebegin', '<div class="lv-bar">' + sw() + '</div>');
    apply(get());
  }
  function sportOf(c) {
    var s = c.getAttribute('data-sp');
    if (s) return s;
    var l = c.querySelector('[data-lc]');
    return l ? l.getAttribute('data-lc').split('|')[0] : '';
  }
  function scan() {
    if (!allowed()) return;
    document.querySelectorAll('.tr-cards, .sl-cards, .mt-grid').forEach(function (g) {
      var k = kind(g);
      if (!k) return;
      g.setAttribute('data-lv-kind', k);
      place(g);
      var cards = [].slice.call(g.children), seen = {};
      cards.forEach(function (c) { var s = sportOf(c); if (s) seen[s] = 1; });
      var mixed = Object.keys(seen).length > 1;
      g.classList.toggle('lv-mixed', mixed);
      cards.forEach(function (c) {
        if (k === 'picks' && c.getAttribute('data-sp') && !c.querySelector(':scope > .lv-sp'))
          c.insertAdjacentHTML('afterbegin', '<span class="lv-sp">' + c.getAttribute('data-sp') + '</span>');
        if (k !== 'trends') return;
        var rows = c.querySelector('.tr-rows');
        if (!rows) return;
        var n = rows.querySelectorAll(':scope > .tr-row:not([hidden])').length - 1;
        if (n > 0) rows.setAttribute('data-lv-n', '+' + n + ' more'); else rows.removeAttribute('data-lv-n');
      });
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.lv-sw [data-lv]');
    if (b) { set(b.getAttribute('data-lv')); return; }
    if (!html.classList.contains('lv-list')) return;
    var c = e.target.closest && e.target.closest('[data-lv-kind="trends"] > .tr-card');
    if (!c || c.classList.contains('acc-lock') || e.target.closest('a, button, .lc-chip, .lc-pop')) return;
    c.classList.toggle('lv-open');
  });
  var t = null;
  function soon() { if (!t) t = setTimeout(function () { t = null; scan(); }, 60); }
  function start() {
    apply(get());
    if (window.RTYBAccess && window.RTYBAccess.apply && html.classList.contains('lv-list')) window.RTYBAccess.apply();
    scan();
    if (window.MutationObserver) new MutationObserver(soon).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  window.RTYBListView = { scan: scan, set: set, get: get };
})();

/* RTYB 101 (Chris, Dec 10): part of assets/access.js (scripts/access.py adds it).
 * The site's learning mark: a teal "RTYB 101" pill with the logo's stopwatch in a graduation cap,
 * next to the page title, opens a short how-to for the page (a window on a computer, a sheet from
 * the bottom on phones): the title, up to 6 steps, tips, Got it, and a link down to the page's
 * own About block. The words come from assets/rtyb101.json (scripts/rtyb101.py, written in admin):
 * the published copy only, or the draft with ?rtyb101=draft. {sport}, {seg} and {line} fill in
 * per sport. A sport's own pages follow `show`; the all-sports index pages show the pill only when
 * listed in on_index (Chris, Dec 11: Picks yes; Trends, Streaks, Matchups, Odds, Stats no). NEW shows until the visitor has opened that page's RTYB 101 once (localStorage).
 * Styles: template.html .r101-* with the --learn tokens (teal: learning only). */
(function () {
  if (window.RTYB101) return;
  window.RTYB101 = true;
  var ICON = '<svg viewBox="0 0 28 28" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    '<circle cx="14" cy="17" r="8"/><path d="M14 17l3-3"/><path d="M12 7.5h4"/><path d="M6 6.5L14 3l8 3.5L14 10z"/><path d="M22 6.5v3"/></svg>';
  var SPORT = { nba: 'NBA', nhl: 'NHL', nfl: 'NFL', ncaab: 'College Basketball', ncaaf: 'College Football', mlb: 'MLB', wnba: 'WNBA', ncaabase: 'College Baseball' };
  var SEG = { nba: '1st Quarter', wnba: '1st Quarter', nfl: '1st Quarter', ncaaf: '1st Quarter', ncaab: '1st Half', nhl: '1st Period', mlb: 'First 5', ncaabase: 'full game' };
  var LINE = { nhl: 'puck line', mlb: 'run line', ncaabase: 'run line' };
  var SECTION = { hub: 'hub', odds: 'odds', games: 'matchups', trends: 'trends', streaks: 'streaks', due: 'due', stats: 'stats',
                  splits: 'splits', days: 'days', combos: 'combos', teams: 'teams' };

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function sport() { return (document.body && document.body.getAttribute('data-sport')) || ''; }
  var onIndex = false;   // an all-sports index page (/picks/, /trends/...): shows only when listed in on_index (Chris, Dec 11)
  function pageKey() {
    if (document.querySelector('[data-plans-page]')) return '';
    if (document.querySelector('[data-fu-hub]')) return 'futures';
    if (document.querySelector('.lm-page') || /\/line-moves\/(?:index\.html)?$/.test(location.pathname)) return 'linemoves';   // /line-moves/ and each sport's (Chris, Dec 21)
    if (document.querySelector('.pwr-page')) return 'power';   // Power Ratings: the index and each sport's (Chris, Dec 30)
    var lt = document.querySelector('[data-lr-tool]');
    if (lt) return lt.getAttribute('data-lr-tool');   // the betting tools (Chris, Dec 28)
    if (document.querySelector('.pl-page')) return 'parlays';   // every parlay page and the calculators (Chris, Dec 18)   // the /futures/ index only (Chris, Dec 15)
    var path = location.pathname;
    if (document.getElementById('mx-h2h') || document.getElementById('mx-about')) return 'matchup';
    if (document.querySelector('.pk[data-pk-step], .bbs-bar[data-pk-on="picks"]')) return 'picks';   // every Picks page, picks or not (Chris, Dec 21)
    if (/\/teams\/[^\/]+\/$/.test(path)) return 'team';
    if (/\/conferences\//.test(path)) return 'conferences';
    var app = document.getElementById('sportApp');
    if (app) return SECTION[app.getAttribute('data-section')] || '';
    if (document.querySelector('.ix')) {
      var ix = (path.match(/\/(picks|trends|streaks|matchups|odds|stats)\/(?:index\.html)?$/) || [])[1];
      onIndex = !!ix;
      return ix || '';
    }
    return '';
  }
  function fill(s) {
    var sp = sport();
    return String(s || '').replace(/\{sport\}/g, SPORT[sp] || 'every sport').replace(/\{seg\}/g, SEG[sp] || 'first segment')
      .replace(/\{line\}/g, LINE[sp] || 'spread');
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function seenKey(key) { return 'rtyb101-seen-' + key; }
  function seen(key) { try { return localStorage.getItem(seenKey(key)) === '1'; } catch (e) { return false; } }
  function markSeen(key) { try { localStorage.setItem(seenKey(key), '1'); } catch (e) {} }

  function buildDialog(key, P) {
    var dlg = el('dialog', 'r101-dlg');
    dlg.setAttribute('aria-labelledby', 'r101-title');
    var box = el('div', 'r101-box');
    var hd = el('div', 'r101-hd');
    var ic = el('span', 'r101-ic');
    ic.innerHTML = ICON;
    var h = el('h2', 'r101-h');
    h.id = 'r101-title';
    h.appendChild(el('span', 'r101-brand', 'RTYB 101'));
    if (P.title) h.appendChild(el('span', 'r101-of', fill(P.title)));
    var x = el('button', 'r101-x', '×');
    x.type = 'button';
    x.setAttribute('aria-label', 'Close');
    hd.appendChild(ic); hd.appendChild(h); hd.appendChild(x);
    box.appendChild(hd);
    var ol = el('ol', 'r101-steps');
    var sp0 = sport();   // a step can be for some sports only (Chris, Dec 15: no conference tournaments in football)
    (P.steps || []).filter(function (s) { return !s.sports || !s.sports.length || s.sports.indexOf(sp0) !== -1; }).forEach(function (s, i) {
      var li = el('li');
      li.appendChild(el('span', 'r101-n', String(i + 1)));
      var d = el('div');
      if (s.title) d.appendChild(el('div', 'r101-st', fill(s.title)));
      if (s.text) d.appendChild(el('div', 'r101-sx', fill(s.text)));
      li.appendChild(d);
      ol.appendChild(li);
    });
    box.appendChild(ol);
    var sp = sport();
    var tips = (P.tips || []).filter(function (t) { return !t.sports || !t.sports.length || t.sports.indexOf(sp) !== -1; });
    if (tips.length) {
      var tw = el('div', 'r101-tips');
      tw.appendChild(el('div', 'r101-th', 'Tips'));
      var ul = el('ul');
      tips.forEach(function (t) { ul.appendChild(el('li', null, fill(t.text))); });
      tw.appendChild(ul);
      box.appendChild(tw);
    }
    var ft = el('div', 'r101-ft');
    var about = document.querySelector('.seo-about, #mx-about');
    if (about) {
      var a = el('a', 'r101-more', 'Read the full guide ↓');
      a.href = '#';
      a.onclick = function (e) {
        e.preventDefault();
        close();
        if (about.tagName === 'DETAILS') about.open = true;
        about.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
      ft.appendChild(a);
    }
    var ok = el('button', 'r101-ok', 'Got it');
    ok.type = 'button';
    ft.appendChild(ok);
    box.appendChild(ft);
    dlg.appendChild(box);
    function close() { if (dlg.open) dlg.close(); }
    x.onclick = close;
    ok.onclick = close;
    dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });   // a click outside the box
    document.body.appendChild(dlg);
    return dlg;
  }

  function mount(key, P) {
    var h1 = document.querySelector('h1.page-title') || document.querySelector('main h1, h1');
    if (!h1 || document.querySelector('.r101-pill')) return;
    // Under the title and its description (Chris, Dec 10): title, the line under it, then the pill.
    var at = h1, sib = h1.nextElementSibling;
    for (var i = 0; sib && i < 3; i++, sib = sib.nextElementSibling) {
      if (sib.tagName === 'P') { at = sib; break; }
    }
    var row = el('div', 'r101-row');
    at.parentNode.insertBefore(row, at.nextSibling);
    var b = el('button', 'r101-pill');
    b.type = 'button';
    b.setAttribute('aria-haspopup', 'dialog');
    b.setAttribute('aria-label', 'RTYB 101: how to use this page');
    var ic = el('span', 'r101-ic');
    ic.innerHTML = ICON;
    b.appendChild(ic);
    b.appendChild(el('span', 'r101-brand', 'RTYB 101'));
    b.appendChild(el('span', 'r101-sub', 'How this page works'));
    if (P.new && !seen(key)) b.appendChild(el('span', 'r101-new', 'NEW'));
    row.appendChild(b);
    var dlg = null;
    b.onclick = function () {
      dlg = dlg || buildDialog(key, P);
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
      markSeen(key);
      var nw = b.querySelector('.r101-new');
      if (nw) nw.remove();
      if (window.gtag) window.gtag('event', 'rtyb101_open', { page_key: key, sport: sport() });
    };
  }

  function start() {
    var key = pageKey();
    if (!key) return;
    var draft = /[?&]rtyb101=draft\b/.test(location.search);
    fetch(root() + 'assets/rtyb101.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : {}; }).then(function (all) {
      var p = (all || {})[key];
      if (!p) return;
      if (onIndex && (all._on_index || []).indexOf(key) === -1) return;
      var P = draft ? p.draft : p.live;
      if (!P || !P.show || !(P.steps || []).length) return;
      mount(key, P);
    }).catch(function () {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

/* Line Check: Top Moves (Chris, Dec 10): part of assets/access.js (scripts/access.py adds it).
 * Draws into any <section data-top-moves data-tm-sports='[[slug, label], ...]'>: the biggest line moves
 * since the open, one per game (its biggest), games still to start first (a game drops off at its start,
 * the next slides up (Chris, Dec 15: started games never show; none to come: "No line moves available at this time."),
 * Chris Dec 13), the soonest day with a move to come (football: the week's), 5 at most (phones 3, no arrows; Chris Dec 10), ranked
 * by size (spreads and totals: points x2; moneylines and price-only moves: no-vig % / 2), the earlier
 * start on a tie. Pills: the sports (Home, when 2+ have moves), then All + each segment with a move.
 * 5 at a time on a computer, 3 on phones, arrows for the rest. data-tm-link: an "All {sport} moves"
 * link to the Odds page's #top-moves (Home, hubs). No move anywhere: the section stays hidden, and so
 * does the Odds page's chip (a[data-tm-chip]). From {slug}/linecheck.json (scripts/linecheck.py). */
(function () {
  if (window.RTYBTopMoves) return;
  window.RTYBTopMoves = true;
  var SEG = { '1q': '1Q', '2q': '2Q', '1h': '1H', '2h': '2H', '1p': '1P', '1i': '1ST INN', 'f5': 'F5', 'f3': 'F3', 'game': 'GAME' };
  var SEG_NAME = { '1q': '1st Quarter', '1h': '1st Half', '2h': '2nd Half', '1p': '1st Period', '1i': '1st Inning', 'f5': 'First 5', 'f3': 'First 3', 'game': 'Game' };
  var SEG_ORDER = ['1p', '1i', 'f3', 'f5', '1q', '1h', '2q', '2h', 'game'];
  var WEEKLY = { nfl: 1, ncaaf: 1 };
  var NEED_BOOKS = { ncaab: 2, ncaaf: 2, ncaabase: 2 };
  var cache = {};

  function root() { return (window.RTYBAccess && window.RTYBAccess.root) || '/'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function sgn(x) { var r = Math.round(x * 10) / 10; return r === 0 ? 'PK' : (r > 0 ? '+' : '') + r; }
  function price(p) { return typeof p === 'number' ? (p > 0 ? '+' : '') + Math.round(p) : ''; }
  function load(slug) {
    if (!cache[slug]) {
      cache[slug] = fetch(root() + slug + '/linecheck.json', { cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
    }
    return cache[slug];
  }
  function logo(L, slug, code, size) {
    var info = (L.logos || {})[slug] || ['', ''], kind = info[0], st = ' style="width:' + size + 'px;height:' + size + 'px"';
    if (kind === 'svg') {
      var b = root() + 'assets/logos/' + slug + '_';
      return '<span class="tlogo"' + st + '><img class="tl-light" src="' + b + 'light.svg" alt="" loading="lazy"><img class="tl-dark" src="' + b + 'dark.svg" alt="" loading="lazy"></span>';
    }
    if (kind === 'd' || kind === 'l') {
      var p = root() + 'assets/logos/' + L.sport + '/' + slug;
      return kind === 'd'
        ? '<span class="tlogo"' + st + '><img class="tl-light" src="' + p + '.png" alt="" loading="lazy"><img class="tl-dark" src="' + p + '-dark.png" alt="" loading="lazy"></span>'
        : '<span class="tlogo"' + st + '><img src="' + p + '.png" alt="" loading="lazy"></span>';
    }
    var hex = (info[1] || '5B6674').replace('#', '');
    var r = parseInt(hex.slice(0, 2), 16), g = parseInt(hex.slice(2, 4), 16), bl = parseInt(hex.slice(4, 6), 16);
    var fg = (0.299 * r + 0.587 * g + 0.114 * bl) > 150 ? '#111' : '#FFF';
    return '<span class="team-badge" style="width:' + size + 'px;height:' + size + 'px;background:#' + hex + ';color:' + fg + '">' + esc(code) + '</span>';
  }
  function when(st) {
    if (!st) return '';
    var d = new Date(st), opts = { timeZone: 'America/New_York' };
    var day = d.toLocaleDateString('en-US', Object.assign({ weekday: 'short' }, opts));
    var today = new Date().toLocaleDateString('en-US', Object.assign({ weekday: 'short' }, opts));
    var t = d.toLocaleTimeString('en-US', Object.assign({ hour: 'numeric', minute: '2-digit' }, opts));
    return (day === today ? '' : day + ' ') + t + ' ET';
  }

  // every game's biggest move per segment, still to start; {seg: [rows]} plus 'all'
  function moves(L) {
    var now = Date.now(), bySeg = {}, all = [], pastSeg = {}, pastAll = [];
    Object.keys(L.games || {}).forEach(function (id) {
      var g = L.games[id], past = !!(g.st && Date.parse(g.st) <= now);
      if (NEED_BOOKS[L.sport] && g.nb != null && g.nb < NEED_BOOKS[L.sport]) return;
      var bestAll = null;
      Object.keys(g.m || {}).forEach(function (seg) {
        var ms = g.m[seg], best = null;
        ['ats', 'ml', 'total'].forEach(function (m) {
          var x = ms[m];
          if (!x || !x.d) return;
          var size = x.kind === 'line' ? x.pts * 2 : (x.pct || 0) / 2;
          if (!best || size > best.size) best = { id: id, g: g, seg: seg, m: m, x: x, size: size, past: past };
        });
        if (best) {
          var bs = past ? pastSeg : bySeg;
          (bs[seg] = bs[seg] || []).push(best);
          if (!bestAll || best.size > bestAll.size) bestAll = best;
        }
      });
      if (bestAll) (past ? pastAll : all).push(bestAll);
    });
    // games still to start first; fewer than 5: the most recent games that already started fill the row
    // (Chris, Dec 13: keep it filled), the latest day first, biggest move first
    function trim(list, past) {
      if (list.length && !WEEKLY[L.sport]) {   // the soonest day with a move to come
        var first = list.map(function (r) { return r.g.day || ''; }).sort()[0];
        list = list.filter(function (r) { return (r.g.day || '') === first; });
      }
      list.sort(function (a, b) { return b.size - a.size || ((a.g.st || '') < (b.g.st || '') ? -1 : 1); });
      return list.slice(0, 5);   // games still to start only (Chris, Dec 15: a game that's started never shows, no fill-ins)
    }
    var out = { all: trim(all, pastAll) };
    Object.keys(bySeg).concat(Object.keys(pastSeg)).forEach(function (s) { if (!out[s]) out[s] = trim(bySeg[s] || [], pastSeg[s]); });
    return out;
  }

  function card(L, r) {
    var g = r.g, x = r.x, m = r.m, up = x.d > 0, sp = L.sport;
    var word = m === 'ml' ? 'ML' : m === 'total' ? 'O/U' : (sp === 'nhl' ? 'PL' : (sp === 'mlb' || sp === 'ncaabase') ? 'RL' : 'ATS');
    var who, from, to, tone = '', say;
    if (m === 'total') {
      who = '<span class="tm-logos">' + logo(L, g.as, g.a, 22) + logo(L, g.hs, g.h, 22) + '</span><span class="tm-who">' + esc(g.a) + ' / ' + esc(g.h) + '</span>';
      from = x.kind === 'line' ? String(x.o[0]) : x.o[0] + ' ' + price(x.o[up ? 1 : 2]);
      to = x.kind === 'line' ? String(x.n[0]) : x.n[0] + ' ' + price(x.n[up ? 1 : 2]);
      tone = up ? ' tm-over' : ' tm-under';
      say = up ? 'Over' : 'Under';   // the arrow + the word (Chris, Dec 10)
    } else {
      var home = x.d > 0, slug = home ? g.hs : g.as, code = home ? g.h : g.a, opp = home ? g.a : g.h;
      who = '<span class="tm-logos">' + logo(L, slug, code, 24) + '</span><span class="tm-who">' + esc(code) + '</span><span class="tm-opp">' + (home ? 'vs ' : '@ ') + esc(opp) + '</span>';
      if (m === 'ml') { from = price(x.o[home ? 1 : 0]); to = price(x.n[home ? 1 : 0]); }
      else {
        var s = home ? 1 : -1;
        from = sgn(s * x.o[0]); to = sgn(s * x.n[0]);
        if (x.kind !== 'line') { from += ' ' + price(x.o[1]); to += ' ' + price(x.n[1]); }
      }
      say = nm(L, slug, code);   // +1.5 -> -3 Midshipmen: the nickname of the side it moved to (Chris, Dec 10)
    }
    var arrow = m === 'total' ? '<svg class="tm-ar' + tone + '" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">' +
      (up ? '<path d="M12 19V5M6 11l6-6 6 6"/>' : '<path d="M12 5v14M6 13l6 6 6-6"/>') + '</svg>' : '';
    var tip = m === 'total' ? 'Moved to the ' + say + ' since the open' : 'Moved toward ' + nm(L, slug, code) + ' since the open';
    return '<div class="st-card tm-card" role="group" aria-label="' + esc(tip) + '" title="' + esc(tip) + '">' +
      '<span class="tm-top"><span class="bn-label">' + (SEG[r.seg] || esc(r.seg.toUpperCase())) + ' ' + word + '</span><span class="tm-when">' + esc(r.past ? 'Started' : when(g.st)) + '</span></span>' +
      '<span class="tm-team">' + who + '</span>' +
      '<span class="tm-mv"><span class="tm-from">' + esc(from) + '</span><span class="tm-to">&rarr; ' + esc(to) + '</span>' + arrow + (say ? '<span class="tm-say' + tone + '">' + esc(say) + '</span>' : '') + '</span></div>';
  }

  // every team's nickname, college too (linecheck.json names; Chris, Dec 10: the code sits by the logo on top)
  function nm(L, slug, code) { return (L.names && L.names[slug]) || code; }

  function pills(name, items, cur, attr) {
    return '<div class="fr-pills tm-pills" role="group" aria-label="' + esc(name) + '">' + items.map(function (it) {
      return '<button type="button" class="seg-btn" ' + attr + '="' + esc(it[0]) + '" aria-pressed="' + (it[0] === cur) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }

  function mount(sec) {
    if (sec.getAttribute('data-tm-done')) return;
    sec.setAttribute('data-tm-done', '1');
    var sports = [];
    try { sports = JSON.parse(sec.getAttribute('data-tm-sports') || '[]'); } catch (e) {}
    var link = sec.hasAttribute('data-tm-link'), body = sec.querySelector('.tm-body');
    if (!sports.length || !body) return;
    Promise.all(sports.map(function (s) { return load(s[0]); })).then(function (docs) {
      var have = [];
      docs.forEach(function (L, i) {
        if (!L) return;
        var mv = moves(L);
        if (mv.all.length) have.push({ slug: sports[i][0], label: sports[i][1], L: L, mv: mv });
      });
      if (!have.length) {   // no moves for games to come (Chris, Dec 15): say so, no pills
        body.innerHTML = '<p class="tm-note tm-none">No line moves available at this time.</p>';
        sec.hidden = false;
        return;
      }
      var chip = document.querySelector('a[data-tm-chip]');
      if (chip) chip.hidden = false;
      var S = have[0], seg = 'all';
      function per() { return window.matchMedia('(min-width: 900px)').matches ? 5 : 3; }
      function draw() {
        var segs = SEG_ORDER.filter(function (k) { return (S.mv[k] || []).length; });
        if (seg !== 'all' && segs.indexOf(seg) === -1) seg = 'all';
        var list = (S.mv[seg] || []).slice(0, per());
        var head = (have.length > 1 ? pills('Sport', have.map(function (h) { return [h.slug, h.label]; }), S.slug, 'data-tm-sport') : '') +
          (segs.length > 1 ? pills('Segment', [['all', 'All']].concat(segs.map(function (k) { return [k, SEG_NAME[k] || k]; })), seg, 'data-tm-seg') : '');
        var more = link ? '<div class="fr-links"><a class="fr-more" href="' + root() + S.slug + '/line-moves/">All ' + esc(S.label) + ' line moves &rarr;</a></div>' : '';
        body.innerHTML = '<div class="tm-bar">' + head + '</div>' +
          '<div class="tm-cards">' + list.map(function (r) { return card(S.L, r); }).join('') + '</div>' +
          '<p class="tm-note">The biggest line moves since the open, one per game, for games still to come.</p>' + more;
      }
      body.onclick = function (e) {
        var t = e.target.closest('[data-tm-seg],[data-tm-sport]');
        if (!t || t.disabled) return;
        if (t.hasAttribute('data-tm-seg')) seg = t.getAttribute('data-tm-seg');
        else { S = have.filter(function (h) { return h.slug === t.getAttribute('data-tm-sport'); })[0] || S; seg = 'all'; }
        draw();
      };
      draw();
      sec.hidden = false;
      window.matchMedia('(min-width: 900px)').addEventListener('change', draw);
    });
  }
  function scan() { document.querySelectorAll('section[data-top-moves]').forEach(mount); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
})();

/*
 * Add RTYB to your home screen (Chris, Dec 11; part of assets/access.js, styles template.html .hs-*).
 *
 * Phones only, never inside the home-screen app itself. Counts visits (one per browser session, localStorage
 * rtyb-hs-visits); from the 3rd visit on, a small card sits above the bottom bar until the visitor adds the
 * app or closes the card (rtyb-hs-done, never again). Never on the same page view as the RTYB 101 first-visit
 * card. Android / Chrome: "Add to home screen" opens the browser's own install prompt (beforeinstallprompt);
 * no prompt (other browsers): the menu steps. iPhone / iPad: the two taps, Share then Add to Home Screen.
 * The app itself: site.webmanifest (display standalone, shortcuts to Picks, Odds and Trends).
 */
(function () {
  'use strict';
  var K_VISITS = 'rtyb-hs-visits', K_DONE = 'rtyb-hs-done', K_SESSION = 'rtyb-hs-s', AFTER = 3;
  var deferred = null;
  var LEAD = 'One tap to tonight&rsquo;s odds, picks and trends, full screen like an app.';
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function standalone() {
    return (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || window.navigator.standalone === true;
  }
  function phone() {
    return window.matchMedia && matchMedia('(max-width: 720px)').matches && ('ontouchstart' in window || navigator.maxTouchPoints > 0);
  }
  function ios() { return /iPhone|iPad|iPod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); }
  function done() { store(K_DONE, '1'); var c = document.getElementById('hsCard'); if (c) c.remove(); }

  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();          // the card offers it instead of the browser's banner
    deferred = e;
    var b = document.getElementById('hsAdd'), h = document.getElementById('hsHow');
    if (b) b.hidden = false;
    if (h) h.innerHTML = LEAD;
  });
  window.addEventListener('appinstalled', done);

  // one visit per browser session
  try {
    if (!sessionStorage.getItem(K_SESSION)) {
      sessionStorage.setItem(K_SESSION, '1');
      store(K_VISITS, String((parseInt(store(K_VISITS), 10) || 0) + 1));
    }
  } catch (e) {}

  function card() {
    if (standalone()) { store(K_DONE, '1'); return; }
    if (!phone() || store(K_DONE) || (parseInt(store(K_VISITS), 10) || 0) < AFTER) return;
    var intro = document.getElementById('r101Intro');
    if (intro && !intro.hidden) return;                 // the RTYB 101 card has this page view
    if (document.getElementById('hsCard') || /\/ops-|\/login\//.test(location.pathname)) return;
    var root = (document.querySelector('link[rel="manifest"]') || {}).href || '';
    var icon = root.replace(/site\.webmanifest.*$/, '') + 'assets/icons/apple-touch-icon.png';
    var how = ios()
      ? 'Tap <b>Share</b> <span class="hs-share" aria-hidden="true"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M8 7l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg></span>, then <b>Add to Home Screen</b>.'
      : 'Open your browser menu <b>&#8942;</b>, then <b>Add to Home screen</b> or <b>Install app</b>.';
    var el = document.createElement('div');
    el.className = 'hs-card';
    el.id = 'hsCard';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', 'Add Run To Your Bets to your home screen');
    el.innerHTML = '<img class="hs-icon" src="' + icon + '" alt="" width="44" height="44">' +
      '<div class="hs-body"><p class="hs-title">Add RTYB to your home screen</p>' +
      '<p class="hs-how" id="hsHow">' + LEAD + (deferred && !ios() ? '' : ' ' + how) + '</p>' +
      '<button type="button" class="btn-gold hs-add" id="hsAdd"' + (deferred ? '' : ' hidden') + '>Add to home screen</button></div>' +
      '<button type="button" class="hs-x" id="hsX" aria-label="Close">&times;</button>';
    document.body.appendChild(el);
    document.getElementById('hsX').addEventListener('click', done);
    document.getElementById('hsAdd').addEventListener('click', function () {
      if (!deferred) return;
      deferred.prompt();
      deferred.userChoice.then(function (c) { if (c && c.outcome === 'accepted') done(); }).catch(function () {});
      deferred = null;
    });
  }
  // a moment after load, so it never jumps in while the page draws
  if (document.readyState === 'complete') setTimeout(card, 3000);
  else window.addEventListener('load', function () { setTimeout(card, 3000); });
})();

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
        } else { t = 'Want to see your books?'; x = 'Pick the sportsbooks you use, and futures put your books first, with the best price among them outlined. On a phone, swipe the table to see every book.'; btn = 'Pick your books'; }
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

/* The Running Tab for members (Chris, Dec 15): part of assets/access.js (scripts/access.py adds it).
 * Site accounts and the newsletter (Beehiiv) were separate lists. Now:
 *  - Sign up free: a "Send me the Running Tab" box (ticked) on the register page; the choice is saved
 *    on the account as Supabase user metadata `rtyb_news`: 'want' | 'on' | 'no'.
 *  - 'want': the Worker's /news/join adds the member's email to Beehiiv (the member's own sign-in,
 *    the Worker's BEEHIIV_API_KEY); then 'on'. Until the key is set the Worker answers 503 and the
 *    choice stays 'want', so nobody is lost: they join on a later visit.
 *  - No choice yet (members from before, Google sign-ups): a one-time "Get the Running Tab?" card on
 *    the home page (never while the setup card shows): Yes -> 'want' (then joined), No thanks -> 'no'.
 *  Nobody is added without saying yes. Styles: the setup card's .pf-card (template.html). */
(function () {
  if (window.RTYBNews) return;
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token', WORKER = 'https://rtyb-admin.cdavid1919.workers.dev';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function ss(k, v) { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) {} return null; }
  function sess() { try { var s = JSON.parse(ls(SB_TOKEN) || 'null'); return s && s.user && s.access_token && s.expires_at * 1000 > Date.now() + 60000 ? s : null; } catch (e) { return null; } }
  function state() { var s = sess(); return s ? ((s.user.user_metadata || {}).rtyb_news || '') : null; }
  function setState(v) {
    var s = sess();
    if (!s) return Promise.resolve(false);
    return fetch(SB_URL + '/auth/v1/user', {
      method: 'PUT', headers: { apikey: SB_KEY, Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ data: { rtyb_news: v } })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(u) {
      if (!u || !u.id) return false;
      var cur = sess(); if (cur) { cur.user = u; ls(SB_TOKEN, JSON.stringify(cur)); }
      return true;
    })['catch'](function() { return false; });
  }
  // 'want' -> Beehiiv, once per visit
  function join(from) {
    var s = sess();
    if (!s || ss('rtyb-news-try')) return Promise.resolve(false);
    ss('rtyb-news-try', '1');
    return fetch(WORKER + '/news/join', {
      method: 'POST', headers: { Authorization: 'Bearer ' + s.access_token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ from: from || 'signup', page: location.pathname })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(d) {
      if (d && d.ok) {
        try { if (window.rtybTrack) window.rtybTrack('newsletter_signup', { method: 'account_' + (from || 'signup'), page: location.pathname }); } catch (x) {}
        return setState('on');
      }
      return false;
    })['catch'](function() { return false; });
  }
  function isHome() {
    return /\/(index\.html)?$/.test(location.pathname) && !document.querySelector('[data-plans-page], #sportApp') && !!document.querySelector('.fv-home, #r101Intro, .hero');
  }
  function card() {
    if (!isHome() || document.getElementById('pfCard') || document.getElementById('nwCard')) return;
    var c = document.createElement('div');
    c.className = 'pf-card'; c.id = 'nwCard';
    c.innerHTML = '<p><b>Get the Running Tab?</b> The free Run To Your Bets newsletter, in your inbox. Unsubscribe anytime.</p>' +
      '<button type="button" class="pf-card-go" data-nw="yes">Yes, send it</button><button type="button" class="pf-card-x" data-nw="no" aria-label="No thanks">&times;</button>';
    var at = document.getElementById('r101Intro') || (document.querySelector('h1') || {}).parentNode;
    if (!at || !at.parentNode) return;
    at.parentNode.insertBefore(c, at.nextSibling);
    c.addEventListener('click', function(e) {
      var b = e.target.closest('[data-nw]'); if (!b) return;
      if (b.getAttribute('data-nw') === 'no') { setState('no'); c.remove(); return; }
      c.innerHTML = '<p><b>You&rsquo;re on the list.</b> Watch your inbox for the Running Tab.</p>';
      setState('want').then(function() { ss('rtyb-news-try', ''); join('card'); });
      setTimeout(function() { c.remove(); }, 6000);
    });
  }
  function run() {
    var st = state();
    if (st === null) return;               // a guest: nothing
    if (st === 'want') { join('signup'); return; }
    if (st === '') setTimeout(card, 400);  // after the setup card has had its turn
  }
  window.RTYBNews = { join: join, state: state, set: setState };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();

/* Best Bets analytics (Chris, Dec 13; scripts/best_bets.py): best_bets_view, best_bets_click, best_bets_card.
 * Bet it or fade it was taken down (Chris, Dec 13 evening: not what he had in mind). Part of assets/access.js. */
(function() {
  'use strict';
  if (!document.querySelector || !window.fetch) return;
  function track(name, extra) { if (window.gtag) window.gtag('event', name, extra || {}); }

  function start() {
    // what readers click on Best Bets articles (Google Analytics)
    document.addEventListener('click', function(e) {
      var a = e.target.closest && e.target.closest('a');
      if (!a) return;
      var bb = a.closest('[data-bb]'), card = a.closest('.bb-card, .bb-feat');
      if (bb) track('best_bets_click', { article: bb.getAttribute('data-bb'), link: (a.textContent || '').trim().slice(0, 60), href: a.getAttribute('href') });
      else if (card) track('best_bets_card', { href: a.getAttribute('href'), sport: card.getAttribute('data-sp') || '' });
      else if (a.hasAttribute('data-bf-art')) track('best_bets_from', { page: location.pathname });
    }, true);
    var self = document.querySelector('[data-bb]');
    if (self) track('best_bets_view', { article: self.getAttribute('data-bb') });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

/* Top 5, then Premium (Chris, Dec 14): the ranked boards (Teams index, Conference Leaders, Day of Week
 * Teams, Combos Teams, the league Splits board) show Guest and Free the first 5 rows of whatever sort or
 * filter is on, then a gold Premium bar and a few blurred rows; the rest stay off the page. Premium and
 * Comp see everything. The team pages keep every number open.
 *
 * Mark a list's row holder (a <tbody> or a <ul>) with data-pm-top="5" and data-pm-what="Every team, every day, sorted your way." (the bar's whole line). This script watches for them, and again after every sort, filter
 * or redraw (a MutationObserver), so the page code never has to count rows itself.
 * A display lock: the numbers come from the free data.json, like the team pages.
 */
(function() {
  'use strict';
  var BLURRED = 6;   // blurred rows under the bar; the rest hidden
  var busy = false, OBS = null;

  function state() {
    var A = window.RTYBAccess;
    if (A && A.getState) return A.getState();
    var h = document.documentElement.classList;
    return h.contains('rtyb-premium') ? 'premium' : h.contains('rtyb-signed-in') ? 'free' : 'guest';
  }
  function root() {
    var s = document.querySelector('script[src*="assets/access.js"]');
    try { return new URL(s.src, location.href).pathname.replace(/assets\/access\.js$/, ''); } catch (e) { return '/'; }
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function(c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function bar(box, st) {
    var guest = st === 'guest', what = box.getAttribute('data-pm-what') || 'Every row, sorted your way.';
    var href = root() + (guest ? 'register/' : 'pricing/') + '?next=' + encodeURIComponent(location.pathname);
    var html = '<div class="pm-bar"><span class="pm-bar-tag">Premium</span>' +
      '<span class="pm-bar-txt">' + esc(what) + '</span>'   // the whole line (Chris, Dec 14: option 7, "Every team, every segment, sorted your way.") +
      '<a class="pm-bar-go" href="' + href + '">' + (guest ? 'Join free' : 'Go Premium') + ' &rarr;</a></div>';
    if (box.tagName === 'TBODY') {
      var t = box.closest('table'), n = 0;
      var hr = t && t.tHead && t.tHead.rows[0];
      if (hr) [].forEach.call(hr.cells, function(c) { n += c.colSpan || 1; });
      var tr = document.createElement('tr');
      tr.className = 'pm-bar-row';
      tr.innerHTML = '<td colspan="' + (n || 20) + '">' + html + '</td>';
      return tr;
    }
    var li = document.createElement(box.tagName === 'UL' || box.tagName === 'OL' ? 'li' : 'div');
    li.className = 'pm-bar-row';
    li.innerHTML = html;
    return li;
  }

  function gate(box) {
    var st = state(), top = +box.getAttribute('data-pm-top') || 5;
    var old = box.querySelectorAll(':scope > .pm-bar-row');
    for (var i = 0; i < old.length; i++) old[i].remove();
    var kids = [].filter.call(box.children, function(x) { return !x.hidden || x.classList.contains('pm-cut'); });
    if (st === 'premium') {
      kids.forEach(function(x) { x.classList.remove('pm-lockrow'); if (x.classList.contains('pm-cut')) { x.classList.remove('pm-cut'); x.hidden = false; } x.removeAttribute('aria-hidden'); });
      return;
    }
    kids.forEach(function(x, i) {
      var lock = i >= top, cut = i >= top + BLURRED;
      x.classList.toggle('pm-lockrow', lock && !cut);
      if (lock) x.setAttribute('aria-hidden', 'true'); else x.removeAttribute('aria-hidden');
      if (cut) { x.classList.add('pm-cut'); x.hidden = true; }
      else if (x.classList.contains('pm-cut')) { x.classList.remove('pm-cut'); x.hidden = false; }
    });
    if (kids.length > top) box.insertBefore(bar(box, st), kids[top]);
  }

  function run() {
    if (busy) return;
    busy = true;
    try { [].forEach.call(document.querySelectorAll('[data-pm-top]'), gate); }
    finally { if (OBS) OBS.takeRecords(); busy = false; }   // our own changes never queue another pass
  }
  var queued = false;
  function soon() { if (queued || busy) return; queued = true; setTimeout(function() { queued = false; run(); }, 0); }   // not requestAnimationFrame: it never fires in a background tab

  function start() {
    run();
    if (window.MutationObserver) {
      OBS = new MutationObserver(function(ms) {
        if (busy) return;
        for (var i = 0; i < ms.length; i++) {
          var t = ms[i].target;
          if (t.nodeType === 1 && (t.hasAttribute('data-pm-top') || t.querySelector && t.querySelector('[data-pm-top]') || t.closest && t.closest('[data-pm-top]'))) { soon(); return; }
        }
      });
      OBS.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden'] });
      new MutationObserver(soon).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    }
    document.addEventListener('rtyb-access', soon);
    // Google Analytics (Chris, Dec 14): which board's Premium bar gets the click (content/analytics.html rtybTrack)
    document.addEventListener('click', function(e) {
      var a = e.target.closest && e.target.closest('.pm-bar-go');
      if (!a || !window.rtybTrack) return;
      var box = a.closest('[data-pm-top]');
      window.rtybTrack('premium_bar_click', { page: location.pathname, board: (box && box.getAttribute('data-pm-what')) || 'Day of Week segments', state: state() });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();

/* Google One Tap (Chris, Dec 18): part of assets/access.js (scripts/access.py adds it).
 * A guest signed in to Google in their browser gets Google's own "Continue as ..." box, one tap to
 * a free Run To Your Bets account (or back into theirs). Shown only to guests, never on Register /
 * Log in / Pricing / Account (they have the Google button), never in admin; only on a page with a
 * lock on it (a locked card, the Top 5 bar, a Premium panel) or from a guest's 3rd page view.
 * Google rations the prompt itself (closing it hides it for hours, then days).
 * The token goes to Supabase (grant_type=id_token, with a nonce), the session is saved where
 * supabase-js and access_client look for it, then the page reloads signed in.
 * Needs config/access.json google_one_tap.client_id (the Google OAuth client Supabase's Google
 * provider uses) with https://runtoyourbets.com in its Authorized JavaScript origins. No id: off. */
(function () {
  if (window.RTYBOneTap) return;
  window.RTYBOneTap = true;
  var SB_URL = 'https://hctywjnsetqknxnysfpk.supabase.co', SB_KEY = 'sb_publishable_DjQxzM3l5Niikxe6EUY9tA_5I1DvsAs';
  var SB_TOKEN = 'sb-hctywjnsetqknxnysfpk-auth-token';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function signedIn() { try { var s = JSON.parse(ls(SB_TOKEN) || 'null'); return !!(s && s.user); } catch (e) { return false; } }
  function track(n, p) { try { if (window.rtybTrack) window.rtybTrack(n, p); } catch (e) {} }
  function rand() {
    var a = new Uint8Array(24); crypto.getRandomValues(a);
    return Array.prototype.map.call(a, function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  }
  function sha256(s) {
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)).then(function(buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    });
  }
  function eligible() {
    var A = window.RTYBAccess, cfg = A && A.onetap;
    if (!cfg || !cfg.client_id || !window.fetch || !window.crypto || !crypto.subtle) return null;
    if (signedIn() || (A.getState && A.getState() !== 'guest')) return null;
    if (document.querySelector('[data-plans-page]') || /\/ops-[a-z0-9]+\//.test(location.pathname)) return null;
    if (/[?&]rtyb_dev=/.test(location.search)) return null;
    return cfg;
  }
  // page views as a guest (one per browser tab session)
  var views = 0;
  try {
    if (!sessionStorage.getItem('rtyb-ot-seen')) {
      sessionStorage.setItem('rtyb-ot-seen', '1');
      ls('rtyb-ot-views', String((+ls('rtyb-ot-views') || 0) + 1));
    }
    views = +ls('rtyb-ot-views') || 0;
  } catch (e) {}
  function locked() { return !!document.querySelector('.acc-lock, .pm-bar, .acc-cnt, .acc-panel, [data-pv]'); }

  var started = false;
  function start(cfg) {
    if (started) return;
    started = true;
    var raw = rand();
    sha256(raw).then(function(hashed) {
      var sc = document.createElement('script');
      sc.src = 'https://accounts.google.com/gsi/client';
      sc.async = true;
      sc.onload = function() {
        if (!window.google || !google.accounts || !google.accounts.id) return;
        google.accounts.id.initialize({
          client_id: cfg.client_id,
          nonce: hashed,                    // Google signs the hash; Supabase checks it against the raw nonce
          auto_select: false,
          cancel_on_tap_outside: true,
          context: 'signup',
          itp_support: true,
          use_fedcm_for_prompt: true,
          callback: function(res) { finish(res && res.credential, raw); }
        });
        google.accounts.id.prompt();
        track('one_tap_shown', { page: location.pathname });
      };
      document.head.appendChild(sc);
    })['catch'](function() {});
  }
  function finish(idToken, raw) {
    if (!idToken) return;
    fetch(SB_URL + '/auth/v1/token?grant_type=id_token', {
      method: 'POST', headers: { apikey: SB_KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider: 'google', id_token: idToken, nonce: raw })
    }).then(function(r) { return r.ok ? r.json() : null; }).then(function(s) {
      if (!s || !s.access_token || !s.user) { track('one_tap_error', {}); return; }
      if (!s.expires_at && s.expires_in) s.expires_at = Math.floor(Date.now() / 1000) + s.expires_in;
      ls(SB_TOKEN, JSON.stringify(s));
      var fresh = s.user.created_at && Date.now() - new Date(s.user.created_at).getTime() < 9e5;
      if (fresh) { ls('rtyb-su-' + s.user.id, '1'); track('sign_up', { method: 'google_one_tap' }); }
      else track('login', { method: 'google_one_tap' });
      setTimeout(function() { location.reload(); }, 300);   // every script picks up the account (plan, setup, Running Tab card)
    })['catch'](function() { track('one_tap_error', {}); });
  }
  function check() {
    var cfg = eligible();
    if (!cfg) return;
    if (views >= 3 || locked()) start(cfg);
  }
  function go() {
    setTimeout(check, 4000);    // the locks are drawn after load
    setTimeout(check, 12000);   // a lock that shows up later (scrolling, More)
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
