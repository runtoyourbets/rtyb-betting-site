# RTYB - Run to Your Bets

Static site on GitHub Pages, built by `scripts/build_site.py` and rebuilt by the
refresh job (`.github/workflows/refresh.yml`) every 10 minutes. Tests:
`python3 -m unittest discover -s tests`. Off-season sports' pages rebuild once a day
(Chris, Dec 8; build_site.pages_due, data_feed/offseason_build.json; a push, FULL_BUILD=1,
and local builds rebuild everything). New computer, accounts, secrets,
how to push safely and what's still open: HANDOFF.md (read it first).

## Sport families

- Every page change applies to every sport through the shared config
  (`scripts/sports.py`: `FAMILY`, `FAMILY_MARKETS`, `calendar`) and the shared
  templates, in the same session. Never build a feature for one sport only.
- Period family: NHL, MLB. Spread family: NBA, WNBA, NCAAB, NFL, NCAAF,
  College Baseball (Dec 7: game markets only, `sports.GAME_ONLY`: its one
  segment is the full game, Moneyline · Run Line · Total, graded on the final;
  the run line is whatever the books post, -1.5, -2.5, -3.5...; no NRFI,
  YRFI or First 5 anywhere; baseball's words stay: Run Line,
  runs, `sports.BASEBALL_WORDS`; Combos (Chris, Dec 10): the game's Pairings only, a Moneyline | Run Line
  pill, no Sides / Totals chain). Tracked like MLB (Chris, Dec 7): Moneyline ·
  Total · Run Line in that order everywhere (FAMILY_MARKETS['ncaabase'], cards,
  pills, Awards, Due Factor ML · O/U · RL); no team totals (the Odds API has none
  for college baseball).
  Regular Season / Postseason (Chris, Dec 7): All Games · Regular Season ·
  Postseason pills after the season pills on every page with the season bar
  (sport.js spMount / phaseGames: Teams index, Stats), the team pages' Season
  Markets rows and Game Log pills (team_render.js). ESPN's super regionals and
  College World Series (season types 4, 5 and the finals' 6) are postseason (fetch_sport_games).
  Seasons shown (Chris, Dec 8): 2026 on (sport_build.FIRST_SEASON; 2025's data stays
  in data_seed, hidden). The innings aren't fetched (fetch_sport_games.need_ls: the
  full game only). The conference tournaments are postseason (ESPN files them as
  regular season), and Postseason gets round pills: All · Conf Tournaments ·
  Regionals · Super Regionals · CWS (sports.POST_ROUNDS / post_round from the note,
  data.json postRounds, sport.js spRounds). Conference pages: the Power 4
  (conferences.LAUNCH['ncaabase']), their tournament from this season's data once
  the season is over (past_seasons done=True); Leaders and tallies in baseball's
  words and order (lead_cols: Moneyline · Over/Under · Run Line).
  Every Division I team (Chris, Dec 8; scripts/ncaabase_teams.py, 309 teams, the
  baseball conference from the tournament played in): the Power 4 are the default
  everywhere a conference filter exists (sport.js p4Default: Teams index, Matchups,
  Odds, Streaks; Power 4 · Other conferences in the dropdown) with a footnote
  (p4Note); All conferences shows every team.
- Stats nav (Chris, Dec 25; build_site.stats_links): every sport's Stats pages, the Teams index and (college) the
  Conferences index share one list: Overview, Teams, Conferences, Splits, Day of Week, Combos. Desktop (1024px+): a third
  nav bar of text tabs under the sport row (with_stats_bar, .hr3), gold for the page you're on; purple is the filters'.
  Phones: short name-only pills, three a row, gold for the current page; tablets: tab cards, two a row (stats_tabs_html,
  .stc-pages). Desktop filters sit in one bar per section; the season is a dropdown in it everywhere (sport.js spInline). /stats/: Season Results, Team Leaders (stats_index.leaders: the free
  table's top 3, at least half the busiest team's games), Best Split (desktop only).
- Odds fallback (Chris, Dec 7): a game still to play with no line in its
  first segment shows its full-game odds under a GAME chip (Odds, Slate,
  Matchups cards); no line at all: "-" in every cell (Chris, Dec 7). A
  slate where no game has a first-segment line opens on the Game pill; a
  mixed slate outlines the Game pill in gold.
- The Slate (Chris, Dec 9; front.complete_markets; phones show 2 games, Chris Dec 15: SLATE_PHONE): a game shows only when every cell of its odds
  row is filled: the first segment's row, else the full game's (GAME); neither complete, the game stays
  off, and the pills, counts and "7 Games" count only complete games. A sport with none doesn't show on
  Home; 1 or 2 complete games show 1 or 2 cards.
- Matchups Results box (Chris, Dec 9; sport.js resultRows): follows the pill, and every segment
  shows every market it has: Home (ML), Favorites (ML), Favorites (ATS / Puck Line / Run Line),
  Over/Under, Team Total (Over: both teams, each at its own price); NHL's 1st Period O/U 1.5,
  BTTS Yes, 3-way ML (home team), Tie (3-way); MLB's 1st Inning & First 5 YRFI and the F5 rows.
  A market with no graded game that day has no row (no team totals saved: College Basketball,
  College Baseball, any 2nd Half).
- Odds on matchup (H2H) pages and team pages' Next Game (Chris, Dec 11): the Matchups page's card cells (best line
  and price, no sportsbook logos, no "best price" note), segment pills, both teams (matchup_render oddsPane; team_render
  nextOdds). Team pages' Last Game cells: the number on top, the team code under it (it ran past the cell on phones).
- Team pages (Chris, Dec 7): Game Log has Results | Upcoming (the team's
  games still to play: its side at the best price once posted, the GAME
  fallback, "-" cells; a muted line for a rematch, a conference game, a
  back-to-back). The season pills sit under each section's header (Season
  Markets, Game Log, Situational Results, Lines & Results), each section
  switching on its own (build_site.season_sections, assets/matchup.js).
- Line Check (Chris, Dec 9): a badge on every Trends, Streaks and Picks bet, every sport: Line Check ·
  Agree (the line moved the same way as the bet) / Disagree (the other way); no real move, no badge
  (Chris, Dec 9: no Steady).
  A move: half a point or more on a spread or total, or 2%+ in no-vig price on the same number;
  moneyline 2%+ in no-vig win chance; a Puck Line / Run Line 1.5 flip is no move. Every build writes
  {slug}/linecheck.json (scripts/linecheck.py: open, now, move per game, segment and market); cards
  tag their bet with data-lc="slug|id|seg|market|pick" (front.lc_attr / lc_streak, sport.js lcAttr /
  lcStreak; a pick's badge sits in its unlocked body only); scripts/linecheck_client.js (part of
  assets/access.js) draws the chip (icons, Chris Dec 9: up and down arrows, then a circle check for Agree or a circle X
  for Disagree, the word beside them on cards; tight rows and phones: the icons only), the hover line and the popover
  (phones: a sheet): open, now, the move, "Moves like this" from data_feed/linecheck_records.json
  (30+ bets, units hidden for guests). Glossary: Line Check (term:line-check). Next: Picks unit sizes,
  Matchups / Odds arrows, then Edge Plays after the 3-season backtest.
- Goalie Trends / Pitcher Trends (Chris, Dec 10; sport.js gtSection, template.html .gt-*): NHL and MLB Trends pages
  only, after Team Trends and before League Trends. Each starter on the slate: his best trend (goalies 5+ starts,
  pitchers 3+; 70%+ and 12+ points over the league's rate in that market, GT_RATE / GT_EDGE) and his longest streak
  (3+ straight starts), one card each, the segment pills on top; markets: the team's moneyline, the total, BTTS /
  NRFI and goals / runs allowed. The team logo and code (Chris, Dec 10: logos, not the stick or baseball), a Cards | List switch (listview kind goalies),
  instead of the logo. Today: confirmed starters only (NHL: the league's game sheet; MLB: the probables); a past
  day: who started, each line marked Hit / Miss / Push (the Team Trends chip: green, red, gold; Chris Dec 13). Backtest (Dec 10,
  3,620 NHL starts): no goalie trend beats the price on its own, so no home page or stand-alone Picks from it;
  Game Over after a goalie Over run (+3.6%) is the one candidate extra for a stacked pick. Matchups cards' goalie
  box: Likely / Projected (Daily Faceoff) or "Last start" until confirmed. Next: the MLB pitcher backtest.
  Goalies tab in admin (Chris, Dec 11): the league's box score lists starters only at puck drop, hours after
  RotoWire / Daily Faceoff confirm them, so Chris picks each team's starter from a dropdown (data_feed/goalie_slate.json:
  tonight's and tomorrow's games, the roster goalies from fetch_starters.nhl_rosters, once a day, plus this season's
  starters); worker /goalies/save writes data_admin/goalies.json; nhl_sport.expected_goalies shows a pick as
  "confirmed" until the league's own replaces it (tests/test_goalie_picks.py).
  Daily Faceoff (Chris, Dec 13; scripts/fetch_goalies_dfo.py, every refresh after fetch_starters): today's and
  tomorrow's starters from dailyfaceoff.com/starting-goalies/{date} (__NEXT_DATA__), data_feed/starters/dfo_goalies.json,
  their codes mapped to ours (ANA ANH, TBL TB, SJS SJ, LAK LA, NJD NJ), status confirmed / likely / projected. The
  order in expected_goalies: the league's box score, the admin's pick, Daily Faceoff (matched to the goalie's id by
  first initial and last name), then the team's last starter ("expected"). Matchups cards' goalie box reads
  Confirmed, Likely, Projected or Last start (sport.js startersBox). Goalie Trends show Daily Faceoff's Confirmed
  starters before puck drop.
  RTYB Edge, NHL (Chris, Dec 11; admin only): our own xG on the NHL play-by-play (scripts/nhl_pbp.py, a morning
  GitHub job; scripts/nhl_xg.py, AUC 0.755 on a season it never saw); scripts/nhl_edge.py backtests the pregame
  model against every saved line; scripts/nhl_edge_today.py (every build) writes tonight's spots from the three
  systems that held in every season (shutout loss on 2.0+ xG -> 1P team total Over 0.5; scored above its xG 3+
  straight -> 1P team total Under, 5+ -> team total Under; the model's 2-way 1P moneyline 5+ points better than
  the market) to premium/edge/nhl.json (private repo); admin's Edge tab reads it (worker /edge/get). Season-long
  xG matchups lost: the market prices them. Next: Chris posts picks to a Premium Edge section, graded in public.
  RTYB Edge, more sports (Chris, Dec 12; scripts/edge_more.py, after Line Check in build_site): College Basketball 1H
  spots from our luck-adjusted efficiency model (3P% / FT% at the league's; prior ratings data_feed/edge/ncaab_prior.json,
  this season's ESPN team box scores from the SportsDataverse release replayed each run; non-D1 visitors never move a
  rating): 3+ pts off the 1H spread, Nov-Dec only, Line Check not Disagree (backtest +8.5% / +17.5% / +7.4%). Appended
  to premium/edge/nhl.json with sport (no Worker change); the Edge tab shows the sport and the goalie line for NHL only.
  NFL game totals (watch list): pace + EPA per play, opponent-adjusted (data_feed/edge/nfl_prior.json; this season's
  nflverse play-by-play replayed every 12 hours, premium/edge/nfl_ratings.json), 3+ pts off the total, next 7 days.
  The research (all sports, what passed and what the books price): the "Edge Plays research" doc, Dec 12.
- The Big Numbers keep up with the clock (Chris, Dec 10; bignums.ALTS / live_attr, front.BN_PICK_JS rtybBnLive):
  each market's card carries its game's start and the next 4 games in line (hidden); on load and every minute the
  page shows each market's first game still to start, so a card never waits for a rebuild. A segment or sport with
  none left loses its pill (the next opens); every game underway: the section hides. Home, hubs and Odds pages.
- Line Check: Top Moves (Chris, Dec 10, evening; scripts/topmoves_client.js in assets/access.js, bignums.top_moves /
  odds_chips, template.html .tm-* / .ot-chip): its own section. Odds pages: two chips on top (The Big Numbers ↓,
  Line Check: Top Moves ↓; soft gold, Chris Dec 10: --chip-gold-bg / -line / -text; no count, Chris Dec 13), then the odds table, then The Big Numbers and
  Top Moves stacked under it. Home and every hub: after The Big Numbers (Home: sport pills), "All {sport} moves →" to
  the Odds page's #top-moves. Pills: All + each segment with a move. 5 cards a row on a computer, 3 stacked on phones,
  never more (Chris Dec 10: no arrows, no 10). From {slug}/linecheck.json (linecheck.sport_file adds as / hs / st / day / nb and
  logos {slug: [svg | d | l | '', color]}): each game's biggest move since the open, games still to start first (gone
  at the start, the next slides up; Chris Dec 15: started games never show, no fill-ins; none to come: "No line moves available at this time." and Home drops that sport's pill), the soonest day with a move (football: the week's), ranked by size (points x2
  for spreads and totals, no-vig % / 2 for moneylines and price-only moves), the earlier start on a tie; college: 2+
  books. A card: segment + ATS / PL / RL / ML / O/U and the time, the logo and code the line moved toward (totals:
  both), then open -> now and the side in words (Chris, Dec 10): sides the team's nickname, college too (+1.5 -> -3
  Midshipmen; linecheck.json names, linecheck.nickname), totals a warm up arrow + Over or a purple down arrow + Under. No move: no section, no chip.
- Line Moves (Chris, Dec 19; scripts/line_moves.py, build_site.write_line_moves): /line-moves/ (each sport's 5 biggest) and
  /{sport}/line-moves/. What counts as a move (linecheck.qualifies, also the badge and the Market persona): full game 1.5+,
  halves 1+, quarters 0.5+ (team totals half of that), football spreads across 3 or 7 (1H: 3), hockey and baseball totals
  0.5+, prices 4%+ in no-vig chance (hockey's 1st period total / team total 2%). The page: a date bar (back through last
  season: every saved odds file; {slug}/line-moves/days/{day}.json holds each day's html, days.json the list; football by weeks, Chris Dec 19: Tuesday to Monday, one file a week keyed by the Tuesday,
  labels "Week 16 · Dec 24-27" / "Bowls · Dec 16-22", game times with the weekday, This Week), Top 10 Line
  Moves (biggest first, 2 a game, Cards | List on the site-wide rtyb-view, phones 5 then Show all 10), then Every Game: one
  grid a game (segments x Spread / Total / ML, NHL adds the 1P team totals), games with a move first (10, then More),
  the rest folded; college a conference picker. A past day grades each move: the side the market moved toward at the
  closing line, Won / Lost / Push (the Market squiggle, no word "market"; Chris Dec 19 evening), as soon as each game is final (Chris, Dec 19 night: "I don't mind the records
  going live after finals"; today's record line reads "so far today"); the record line and Updated time sit under the Top 10
  cards; grid cells never carry results, the open line sits under the number with no word; college: All / Power / Mid-Majors /
  each conference (optgroups) + a team search (data-tm); More games / Show all 10 are .lm-btn pills. Dec 19 night (Chris, "go B everywhere"): the Top 10 filters by segment (All · 1st Quarter · 1st Half · Game...)
  over market (All · Spread / Puck Line / Run Line · Total · Moneyline · Team Total); the day file carries each (segment, market)'s
  10 biggest (line_moves.candidates), the script shows the filter's 10 (2 a game) and renumbers, and the record line follows
  the pills (data-recs, line_moves.tallies). College Basketball has no moneyline anywhere on its page (NO_ML). Every Game:
  team names link to the matchup page (h2h.path), finals carry each team's score beside its name, and an Up next pill (today
  only) jumps to the next game to start. Dec 19 QA (Chris, options A + D): cards read open -> now
  (no "from", no side word), a moved grid cell is gold (--chip-gold-*) with "open X" under the line; a line under each
  heading ("Lines update until games begin...") and Updated time; games 6 then More, 3 a row from 1200px; LM_V rewrites past days. No picks section (the badge does it). Dec 21 (Chris): no record line on the page (graded at the close it sits near 50%; tallies stay in the data); the Top 10 note says games move in and out. The badge is Market Up /
  Market Down (trend arrows, green / red); the popover: Open, Now, the move, moves like this, "See all {sport} line
  moves" to #g-{id}. Odds pages: Line Moves | Big Numbers | Futures (bignums.odds_chips). Futures and Line Moves pages
  carry the nav row (nav.ODDS_SUB). Odds Today text (now plain_text.odds): a closed box, 16 games. Parked (Chris, Dec 19 night: "table it"): the badge popover's two-season records (artifact "Line Moves:
  badge records and odds arrows", options A / B / C; Claude's pick B, 100+ bets, losing records shown too) and arrows on moved
  Matchups / Odds cells (D / E / F; pick E, the whole marked cell opens open -> now). The two-season recount (Dec 19) is in chat;
  the line-move picks backtest is its own project (start: NBA game total Under, NBA 1Q spread, MLB F5 Over, NCAAF 1Q Under,
  NCAAB 1H 2-2.5 pt moves toward the dog).
  RTYB 101 (Chris, Dec 21): page key `linemoves` on /line-moves/ and every /{sport}/line-moves/ (what counts as a move, the date
  bar, Top 10, the card, Every Game, Won / Lost); admin's RTYB 101 tab and the Worker list it.
- Combos (Chris, Dec 10; sport.js renderCombos): every Teams table sorts (the headers on a computer, Sort by on
  phones; a column high to low, again low to high), GP first. Pairings: Won-Over · Won-Under · Lost-Over ·
  Lost-Under (+ Tied-Over / Tied-Under on a segment that can tie; phones W-O, W-U...; spread sports: Won = covered).
  Sides (Won | Lost) and Totals (Over | Under) Teams: each chain segment, then the last two together (1H Over-Game
  Over), then every one: Boat Race / Getting Run, the Over / Under Trifecta (1Q, 1H and the game); two-segment
  chains (NHL 1P, MLB F5, NCAAB 1H) have only "1P Over-Game Over". Show: All Games (Wire to Wire) · Teams · Leaders
  (top 5 per combo, then the team that does it least). Dec 13 (Chris): no "last 4 weeks" table; Sides / Totals All Games open
  with "Every segment, the same way" (games Over / Under in all of them, the favorite / underdog winning all of them;
  sport.js cbEvery); Teams have a key above the table (cbKey: what each column means, Boat Race / Getting Run spelled out,
  the phones' labels too) and colored cells: 10+ points above the league's rate for that column (5+ games) green, 10+
  below red (Totals: warm / purple, the Over or Under side). Dec 14 (Chris): cells read "15 (60%)".
- RTYB 101 (Chris, Dec 10; scripts/rtyb101.py, scripts/rtyb101_client.js in assets/access.js, template.html .r101-*):
  the site's learning mark. A teal pill (--learn tokens: teal is for learning only, never a selling button or a
  result) with the logo's stopwatch in a graduation cap, "RTYB 101" + "How this page works" (+ NEW until opened),
  sits under the page title and its description (Chris, Dec 10: smaller, 34px) and opens a window (phones: a bottom sheet): "RTYB 101"
  + the title, up to 6 steps, up to 4 tips (each optionally for some sports), Got it, and "Read the full guide"
  (opens the page's About block). Words: content/rtyb101.json, written in admin's RTYB 101 tab (worker
  /rtyb101/save): each page's draft plus `live`; the build writes assets/rtyb101.json; the site shows live only
  (?rtyb101=draft previews the draft). {sport} / {seg} / {line} fill in per sport. A step can be for some sports only, like a tip (`sports`; Chris, Dec 15: the conference page's Postseason step is basketball and baseball, football gets Bowl season instead). Pages: hub, odds, matchups,
  picks, trends, streaks, due, stats, splits, days, combos, teams, team, matchup, conferences (index pages use
  their section's). Next: the RTYB 101 mark on Betting Guides and the About page's how-to section.
- Cards | List (Chris, Dec 9; scripts/listview_client.js, part of assets/access.js; template.html .lv-*): on a
  sport's own Picks, Streaks and Trends pages only (never Home, the arenas, the index or conference pages), every
  card grid (.tr-cards, .sl-cards with .ixs-card, Matchup Trends' .mt-grid) gets a Cards | List switch at the
  right of its section header (Picks: its filters), every sport. The pager (config pager) shows 3 at a time in
  Cards, 5 in List (list_first / list_step), More then Less. One site-wide choice in localStorage rtyb-view, Cards by default. List draws the same cards
  as rows (locks, Line Check and links unchanged): trends show the first game and "+N more" (click opens the rest),
  picks the game, the pick and its first reason, streaks the team, the run and the next game; a locked card is a
  row with its button (free purple / Premium gold edge). The sport chip shows only where a grid mixes sports
  (pick cards carry data-sp). All pills stay as they are.
- Premium lockdown, stage 1 (Chris, Dec 11; scripts/premium.py, tests/test_premium.py): a matchup page ships only
  each list's free cards (Streaks, Matchup, Team and League Trends: the first N of the kind on the page, config
  access.json lists' Free count; Chris's Dec 4 "A", fixed free cards). Every other card is a stand-in ([data-pv]: the
  filter attributes and public facts only: team chip, market label, start time; no rate, record, units or bet). The
  real cards go to premium/h2h/{folder}/{slug}.json (gitignored), which the refresh force-pushes (one commit, no history)
  to the private repo runtoyourbets/rtyb-premium (secret PREMIUM_TOKEN) before the pages go out. The Worker's
  /premium/h2h (Worker secret PREMIUM_TOKEN) hands them to a signed-in Premium or Comp member only; access_client.js
  premiumFill puts them back. A page kept between rewrites needs its bundle (h2h.premium_kept), else both are written
  again. Stage 2, Picks (Dec 11): the public picks/cards.json keeps each sport's 3 free picks' bodies (Chris, Dec 15: 4 -> 3; Picks and Streaks follow the Trends rule: 1 open, the free count with an account, a total across every view, config budget kinds) (picks_pages.free_ids);
  every card's are the private repo's picks/cards.json (Worker /premium/file; data-pk-prem cards are Premium); the full
  log is premium/picks_log_v2.json, the public picks_log_v2.json only picks whose game started (picks_v2.public_log).
  Stage 3 (Dec 11): team pages' Premium streaks and Team Trends (premium.split_team, bundle premium/h2h/{sport}/teams/
  {slug}.json) and their past seasons (premium/h2h/.../{slug}/season-{year}.json, assets/matchup.js asks the Worker);
  Due Factor's segments after the first (due_factor.public_doc; the full file in the private repo, sport.js asks the
  Worker). Stage 4 (Dec 11, night): League Trends (trends.public_doc: each slate's first 3 cards of the default view whole,
  the rest stand-ins {pv, seg, mk, tag, games}; the frozen log moved to premium/trends_log/cards/) and Streaks
  (streaks.public_doc: Top Streaks, In Play, Still Running and each season's Season's Longest keep their free
  ones, the rest {pv, k, m, v, n: 0}; past days' snapshots too, SNAP_V 3); the whole files are premium/{slug}/
  trends.json, streaks.json and streaks/{day}.json (Worker /premium/file). A stand-in never spends the free
  budget (access_client gateLists). Still public: Team / Matchup Trends and Day of Week are computed in the
  browser from data.json (the free pages' data); data.json's legacy 'trends' and 'streaks' keys (unused by
  the pages) and the old trends_log/{sport}.json the preview drafter reads.
- Segment Odds pages (Chris, Dec 14; scripts/seg_pages.py, tests/test_seg_pages.py): /{sport}/odds/first-quarter/,
  /first-half/, /second-half/ (also first-period, first-inning, first-five), the Odds board opened on the segment
  (#sportApp data-seg-page) plus blocks under it (#segBlocks): {sport} {seg} right now (the best free trend tonight,
  the best cover and Over teams, the longest active streak, the biggest line move today, each linked with ?seg=),
  How the line is set (the segment's share of the game total and spread, a table of game totals, what really happens;
  the 2nd Half: the halftime rules of thumb fit on this season's halftime lines, fo['2h']) and three seasons of
  history. Text and FAQ: content/seo/{slug}__odds__{page}.md. The pills move between the pages without a reload
  (sport.js segPage: pushState, then the page's title, H1, intro and blocks swap in; Back reloads). LAUNCH (Dec 14):
  NBA, NFL, College Football 1Q / 1H / 2H, College Basketball 1H / 2H, NHL 1P (its lesson: the 1.5 is fixed, the
  price moves with the game total; nhl/sport.json + the old-format history files, seg_pages._nhl_old); MLB and WNBA
  when their seasons start. The blocks sit under The Big Numbers and Top Moves (sport_app_body's `after`). Dec 14, afternoon (Chris; canvas "NBA 1st Quarter page"): Right now tiles (logos, one big number, green cover / warm Over / purple Under / gold line move) + Tonight's read (sentences from the same data), then one teal RTYB 101 card "How {sport} {seg} lines work" (the line, the spread, Read the odds, what really happens, three seasons), How I bet the {seg} (Chris's answers, content/seg_tips.json, `sports` per tip) and Keep learning pills (guides, glossary, /how-to-use/); How to read hides on these pages, the md files keep the FAQ only. Linked back from quarters-halves and first-segment-betting, each sport guide's Where to go next, the glossary's 1st Quarter / Half / Period (guides.seg_odds) and the RTYB 101 page's Odds card (howto_page.seg_links). A sport
  whose 2H spread barely follows the halftime margin (College Football) says so. Education only; the halftime model
  is its own project. No numpy (the refresh's test step has none): seg_pages.fit is plain Python.
- Top 5, then Premium (Chris, Dec 14; scripts/toplock_client.js in assets/access.js, template.html .pm-bar*):
  the ranked boards show Guest and Free the first 5 rows of whatever sort, filter or search is on, then a gold
  Premium bar (Chris, Dec 14, option 7: "Every team, every segment, sorted your way." per board; guests Join free, Free Go Premium) and 6 blurred rows,
  the rest hidden. Mark the row holder (tbody / ul / ol) data-pm-top="5" data-pm-what="..."; a MutationObserver
  re-gates after every sort or redraw. On: the Teams index (and so each conference page's Standings), Conference
  Leaders on the conferences index, Day of Week Teams, Combos Teams. Team pages stay fully open. Day of Week Teams: the
  same column or pill again ranks worst first (DW.dir; Chris, Dec 18), like the Teams index and Combos. Phones (Dec 18): the
  Teams index's list head is a button that flips best / worst first (tlMobDir), and Combos Teams has a High to low / Low
  to high button beside its Sort by (cbDir). Conference Leaders already flip on a second tap. A display lock:
  the numbers are in the free data.json. Day of Week All Games: the first segment open, the same bar (sport.js
  pmBar) above the blurred segments (Chris: "blurred but doesn't say why"). Next maybe: the league Splits board.
- Free team table (Chris, Dec 24; scripts/free_records.py, sport.js tlOpen / freeHtml, tests/test_free_records.py): the Teams
  index and every conference page's Standings open on one free view per sport (free_records.FREE: 1H ATS; NHL 1P Over 1.5;
  MLB NRFI; College Baseball moneyline): every team, Team | record | rate, each column sorts, no Premium bar. It's written into
  the built page (crawlers read it) and sport.js redraws the same rows over it (data-free on #sportApp); a few sentences from it
  sit under the Teams index (free_records.summary). A guest's tap on any other pill opens Sign up free (config actions
  teams-pills; the free pills carry data-tl-free); a free account sees 5 rows and the Premium bar. Search, the conference dropdown and Find your team keep it open. Any other
  segment, market, Home / Away, Today, season, or Conference / Non-conference games: the first 5, then the Premium bar. Premium
  sees the full table (last 10, streak, units) in every view. Records count finals only, here and in the team pages' text
  (seo_text.team_doc), so a game under way never makes two pages disagree. Conference Standings open on All games.
- Google Analytics (content/analytics.html, Chris Dec 14: "double-triple counting me and Matt"): a browser that opened
  admin, used ?rtyb_internal=1, or is signed in as Chris's or Matt's account (INTERNAL: hashed emails, never the address)
  sends GA nothing (no config, gtag a no-op), remembered per browser; ?rtyb_internal=0 clears it. Referrers stripe.com and
  accounts.google.com are ignored. Events: sign_up (email, and Google once within 15 minutes of the account being made:
  plans_pages signedIn), begin_checkout, purchase, newsletter_signup, premium_bar_click (toplock_client: page, board,
  state), best_bets_*.
  Bots (Chris, Dec 30): content/analytics.html BOTS, Clarity user IDs that send GA and Clarity nothing (they still see the page).
  Microsoft Clarity (Chris, Dec 21; project zwqfq6a7hm on the Run To Your Bets account): heatmaps and recordings, loaded in
  content/analytics.html only where GA starts (never internal browsers, never /ops-...); the privacy policy names it.
- Guests (Chris, Dec 9; config/access.json): Matchups and Odds open today and the last 2 days (football:
  this week and last); an older day shows a "See past matchups / odds free" card under the date bar
  (sport.js guestPastLocked / lockPast). The 2nd Half is free-account everywhere but Odds (actions
  second-half: any [data-*seg="2h"] pill or tab opens Sign up free; team pages hide [data-seg-row="2h"]
  rows from guests); on Odds every segment of an open day is open.
- College sports' games need books (Chris, Dec 9; sports.MIN_BOOKS): a College Basketball, Football or
  Baseball game shows on Odds, Matchups, the slates and the conference blocks only once 2+ books
  post a line for it (data.json `nb`, sport_build.book_count; sport.js enoughBooks; front.game_lined).
  Lower-division games never get lines; Game Logs and team pages keep every game.
  Matchups (college, and the conference pages' Next Matchups; sport.js onSchedule): today only games with their 2+
  books (Chris, Dec 28: "it should only show matchups that have odds"). The days ahead keep the schedule built out
  (Chris, Dec 26), "-" cells until books post, but only when both teams have a team page; a smaller school's game
  (no logo, almost never a line) waits for its odds. Bracket spots with neither team set stay off.
- 3-way ML exists for NHL only (no 3-way tab, record or data anywhere else,
  including MLB's F5).
  Weekly: NFL, NCAAF (date bars, calendars and day records become weeks).
- If a change can't apply to a sport (missing data, or a market that doesn't
  exist there), say so in the summary instead of skipping it silently.
- Hidden sports (`launched: False`) stay out of menus and noindexed, but get
  every new layout so they're ready the day they're switched on. Off-season
  sports must render from last season's data.

## Naming rule (every page)

- Pro sports (NHL, NBA, WNBA, NFL, MLB): desktop shows the team nickname
  (Lightning, Celtics); mobile shows the abbreviation (TB, BOS).
- College sports (NCAAB, NCAAF): desktop shows the school name (Kentucky,
  Arizona), never the nickname; mobile shows the school abbreviation (UK, ARIZ).
- Inside cards, odds rows and records: abbreviations on every device.
- Exception: the Teams index (/{sport}/teams/) shows names on phones too:
  the nickname for pro teams (Oilers), the school for college (Kentucky).
  Names scan better than codes in that list. Desktop there: the full name
  for pro teams (Edmonton Oilers), the school name for college.
- Team abbreviations: one code per team, the same everywhere (badges, cards,
  tables, Slate). Pro teams use the league's standard code, 3 characters max
  (BOS, NY, GS, UTA); college teams 4 max (UCLA, IOWA, ORST). Teams outside
  the league get one made from the school name (`sports.other_code`, written
  to data.json as `otherCodes`), so a badge never disagrees with the text
  next to it. `sports.team_code` enforces the limits.
- No path may be a Windows reserved name (CON, PRN, AUX, NUL, COM1-9,
  LPT1-9): `sports.SLUG_FIX` (the Sun are `conn`, code still CON);
  tests/test_windows_paths.py. Relocations go in `sports.MOVES` (Sun ->
  Houston Comets, `hou`/HOU, from 2027): earlier seasons keep the old team,
  and the new team's Last season shows it.
- In-season sports: `sports.LAUNCHED` (launched and between `season_start`
  and `season_end`) drives every menu, pill row and list of sports; never
  hard-code one.
- A finished game with no saved line for any market of its segment shows
  nowhere, and Results records count only games with a line for the market.
  Games still to play always show on Matchups and Odds: the schedule is
  fetched through the end of the season (NFL through the Super Bowl), and
  lines fill in as books post them.
- A team's name or logo link never underlines on hover or click (Chris, Dec 7):
  the color changes (template.html a.gm-team rule).
- A team with no team page (outside the league) shows its full name on hover
  (title on the span: sport.js / matchup_render.js teamLink, front.Sport.link).
- Every team shows its logo (scripts/fetch_sport_logos.py also fetches the
  non-Division I opponents'). No logo: a small colored badge with the
  abbreviation.
- Conference logos (Chris, Dec 7): assets/logos/conf/ (fetch_sport_logos.py
  CONF_LOGOS, ESPN ncaa_conf), on the conference hub cards (with the member
  logos), the conference page title and the nav pills (conferences.conf_logo).
  No dark version: a light plate (`--logo-plate`) in dark mode. No logo: the
  short name on a title-bar chip.
- Conference pages (Chris, Dec 7 pm; scripts/conferences.py, the same blocks for
  every conference). Every conference has a page (Chris, Dec 8; conferences.LAUNCH built
  from the teams files, 5+ schools): College Basketball 31, College Football 10, College
  Baseball 29; the power group first (POWER), then the rest by name. Groups (GROUPS):
  Power 5 / Mid-Majors (basketball), Power 4 / Group of 6 (football), Power 4 / Mid-Majors
  (baseball): the index page's dropdown (group_pick, the power group by default, then
  All conferences), the picker's optgroups; the arena and Teams index tiles show the power
  group. Tournament names in ESPN's notes per conference: CONF_INFO ("T. Rowe Price ACC").
  SEO (Chris, Dec 8): titles from the full name (page_title: "Missouri Valley (MVC) Basketball
  Betting: Odds, Records & Trends"), descriptions with last season's champion (page_desc), and
  a 200+ word written breakdown built from the data where no content file exists
  (auto_breakdown: members, conference play, tournament, NCAA run, how to bet the league).
  The index's cards: All conferences first, two rows then More (phones 10 at a time).
  College Baseball switched on (Dec 8, content/site_settings.json).
  The blocks: Standings
  (the Teams index for its teams, sport.js data-conf: Conference · All ·
  Non-conference pills, opening on All since Dec 24;
  the season pills under them), then Matchups, Odds, Streaks,
  Trends (Matchup and Team), Picks (only when it has some), 2 cards each (Chris, Dec 9;
  on desktop as many as fit sit under the Standings table (never the Leaders rail: too narrow for odds cards, Chris Dec 10),
  sport.js cfFeatPlace, the rest full width; Leaders there has no Hottest / Coldest Last 10 or Longest
  Active Streaks cards, Chris Dec 10: the Standings table has them), Postseason (one line a game on desktop) (every
  archived season's conference tournament: 1st Half | Game | 2nd Half tabs,
  then the season pills; the champion card with that segment's tally
  (Favorites-Underdogs ATS, Favorites-Underdogs ML, Over-Under, the champion's
  record), then the game log: Round, Score (the tab's own score, Chris Dec 9: 1st Half the
  1st-half score, Game the final, 2nd Half the 2nd-half score; winner bright, loser muted, every
  game "vs"), ML / Spread / O/U cells naming the segment's winner, no words).
  Every heading carries the conference's name ("Big 12 Odds"); Leaders show
  whoever leads (no game minimum). Postseason: the season pills on top, the
  1st Half | Game | 2nd Half pills under the champion card; a tournament
  game is "{name} Tournament - " or "{name} Championship - " (the Big 12 in
  2024-25, conferences.TOURNEY_RE).
  Standings: no note under the table, the past seasons under it; College Baseball's
  All Games · Regular Season · Postseason pills above it (Chris, Dec 8). An empty
  block (Matchups, Odds, Streaks, Trends, Picks) goes under Postseason (Chris, Dec 8). Matchups and
  Odds cards carry the date ("Tue, Dec 15 · 7:00 PM ET"). College Football:
  all 10 FBS conferences (the Power 4 first), no champion or Postseason
  (NO_TOURNEY). An empty block reads "No SEC streaks available at this time."
  with More Streaks (the whole page); with cards, More SEC Streaks. Leaders
  columns: Spread · Over/Under · Moneyline · Favorites / Underdogs spread. "Conference"
  games leave out the conference tournament. Every More link opens the index
  page on the conference (?conf=slug; sport.js confSlug = conferences.conf_slug).
  Every conference page opens with "{name} Betting Overview" (Chris, Dec 14, replacing Dec 13's whole Conference
  Leaders table; conferences.leaders_here): this conference's own row only, no rank and no sorting, every season,
  scope, segment and % / Units pill; then Standings.
  The index (/{sport}/conferences/): Conference Leaders first, then "The
  conferences" cards (logo top left, name, the defending tournament champion,
  the members' logos), then an About (FBS: teams in conferences plus the
  independents, each conference with its teams and last champion, How to read
  Leaders, FAQ). A dropdown at the top of every conference page picks the
  conference (no logo pills). The sport row has Conferences next to Teams
  (sports.CONF_SPORTS; "Confs" on phones). Leaders:
  the conferences ranked per segment (1st Half, Game, 2nd Half...) and season,
  Non-conference (its teams vs everyone else: spread, straight up, as
  favorites / underdogs, Over) | Conference (favorites, home teams, Over).
  About (Chris, Dec 7; closed, at the page bottom): the breakdown in
  content/conferences/{sport}/{slug}.md (written once and checked: members,
  realignment, the last title game, playoff teams; {{count}} and {{states}}
  filled from the teams file and content/conferences/states.json), "{name} by
  the numbers" (best segment spread / Over / moneyline team, non-conference
  record and rank, the last title game or tournament champion, the biggest
  win), How to read, More conferences pills, FAQ (FAQPage data).
  Linked from (Chris, Dec 7): the arena's Conferences row after Leaders, the
  Teams index (tiles under Leaders; a section under the list on phones), and
  every college team page (a chip next to the team picker, above Last Game:
  logo, name, conference W-L; a conference without a page shows its name
  only), plus the picker's conference heading.
- Next Game on team pages (Chris, Dec 7): every team with a game still to play
  shows it (the note, e.g. the bowl, and venue / TV; the odds grid once posted).
  A Playoff game whose opponent is still to be decided (ESPN's espn--1/--2
  stand-ins) comes from data.json `tbd` (sport_build.tbd_games): team pages
  only (Next Game, Upcoming), the opponent "TBD". Season over: the final record
  straight up from the scores.
- The Run To Your Bets Awards (off-season hub, scripts/offseason.py; Chris, Dec 7):
  every market's pill, the first segments' then the full game's (Game Spread /
  Total / Moneyline; NHL and MLB Game Moneyline / Puck or Run Line / Total, from
  the Full Run's fo / fr); only the league's teams win; shown only once the
  season is completely done (no game still to play on or after today).
- Baseball's spread is the Run Line everywhere, the guide cards too
  (guides.guide_name: the spread guide's card reads "Run Line").
- Today's / This Week's Picks, football (Chris, Dec 7): this week's games from
  today's game day on (Monday shows Monday night, never Sunday's finished games).
- Hot right now (Chris, Dec 15; scripts/hot_hand.py, tests/test_hot_hand.py, template.html .hh-*): the hottest picks
  lately, never the season. An angle is sport + segment + market + side (totals and BTTS split by side, the 3-way's tie
  alone); it qualifies with 5+ graded picks, more wins than losses and up in units, starting with yesterday, then the last
  3, 5, 7, 14, 30 days until one does; ranked by units, then win rate, then sample. The card: Hot right now + the window
  ("Last 3 days"), the sport icon and the angle's name, the record, units (.tm-u: guests don't see them), the %, and
  "View Picks for Today" (never "tonight"; no full-record link). One card on each sport's Picks page; the Picks index up
  to 3, one a sport, the shortest window first. Actionable only (Chris, Dec 27: "we shouldn't be promoting a sport that doesn't
  have games"): hot_hand.playable, a sport shows on a card or the Picks Strip only with a lined game still to start today (ET),
  football on its game days only; Run It Back's closing card is worked out each build, not saved with the night. Not on Home, hubs, Trends or Streaks unless Chris asks.
- Bet by persona (Chris, Dec 15; scripts/bettor_types.py, picks_pages.sport_body / personas / stacked, tests/test_bettor_types.py,
  template.html .bt-* / .pk-per / .pk-stk; canvas "Bet by persona"): seven personas, every pick in each one its evidence points to
  (overlap allowed): Momentum (Rider, Hot), Contrarian (Due), Situational (Spot, Home Cooking, Road Weary, Tired, Fresh), Matchup
  (E2), Analytical (E8 Projection, E9 Starter), Market (Line Check Agree: the pick's market moved its way from the odds file's
  open to its latest best; a pick's own `lc` wins), Season (the Season badge line, not the lean). Stacked = 3+ personas AND the
  move (Market); a purple-to-gold edge and band, first in every list. A sport's Picks page: "Bet by persona" pills (Stacked · All ·
  the seven; no numbers; a persona with no play today grayed) replace the old badge pills, opening on All; each card carries its
  persona tags; data-per on every card. The bottom, "What Kind of Bettor Are You?": Yesterday · Last 7 Days (default) · Season,
  the % scale, a tile per persona (Stacked first) with its win rate and "Today's plays" (rtybPersona(k): filters the list up top;
  the Picks index shows only those cards with a Show all bar), then Read more (the story, every intro). Percentages only (no
  records, units or counts): 58%+ green, 50-57% yellow (--push-text), 40-49% plain, under 40% red. Top Bettor of the Day (week
  for football): a Picks Card beside Hot right now (the best win rate on the latest game day, 3+ decided, 50%+). Momentum and
  Contrarian may share a play (Chris, Dec 16: yes, as built; Due is league-wide, Rider / Hot the team's).
  Dec 15, evening (Chris): the Stacked look (edge + band) only under the Stacked pill; the Stacked pill looks like the
  others until picked; cards show persona icons (no text, title on hover) under All and Stacked only, nothing inside a
  persona; no old badge grid on open cards. Hot right now and Top Bettor cards are off the Picks pages (Picks index and
  sports): next they become small rotating banners / rail snippets on Home, the arenas and other pages, every one pointing
  to Picks. The picks RTYB 101: Trends (all) + Streaks (all) -> picks, the badges are the reasons, the personas, Stacked.
- Picks Strip (Chris, Dec 15; scripts/picks_strip.py, front._strip, template.html .ps-*, tests/test_picks_strip.py): the Picks Cards
  that replace the Hot right now / Top Bettor cards on Picks pages. Desktop: E "the Strip" (one line: RTYB Picks tag, the kicker
  and a sentence, View →); phones: M1 one-line pill (short name · %, never wraps). Items: Hot right now per sport (58%+), Top
  Bettor of the Day (58%+, 3+ decided), Stacked today (count > 0); green numbers only, nothing green: no strip. Each links to its
  sport's Picks (cross-sport: /picks/). Shuffled each page view, one at a time, 8 seconds each, paused on hover and in a hidden tab.
  On: Home and every arena (an arena its own sport only), the Trends, Matchups, Odds and Streaks index pages. Never at the top
  (Chris, Dec 15 evening: "mix it up... between features"): each page view the JS moves it to a random gap, the end of one of
  Home / an arena's sections after the Slate (The Big Numbers, Best Bets, Top Moves, Pairings, Trends, Picks,
  Conferences) or after an index page's sport group (any but the last). Never on Picks pages.
- Persona info circles (Chris, Dec 15, evening): each persona's heading on a sport's Picks page (Stacked and the seven) has the
  site's info circle (front.info_tip) with Chris's short text (bettor_types.TIPS); no line under the heading and no Show all
  (All is the first pill). The Picks index keeps its Show all bar (it has no pills).
- Picks All view (Chris, Dec 15): no line under All; a Stacked play carries the Stacked icon top left (pk-sti); the persona
  pills are icons (All keeps its word; names on hover / aria-label): phones on one row (Dec 15), desktop too (Chris, Dec 16).
- One big Premium panel a page (Chris, Dec 15: "regardless of trends, streaks"): access_client onePaywall shows the first
  "More {noun}s today / Go Premium" panel whose list is in view; every other list gets a one-line "More with Premium →"
  to Pricing in its place (Chris, Dec 16: .acc-pw-mini / .acc-pw-more), rechecked on every redraw.
- Picks: one pick per game per side (Chris, Dec 14; config picks_rules.json one_per_side, picks_v2.side_key / cap): the
  strongest pick on each team across every segment and market, and each total side once (Merrimack had 1H spread,
  game spread and game ML, all lost). On the graded log (557 picks) it keeps 465: 51.2%, -27.0u vs 51.6%, -29.8u.
- Picks wait for last night (Chris, Dec 30: a Kraken Over said "13 straight" after the streak had ended; picks_v2.held / freshen, tests
  LateGamesTest): daily sports post nothing until every earlier game in the sport is final (about 1 to 1:30 AM ET), football until both
  teams' earlier games are; a game stuck 12+ hours never holds them. A posted pick's reasons, records, tags and tier keep up until its
  game starts; the bet, line, price and posted time never change. Before: 23 of 1,144 picks (Dec 1-29) posted before a team's last game ended.
- Picks: no late ones (Chris, Dec 30; config picks_rules.json moved_our_way, picks_v2.too_late): from Dec 31 a spread or total (NBA, WNBA,
  college, NFL) isn't posted once its line has already moved our way from the open by the bar (game 1.5, half 1, quarter 0.5): those went 40%
  (34-52, -20.1u) in December. Lines that moved against us still post (52-50), and they're not relabeled Contrarian: fading every move loses more
  than following. Skipped picks are kept in the private log's `late`, never the public one. Next: is Stacked (it needs the move) picking late lines?
- Streaks index (/streaks/) and the conference pages' Streaks (Chris, Dec 7,
  front.streaks_ahead): the coming slate's runs of 3+ in the first segments;
  none there, every market; fewer than 3, the next games fill in, day by day
  (football: week by week, up to 60 days), every market, a team's next game
  only. Empty: "No NCAAF streaks available at this time." A locked card keeps
  the game's date ("Tue, Dec 22 · 5:00 PM ET", access_client.js whenLine).
- Due Factor (Chris, Dec 7): market pills ATS · ML · O/U · BTTS... with a
  Home / Away · Fav / Dog pill beside ATS and ML; a Tie (NHL / MLB moneyline)
  or Push column when a row has one; Daily the last 5 game days (guest 1 open,
  free 2, Premium all, the rest blurred), Weekly 5 then More; a right rail on
  desktop: "{A} / {B} right now" (the current run of days, football weeks, one
  side won; this week vs the season in pts; today's matchups link), Best day /
  week / month and Hottest 7-day stretch for each side, side A % by weekday.
- Color rule (tokens in template.html):
  - Best price (Odds only) = soft green tint with a thin green outline
    (`--best-bg` + `--best`).
  - Shared result colors (Nov 30, every page, both themes): win / cover /
    positive = light green fill + thin green border (`--win-bg` +
    `--win-line`, class `.res-win`); loss / negative = a lighter red fill +
    thin red border (`--loss-bg` + `--loss-line`, `.res-loss`); Over = warm,
    Under = cool (`.res-over`, `.res-under`); didn't happen = transparent;
    tie/push = soft yellow fill (`--push-dim`). Game logs color the cell
    (the number stays in it), never W / L / O / U pills.
  - Units: colored text only, never a fill or chip (Chris, Dec 7; `.u-pill`,
    `.tm-u` and the rest): green above +0.5u (`--good`), red below -0.5u
    (`--bad`), gold in between (`--push-text`: #F5C542 dark, #A67C00 light so it
    reads on white). Fills belong to result cells only (odds, matchups, game logs).
    Guests never see units (config/access.json hide_for_guests.units).
  - Conference Leaders (Chris, Dec 9): market pills sort the table (Spread · Total · Moneyline,
    baseball Moneyline · Total · Run Line; opens on the first), and every column header sorts
    (again: the other way), kept across season, scope, segment and view (LEAD_JS).
  - Conference Leaders: % | Units pills (Units ranks by the first column's units,
    the record muted beside them; the Units pill is hidden for guests; the % view's rates green above 52%, red below 48%, gold
    from 48 to 52, conferences.pct_tone).
  - Never blue for results or units.
  - Streak counts (Streak Trends, Streaks to Watch, team-page Current
    streaks) are heat chips: `--heat-1..4` for 3-4, 5-6, 7-8, 9+.
  - Total, BTTS and NRFI results are never win/loss: Over/Yes/YRFI warm
    (`--warm-bg` + `--warm-line`), Under/No/NRFI purple (`--cool-bg` +
    `--cool-line`) in game logs, team-page Last game and Matchups results.
- Plain hyphen only; never en/em dashes or minus signs. Records 80% (12-3-8),
  scores 2-0, ranges 35-40, headers W-L-T, prices -160, empty cells "-"
  A stray dash is converted, never a reason to stop the refresh: the admin
  converts on save, the drafter as it writes, the build and the refresh's
  last step in everything written (scripts/hyphens.py); the check runs on
  the finished pages (tests/test_plain_hyphen.py).
- No wasted space on desktop (Chris, Dec 15): a wide card fills its row (content side by side, not a short
  column with an empty half); check every new block at 1440px.
- Phones never scroll sideways (Chris, Dec 5: every page, every table). At phone
  width a wide table becomes stacked blocks: the row's name on top, its values
  in a 2- or 3-up grid under it, each with its own label (short labels on
  phones if needed). Check new pages at 375px: nothing wider than the screen.
- Muted text is `--text-muted` everywhere (4.5:1+ on cards in both themes);
  never `--text-faint` for words. Cards: one 1px `--card-border`, no card
  inside a card (template.html `.st-card`, shared by Stats, Matchups and Odds).

## Betting Guides

Content is Markdown in content/betting-guides/ (21 files; parlays.md "How to Bet Parlays" and round-robins.md "Round Robins" added Dec 18, linked from each sport guide's Where to go next, glossary terms parlay, parlay-leg, same-game-parlay, round-robin, true-odds; index.md, the
general guides and one per sport; quarters-halves.md "What Do 1Q, 1H and 2H Mean" added Dec 14, bet-by-persona.md
"Bet by Persona" Dec 15 (the seven personas, Stacked, how to use them; linked from each sport guide's Where to go next and
the Picks pages' Read more; glossary entries term:{persona}-bettor and term:stacked), and Chris's own
words in units.md, nrfi-yrfi.md and first-segment-betting.md); the Glossary comes from the Definitions
tool (content/definitions.json), never a glossary.md. Guide text says
"Run To Your Bets" (not RTYB). Pipe tables render as the standard table; a
"## FAQ" ("### question" + answer) becomes FAQPage data; every guide page
but the index has a Betting Guides › [page] breadcrumb (BreadcrumbList).
General guides use the front-matter title as H1 and <title>; sport guides
keep their fixed H1. "Updated" and dateModified = the last build that
changed a number on the page (betting_guides_log.json).

Live numbers (scripts/guide_stats.py): `{{sport.segment.stat:window}}` and
`{{asof}}` ("Thursday, Nov 19", ET). An unknown token fails the build with
the file and the token. Windows: `season`, `week`, `lastweek` (daily sports:
Mon-Sun ET so far and the Mon-Sun before; NFL/NCAAF: this game week and the
one before). Off-season sports show the last full season in every window
(no season suffix). College counts Division I / FBS games only. Same data
as the Trends/Stats pages. Empty numbers (fewer than 10 games) never show:
`{{token:window|label}}` writes "label value" and drops both when empty
(`{{nba.1q.over:week|; this week}}`); a list item or sentence with an empty
season value is dropped; anything else empty shows "-".

Every site link in a guide goes through the root helper (guides.rooted), so
it works on GitHub Pages and the domain; tests/test_betting_guides.py checks
every guide link resolves. Section headers (## on every guide page, the
glossary and the index) are purple Barlow Condensed (`--accent-purple-text`),
no icon tile or underline, 36px above; "Where to go next" lists become pills
(with icon tiles). Sport guides show two example games per sport
(content/betting-guides/examples.json, tests/test_guide_examples.py checks
every won / lost / push cell against its score and line): NHL and MLB an
Example card under each bet with a row per game; spread sports one card
per game (first quarter, then first half) under "The bets", then any
example's `note`. Then "How to read the odds" (the first example only,
whole dollars). Body text max 720px.
Records and scores never wrap at the hyphen (`.nw`: seo.nowrap on the
built pages, SHELL_JS on what the sport pages draw).

- `nhl.1p`: `over` (O-U), `btts_yes` (Y-N), `tie` ("34% (117 of 346)"),
  `home_ml` (2-way W-L), `top_score` ("1-0 (27%)"), `goal_share` ("29%")
- `mlb.1i.nrfi` ("49% (1,200 of 2,429)"); `mlb.f5`: `home_ml`, `tie`, `over`
- `nba.1q`, `wnba.1q`: `over`, `fav_ats`, `home_ml`; `nba.1h`, `wnba.1h`:
  `over`, `fav_ats`
- `ncaab.1h`: `over`, `fav_ats`, `home_ml`
- `nfl.1q`: `over`, `fav_ats`; `nfl.1h`: `over`, `fav_ats`, `home_ml`
- `ncaaf.1q`, `ncaaf.1h`: `over`, `fav_ats`

`over` = the segment total's Over (O-U, pushes out); `fav_ats` = the
segment favorite covering the segment spread (W-L); `home_ml` = the home
team winning the segment, 2-way (W-L, ties out). Rates read "59% (204-142)".

## SEO page text

content/seo/ holds one Markdown file per index, hub and sport page (82;
front matter path / title / description / description_offseason / intro);
scripts/seo_text.py applies them in seo.finish. A path with no built page or
an unknown token fails the build. Titles end "| Run To Your Bets" (every
page; og:site_name too). Off-season: "Today" / "Week {{week}}" become
"[YEAR] Season" and description_offseason is used. Tokens: the guides' plus
`{{asof}}`, `{{season}}`, `{{week}}`, `{{season_start}}`, `{{date}}`,
`{{headline}}`. The body is the About block: closed (How to read's pattern),
at the page bottom (How to read · About · Betting Guides · footer); "## More
..." links become gd-pills (short name, full name in aria-label/title), "##
... in other sports" a stacked list of sports.LAUNCHED, "## FAQ" FAQPage
data. Team pages (~640) get their title, description, intro, About and FAQ
from their own numbers (content/seo/_team-pages.md is the spec). "Updated
1:05 PM ET" under the intro: seo_updated_log.json (Odds and Matchups: the
last odds pull). tests/test_seo_text.py: unique titles and descriptions,
110-165 characters, no "RTYB".
College matchup pages in Google (Chris, Dec 10; h2h.indexed, tests/test_matchup_index.py): indexed and in the
sitemap only when the pair meets this season (a game with 2+ books, or one still to play; off-season: the season
just played). The rest stay on the site with noindex (about 4,900 of 14,300: old pairings). Search Console, Dec 10:
the sitemap's 14,293 pages read, but Google had judged only 886 (479 indexed), so the sitemap points it at the
pages worth ranking. A scheduled rematch brings a page back on its own.
Matchup pages in Google, tighter (Chris, Dec 30: "do it now, fix it"; h2h.google_window): impressions fell from 2,511 (Dec 23) to
15 (Dec 28), no manual action, pages still indexed, cause not proven; best guess too many similar pages (8,169 of 9,501 in the sitemap
were matchups, 2 clicks in all). Every sport now: in Google and the sitemap only from 10 days before a game to 2 days after (about 870);
the rest carry <meta name="googlebot" content="noindex"> (Google only: Bing and ChatGPT keep them). Judge it by Search Console in late January.
Sitemaps (Chris, Dec 10; seo.write_sitemaps): sitemap.xml (the one submitted to Search Console) is an index of
sitemap-core.xml (every page but the matchups) and sitemap-matchups.xml, so Search Console shows each group's
indexing on its own; indexnow.py diffs both.
Picks pages (Chris, Dec 8): content/seo/picks.md and {sport}__picks.md, written to
content/seo/_picks-guide.md (files starting with "_" are specs, never pages).

Stats pages and segment Odds pages in search words (Chris, Dec 21, after Search Console: "nhl 1st period stats" at 24,
"nba first quarter odds" at 37-67): every Stats page's H1 reads "1st" (build_site.stats_meta), its <title> "1st ... Stats: First ...",
an intro of live numbers (guide_stats tokens in content/seo/{slug}__stats.md `intro`), FAQ answered with the same tokens, and its
"More" pills link the segment Odds pages; segment Odds titles carry "1st", "First" and "Today"; each segment Odds page's Keep
learning links "{sport} 1st ... stats" (seg_pages.keep_learning). One page per search: no separate "1st period stats" page.

SEO plan, Jan 1 (Chris: "I'd like all of this done"; Google impressions fell 94% from Dec 24, still indexed, no manual action): segment Odds pages carry the segment's team records in the built page (seg_pages.records: the free view, 1H ATS / NHL 1P Over 1.5, every team, college the top 25; 1Q the top 5 and a link to the Teams index; no 2nd Half, its lines aren't in the team records) and "& ATS Records" in the title; /tv/{sport}/ titles read "{sport} Games Today ({date}): TV Channel, Live Stream..." every day (football: no game today says so and names the next one); parlay titles carry {{today}} ("Jan 1"; off-season: the season); parlays.free_words writes the guest's open parlay in plain words; general guides' <title> ends "| Run To Your Bets"; quarters-halves answers "What does H1 mean".
Readable before the script runs (Chris, Jan 1: "make all changes that gets my site, if I type it in on any sport, any page... it should come up first"; Google's
AI box said we had no 1st period odds): scripts/plain_text.py (replaces front.odds_text) writes a closed box on every sport's Odds, segment Odds, Matchups, Trends and
Streaks pages from today's data, prices included, a segment page's own segment first; football the week's games; Trends and Streaks only the one card a guest sees.
One job per Odds page: the main one is "{sport} Odds Today: Game & 1st Period Lines" (H1 "NHL Lines & Odds", sports.h1), the segment pages own "1st Period Odds".
Each page is named the way people type it with our name, at its foot ("Run To Your Bets NHL Odds · Updated...") and in its data (seo_text.brand_name / page_graph,
breadcrumbs on Power Ratings, Line Moves and Futures too). No week number (bowls): "This Week". tests/test_plain_text.py. Judge it by Search Console in late January.
Site name (Chris, Dec 21: Google's results read "Porkbun", the registrar's parking page it saw before launch): the home
page carries WebSite + Organization JSON-LD (seo.site_name_ld: name "Run To Your Bets", alternateName RTYB, logo, socials);
after it goes live, request indexing of the home page in Search Console. Google updates site names on its own schedule.

## AI search

llms.txt (Chris, Dec 14; scripts/llms.py, written by seo.finish next to robots.txt every build): a plain-language
map for ChatGPT, Claude and the rest (llmstxt.org format): the summary and key facts, each launched sport's hub, odds,
segment Odds pages, trends, streaks, teams, picks and conferences, Best Bets and the 20 newest live articles, the guides,
About and Pricing. Best Bets articles' NewsArticle data carries `about`: a SportsEvent (teams, start, venue, the bowl's
name; best_bets.sports_event). AI crawlers don't run JavaScript: only what's in the built page counts.

## Games on TV (a search play)

Chris, Dec 14 (scripts/tv_pages.py, tests/test_tv_pages.py, template.html .tv-*): /tv/ (tonight, every sport with a game in
the next 10 days), /tv/{sport}/, /tv/tomorrow/, /tv/bowl-games/ (every bowl still to play). One line a game, no odds (Chris:
"real simple"): "7:00 p.m. ET - Raptors at Hornets - YES Network | NBA League Pass" (each team's logo; Chris Dec 14 night: the day over the time on multi-day lists, the bowl name under the game, phones stacked); at most 2 ways to watch (tv_pages.channels:
ESPN's listing cleaned up (CLEAN), national first (NATIONAL, gold), then local, then the league's stream (STREAM: NBA League Pass,
ESPN+ for the NHL, NFL+, MLB.TV)); each game links to its matchup page. Only games where both teams have a team page (Chris, Dec 15: those are the ones with odds). Titles carry the date; ItemList of SportsEvent (channel in
the description) and FAQPage from the day's data. Linked from the footer (Run To Your Bets column: Games on TV), each Slate's
links (On TV tonight; Home: Games on TV tonight) and the channel in a Best Bets article's rail; llms.txt once built. Chris's own intro per page: content/tv/{name}.md (bowl-games.md, Dec 14), under the title. Football weeks (Chris, Dec 16; tv_pages.football_week): /tv/nfl/ and /tv/college-football/ list the week, Tuesday to Monday, from today on (nothing left: the next week), the day over the time, the full slate (Chris, Dec 16 evening: no More there); /tv/ and /tv/tomorrow/ put football last as "{sport} this week" from that day on, 5 games then a More button that opens the rest inside the same card (.tv-xtra rows, button.tv-more, Less to fold); Bowl Games stays. Every TV list shows the full team name where there's room (Miami Dolphins, South Alabama Jaguars; .tv-nm-l) and the short name on phones (.tv-nm-s). Next: the
Matchups cards' and team pages' TV chips as links.

## Futures odds (a search play)

Chris, Dec 14 (scripts/fetch_futures.py, scripts/futures_pages.py, tests/test_futures.py, template.html .fu-*): The Odds API's
outrights every 6 hours (a refresh step, about 40 credits a day): NFL Super Bowl, NBA title, NHL Stanley Cup, March Madness,
the College Football Playoff; MLB's World Series once books post it (inactive in December). No WNBA or College World Series
futures in the feed. data_feed/futures/{sport}.json (best price per team per book, the first price we saved, a daily best).
Pages: /futures/ (each sport's top 5) and /{sport}/futures/ (every team: best odds and book, implied chance, move since we
first saved it; 30 then Show all; team logos and links; FAQPage). Titles carry the year and the date. Chris's intros:
content/futures/{slug}.md (none yet). ESPN backup (Chris, Dec 14; fetch_futures.ESPN / fetch_espn): ESPN's futures feed (DraftKings, free) fills data_feed/futures/{sport}.json
(`source: espn`) for MLB, WNBA and College Baseball where The Odds API has no prices; the API wins when it has some. A weekly
scheduled task (Mondays 1:43 PM ET) tells Chris which manual files still need fresh odds. Hand-typed prices (Chris, Dec 14): content/futures/manual/{sport}.json {as_of, books, prices {team: {book: price}}}, used only
while the feed has none (WNBA: FanDuel + DraftKings; College World Series: FanDuel; Kalshi left out, a thin market, not a book);
the page reads "{books} odds as of {date}", no Move column until an `open` is saved, "(may be out of date)" after 21 days. Footer link (Run To Your Bets column) and llms.txt once the pages are built. Odds pages (Chris, Dec 15): a purple Futures pill with a gold trophy (futures_pages.odds_pill) under RTYB 101 on each sport's Odds page with a futures page, and above the books box on the Odds index.
Dec 15 redesign (Chris; College Football first, then the rest): no rank or Move column (the `open` price is still saved),
every book side by side (futures_pages.BOOK_ORDER: the majors first, the Odds page's logos; up to 7 on a computer, 5 on a
tablet, 3 on phones, data-k), Chance before them (no Best odds column, Chris Dec 15: the green outline is enough), each team's best price outlined green
(--best); phones: the team code with the chance under it. A search on sport pages (fu-q); college sports show 50, then
Show all teams; pro sports every team; no team counts anywhere. Icon pills (sport_icon, a trophy for All futures). A
right rail from 1100px: every other sport's top 3. Under the table "Odds are subject to change.", then a written section
from the day's prices (who's favored, how the playoff works: futures_pages.ABOUT, how to read the odds, the widest gap
between books on a top-10 team, the book with the most best prices, the field's total implied chance), Keep going pills,
FAQ (+ which book, do odds change after I bet). Dec 15, later: intros in Chris's pattern (content/futures/{slug}.md: "The
{event} takes place {date}, at {venue} in {city}, and listed below are the futures odds on which ... will be this year's
champion"; date and venue only where they're set: CFP Jan 25 2027 Allegiant Stadium, Super Bowl LXI Feb 14 2027 SoFi, Final
Four Apr 3 and 5 2027 Ford Field, MCWS from Jun 18 2027 Charles Schwab Field; NBA, NHL, MLB, WNBA without), Movers (once a
week of saved prices), When to bet futures. Update the dates each season. Dec 15, evening (Chris): the team column stops at 260px
and the book cells take the rest (no gap before Chance); intros for NBA / NHL (June), WNBA (expected October), MLB (October)
in his words; the written part follows VegasInsider's sections in our voice: who's favored (team names linked), How the
{event} works (ABOUT), {event} champions (content/futures/history.json: the last 10, the defending champion first, logos and
links; Chris gave the college lists, the pro 2026 champions checked: Seahawks, Knicks, Hurricanes, Brewers, Valkyries),
Movers, How to read, Why the best price matters, How futures odds move during the year (SEASON), When to bet futures,
Fast facts (FACTS), Keep going, FAQ (+ What is a futures bet, Who won last year). Add each new champion to history.json. Facts checked Dec 15 (Chris caught NHL's 82): NHL 84 games from 2026-27; the 2026 CFP's auto bids are the Power 4 champions + the top Group of Six team, 7 at-large, the top 4 ranked get byes; WNBA 50 games in 2027. Check every fact in ABOUT / FACTS / SEASON against a current source before it goes up. Logos (Dec 15): assets/books/circasports.png; the Comets' assets/logos/wnba/hou.png (futures_pages.moved: a sports.MOVES team not in the season's teams yet still gets its logo and code). Your books (Chris, Dec 15): the "Want to see your books?" box (prefs.hint_html 'futures') above each sport's table; a member's books move first in their order and the green outline goes to the best price among them (prefs_client futures(), cells carry data-bid, the source id via futures_pages.bid). Dec 15, morning (Chris): an RTYB 101 pill on /futures/ only (rtyb101 page key `futures`, data-fu-hub; admin and Worker list it: redeploy the Worker); more top padding, the phone intro at --fs-team; "Updated ..." moved under the table, then "Odds are subject to change." and "Chance is the implied probability of the best price." stacked; the phone head reads Team over Chance %; with 1 or 2 books (fu-few: WNBA, MLB, College Baseball) phones show the nickname (pro) or school instead of the code; phones keep 3 books and the books box says "don't see yours? Pick it"; the intro under the H1 is the index's 14px muted line on every futures page; a member's book logos sit on one row, then "+N" (prefs_client fitBooks, Chris's option A; the Odds index's box too); the champions table's Year column is 70px (Champion sits next to it). Arena futures box (futures_pages.hub_box, after #sportApp on every sport hub, the last block before Updated): "{prize} Odds" as the arena's own section heading (fr-sec), then Team | Odds for the top 5 at the best price (Chris, Dec 15: no chance; the full name on a computer, college school + nickname; the code on phones), each team linked, All {prize} odds; no prices saved: "No {prize} futures odds are listed at this time. Check back soon." The Comets (Dec 15): off-season, build_site.load_teams uses the season ahead when a move starts then, so /wnba/teams/hou/ is the team page now (the Sun's 2026 as Last season) and /wnba/teams/conn/ forwards to it.

Dec 20 (Chris: "a large gap at the top"): the Futures, Best Bets and TV hubs (.bb-hub) have no top padding of their own, so the
gap under the nav matches Line Moves, Picks and Parlays (about 19px phone, 23px desktop); no phone padding on .fu-top.
Dec 18 (Chris): the "Your books first" box only on /futures/; sport futures pages get a gear by the search (.fu-gear,
data-fu-books: the setup's books step for a member, Join free for a guest). Phones: once a member has picked books
(prefs_client futures() sets .fu-mine), every book shows and the table scrolls left and right, the team column pinned.

Dec 29 (Chris: "save this URL"): College Baseball's prices come from Oddschecker, read in Chris's open browser tab
(https://www.oddschecker.com/us/baseball/college-baseball/college-world-series/winner, saved as `source_url`): DraftKings, BetMGM, Caesars,
Fanatics (Borgata copies BetMGM: left out; FanDuel is blank there and its site is blocked for Claude: Chris pastes its page with Ctrl+A, Ctrl+C), only teams at +15000 or shorter at any book. Manual files can carry `as_of_by` {book: date}, shown under the table; a typed-in page's "as of" and title date are its newest set's, never
today's; the best-book lines count only teams 2+ books price. futures_pages.STORY: "What to know for the 2027 season" (update or drop it
each season).

Dec 29 (Chris): phones show every book on every futures table, for everyone: the table scrolls left and right, the team column pinned
(3 books before; the books box says to swipe; tables with 1 or 2 books don't scroll).

## Betting Tools

Chris, Dec 28 (scripts/ride_tools.py, sudden_death.py, ride_client.js -> assets/ride.js; tests/test_ride_tools.py; template.html
.lr-*; mockup artifact "Let It Ride mockup"). The hub /betting-tools/ (Chris, Dec 28: one page for every calculator;
ride_tools.CARDS / HUB_GROUPS), each tool under it with a breadcrumb and a pill row of its group; Sudden Death stays under /futures/ and
the parlay tools under /parlays/. The first night's /let-it-ride/ and /bet-size-simulator/ forward (OLD). In the footer's Resources, the
phone menu, the site map and llms.txt; ride_tools.strip puts tool pills at the bottom of every futures page (futures_pages.tools) and
Streaks page (streaks.tools_strip); the guides' Where to go next and the glossary (martingale, fibonacci-betting, paroli, let-it-ride,
flat-betting, max-wager) link them. Don't use "rollover" as a search word: on Google it means a bonus's wagering requirement. What-ifs only, never "bet this tonight".
- /betting-tools/let-it-ride/: Count wins, Hit a goal, Real streak (a team's best run on a bet, every price posted, a cash out slider), a Max
  wager field (0 = no limit) and one plain line: what's left once a book stops you (typical limits, ride_tools.LIMITS; none for a
  market: $1,000). Chris, Dec 28: never name a book or prediction market on these pages (the futures price too): "Every betting
  shop and prediction market sets its own limits, and they are always changing." Biggest rides per sport, moneylines too; in-season sports first.
- /futures/sudden-death/ (Chris named it) linked from the NFL, College Football and College Basketball futures pages (no
  calculator on them since Dec 29; a gold Sudden Death pill with the tool's icon at the end of the sport pills, no sentence, to /futures/sudden-death/#{kind}; /futures/ has it too; futures_pages.sd_pill, Chris, Dec 29): the future against rolling the moneyline. One-and-done only: never NBA, NHL, MLB. A game
  the books posted uses their price; the rest are our guess (ratings from the season's spreads, the bracket played out). NFL seeds
  come from the standings until the Wild Card games are set; a played round and a knocked-out team drop off. March Madness is a
  made-up bracket and steps aside once the real one is out: wire in the real bracket by Selection Sunday (Mar 14, 2027).
  Last year's champions: content/tools/champions.json (Seahawks, Indiana, Michigan; add each new champion).
- /betting-tools/bet-size-simulator/: flat, Martingale, Fibonacci, Paroli on your own numbers or a real team's season (bet it or fade
  it), a stop and a max wager. The next bet (Won / Lost buttons) lives on the three system pages only.
- /betting-tools/martingale-calculator/, fibonacci-calculator/, paroli-calculator/ (ride_tools.SYS): the next bet, the losing-streak
  (Paroli: winning) table, how it works, the good and the bad, and the system run on every team and bet this season (real_results; the
  numbers in the text are checked by tests/test_ride_tools.py test_systems).
- RTYB 101 keys letitride, suddendeath, betsize (the simulator and the three systems), parlaycalc, roundrobin ([data-lr-tool]); a Betting
  tools group on /how-to-use/.
- Nav and hub (Chris, Dec 29: "looks terrible, nav, etc"): Tools in the desktop menu after Stats; a Betting Tools row under it on every
  tool page, Sudden Death and the three parlay tools included (nav.tools_row, home.page current='tools:' + path), the current page gold,
  two lines on phones; no tool pills or breadcrumb on the pages. The hub opens on two gold cards built from real games every build
  (ride_tools.features: the biggest ride still alive this season, last season's Super Bowl champion both ways); Which one do I need? sits
  beside the FAQ. A new tool page's CSS only reaches the site with a refresh: never commit a built page ahead of its assets/site.css.
- Dec 30 (Chris: "its just an index page... don't need it to be sexy"): the hub is plain cards in three groups, no gold cards. The Betting Tools row is six links
  (All, Let It Ride, Sudden Death, Your Line, Bet Size, Parlays); Bet Size and Parlays carry small pills under the row for their own tools
  (nav.TOOL_GROUPS). Then each page, one by one, with him.
- Dec 31 QA (Chris): never "died", "dead" or "still alive" about a bet or a streak anywhere on the site ("get died off the site"): "ended 11/13" or "active" (tests/test_ride_tools.py WordsTest). No 21+ or
  1-800-GAMBLER line inside any page (the footer has it on every page; Chris, Dec 31: "take it off all the pages"); only the Terms page's own section and the emails keep one. Sudden Death: logos beside the team, every opponent, the table and the champion (ride_tools.sd_logo). Series Price and Your Line: inputs in a 420px column, answers at --fs-read with the
  logo ("way too big" before). Series Price opens with How a series price is made in three short steps. Your Line: "Who's at home?" (either team or Neutral) instead of setting the home edge to 0; the sport pills follow the ratings index's order.
- Next: a public second half calculator (the math only, never the plays or angles), hedge / no-vig / odds converter. (Series Price: built Dec 31.)
- Page layouts (Chris, Dec 30): inputs left, answer right, on every tool; Let It Ride has no "Each sport's biggest ride" list; Sudden Death puts last
  year's champion beside Future or roll it?; the system pages' streak table sits beside the inputs; FAQs in two columns on a computer; one text size.
- The calculators are open to everyone; a real team takes a free account (access.json actions ride-real, [data-lr-real]); a guest
  can replay the biggest ride. Data: assets/ride/{slug}.json, every build. GA event betting_tool.

## Power Ratings (Chris, Dec 29)

scripts/power_ratings.py, power_client.js -> assets/power.js, tests/test_power_ratings.py, template.html .pwr-*; canvas "Power Ratings".
100 = an average team; the gap between two teams = the point spread on a neutral court. Power = half "how good the books think they
are" (closing spreads, 21-day half-life; gold) + half "how good they've really been" (final margins capped at 20, NBA 40 / NFL 60 days;
purple). Never write "ahead of the line" (it confused Chris). Total = points a team adds to or takes off an average game (both teams
add up; never "split the middle"). One home edge a league (a team's own made it worse). Tested: it misses the final margin by 11.2 (NBA)
/ 10.1 (NFL), the closing line by 10.8 / 9.6: a tool to read a line, never a pick by itself.
- Pages: /power-ratings/, /nba/power-ratings/, /nfl/power-ratings/, /betting-tools/make-your-own-line/ (never name a book),
  /betting-guides/power-ratings/. In the sport row after Teams ("Ratings" on phones; sports.RATINGS_SPORTS). Footer: Power Ratings under
  Trends & Stats; the single calculators are off it.
- A sport's page (Chris's QA, Dec 29 night): pills Spread | Totals. Spread: the board (15 rows, phones 10, then Show all), movers 5 up / 5 down
  with arrows (no bars), who keeps beating / missing the spread (say "points a game"). Totals: every team (Total, Books early, Books now, Really
  played, Over-Under; phones: Total, Books now, Over-Under), Most points added | taken off, How do totals work? (a real game), Where the books
  missed on totals. No Build a Total. Say "100 is the baseline", never "an average team"; "Right now, the average NBA game is 224.3 points".
- The day's games (football: Tuesday to Monday) never come down: our number is the one from that morning, the books' is the closing line. Ratings count games through yesterday, so nothing moves during the day. A tap opens the game in Make Your Own Line
  (#nba:hou:lal) on the same numbers (power_ratings.parts).
- Team pages end with the season chart (team_block): two lines, tiles, "The spread said... They've really...". Numbered notes come from
  content/power-notes/{slug}.json ({team: [{date, label, text}]}): only notes Chris has approved.
- Dec 30 rebuild (Chris: "our spreads look too small... give it another run"): College Basketball, College Football and WNBA joined (WNBA: its final
  ratings until May). The old fit held teams back too hard (`hold` 2 -> 0.5, college basketball 0.25; blowout cap 20 -> 30 / 40): spreads ran
  23% to 39% short; a point here is now a point on the closing line (tested on 3 seasons a sport, CFG). A gap of 3+ points to the books is no
  edge (NBA 526-536, NFL 88-92, College Basketball 875-782, College Football 318-291, WNBA 125-125). The sport page: the table
  (one type size), beside it the day's spreads (Ours | Books) and Biggest movers (Open | Current, Up | Down pills, every team, the table's own
  number); under it the words and FAQ side by side. Totals: Points added, Game average, Over-Under. No "The books don't always get it
  right" section (two sentences instead), no How to read it box (RTYB 101 page key `power`). Index: cards read NBA / College Basketball, full
  team names on a computer, "All NBA teams". "Confs" leaves the phone row where a sport has ratings.
- The moneyline (Chris, Dec 31: "show users how the lines are made"; "keep the baseline of 100 consistent, and then teach people about
  probabilities and money lines on those pages too"): NHL joined on the same 100. Hockey's ratings are fitted on the no-vig moneyline (75%) and
  the goal margin (25%, overtime = 1 goal); 25 points = 1 on the log-odds scale, so a point is about 1% of win chance in a close game; no
  offense / defense there, Chance to win and Fair price instead. Spread sports turn a gap into a chance with a bell curve (CFG sd: NBA 12.75, NFL
  11, NCAAB 11.5, NCAAF 14.25, WNBA 12; three seasons of closing spreads vs no-vig moneylines, about 1.4% off). Every sport's page has two cards
  (power_ratings.lesson): "Why are the Senators -195?" (the day's game we're closest to the books on: ratings, gap, home edge, chance, fair price,
  the books' cut) and the gap / spread to moneyline chart. Puck line: by_two, fitted on 3,134 games. Make Your Own Line shows the moneyline
  everywhere, the puck line for the NHL. No edge: 5+ points off the books went 211-319. The test records stay in CFG and here, never on the pages (Chris, Dec 31: "we don't need to show those records"); the numbers are called projected spread / moneyline / total.
- Series Price (Chris, Dec 31: "if the Spurs were to meet the Knicks in the finals right now... you could also just say it's a guesstimate"):
  /betting-tools/series-price/ (scripts/series_price.py, the [data-pwr-series] part of power_client.js, tests/test_series_price.py). NBA, NHL, WNBA:
  two teams, their ratings, home court (the better record unless changed), best of 3 / 5 / 7, games won so far; the projected series price, one
  game at each building, how long it goes. In the Betting Tools row, the hub, the three futures pages (futures_pages.series_pill), the ratings pages'
  Keep going, site map, llms.txt. Checked on 51 real NBA / WNBA series (favorites said 75% / 67%, won 70% / 71%); 2026 Finals ours -195, books -205;
  none of it on the page.
  Jan 2 (Chris: "the projected series prices seem ridiculously high... look at past and see how they weigh it"): MLB joined, and a series has its own numbers (series_price.SERIES), not the
  ratings pages': a 90-day memory, title odds (NBA, WNBA 75%, NHL half, MLB none) and a bigger playoff home edge. Checked on 98 real series (covers.com's closing series prices): off by
  4.7 points of win chance in the NBA (was 9.1), 5.6 NHL (9.3), 2.5 MLB (3.9). The series math was never the problem. Baseball's orders: 2-3-2, and the Wild Card all at one park. College Baseball later.
- College Baseball (Chris, Dec 31: "last year's ratings for power conferences"; CFG `only`): /college-baseball/power-ratings/, the 63 SEC, ACC, Big 12 and Big Ten teams, 100 = the middle
  of those; the open rating (Mar 6), the final and the change; the moneyline like hockey, a run line (-1.5) in Make Your Own Line, runs for totals. Words per moneyline sport: CFG `w`. Not rated: the starting
  pitcher. Off-season pages say Final instead of Current. Books' prices count 60%, scores 40%, tested on 851 games.
- MLB (Chris, Dec 31: "I want to get MLB up there"): /mlb/power-ratings/, in the MLB nav, on the index and in Make Your Own Line; the final 2026 ratings (playoffs included) until the 2027 season has enough games.
  Priced on the moneyline like hockey: books' prices 80%, scores 20%. Tested on 6,456 games, 2024 to 2026: 3.7 points of win chance off the books; 6+ points off them went 520-738, so never a pick. Not rated: the starting pitcher.
- The index (Chris, Dec 31; HUB_ORDER): in season first, NBA, NHL, College Basketball, NFL, College Football, College Baseball, WNBA, MLB; links read "All NBA Power Ratings" (phones "All NBA").
- Preseason ratings from futures (Chris, Dec 31, on hold: "we could hold off on that for now"): title odds line up with our ratings (Dec 31: MLB 0.91, NHL 0.90, NBA 0.86, NFL 0.77, College Baseball 0.65 against last season's final).
- Table lengths (Chris, Dec 31): pro sports show every team on a computer (phones 10, then Show all teams). College opens on the top 25 (phones 10), then
  10 more a tap, with a conference dropdown and Find a team that drive both the Spread and Totals tables (power_ratings.finder, data-pwr-col); a picked
  conference shows all its teams with their national rank. The day's games: 10, then Show all. College's "Why is ...?" card uses the best teams' game
  among the ones we're close to the books on.
- Names (Chris, Dec 31): pro teams read in full on a computer (Boston Celtics) in the tables and Biggest movers, the code on phones; the day's games use the codes; college the school.
- Totals (Chris, Dec 31): every sport's Totals view has two cards (power_ratings.total_lesson): "How a Total (Over-Under) Is Made" (the average game, what each team adds or
  takes off, the projected total, the books') and "Same team, three different totals". The words start "We always start with the average score". The table's sort
  reads Highest | Lowest (plain words here, never cute ones). Biggest movers: Open | Current ("Now" on phones) | Change, the note "The open rating is from the start of the 2026-27 season."
- Today's matchups (Chris, Dec 31; power_ratings.tonight, .pwr-day): the box beside the table is never "Tonight's spreads": Today's / Tomorrow's / This week's matchups, a
  Spread | Total toggle (NHL Moneyline | Total) that opens on the page's own view, columns RTYB | Odds (current odds), both teams' logos, the favorite first and bright; the codes in every sport on every device, no final scores (Chris, Dec 31, evening).
- Next: 1Q / 1H Premium pages (the RTYB Edge), notes in admin, "where the books got it right and wrong" in each Season in Review (Chris, Dec 29), the Edge as an info icon in the Analytical persona (never picks or
  counts toward Stacked until it proves itself), last season's final rating as the start of a season.

## About page

/about/ "Why Run To Your Bets" (Chris, Dec 8; project "About RTYB"): Chris's own story in his
words, content/about.md (front matter title / description / lead), scripts/about_page.py in the
Betting Guides' article style. Linked from the footer (Run To Your Bets column, first) and the
avatar menu ("About RTYB", Chris Dec 11). Live (Chris, Dec 10): his "About Run To Your Bets" (lead "Simplicity is underrated. So is getting paid by
the 2nd quarter."), every feature and guide linked inline, "## Where to go next" pills (Betting Guides, Glossary,
The Running Tab, Trends, Pricing); `status: hidden` in the front matter hides it again. Dec 11 (Chris): his edited text, a gold icon tile on each section heading, "How the data works" as 6 cards (a bullet's bold name is the title; text starts with a capital), one pull quote after "Your bets, your rules" (about_page.QUOTE, no name under it; a card with a gold border, light mode a thick gold left bar and dark ink, never an underline, Chris Dec 11), Chris's email as a mailto link (gold, light mode purple), Free and Premium as plan cards, and a sticky right rail from 1100px (Jump to, Free or Premium, The Running Tab, Where to go next; the story's own Where to go next hides there); under 1100px no rail. Tokens --fs-ab-h / --fs-ab-quote / --fs-ab-card; light mode: gold tiles with dark ink, the quote dark with a gold underline. Next: a how-to for each feature under "How to use each feature"; the welcome
emails link to it.

## How to use (RTYB 101 page)

/how-to-use/ "How to Use Run To Your Bets" (Chris, Dec 11; scripts/howto_page.py, template.html .ht-*): every page's
published RTYB 101 walkthrough on one page, the same words as the pills (content/rtyb101.json). Sport pills (hidden until needed, Chris Dec 11: content/rtyb101.json howto_sport_pills; All sports +
sports.LAUNCHED; #slug in the URL) fill {sport} / {seg} / {line}, point each card's Open link at that sport's page (All:
the index page, else the first launched sport), filter the tips and hide Conference pages for pro sports; an odd card
out spans the row. Groups by how you bet (Chris, Dec 11): Start here (Pick your sport, Find a play, Get the best price), Before you bet (Sport home, Odds, Matchups), Find a play (Picks, Trends, Streaks, Due Factor), Do your homework (Stats, Splits, Day of Week, Combos), Teams and conferences. Desktop rail from
1100px (sticky): On this page, RTYB Tips (every page's tips; Chris Dec 11: not CD's Tips), Learn the bets, Free account, The Running Tab; under 1100px
the tips are a swipe row under Start here and the rail hides. Advanced (free): content/rtyb101.json `advanced` {sport:
[{title, text, live}]}, a sport's section only with a live angle. `howto_live` (true since Dec 11, Chris: live) indexes it and puts it in the sitemap; false hides it again. ItemList of HowTo data. Once live, the same flag turns on the About rail's teal "New here? RTYB 101" box (about_page.howto_box) the phone menu's teal RTYB 101 item under Betting Guides (nav._howto_item), and the home page's first-visit card under the product line (front.rtyb101_intro: shown until opened or closed, localStorage rtyb101-intro). Next: admin editing for Advanced.

## Best Bets (replaces Preview)

Chris, Dec 13 (scripts/best_bets.py, scripts/best_bets_draft.py, scripts/betfade_client.js in assets/access.js,
template.html .bb-* / .bf-*, tests/test_best_bets.py): one article per game. Content first (Chris, Dec 13 evening): the
Run To Your Bets Betting Staff analyzed all the numbers and simplified them, the story and the script, not just data,
SEO-focused; CD is the author ("By CD · With the Run To Your Bets Betting Staff"), never "CD's picks". Sections: Quick
Summary (the staff's lines + "Our lean" from the first bet), Our Best Bets, Beyond the Numbers (the `take` field: the
story; required to publish), The Numbers Behind Our Lean (`angle`), Odds, Trends, the "How we build Best Bets" line. Headlines "{Away} vs {Home} Best Bets, Picks & Predictions: 1st Quarter & 1st Half (Dec 13)".
Preview is retired (site_settings PREVIEW_LIVE false): every /preview/ and /{sport}/preview/ page, /on-tap/ and
/daily/ forward to the Best Bets hubs (build_site.retire_previews); the admin's Preview tab is hidden.
- Files: content/best-bets/{id}.json, id {sport}-{date}-{away mu}-vs-{home mu} (status draft | live | down; headline,
  dek, take, angle, bets [{seg, mk ats | ml | total, side away | home | over | under, line, price, u}], bf_off, image
  {v, focus, alt}, go_live, show kickoff | none | ISO, pin, team_pages). Settings content/best_bets_settings.json
  (cap 6 a day, take_required, draft_days 2, draft_time 08:00). Images assets/best-bets/{id}/400, 800, 1200.webp and
  1200.jpg (the share image), cut to 1200x630 around CD's focus point in the admin.
- Pages: /{sport}/best-bets/{away}-vs-{home}-{date}/ (the article, indexed, NewsArticle data, author CD from RTYB),
  /{sport}/best-bets/ and /best-bets/ (Picks | Best Bets tabs, sport pills, the newest featured, today's, past with
  results; empty: "No {sport} Best Bets available at this time." + Picks / Trends links), /best-bets/cd/ (CD's page:
  record, units, win rate, record by market). Picks pages carry the same Picks | Best Bets pills (Chris, Dec 13: option C4,
  two pills with icons, a ticket and a star, the page you're on gold-outlined on a soft gold fill; light mode dark text). SEO files
  content/seo/best-bets.md and {sport}__best-bets.md. Footer: Best Bets in the Run To Your Bets column.
- The article: label, H1, dek, the byline (By CD, linked to /best-bets/cd/, with the Betting Staff), CD's image (else
  both logos), Quick Summary, Our Best Bets (free; "Odds are subject to change."), Beyond the Numbers, The Numbers
  Behind Our Lean, Odds right now, Trends & Streaks (one free, the rest a Premium card to the matchup
  page), the How we build Best Bets line, Keep going pills; rail: the game, the Best Bets record, more of
  the sport's, The Running Tab. Bets are graded after the final at the posted line and price (best_bets.grade_bet / units).
- Home and every sport hub: Today's Best Bets (front.best_bets_row, .fv-bb under The Big Numbers): live articles
  from go_live until kickoff (or show's time; show none: hubs only), pinned first, then soonest start, 3 cards
  (phones too: all 3 with their images, Chris Dec 15), "All N Best Bets".
- Bet it or fade it (why bet / fade each team, Over / Under) was built and taken down the same night (Chris, Dec 13:
  "wasn't what I was thinking"): no section on articles, team or matchup pages, no {slug}/betfade.json, no admin
  checkboxes. best_bets.bf_items stays only as part of the drafter's packet (the teams' strong and weak rates).
- Admin opens on an Admin pill (Chris, Dec 14): a blank Dashboard for now; the other tabs follow and wrap to a second row.
- Admin, Best Bets tab (ops-n2viaz/bestbets.json every build + Worker /bestbets/list): the queue (Today, Tomorrow,
  Next 7 days, Scheduled, Live, Graded; sport pills under them, All + each sport with its count, Chris Dec 13; Suggested / Drafted / Needs Beyond the Numbers / Scheduled / Live), Write one (blank) or
  Draft with AI (draft.yml with a game), the editor (headline, summary, image upload with focus point and alt text,
  Quick Summary, Beyond the Numbers, up to 3 bets with the best line and price filled in, The Numbers Behind Our Lean + Redraft,
  Publish now / Schedule, on Home until kickoff / a time / not at all, Pin, Hide from Home, Take down), settings.
  Publish needs a headline, a bet and (take_required) Beyond the Numbers; the Worker checks it too. Admin theme: Auto | Dark |
  Light (localStorage rtyb-admin-theme). Worker: /bestbets/list, /save, /image, /draft, /settings (redeploy after
  changes: cd worker && npx wrangler deploy).
- Every market in the bet builder (Chris, Dec 14): each segment's spread, moneyline, total, team total (side away / home + ou),
  BTTS (yes / no) and 3-way (away / draw / home), and the Full Game from every book (best_bets.full_game_row: the line most
  books post, the best price at it). Graded by best_bets.grade_bet; the Worker's bbClean checks the same (redeploy it).
- Tale of the Tape (Chris, Dec 14; best_bets.tape_block, template.html .bb-tape-* / .bb-conf*): after Beyond the Numbers, both
  teams side by side this season before the game: record, the game's spread and Over, each first segment's spread (NHL:
  moneyline) and Over; college adds conference / non-conference records and a card per conference linking its page. A bowl's
  label is its name, never ESPN's postseason "Week 1".
- Redraft (Chris, Dec 14: "the numbers behind our lean never worked"): the packet carries the posted bets (best_bets_draft.bets_of, `our_bets`) and The Numbers Behind Our Lean is written as the case for them; a live article can be redrafted (only the angle changes). Admin polls /bestbets/list until the redraft lands and fills it in; Save and Publish wait until then (a save in between used to wipe it).
- QA pass (Chris, Dec 14 evening): cards have no "Our lean" line; the byline is "By CD" over "RTYB Staff" (no CD circle; Chris, Dec 14: "if I tell you, this trumps the rule");
  "The Best Bet(s)" (no Free pill, no odds note): the team's logo and full name, the price right after the bet; Tale of the Tape's note
  without "Percentages leave pushes out"; Odds right now in the Matchups card's cells (one mc-grid per segment, best line and price);
  Trends & Streaks as list rows (best_bets.ts_items: the best trend, the best streak, in turn; 6 rows; config access.json bb.trends:
  guest 1, free 2, the rest Premium stand-ins [data-pv], access_client pageType 'bestbets'); the rail: the game, the 3 latest Best
  Bets (any sport), The Running Tab (no record card). Best Bets pages: title, a short line, then Picks | Best Bets, sport pills, today's
  cards (none: one plain line "No Best Bets available at this time. Check back on game day.", no card, no Picks / Trends pills; Chris Dec 15),
  every past article ever published (6, then More; phones 3, then More by 3, Chris Dec 15), then the record (record_block: record, units, win rate, by market; no graded-line note, Chris Dec 15) above
  the Updated line and the About.
- Dec 14, night (Chris's QA): "by CD" in italics (no gold underline); The Best Bet: a 44px logo, the bet at section size, a
  "Best odds →" pill to the sport's Odds page; Odds right now cells bordered; no "How we build Best Bets" line; Trends & Streaks
  chips carry the site's Trends / Streaks icons (best_bets.ts_chip); the rail's Latest Best Bets: sport · time, then logo Team vs
  logo Team. CD's page: "CD | RTYB Betting Staff" (no circle, no line, no rail), sport pills, the stories 3 a row (6, then More),
  then the record, then About CD. Headlines lead with a bowl's name (best_bets_draft.bowl_name; admin bowlOf). Admin: "When it
  goes live: Right away | At a set time"; a warning when The Numbers Behind Our Lean was written before the bets (drafted.bets);
  a format bar over Quick Summary, Beyond the Numbers and The Numbers Behind Our Lean: **bold**, *italic*, ++underline++,
  ==highlight== (daily.inline renders them site-wide). Refresh: a Best Bets-only push starts a normal (not full) build right away;
  the AP polls are fetched on the first run of each hour.
- Pace (Chris, Dec 30, for now): keep the football / bowl articles as planned, plus 1 daily sport a day (NBA, NHL or College Basketball), posted the day before when lines allow, each with a real angle.
- Drafts: OFF since Dec 16 (Chris: he picks the games later; settings auto_draft false, also the default); Draft with AI
  in admin drafts the game he picks. When on, the refresh runs best_bets_draft.py after the build (from draft_time ET): today and the next draft_days
  days' best games by the queue's score (trends, Line Check moves, bowls), up to cap per day, 2 a run; the headline is
  made in code, Claude writes the dek, the Quick Summary, Beyond the Numbers and The Numbers Behind Our Lean in the
  staff's voice (content/best_bets_writing_guide.md); a redraft keeps the bets, the image and a written Beyond the Numbers.
- Quick publish (Chris, Dec 18: an article took 50 minutes behind a full refresh): .github/workflows/bestbets.yml runs
  scripts/publish_best_bets.py on any push to content/best-bets/ or assets/best-bets/: only the Best Bets pages
  (build_site.write_best_bets, BB_DIRS) and seo.finish(only=...) for those pages and sitemap-news.xml, about a minute,
  then Publish site (pages.yml's workflow_run list). Home's and the hubs' rows, the sitemaps and llms.txt come with the
  next refresh.
  Dec 30: a refresh that started before an article went live used to put its older /best-bets/ page back over the new one; its push
  step now rebuilds the Best Bets pages when the rebase brought in newer articles (refresh.yml, `built` / `newest`).
- Analytics (scripts/betfade_client.js, the old name): GA on every page; articles send best_bets_view and
  best_bets_click, cards best_bets_card.
- Post at the line now (Chris, Dec 23: a reader caught Mavericks +3.5 posted after the line flipped): admin shows "The best line
  now" under any bet whose line or price moved since the draft (Use it); Publish now swaps in the line and price now and asks for
  a second click, then saves lines_at. A scheduled article takes the best line at the first build after go_live
  (best_bets.lock_lines in build_site.write_best_bets; never after kickoff or 6 hours after go_live); a spread or total that moved
  more than 2 points (LOCK_MAX) or across zero is held: back to draft with `held`, a Telegram alert, "Held: the line moved" in
  the queue (tests/test_best_bets_lock.py).
- The record is back on the Best Bets pages (Chris, Dec 23; best_bets.SHOW_RECORD_HUB): a small Results-style card (max 560px)
  at the bottom above Updated: All Best Bets then each sport (a sport's page: each segment), Record | Win % | Units (units hidden
  for guests), a line under it; cards and CD's page still follow SHOW_RECORD (off). /best-bets/'s About heading: "How to Read RTYB
  Best Bets". Yesterday's Results is at most 640px wide on a computer (Home and arenas).
- No record anywhere (Chris, Dec 16: "just editorial content that we're trying to hook people with... images and my thoughts"):
  best_bets.SHOW_RECORD False hides the record block on /best-bets/, the sport hubs and CD's page, and the W/L result on
  past cards; the SEO text has no grading section. Bets are still graded in the data (record() / grade_bet), so
  flipping SHOW_RECORD brings it back.

## Run It Back (last night's report)

Chris, Dec 15 (scripts/run_it_back.py, scripts/fetch_espn_pbp.py, tests/test_run_it_back.py, template.html .rb-*): last
night's games, every sport with lined finals, by the Run To Your Bets Betting Staff (never CD). Not "The Morning Run"
(not morning for everyone). Opens "Missed yesterday's action? Let's run it back." Code finds the stories, no AI guessing:
Easy money (biggest covers), Bad beats (spread or total missed by 1 or less, or flipped in the final 2:00), Dogs that barked
(+120 or longer won outright), Totals (missed the most), Wild swings (1st half vs 2nd half, a comeback from down at the half,
NHL 4+ goals in the 1st period and 1 or fewer after), Late drama (NHL goals in the final 2:00, OT winners, empty-netters, and
what they did to the puck line or total, from data_feed/nhl_shots, scorer names from nhl_pbp's `n` going forward;
basketball and football's final 2:00 from ESPN's summary: data_feed/pbp/{sport}/{night}.json, fetched each refresh), the
night's top players (ESPN leaders), and a summary line per sport (favorites ATS, Overs, dogs straight up). Claude writes the
headline, the summary and 2-3 lines per sport from those facts only (every number on the page is code's); the closing
block is the top Hot right now card + "Today's picks are up" (no picks record, Chris Dec 15). content/run-it-back/{night}.json
(status draft | live | skip | redraft; facts saved with the draft); drafted from 6:30 AM ET once every lined game of the
night is final (refresh's drafts step, ANTHROPIC_API_KEY); nothing goes live until Chris approves it in admin's Run It
Back tab (Worker /rib/list, /rib/save: redeploy the Worker); Redraft rewrites the words on the next refresh. Pages:
/run-it-back/{night}/ (live only) and /run-it-back/ (archive); Home's Yesterday's Best card gets a "Run It Back →" pill
once that night is live (front.rib_pill). Past nights (/run-it-back/, Chris Jan 1, replacing Dec 16's list of dates; run_it_back.archive_body): the latest night on top, then two columns with each night's headline and sports, 10 then More nights, a date box, the 4 newest weekly recaps and Where to go next. Yesterday's Best (front.best_day, Chris Dec 16): up once every booked game of the night is final and never before 12:01 AM ET, down at noon ET ("12 to 12"). Dec 16 (Chris): the icon-logo is the logo's stopwatch running backwards on a sky-blue tile
(run_it_back.ICON / icon(); --rib #38BDF8, --on-rib, --rib-bg: Run It Back's color only, never anywhere else). The page: the normal nav plus
row 2 (run_it_back.row2: Run It Back · Latest · Past nights), then the icon + "Run It Back · Tuesday, Dec. 15" in yellow (the H1,
--chip-gold-text), the lead, the headline (h2), the dek, "By RTYB Betting Staff", then the sport pills, abbreviated (NBA, NHL, NCAAB,
NCAAF). The archive uses the same top. One CTA (Chris, Dec 16; run_it_back.cta, template.html .rb-cta): the sky-blue icon, RUN IT BACK, "View Betting Recap", an arrow;
under Yesterday's Best's rows (home_pill) and inside each sport's Yesterday's Results card under its rows (front.rib_cta, opening at
that sport's #section; not on football's week results). No big card on Home. Next: going live on its own after the last final
once checks pass (Chris, Dec 16), and Home's own card (option B on the canvas) if Chris picks it. Dec 14 was drafted in session for review (not approved); the first live one
is Dec 15's (Chris). College Baseball has no clock (no late plays); MLB when its season starts. Dec 15, afternoon (Chris walked NHL, NBA and college hoops game by game; content/run_it_back_writing_guide.md is his
voice and rules): each sport opens with the Results box (front.result_rows, frozen in facts.results, segment pills), then
1-3 paragraphs in his voice, then quick lists (Pairings: Favorite / Dog + Over / Under by name; Boat races: won every
segment; Day of Week: a team's straight-up record on that weekday, 4+ games at 80%+, and its next game that weekday), then
only Bad beats, Dogs that barked and Late drama as cards, then Results / Combos / Day of Week / Due Factor links. Facts
also carry the day before's summary, came up short (led the half by the spread, didn't cover), 2nd-half collapses and
surges (COLLAPSE / SURGE_*), the first-segment winner that lost; NHL: teams that scored in the 1st, the matinee (before 5
PM ET), comebacks from 2+ down, held on, road wins, shootouts; college: Power vs the rest, conferences with a side at 75%+
over 3+ games, ranked teams that lost or didn't cover, Big Monday / Super Tuesday from January. Football is weekly: one-offs
for a single game or bowls, the big recaps on Sunday (college) and Monday (NFL); MLB, College Baseball and WNBA daily.

## Betting Recaps (Chris, Dec 21)

scripts/recaps.py, tests/test_recaps.py, template.html .rc-*: a weekly recap per sport in the writer's words (Chris talks it
through, Claude writes it in his voice; positions spelled out on first mention). /recaps/ (each sport with a recap: its newest
full width with the week's numbers, the next ones as cards, "New every week: ..." from SCHEDULE), /{sport}/recaps/ (by season)
and /{sport}/recaps/{season}/week-{n}/ (the season the games start in: 2026 for the NFL's January games). Content:
content/recaps/{slug}/{season}/week-{n}.json {status draft | live, season, week, end (the Monday), headline, dek, author
cd | dj | staff, published, image {file, alt}, body}; only live ones build. The body is Markdown (## sections) with block lines
[[results]] (1st Quarter / 1st Half / 2nd Half / Game pills; Week and Season columns: SU and ATS by favorite-underdog and
home-away, Over-Under, Chris's old recap table), [[dogs]] (outright underdog wins, posted moneyline), [[links]]. Photo:
assets/recaps/{slug}/{season}/week-{n}.jpg (1200x630), on the article and the featured card. Footer (Picks & Parlays), site
map and sitemap-news. Schedule (Chris's plan, Dec 21): NFL Tuesday mornings first; NBA, NHL, College Basketball and College
Football to follow.
Dec 21, evening (Chris): sections are ## headings (purple, --fs-ab-h); player names bold, one team linked per section; more
blocks: [[season]] (segment pills; favorites, road / home favorites, home underdogs ATS and straight up, home teams ATS,
Over-Under, record and %; "View more {sport} stats") and [[due]] (the last 5 weeks, favorites ATS and Over-Under, the winning
side green or red; "View the Due Factor"); Dogs that barked as logo cards across the row. Admin's Recaps tab (Worker
/recaps/list, /recaps/save, /recaps/image: redeploy the Worker): every sport, New recap (sport, season, week, the week's last
day), headline, summary, byline, a photo cut to 1200x630 (WebP 400 / 800 / 1200 + 1200 JPEG in assets/recaps/{slug}/{season}/
week-{n}/, image {v, alt}), the text with block buttons, Save draft / Publish / Update / Take down (a taken-down recap's page is
removed at the next build, recaps.stale_dirs).
Season recaps (Chris, Dec 21, built the same night; MLB and WNBA 2026 Season in Review drafted as drafts, by CD): in the same section, /{sport}/recaps/{season}/{kind}/ with kind
early-season, midseason, all-star-break (NBA, NHL, MLB), stretch-run, playoffs / bowls / march-madness, season-review; the season
is the year it starts (2026-27 NBA under 2026). The archive shows each season's season recaps above its weeks; admin gets a Type
(Weekly + week number, or a season recap). Built with it: every sport's own segments in the boxes (recaps.SEGS: 1Q, 1P,
1st Inning, First 5, 1H, 2H, Game; YRFI-NRFI row; baseball favorites by the moneyline and "Run Line", NHL "Puck Line"); a season
recap's Results box is Regular Season | Postseason (no Dogs or Due Factor); /recaps/ lists every launched sport (one with no recap
yet: "First recap coming soon: {SCHEDULE}"). Season review blocks (Chris, Dec 21 night: "a leaderboard box... best and worst
teams... the longest streak, good and bad... pitchers... day of the week, combos... a fun fact... did the reg season translate"):
[[leaders]] (best / worst team per market by units, segment pills, 10+ games), [[streaks]] (longest wins / losses / covers /
non-covers / Overs / Unders, with dates), [[pitchers]] (MLB starters, 15+ starts: best / worst moneyline, best Under / Over /
NRFI, the team's record in his starts), [[dow]] (favorites SU / ATS and Over-Under by weekday, 55%+ shaded), [[combos]]
(favorite or dog won x Over or Under), [[facts]] (biggest upset, cover, Over, Under, with OT / extra innings), [[playoffs]]
(each playoff team's regular season vs playoffs, SU and ATS, the champion first); admin has a button for each. Next: every sport's weekly recap (NBA Tuesday, NHL Sunday, College Basketball Power 5
Monday, College Football Sunday / bowls), each sport's own segments in the Results / Season / Due Factor boxes (today football's
1Q / 1H / 2H / Game), Mon-Sun weeks for daily sports, and spots on the NFL page, Home and the sport menu row.

Home and arenas (Chris, Dec 21 night; canvas "Betting Recaps on Home and arenas: 3 looks", option A; recaps.home_row,
front.recaps_row, template.html .rcx-*): a Betting Recaps section after Yesterday's Results (Home, every arena; an off-season
arena under Champions, where its Season in Review lives). Always exactly one Run It Back card (the newest live night in the last
7 days, sky blue, the night's sports as chips; an arena only when that night had the sport, opened at #{slug}), then photo cards:
Home each sport's newest recap, NFL first, then the rest by date, 4 shown then More (7 in all); an arena the sport's 3 newest.
4 across on a computer, every card the same shape however many there are (Chris, Dec 22: no cards on their side), 2x2 on phones. Nothing live: no section.
The recap page's photo floats right of the opening text (Chris, Dec 21: "float to the right is better"): from 760px, 42% wide up to 380px; boxes, tables and headings start under it; phones: the screen's width.
Weekly blocks (Chris, Dec 22: "team of the week... back-to-backs... streaks going into this week... top 25... anytime one of my
best bets wins"): [[bestbets]] (the sport's live Best Bets that won that week, wins only, no record; linked), [[b2b]] (the second
night of a back-to-back: every team / against a rested team / both tired, SU, ATS, O-U once a game; NBA, WNBA, NHL, College
Basketball), [[hot]] (active runs of 5+ going into next week: wins / losses, covers / non-covers, Overs / Unders, game and first
segments; a tie or push ends a run; 8 cards), [[top25]] (college: ranked teams SU / ATS and the ones that lost, from ar / hr).
NBA weekly (Chris, Dec 22): Tuesdays, Tuesday-to-Monday weeks from the Oct 20 opener (Week 9 = Dec 15-21, drafted Dec 22); the
intro says the cadence, then team of the week, games played, back-to-backs, Best Bets that cashed, streaks going in.
Dec 22 (Chris, from Home on a phone): the Home / arena cards drop the summary line, the headline is one line on a computer (two on
phones), every card reads "View the recap", "All recaps" sits at the bottom left (rcx-foot, with More), the Run It Back chips
spaced out; no Run It Back button or strip under Yesterday's Results when Betting Recaps below opens with the Run It Back card
(front._no_rib). /recaps/: sport icons on the pills and section headings, a longer intro, "All {sport} recaps" at the bottom
left of each section, cards with "View the recap". Run It Back's <title>: "Run It Back: Dec. 21 Betting Recap: {headline}" (the
address stays /run-it-back/{night}/).
College Basketball weekly (Chris, Dec 22): Mondays, Monday-to-Sunday weeks (end = the Sunday; Week 1 ends Sun Nov 8, so Dec 14-20
is Week 7), by Donovan James; no back-to-back block (college has almost none). Recap schedule from Dec 27: Sunday NHL + College
Football, Monday College Basketball, Tuesday NFL + NBA; the Running Tab newsletter goes out every Thursday, the first Thu Jan 7 (moved from Dec 31, Chris Dec 28: the footer address, a UPS Store box, comes first; the Beehiiv identity check was done Dec 15); socials launch Sun Dec 27.
Sport pills on phones (Chris, Dec 22: "I don't want to see 3 lines of pills"): sports.pill_name (NCAAB, NCAAF, NCAA Baseball on
phones; Futures pills the league names, All), no icons in phone pill rows, 6px 11px pills, 6px gaps: two lines at 375px.
Home recaps QA (Chris, Dec 22 afternoon): 4 cards only (no More); the Run It Back card's tile reads RUN IT BACK under the
icon, the night ("Monday, Dec. 21") under it in sky blue, the headline cut at its first comma (one sentence); every card's
label (NFL · Week 15) in --chip-gold-text and "View Recap →"; All Recaps to /recaps/.
Recap article QA (Chris, Dec 22): the H1 is "{sport} Week 15 Betting Recap", the headline an H2 under it; the photo floats left;
the Results, Season and Due Factor boxes open on the first segment (1st Quarter, 1st Period, 1st Inning...); Results and Season
cells read "9-6-1 (60%)" (53%+ green, 47% and under red) with a % | Units pill (units from the first side at the posted price,
tally's c['u']; the Units pill hidden for guests, .rc-ubtn in access.json); Due Factor: Week | Home | Favorites ML | Favorites ATS |
Over, rows 15, 14, 13..., each cell green when that side took the week, red when it lost it.
Season review QA (Chris, Dec 22): Leaders put the chip and team on one line and the record under it (no wrapping); baseball's
Game pane adds the 1st inning's NRFI / YRFI cards; Starters add Best First 5 and Best YRFI; Day of Week and NRFI by month color
the % text (pc_cell), never fill the cell; Playoffs get segment pills (Game first) and every market (SU, ATS, Over, NRFI) for the
regular season and the playoffs; [[futures]] puts the sport's futures box (futures_pages.hub_box) inside a recap.
Recaps in gold (Chris, Dec 22: "too much purple"): the recap H1 and its ## headings are --chip-gold-text (light mode dark ink, gold
underline); team links stay purple. Due Factor in recaps is a cell grid (centered, narrow week column, an even week gold, res-push).
/recaps/ is small cards like Home's (newest published first, any sport; Chris, Dec 29), Every recap by sport pills, then Coming next (SCHEDULE)
for sports with none. Home's Run It Back card has no sport chips.
Off-season arenas (Chris, Dec 22): no Best Bet of Last Season or Season in Review sections (the recap covers it); [[awards]] puts
the arena's Run To Your Bets Awards (offseason.awards) inside a season recap (MLB and WNBA reviews, after the Leaderboard).
Recap QA (Chris, Dec 27): no hover highlight on the Best Bets that cashed boxes; Due Factor's text sits above its table (every sport), with streaks
counted past the table's 5 weeks; the closing section gets a real heading ("The quarterfinals have arrived") and the week's game count, never a plain "Up next" on a big week.
NHL recap QA (Chris, Dec 27, every sport): the Results box has its own heading ("Week 13 by the numbers"); a "## Label: Team" heading draws as the
label, then the team under it, smaller, with its logo and link (recaps.subheads; a game's line gets both logos, no team no logo; no colon shows);
back-to-back rows have space between the cells; [[dogs]] is the Top 5 upsets by price plus how many dogs won, never all of them.
Card headlines (Chris, Dec 27: "I don't want to see the ellipsis"): every recap and Run It Back night has a `card`, a full
thought in 40 characters or fewer (recaps.card_text; admin's Card headline box; Run It Back's writer makes its own); cards never
clamp or cut text. With no `card`, the headline's first thought without the score or price.
Report cards (Chris, Dec 27): Early Season is College Basketball only; NHL and NBA go straight to Midseason (the first stretch of games vs the second, a
grade per market plus an overall, a toggle, a More button, most improved / biggest drop, what to watch; the format is still being settled).
College Basketball Early Season (Chris, Dec 27; scripts/report_card.py, tests/test_report_card.py, .rg-*; a season recap with `h1`): grades are
profit per bet on the spread and the moneyline only, never totals ("why are we giving A's to unders?"), non-conference games, a win capped at 10u.
Order: [[results]], the power conferences (% | Units re-ranks), a "### SEC" write-up each (logo and grade drawn by report_card.dress), Top 10 made /
lost, the mid-majors 5 at a time with the top 5 written up, Run and Shoot ([[runshoot]], totals), [[honorroll]] and [[detention]] (spreads only,
three segments together), [[superlatives]], the Cupcake Award with runners-up, What to watch. The first mention of a team in a section links.
Every section's text sits under its heading, above its table (Chris, Dec 27); a segment tab shows ATS, Moneyline and one Grade (Units adds Total units);
the Results rows read SU: Faves-Dogs, SU: Home-Away (every recap).
NHL Midseason (Chris, Dec 28: "something similar to NCAAB"; scripts/report_teams.py, tests/test_report_teams.py; NBA Midseason next, one more
entry in CFG): every team graded on the 1st Period moneyline, the moneyline and the puck line, then Overall; games 1-21 against games 22-42
(Chris, Dec 29: never "since"; the card stops at CFG `half`, spans() names both everywhere; Jan 1: the words are "first quarter" and "second quarter" of the season, span_note gives the game numbers once). Blocks: [[teamgrades]] (Overall | a pill per market, % | Units, 10 then 10 more), [[movers]] (most improved / fell the most), [[teamtotals]],
[[goalies]] (12+ starts), [[teamhonor]], [[teamdetention]], [[teamfacts]]. [[bounceup]] / [[bouncedown]] (Chris, Dec 29: "who we expect
to bounce back"): the teams in report_teams.BOUNCE, bad or great in one market through both of the first two quarters: Games 1-21, Games 22-42, Expect (the price
plus CARRY, how much carried over in 2024-25 and 2025-26) and Needs (break-even at the average price). Grade both lists after game 63. Dec 29 QA (Chris): Honor Roll / Detention are tables (a column per market with
the %, Grade, Units); [[teamtotals]] is four cards; [[teamfacts]] leads with the number (Canucks +375, 7 goals in 20 minutes); a % beside every record in
the text; Breaks even is explained above the table; [[weekly]] links the sport's newest weekly recaps; fact cards never use gold text in light mode. Totals never count toward a grade. Its numbers in the text are typed:
recheck them against `end` the morning it goes live.
Delete in admin (Chris, Dec 27: "I need to be able to delete old ones we didn't publish"; Worker /bestbets/delete and /recaps/delete,
tests/test_admin_delete.py): only a draft that was never published, two clicks; Best Bets has an Old drafts pill (games before
today) with Delete all; one commit however many go. /bestbets/list returns every article's id, so a deleted one drops off before the next build.
First NHL and College Football recaps (Chris, Dec 27): recaps._data reads hockey's sport.json; the 1st period favorite is the
moneyline's; a week can carry a `label` ("Bowl Week 2"). NHL weeks run Sunday to Saturday (Dec 20-26 is Week 13).
Admin's Recaps save carries the file's sha and the Worker refuses a save from an older copy (Dec 21: a stale tab wiped the
MLB and WNBA review text).

## Set up your Run To Your Bets (member picks)

Chris, Dec 12 (scripts/prefs.py, scripts/prefs_client.js in assets/access.js, template.html .pf-*): a free or Premium
member picks their sports, teams and sportsbooks once. Saved on the account (Supabase user metadata `rtyb_prefs`
{sports, teams: {sport: [slug]}, books, done, skipped, dismissed, at}, written with the member's own sign-in, PUT
/auth/v1/user; no table change), cached as localStorage rtyb-prefs (removed when signed out: guests get nothing).
Choices: assets/prefs.json (every build: sports.LAUNCHED, each sport's teams, the Books tab's picker). The steps
(Sports, Teams, Books; .cal-modal sheet): open once per visit for a member who signed up in the last 14 days and
hasn't finished or skipped; "Finish your setup" card on Home until done (x hides it); Account's "Sports, teams &
books" row edits them; ?setup opens them. Sports first: every row of sport pills ([data-pick]) and sport links
(Sports menu, footer) puts theirs first, in their order. assets/sport.js (PF / PB): their teams starred and first on
Matchups and Odds; their books first on Odds in their order (pf-mine), then the rest of the default books (Chris: every
book still shows), and the best price is the best at their books; the Odds gear (My books) saves to the account for
members. Dec 13 (Chris): their books' column heads carry no gold ring (pf-mine has no style); Dec 14: no gold ring on their books' logos in Slate / Matchups cells either ([data-pf] has no style), and the gear is the
setup's books step (sport.js openBooks): "Pick and order your books", Your order with arrows and x, the groups' checkboxes
with each book's place number, All / None; guests' order is kept in rtyb-mybooks `on` (mbColumns sorts by it).
Full-game odds (Chris, Dec 13): Unabated's period 1 (fetch_odds_unabated.GAME_PERIOD) goes to each game's gbooks / gopens
(history gclose / gopen), apart from `books` / `segments` so grading and the backfill check don't change; sport_build
puts them first on the Game pill, The Odds API's live books beside them (its live pull never asks the big five). Dec 12, later (Chris): each step has a headline and a how-to (Which sports do you bet? / Star your teams / Pick and order your books) and a "Your order" list with arrows and x (sports and books); the avatar menu has "Sports, teams & books" and, until setup is done, a "Complete your profile" box (+ a dot on the avatar); a "make it yours" box (prefs.hint_html, guests: Join free) on the RTYB 101 page under Start here and on the Odds index, where a member's books redo every cell (front.ob_tag data-ob; the page's line first, else the nearest, then the best price; none of their books: gray). Next: the email drip (thanks, finish setup, RTYB 101, your teams this week, Premium) reads `rtyb_prefs`.

## Supabase backups (Chris, Dec 20)

The Worker's */10 cron (supabaseBackup, the first run of each hour from 4 AM ET, once a day) saves every profiles row and
Auth account (no passwords) to the private repo's backups/supabase/{day}.json, keeps 30 days, Telegram on a failure;
admin Members tab: the last saved day + Back up now (Worker /backup/run); refresh.yml keeps backups/ through its
force-push; restore steps in HANDOFF.md.

## New sign-ups (admin's Members tab; Chris, Dec 29)

A box at the top of Members (ops-n2viaz/index.html mbNew / mbEvents / mbPeriods, from /members/list; no Worker change): today's count, Best day /
Best week / Best Premium day, then Daily (the last 7 days) | Weekly (the last 7 weeks, Monday to Sunday, with the calendar week number: Dec 28-Jan 3
is 53, then 1) | Monthly (a month calendar, Free then Premium in gold each day, arrows between months). Counts only (Chris: "I don't need to see
the users"): no names, no Show more, nothing opens; the members are in the table below. Eastern days. The best one is in gold. Free = joined and
didn't go Premium that day; Premium = went Premium that day (an upgrade counts on the day they pay). Chris's own accounts are left out. A member
who cancels drops out of the Premium history (the Worker reads premium_since for current members only).

## The Running Tab for members

Newsletter boxes off (Chris, Dec 21: a friend typed his email in the footer box and never got an account): signup.ON False drops
every Beehiiv box and its heading (footer, the trends / off-season Running Tab sections, Best Bets rail, About and RTYB 101
rails, the footer and phone-menu links). Sign up free's "Send me the Running Tab" box still adds members to Beehiiv. Back on
with the first issue and a landing page.


Chris, Dec 15 (scripts/news_client.js in assets/access.js, Worker /news/join, tests/test_news_join.py): site accounts and the
Beehiiv newsletter were separate lists (14 free accounts, none on Beehiiv). Nobody is added without a yes. Sign up free has
a ticked "Send me the Running Tab" box (plans_pages #plNews) saved as Supabase user metadata `rtyb_news` 'want' | 'no';
'want' -> the Worker adds the sign-in's own email to Beehiiv (publication pub_472a073a..., Worker secret BEEHIIV_API_KEY,
welcome email on), then 'on'. No choice yet (earlier members, Google sign-ups): a one-time home page card "Get the Running
Tab?" (Yes -> 'want', x -> 'no'; never while the setup card shows). Without the key the Worker answers 503 and 'want' waits.
The key needs Beehiiv's Stripe identity check (Chris). The privacy policy says we only add you when you say yes. The
newsletter starts at 100 free sign-ups (Chris's goal).

## Home and arenas, leaner (Chris, Dec 18; canvas "Home, leaner" and "NBA arena, leaner", approved)

front.sections (fv-lean): one switch on top, sticky under the header (front.switch_bar; LEAN_JS), drives every block's own
pills, which hide (.hsw-off): an arena's segments (1st Quarter · 1st Half · Game...; Yesterday's Results keeps its own,
its 2nd Half lives there). A block with nothing for the pick says so in one line (.hsw-none); Best Bets shows only that
sport's cards, none: no section. Run It Back (front.rib_slots, run_it_back.cta exactly): at the switch's right end from
when last night's recap is live until 11:00 AM ET (Chris, Dec 21; was 10), then at the bottom (Home's strip; an arena's under Yesterday's Results)
until the next recap. Home: the H1 two phrases a line with the tagline to its right (PRODUCT_LINE, "and much more"), phones
"The 1st Period. The 1st Quarter." / "The 1st Half. The 1st Inning." at --fs-hero-pair (26px), no tagline; then The Slate,
Picks, Streaks & Trends (one block, Streaks | Trends: front.st_block), Yesterday's Best from
midnight to noon then Yesterday's Results, Explore Run To Your Bets (front.explore / EXPLORE, canvas "Home · Explore" B: Parlays,
Conferences (College Basketball for now), Futures Odds, Stats, RTYB 101, Line Moves (Chris, Dec 20: replaced Betting Guides); fixed words, no "New"; 3 a row, phones 2), the
Run It Back strip. Home's sport pills are links to each arena (kind 'link', Chris Dec 18 evening: no filtering Home); The Big
Numbers, Top Moves, Leaders and Yesterday's Best are off Home (the arenas and Odds pages keep them). An arena: The Slate,
Picks, Today's Parlays (front.hub_parlays: the hub's three, parlay_hub.grid; tiers as the Parlays pages; Premium
bundle {slug}/teams/hubparlays, access_client premiumFill; config where home/hub front.parlays), The Big Numbers, Top
Moves, Streaks & Trends, Best Bets, Leaders, Yesterday's Results, the conferences row, the futures box. Phones: 2 cards a block.
Calculators: the answer sits beside the inputs and follows every change, no Calculate button (Chris, Dec 30); the prices in purple.
Dec 19 (Chris): no switch anywhere. Home's sport pills are off ("users can find sports"), sport pages have no 1st Quarter /
1st Half / Game switch (each block keeps its own pills; the Slate shows 1Q, 1H and Game rows, front.complete_markets
with_game) and no Yesterday's Best (Home only). front.switch_bar returns only Run It Back (right of the row on Home; level
with the intro on a sport page, LEAN_JS .hub-lede-row). Streaks and Trends are separate sections again (fv-pair, fv-trends).
Home's Slate 3 on desktop, 2 on phones; Yesterday's Results all day on Home.
Dec 22 (Chris): Home gets Today's Parlays right after Today's Picks (front.home_parlays: the multi-sport parlays, parlays.multi over
every in-season sport's legs, the hub's three via parlay_hub.grid; guests 1 open, free 2, the rest Premium stand-ins, bundle
home/teams/hubparlays, access_client premiumFill maps "/" to it; fewer than 2 legs: no section; All Parlays to /parlays/).
Dec 21 (Chris): Best Bets sit right after The Slate on Home and every arena (only with 1+ live article; none: no section).
Dec 26 (Chris: "the one thing nobody else has"): Team Leaders is the first row on Home and every arena, before The Slate (front.leaders,
team_render.js leaders; replaces Leaders low on the arenas, NFL and College Football included). Three cards, top 5, ranked by win %, every row
the same: rank, logo, name, "81% (29-7)"; no units, no green or red, no next game (the team page has it). Spread, Over, Moneyline; NHL's 1st
Period Moneyline, Over 1.5, BTTS No; MLB NRFI, F5 Moneyline, F5 Over (one "1st Inning & First 5" pane). Opens on the 1st half; an arena keeps its
segment pills; Home has sport pills (opens on the sport with the most games today) and no segment pills. Phones: one card, a pill per card.
Units stay on the Teams index.

## vs East / vs West (Chris, Dec 12 ask, built Dec 20)

Situational Results' other-conference row (`vs: 1`: NHL and NFL nonconf, NBA and WNBA ew, MLB's board $interleague) is named by the
conference the team plays: "vs West" on an Eastern team's page, "vs NFC" on an AFC team's, "vs NL" on an AL team's (situational.js
vsLabel / shortOf, VS.conf set by table / sxPool / tags); with no team or conference: East vs West, AFC vs NFC, Interleague.
Pro sports' league Splits board and Stats tables get a conference dropdown (All · East · West; AFC · NFC; AL · NL), REG.conferences
from the teams' two conferences: pick East and the row reads "vs West" for every Eastern team's games. WNBA has the row now too.

## Start-time windows on Splits (Chris, Dec 31)

College Basketball and the NHL: Before 3 PM ET · 3 to 5:59 · 6 to 8:59 · 9 or later (assets/splits/ncaab.js, nhl.js; ids t3, t36, t69, t9; the same
glossary entries), instead of Afternoon / Night and Matinee / Early / Late / West Coast late. The NBA keeps its own (36 games before 6 PM by Dec 31).

## Guest landing pages (Chris, Dec 20: ChatGPT sends people to Teams lists and Stats)

Analytics, Dec 4-20: AI Assistant (ChatGPT) visits land on the Teams lists (/{sport}/teams/, 4-25 seconds, mostly bounces: guests
see 5 rows then the Premium bar) and the Stats pages (1-8 minutes, the best sign-up rate). Guests only (html[data-access="guest"]):
a "Find your team" box above the Teams list (sport.js tl-find: a datalist of every team, Enter or a pick opens the team page, which
is open to everyone; conference pages too) and one Join free card (build_site.GUEST_JOIN, the .pf-hint look) under the Teams list
and every Stats page (GUEST_JOIN_ON). A Best Bets article whose game has started opens with "This game is underway or over. Today's
{sport} Best Bets ->" (best_bets.article_html .bb-over: shown at the build after the start, else by the page's clock).

Odds pages (Chris, Dec 27; build_site.ODDS_JOIN, template.html .gj-odds): guests only, a slim "See your books first" box over the
odds table on every sport's Odds page and its segment Odds pages; Join free goes to /register/?next=/{slug}/odds/. Why: Dec 20-26, 172
visits started on NBA odds and none signed up from there. No dashes, no units, one line on phones.

## Google One Tap

Chris, Dec 18 (scripts/onetap_client.js in assets/access.js): Google's "Continue as ..." box for guests signed in to Google,
one tap to a free account (Supabase grant_type=id_token with a nonce; the session saved as sb-...-auth-token, then a reload).
Guests only, never on Register / Log in / Pricing / Account or admin; only on a page with a lock (.acc-lock, .pm-bar,
.acc-cnt, .acc-panel, [data-pv]) or from a guest's 3rd page view; Google rations it after a close. GA: one_tap_shown,
sign_up / login {method: google_one_tap}. On since Dec 18: config/access.json google_one_tap.client_id (the Google OAuth
web client Supabase's Google provider uses, with https://runtoyourbets.com in its Authorized JavaScript origins).

## Home screen app

Add RTYB to your home screen (Chris, Dec 11): site.webmanifest (display standalone: full screen from the icon, no
address bar; Android long-press shortcuts Picks, Odds, Trends; start_url ?source=homescreen) and the iOS meta tags in
seo.py (apple-mobile-web-app-capable, title RTYB, theme-color). scripts/homescreen_client.js (part of assets/access.js,
template.html .hs-*): phones only, never inside the app; counts visits (one per browser session, localStorage
rtyb-hs-visits) and from the 3rd shows a card above the bottom bar (iPhone: Share, then Add to Home Screen; Android
Chrome: an "Add to home screen" button opening the browser's own prompt; other browsers: the menu steps) until added or
closed (rtyb-hs-done); never on a page view where the RTYB 101 first-visit card shows.

## Footer

One footer on every page (scripts/nav.py footer(); sports.FOOTER is 'everywhere'). Two rows (Chris, Dec 18; canvas
"Footer in two rows", approved): row 1 the logo, line and Running Tab signup, then Sports, Odds (+ Futures Odds, Games on
TV), Trends & Stats (+ Streaks, Stats), Picks & Parlays (Picks, Parlays, Best Bets, Run It Back, Matchups); row 2 Follow
us (the socials, sports.SOCIALS: X first, Instagram, Threads, Telegram, Reddit (r/RunToYourBets, Dec 27); once only), Learn (nav.LEARN; How to Bet Parlays
and Round Robins join the day their guides exist, nav.LEARN_LATER), Resources (RTYB 101, Glossary, the three parlay tools,
Site Map), Run To Your Bets (About, Betting Staff, the Running Tab, Pricing, Contact). Then the 21+ line, small print,
copyright and Privacy · Terms · Site Map · email. Phones: the brand and signup, every column as a tap-to-open row, the
socials under them. /site-map/ (scripts/site_map.py, written with the home pages): every page people can open, each
sport's pages under its name, then Picks & Parlays, Odds & TV, Learn (every guide), Resources, Run To Your Bets; only
pages built on disk and never a forward.

## Design tokens

Every new page or component uses these tokens only (CSS variables and `.t-*`
classes in template.html's `<style>`, written out as assets/site.css). No page,
script or other stylesheet sets its own font-family, font-size, font-weight or
colors for text, cells or units; tests/test_design_tokens.py enforces it. Team
badges (logo stand-ins) are the one exception.

Type: two families. Barlow Condensed (bold) for page titles and section
headings, Source Sans 3 for everything else, numbers included, with tabular
figures on the body. No mono font. No bold numbers: emphasis is color and fill.
Preview's article text (scripts/preview.py `.pv-body`) is Source Sans 3
(`--ff-read`) at `--fs-read` (18px, 17px phone), line-height `--lh-read`
(1.65); its dek is `--fs-dek`. The 1200×630 image cards (`.pc-*`, scripts/preview.py
card_html) use `--pc-grad` (no background image), `--pc-over` / `--pc-over-ice`
over the sport's assets/share/bg/ image, `--pc-text`, `--pc-muted`,
`--pc-box-bg`, `--pc-box-line`, `--fw-pc-heavy` and the `--fs-pc-*` sizes;
`--gold` only for the big number and the line chip.
The home page's product line under the H1 is `--fs-lede` (17px, 16px phone);
the sport row's label (nav) is Barlow Condensed at `--fs-row-label` (16px).
Odds tables' segment and market labels (1Q, ATS, ML...) are the `.mk-h` chip:
`--mkh-text` on `--mkh-bg` (gold in dark, purple in light).

One gold: `--gold` (#F5C542, both themes) for the logo, PICKS, GO PREMIUM,
labels, chips, pills, push pills and the dark odds-header accent; no other
gold anywhere. Light mode never puts gold text on a light background: dark
text (`--on-gold`) on a gold chip, or dark text with a gold underline or left
bar (template.html "One gold, light mode" rules).

| Token | Use | Font | Weight | Size |
|---|---|---|---|---|
| hero | Home page brand H1 only | Barlow Condensed | 700 | 40px (30px phone) |
| title | Page title | Barlow Condensed | 700 | 32px (26px phone) |
| section | Section heading | Barlow Condensed | 700 | 20px (18px phone) |
| team | Card title, team names, segment scores next to teams | Source Sans 3 | 600 | 15px |
| body / num | Body and table text; main numbers (lines, records, %, units) | Source Sans 3 | 400 text / 500 numbers | 14px |
| price | Prices under lines, secondary numbers, notes | Source Sans 3 | 400, muted | 13px |
| label | Column headers, small caps labels, status | Source Sans 3 | 600, caps, 0.6px spacing, muted | 11px |

Colors:

| Token | CSS variable | Dark | Light |
|---|---|---|---|
| page bg | `--bg` | #0B0F15 | #F5F7FA |
| card bg | `--panel` | #131921 | #FFFFFF |
| card border | `--card-border` | #2A3442 | #D5DCE5 |
| divider | `--border-soft` | #1F2731 | #E6EBF1 |
| text | `--text` | #E8EDF3 | #141B24 |
| muted text | `--text-muted` | #A3AFBE (7.9:1 on cards) | #5A6676 (5.8:1) |
| cell | `--cell` | #1A212B | #F1F4F8 |
| win fill | `--good-dim` | rgba(34,197,94,0.16) | #DFF3E6 |
| win cell | `--win-bg` + `--win-line` | rgba(34,197,94,0.16) / rgba(74,222,128,0.55) | #DFF3E6 / #7FCF9C |
| loss cell | `--loss-bg` + `--loss-line` | rgba(248,113,113,0.13) / 0.55 | #FDEEEE / #EFA3A3 |
| best bg | `--best-bg` | rgba(34,197,94,0.10) | #EEFAF2 |
| best outline | `--best` | rgba(74,222,128,0.55) | #7FCF9C |
| units up | `--good` | #4ADE80 | #15803D |
| units down | `--bad` | #F87171 | #B91C1C |
| units even | `--push` | #F5C542 | #F5C542 fill; the number in `--on-gold` on a gold chip |
| push fill | `--push-dim` | rgba(245,197,66,0.14) | #FBF3D6 |
| brand gold | `--gold` | #F5C542 | #F5C542 |
| text on gold | `--on-gold` | #0B0F15 | #0B0F15 |
| footer bg | `--foot-bg` | #0E131A | #EEF1F5 |
| tab bar bg | `--bb-bg` | #1D1733 | #4B2FB8 |
| tab bar top line | `--bb-line` | rgba(167,139,250,0.40) | #4B2FB8 |
| tab off | `--bb-off` | #C9C2E6 | #D9D0FF |
| tab on | `--gold` (Dec 3: the active tab is gold icon + label, no chip or bar) | #F5C542 | #F5C542 |
| card title bar | `--title-bg` | rgba(167,139,250,0.14) | #EFEAFE |
| card title text | `--title-text` | #D6CCFF | #4B2FB8 |
| guide section heading | `--accent-purple-text` | #A78BFA | #4B2FB8 |
| streak heat 3-4 | `--heat-1` | #F8E3A0 | #F8E3A0 (dark text) |
| streak heat 5-6 | `--heat-2` | #F5C542 | #F5C542 (dark text) |
| streak heat 7-8 | `--heat-3` | #F59E0B | #F59E0B (dark text) |
| streak heat 9+ | `--heat-4` | #EA580C | #EA580C (white text, `--on-heat-4`) |
| Over / Yes / YRFI result | `--warm-bg`, `--warm-line` | rgba(245,158,11,0.18) / 0.55 | same |
| Under / No / NRFI result | `--cool-bg`, `--cool-line` | rgba(167,139,250,0.18) / 0.55 | same |

Spacing:

| Token | Value |
|---|---|
| `--cell-gap` | 8px between every odds/result cell, side to side and row to row |
| `--cell-min-h`, `--cell-pad`, `--cell-radius` | cells: 48px min height, 4px 6px padding, 8px radius; line on top, price under |
| `--open-gap` | 12px extra after the Open column |
| `--odds-pad-x`, `--game-pad-top`, `--game-pad-bottom` | Odds tables: 24px left/right, 12px above and 14px below each game, a divider between games |
| `--card-pad`, `--card-radius` | cards: 16px 18px padding (`--card-pad-y`, `--card-pad-x`), 1px `--card-border`, 14px radius |

Every Stats card (Overview, Splits groups, Edges, team-page Splits) opens with a title bar:
a soft purple band (`--title-bg`) across the top with the title in label style
(`--title-text`). Stat rows keep label / record / % / units at 1.4 / 1.2 / 0.8 / 1.

- Run It Back goes live on its own from 12:00 AM ET once the night's last game is final (Chris, Dec 16-17): after the draft, run_it_back.checks() (lengths, every sport written, no long dashes, every number in the facts); a fail keeps it a draft with 'held' and pings Chris on Telegram. Dec 23: a half's two scores added up count as facts; a failed first write gets one more try, told what failed; a held draft that passes later goes live on its own; scripts/publish_run_it_back.py puts the page out in the same refresh.
- Run It Back shows college straight up too (Chris, Dec 30): College Basketball and College Football's Results box gets Home (ML) and Favorites (ML) on the 1st Half and Game (front.result_rows college_ml=True, Run It Back only). College moneyline stays out of Matchups, trends, picks and streaks (sports.COLLEGE_NO_ML).
- Run It Back play-by-play (Chris, Jan 1): ESPN answered 403 to fetch_espn_pbp's custom User-Agent, so data_feed/pbp was empty from Dec 13 to 31; it
  uses Python's default now, like fetch_sport_games. Hockey's goals come in the same step (nhl_pbp.night -> data_feed/pbp/nhl/{night}.json, with a special game's
  name, e.g. the Winter Classic). Facts carry `finish` (how a close game ended, run_it_back.Night.finish), `note` and `neutral`. Neutral games: "designated home team",
  said softly, and "vs", never "at" (the writing guide).
- Run It Back, no repeats (Chris, Jan 2: "do the math on it... no repeat stuff"): a game is told once, in Bad beats or Late drama, never both; a dog that won late says so in its own row. A late Over counts only when
  it still needed LATE_NEED points with 2:00 left (7 in basketball, 4 in football; a normal finish is 9 or 10); a lost cover needs a 3-point cushion or the last 30 seconds. Rows carry the math and rotate their wording
  (LATE_SAY, lost_late, late_win); play_words turns ESPN's play into words, only for the play that changed the bet. repeats() asks the writer for a second try when a phrase comes up too often, and never holds the page.
- Run It Back Streaks (Chris, Dec 28): every sport's first box under Quick hits (run_it_back.Night.streaks, streak_words, streaks_box; facts.streaks): 4 longest still going (5+), 2 that ended, football also 2 "improved to" season records; one row a team, counted through that night only. An even total reads "Totals 6-6 (50%)" or "Over-Under", never "the Over and the Under went 6-6".
- Run It Back QA (Chris, Dec 17): every record from the winning side with % (run_it_back.framed: "Underdogs 26-18 ATS (59%)"; facts say_it, board, best_market, conference lines); four paragraphs per sport (overview, conference for college, standout team, totals), **bold**, opponents named; team and conference names link to their pages (link_names); Bad beats only real ones (bad_beats: blown leads, late flips, an Under that died / Over that stalled after the half); 'Won every segment' (no "boat race"); Day of Week two lines. The bottom section: Quick hits (canvas RunItBackBottom option C, Chris picked it): run_it_back.quick_hits, the clear most common pairing (2+ games, no tie), segments.best_boat, one Day of Week spot, each linked.
- Google News basics (Chris, Dec 17; scripts/news_sitemap.py, scripts/contact_page.py, tests/test_news_sitemap.py): sitemap-news.xml
  (live Best Bets and Run It Back nights published in the last 2 days, news: tags), listed in robots.txt; every article's
  lastmod in sitemap-core.xml (so an edit reaches IndexNow); Run It Back pages are in the sitemap and carry NewsArticle data
  (run_it_back.article_ld); IndexNow sends articles first; /contact/ (info@runtoyourbets.com, socials, ContactPage data),
  the footer's Contact links to it. sitemap-news.xml submitted in Search Console Dec 17 (Success, 12 articles).

## Bylines (Chris, Dec 17)
- Dec 27 (Chris: "let's get him as a basketball and hockey writer too... randomize it all"): Tom Andersen (key tom, /best-bets/tom/),
  a third pen name, covers basketball and hockey; DJ writes about the pros too. Best Bets from Dec 28 on with no author of their own
  rotate (best_bets.ROTATE / author_of, fixed per article): NBA, NHL, WNBA cd / dj / tom; NFL, MLB cd / dj; NCAAB dj / tom; NCAAF and
  College Baseball dj. Older articles keep their writer (tests/test_bylines.py). Every recap and report card is Tom's
  (Chris, Dec 27: "we can give all recaps to him"; the live ones too), admin's New recap opens on him, and his page lists them
  (best_bets.author_recaps); Run It Back stays the staff's. Home's Betting Recaps: Run It Back, then the newest recap first, any sport (no NFL first).
- best_bets.AUTHORS: CD covers the pros (NBA, NFL, NHL, MLB, WNBA) at /best-bets/cd/; Donovan James (DJ) covers college
  (NCAAB, NCAAF, College Baseball) at /best-bets/dj/. Picked by sport; an article's own "author" (cd, dj, staff) wins.
  Both are pen names: bios describe the coverage only, never an invented career, school or past job.
  Bylines (Chris, Dec 17): "by Donovan James" / "by CD", no circles, no beat line under the name. Author page titles:
  "Donovan James" and "CD" (no circle, no "aka DJ"); the About sections stay.
- The RTYB Betting Staff writes Run It Back and any article set to author "staff": /betting-staff/ (scripts/staff_page.py),
  linked from the Run It Back byline. NewsArticle data names the Person (CD or DJ) plus the staff Organization.

## League & Conference Trends (Chris, Dec 17)
- College sports (NCAAB, NCAAF, College Baseball): the Trends page's League Trends becomes "League & Conference Trends",
  one list with conference cards mixed in (trends.conf_cards: the same angles and bets on one conference's teams via
  generate's scope; a side angle counts when the team in the spot is in the conference, a game angle when one plays;
  the league rate stays the whole league's; 15+ decisions (conf_min_games), 5 points over, up in units, a game on the
  slate (2+ books and a line in that segment, as the page shows it); no moneylines (college All hides them); the best 2 per conference (conf_per)). Cards carry scope 'conf', conf
  (short name), cfull, cslug (page). Open slates up to 3 days ahead get them each run (conf_days, about 2s); a frozen slate
  from before got them once (cv). sport.js: the conference chip (logo + name, to its page), All · League · Conference pills,
  the conference dropdown also drops conference cards outside the group. Trends page only: hubs, Home, matchup pages,
  previews and segment Odds pages skip scope 'conf' (tests/test_trends_conf.py).

## Trend info circle (Chris, Dec 17; canvas "Trend info circle", option C)
- League & Conference Trends cards carry `info` {split: [[key, w, l] x2], recent: [{d, a, h, s, r, sc, b, c}] up to 10}
  (trends.info from Rec.log). The split: college, non-conference vs conference games; pro side bets home vs road; game
  bets and the home / road favorite / underdog angles, the last 30 days vs before. Kept only on slates from yesterday
  (football: the last 7 days) to conf_days ahead; a frozen slate gets it once (iv). sport.js trInfo: title, what counts
  (+ a conference card's scope line), the two split boxes (green above the league rate, red below), Last 5 | Last 10
  (spans with data-ti-n, toggled by seo.TIP_JS: the (i) is a button), the games, "League average, pushes left out". Matchup pages
  too (matchup_render ltInfo). Open to everyone (guests
  and free see all of it while it's new). Team Trends too (assets/team_trends.js infoBody: home vs road this season, the
  window's last 5 | 10 from the bet's side; Trends, team and matchup pages). Matchup Trends cards have no card (i) yet.

## Parlays (Chris, Dec 17; every sport since the night)
- scripts/parlays.py, scripts/parlay_hub.py, tests/test_parlays.py, template.html .pl-* / .pc-*: /{sport}/parlays/ for every
  sport (parlays.SPORTS), inside the Picks family (Picks | Parlays | Best Bets), and /parlays/ (the index). Built each build
  from today's picks and the day's live Best Bets: games not started, one leg per game (but Game Script), no leg worse than
  -250, a pick in at most 2 parlays. Leg order (Chris): a Best Bets bet, then 1st segments, team totals, the full game; then
  Stacked, personas, net. Every leg is one of our picks (from trends, streaks, data); "It's up to you to fade or follow."
- The five (Chris's names): Anchor | Two-Team Parlay (the 2 strongest, chalk fine), Trifecta | Three-Team Parlay (3 games,
  a new segment and start time with each leg where it can), 10xer | Four-Team Parlay (plus money first, +1000 or more),
  Wheel | Round Robin (5 legs, 26 tickets: 10/10/5/1; what all 5 / 4 / 3 winning returns), Game Script | Same-Game Parlay
  (a side + the total of one game and segment telling one story; "not a tested edge"). One of each first, then on a
  big slate (8+ games) up to 3 Anchors and 2 Trifectas, no leg twice inside a kind. Each kind has its color (Anchor purple,
  Trifecta green, 10xer gold, Game Script orange, the Wheel the Stacked purple-to-gold edge).
- Cards (Chris, Dec 17 night): "Anchor | Two-Team Parlay", the price and "Bet $100 to win $X", each leg's segment chip,
  team logo(s) (parlays.logo) and bet, the price. No "Best Bet" tag on legs (Chris, Dec 20). No win-chance line, no reason line, no one-liner, no Free badge.
- A sport page: the source line, "How do you parlay?" tiles (the five, an info circle each with the persona-style
  write-up; a tile filters the cards to that kind), "Bet by persona" pills (Stacked · All · the seven; a persona with
  nothing tonight grayed): each set is rebuilt from that persona's legs only (parlays.sets_of); then the five bettors'
  write-ups, how they're built, and the caveat (straight bets are the better long-run play; we do the work). The first
  Anchor under All is open; every other card is a Premium stand-in (bundle premium/h2h/{slug}/teams/parlays.json).
- /parlays/ (parlay_hub): Best multi-sport parlays (parlays.multi: every sport's legs together; first Anchor open, the rest
  Premium, bundle premium/h2h/multi/teams/parlays.json, access_client maps /parlays/ to it), the top parlay in each
  sport, sport pills, the five tiles, a parlay calculator (each leg's price and the other side: true odds, the book's edge
  on the ticket), a round robin calculator (sizes, per-ticket bet, average return by winners), the payout table 2-10 legs
  (apps at -110 multiplied vs a common Vegas card 13/5, 6, 10, 20, 40, 75, 150, 300, 700 vs true odds, edges), true odds,
  apps vs offshore vs a Vegas counter vs prediction-market combos, FAQ (FAQPage). In the sitemap and llms.txt.
- Dec 18 (Chris): each kind has an icon (parlays.ICON_PATHS: an anchor, a triangle, a rocket, a five-piece wheel, a film
  clapper; .pl-ic colored by data-plk) on cards, pills and tiles; colors Anchor purple, Trifecta green, 10xer gold, Wheel
  --pl-wheel (its own token; not teal: teal is RTYB 101's), Game Script orange (.st-card.pl-card: .st-card's border used to
  hide them). A sport page: the H1's line (content/seo/{slug}__parlays.md intro), RTYB 101 (page key parlays), Picks |
  Parlays | Best Bets, Bet by persona | Bet by parlay type (tabs), the cards, then How Do You Parlay? (tiles like What Kind
  of Bettor Are You?, Today's parlays filters the cards; RTYB 101 Read more with the five bettors), then the closed About
  block (PARLAYS_GUIDE rows, FAQ). The index pages' Picks | Parlays | Best Bets link /parlays/. /parlays/: the Picks
  index's head, sport pills, the parlays, Parlay tools tabs (Parlay calculator | Round robin calculator | Payouts), How Do
  You Parlay?, About (content/seo/parlays.md). The tools' own pages (parlay_hub.CALC_PAGES) for search. Calculators: a -/+ button on every price (phones' number pad has no minus key); the payout table stacks
  on phones.
- Dec 18, later (Chris): the Picks look and rules. The kind colors (card bar, icon tint) are Premium's (html[data-access=
  "premium"]); guests and free accounts see plain open cards, the purple Join Free and gold Join RTYB locks and the "More
  parlays today" panel (access_client pageType parlays / parlays-hub, config where + lists sport.parlays / hub.parlays). The
  build picks the day's random open cards (parlays.open_slots, seeded by the day and page; data-acc-tier guest | free):
  a sport page 1 for guests, 2 with a free account; /parlays/ 2 and 5; the rest are Premium stand-ins. Tabs read Persona |
  Parlay Type. /parlays/: the multi-sport parlays as a row per kind, 3 each (parlays.MULTI_PER), no top parlay per sport;
  Parlay tools are pills to /parlays/parlay-calculator/, /parlays/round-robin-calculator/ and /parlays/payouts/ (the
  morning's /parlay-calculator/ and /round-robin-calculator/ forward there). A locked parlay's face: its icon and name and
  the number of legs.
- Dec 18, later (Chris): the hub shows Anchor, Trifecta and Game Script a sport (parlay_hub.HUB_KINDS; a 10xer fills a
  missing one, never the Wheel), one row. /parlays/multi-sport/: an intro for mix-and-match bettors, each row's header with
  a line under it, no icon or name in the cards; guests 1 open, free 2 (OPEN 'multi'). The type filter hides cards
  (.pl-card[hidden]).
- Off-season (Chris, Dec 18): an off-season sport's Parlays, Picks and Best Bets pages show no pills, just one larger line
  (.off-msg): "The MLB season has ended. Parlays will be available when the 2027 season begins." (sports.offseason_line /
  next_season: '2027', or '2027-28' for a season across New Year).
- Parlay Story (Chris, Dec 18; canvas ParlayEditorial option A): admin's Parlay Story tab picks 2-5 legs from today's
  picks (premium/parlays/legs.json, every leg still to start with the pick's own reasons `says`; private: Worker
  /parlaystory/legs reads it), each leg gets Chris's take; headline, summary, intro, by CD / Donovan James / Staff, the
  type (auto: 2 Anchor, 3 Trifecta, 4 10xer, one game Game Script) and the ticket price. Saved as
  content/parlay-stories/{day}.json (Worker /parlaystory/get, /save; live or down starts a refresh). On /parlays/ (above
  the sports) and /parlays/multi-sport/: the story, then each leg with The numbers and Our take (parlay_hub.story); the
  build drops it and the page's script hides it once the first leg starts. No archive page, open to everyone.
- A parlay whose first leg started keeps its legs (premium/parlays/{sport|multi}/{day}.json, private; graded later, no
  record on the site).

## 2nd Half Spots (admin only; Chris, Dec 19, "CD's Live Betting Data Tool" handoff)
- scripts/second_half.py (every build, after Edge; never stops it) -> premium/second_half/{key}.json + log_{key}.json (the
  private repo; Worker /second/get; admin's 2nd Half tab). Sports with a saved 2nd-half line (odds files' `half`, the books'
  halftime line, 99% of games): College Basketball, NBA, NFL, College Football, WNBA; NHL (game minus 1st period) and MLB
  (game minus First 5) later on a baseline. A team's 2H result = final minus halftime (OT in the 2H); against the real 2H
  line, else the baseline (closing game line minus closing 1H line, marked *). Profiles: season / last 10 / last 5 / before
  that, avg vs the number, splits (home, road, neutral, game favorite / underdog, leading / trailing at the half), last 10.
  Lists (config/second_half.json): Back / Fade / Over / Under (season and last 10 at 60%+ / 40%-, 8+ games, football 5+) and
  Chris's Due lists (he's a Due Factor bettor: the last 5 went 1-4 or worse one way, the rest of the season .500+ the other).
  Backtest: walk-forward on every past day, graded at the real 2H line and price, + "line agreed" (the halftime line past the
  baseline the list's way). Results log: each day's spots kept as built (frozen at the start), graded when final.
  Admin Today view (Chris, Dec 20: "it just says Rutgers vs. Army"): a section per list in order Back, Fade, Over, Under, then the
  Due lists, with list pills (counts; green = made money every backtest season); each row leads with the bet in words ("Raptors 2H +4
  fading Rockets", "2H Under 68"), the matchup under it (away @ home), the lines from the listed team's side, a Conflict chip when the
  same game sits on lists pointing opposite ways.
  Better number (Chris, Dec 20): grade() returns the edge (points the halftime line beat the baseline for the list's side); tally
  splits bn / wn. Backtest: the money is in the better number (the line moved AGAINST the side), never "line agreed" (dropped).
  Tabs: Today (each row: "At halftime: bet only if X's 2nd-half line is better than -9"), Better number angles (every game, no
  list, N = 1-4 points better; second_half.angles; green = up every season: College Basketball Under 3+/4+, NBA Under 1+/2+ and
  side 4+, College Football Over 1+/2+ and side 2-4+; NFL none), Leaders (second_half.leaders: teams' 2H ATS / O/U vs the real
  line by season, college conferences' 2H O/U in conference games). Tested Dec 20: team leaders don't carry season to season
  (College Basketball -38u / -40u); College Basketball conference total leans held within a season (Dec-Jan -> Feb-Mar
  149-115 +16.1u), College Football's didn't. The halftime line is the morning-after capture (breaks.json), so live use is by hand.
  Live calculator (Chris, Dec 20: "a lot of books don't put out 2nd halves, just live numbers"; admin tab + a button on each Today
  row): pick today's game (second_half.live_slate: pregame lines and the baseline; yesterday too for late games) or enter the lines
  by hand, then the score, the live full-game spread (home) and total, minutes left (blank = halftime; later the baseline shrinks
  with the clock, rough). Rest of game = live spread + home margin, live total - points scored; vs the baseline -> which side gets a
  better number, the Better number angle's record at that size, and today's lists on the game with their better-number record.
  Dec 20 (Chris: "I need this to be simplified"): the answer sits on top, one PLAY or PASS line for the spread and one for the total
  (shVerdict: the Telegram rule, an angle or list up every season with 40+ bets backing the better number; 1 unit with 2+ or
  1.5+ past its minimum, else 1/2), the math and every backtest line folded under "Why: the math and the backtest".
  First run (Dec 19): the tendency lists lose in every sport (the market prices 2H tendencies); College Basketball Due: Under
  was up both seasons (390-334 +8.1u, 27-16 +7.5u). Next: process vs luck from half play-by-play (SportsDataverse / nflverse
  in a separate slow job), saving every line snapshot with a timestamp, the opener pinned to one book, Phase 4 ratings, Phase 5
  live calculator.

  Halftime Plays (Chris, Dec 20: "yes, build it out for all sports... with halves"; private: admin and Telegram only, never
  the site): the build writes premium/second_half/halftime_feed.json (second_half.halftime_feed: each sport's proven rules,
  second_half.rules_of: a list's better-number record or an every-game angle at the smallest N that was up every backtest
  season with 40+ bets; today's games with baseline, totals baseline, full names and list spots). The Worker's */2 cron
  (halftimeScan, worker/wrangler.toml) finds games at halftime on ESPN's scoreboard, pulls The Odds API's live event odds
  (spreads, totals, spreads_h2, totals_h2; every US book), takes the best 2nd-half number on each side and total (a book's 2H
  line, or its live full-game line minus the score; never worse than -150), fires the rules and calls PLAY (1 unit: 2+ rules or
  1.5+ past the rule's minimum; else 1/2 unit) or PASS with the reason; one Telegram message a scan to the review chat; a
  watch list once a day from 10 AM ET. Calls go to the private repo's halftime/{day}.json (refresh.yml restores halftime/
  from origin before its force-push); second_half.halftime_results grades them after the final (halftime_results.json:
  today, last 7 days, season, by angle, by sport). Admin: 2nd Half tab, Halftime Plays (first; worker /halftime/get). Worker
  secrets ODDS_API_KEY and TELEGRAM_BOT_TOKEN (copied from the repo's secrets by worker.yml on every deploy); PREMIUM_TOKEN needs Contents write on rtyb-premium. NFL has no proven rule
  (nothing called); WNBA none until its season. Tested on Dec 20's Bovada lines: Boston College Under PLAY, Colgate and
  Rutgers PASS. Credits (Chris, Dec 20): each Odds API call's x-requests-last adds to the day file's `credits` {used, calls,
  remaining}; halftime_results sums today / last 7 days / this month; the admin shows them under the record (about 15-20k a
  month on top of the site's ~245k; these calls are not in data_feed/oddsapi/usage.jsonl).

- NHL (Chris, Dec 26, in testing): scripts/nhl_breaks.py pulls this season's prices inside each intermission (the league
  report's period end times) to data_feed/oddsapi/nhl_breaks/. history's live_p1 lines are not usable for this: taken about
  35 minutes after the listed start, often before the 1st period ended (a fake edge).

## Live Betting (admin only; Chris, Dec 27: was 2nd Half)

- Admin's tab: features first (Plays · Results · Angles · Fades · Calculator · How it works), small sport pills under
  them (Spread Sports: NBA, College Basketball, NFL, College Football, WNBA | Moneyline Sports: NHL in testing, MLB nothing
  saved yet). Every page is one sport only. Plays: today's calls, then the number each game to come needs at halftime.
  Results: a month calendar (W-L and units a day), a day opens its plays; category pills (Spreads, Unders, Overs); Yesterday,
  Last 7 days, Since Dec 20. Plain words, few notes.
- One consensus line everywhere (second_half.consensus, the Worker's htCons): the number most books have, at least 2 books on
  it, at their median price; no two books agree: no call, no grade. The rules, the backtest, the calls and the record all use
  it. The first week's 131 calls went out at the best single book (89-42, +28.0u); at the consensus 62-39, +9.5u, 30 with no
  shared line (halftime_results keeps the old number in `one_book`). Fewer calls from here on.
- Fades (Chris, Dec 27: "we want to view all of these"; second_half.fade_leaders): bet against teams at 60%+ (or 40% and under)
  for the season and the last 10. The Fades page: the record, today's (football: the week's) fades with the number each needs,
  the leaders; Results has Spread fades and Total fades (this season, day by day, only at a better number). Tracked, never sent
  as plays. One bet a game (bet_side): both teams on a list is one bet; the first count doubled them (College Football totals
  87-59 was really 68-51, +6.6u, last season -0.2u).
- Second Wind (the name for the outlier and line-move halftime plays; Chris, Dec 30: "I just want this automatically done... through Telegram"; second_half.TAGS / pregame /
  tag_rules, the Worker's htTagged): a tag from before the game + the halftime number. College Basketball 2H Under (a total 10+ above a team's
  usual, not a season high, 155+): 74-34, 37-14 at the baseline or better; NBA side 4+ better with no pregame spread move 62-36 (moved: 48-41);
  NBA 2H Over at the baseline or lower when the 1st half total moved up 62-42; College Football 2H Over 1+ better when the total moved down
  40-21. Season-high outliers have nothing after halftime (99-94). A tag that loses money in either season drops out on its own. Telegram:
  bets only, never a PASS (saved, not sent), the live full-game number first (his books post live lines, not 2nd halves). Every play is
  1 unit (no more halves).
- Bets recap on Telegram (Chris, Dec 31: "a recap each night of the bets and first thing in the morning"; the Worker's betsRecap, rcText; tests/test_bets_recap.py): every bet the bot
  sent. Night: once the day's games are final and graded, else 12:30 AM ET with what's in; morning: 6:45 AM ET, yesterday in full. Each bet with its result, then the last 3 days, last 7
  days, since Dec 20, the week by bet (spreads, Overs, Unders, Second Wind) and by sport. Sent once each (private halftime/recap.json) to config/telegram.json recap_chat, Chris's own chat; the morning one goes to the plays group too (Chris, Dec 31: "in the morning only").
- Results opens on All (Chris, Jan 1: "I want to see an all"): every sport's plays together (Results only; the other tabs are one sport), By sport tiles, the sport
  on each row; a Second Wind category (the play's `wind`, since Dec 30) with its reason on the row; How it works explains Second Wind and its four bets (SH_WIND, keep it in step with second_half.TAGS).
- Hockey (Chris, Jan 1: "find me a NHL live betting system... I want full unit plays... all the alerts"; scripts/nhl_live.py, the Worker's nhlScan,
  tests/test_nhl_live.py): tested on scripts/nhl_live_prices.py's pull (job nhl-live, 786,000 credits: 13 live markets at both breaks, three
  seasons, 3,134 games; data_feed/oddsapi/nhl_live/), at the shared line. On: one-goal lead after the 2nd = live game Under at a fair price or better
  (444-249, +31.0u; best price +61.2u); a team down two after the 1st = its team total Over, 1.5 more (181-103, +16.8u) and after the 2nd, 0.5 more
  (364-182, +13.0u). Each up in all three seasons, recounted every build, off on its own if not. lead2 (two-goal lead, live Over) was on for an hour:
  the third season went 147-168, off. Out: 0-0 after the 1st Under 4.5 (102-80, 103-108, 52-32), two goals in the 1st -> 2nd period Over 1.5
  (-15.8u in 2024-25), 5+ goals (53-54 Over), moneylines after the 1st. Live shots and xG add nothing to the price. Luck check: no single cut of
  about 14,000 clears the bar luck alone sets (best z 4.03, luck's 95th 4.16), so judge these on plays since Jan 1. No bets before the game
  (Chris, Jan 2: "I don't want to see those NHL recommendations anymore"): the four Edge spots are out of Telegram, Plays and every record; the Edge tab keeps them.
  A game counts once (second_half.clean_plays; the Worker checks yesterday's file before 6 AM). 1 unit each; the alert names the
  best price; Telegram to Chris's own chat, not the group.
- The Stack (Chris, Jan 1: "use all of our data... this ultimate system"; scripts/stack.py, tests/test_stack.py): one vote a signal on a game's total
  (Due Factor, day of week, season lean, 4+ straight, no rest, after overtime, total far from a team's usual, line move; NBA at the half: the line
  itself), net = for minus against. More agreement wins more on totals in the NHL and NBA only (shuffle test: luck did as well 0.1% / 0.9% of the
  time); nothing on sides, College Basketball, NFL or College Football. Bets, up in every season, recounted every build: NBA 2nd half total at net 2+
  (99-64, +19.0u, two seasons; goes to the plays group like the other NBA plays), NHL one-goal lead after the 1st, net 2+ Under (stack1, 214-123,
  +26.7u), NHL one-goal lead after the 2nd with a team on no rest, Under at -300 or better (tired2, 208-82, +38.3u, the best hockey spot found). Our
  own pick is shown, never counted (with it the score did a little worse; only a month of picks). Alerts list what's for and against; Results has a
  Stack category; Plays shows each game's votes.
- The unseen-games test (Chris, Jan 1; scripts/hoops_live_prices.py, 1.34M credits: NBA at the end of the 1st, the half and the end of the 3rd, College
  Basketball at the half, three seasons, with each team's box score at the break; data_feed/oddsapi/hoops_live/). NBA Stack held: 162-113 on new games, all
  237-164 (+37.6u), Unders 137-80, Overs 100-84 (stack.TESTED + the games since). Luck: "stay with the hot team" (181-183, never turned on), 10 or fewer 1st
  half turnovers (98-99), quarter breaks. Changed: NBA sides need 5+ points better (second_half.FLOOR, was 4), the NBA Over after the 1st half total
  moved up is gone, College Basketball's outlier Under is tracked and never sent (TRACKED). Any new halftime idea gets tested there on a season it wasn't found in.
- Right side or wrong side (Chris, Jan 2: "start grading the bets afterwards... they just started fouling"; scripts/late_grade.py, tests/test_late_grade.py): every
  basketball and football play, where it stood with 2:00 left against what teams normally score in the last 2:00 of a game that close (our saved endings):
  60%+ = Right side, 40-60% = Toss-up, under 40% = Wrong side; a loss on the right side = bad beat, a win on the wrong side = got lucky. Results: on each row and three
  tiles. It changes no record. Notes (scripts/second_half_facts.py, saved as `h2` in data_feed/pbp): what happened after halftime, as Hurt the bet / Helped the bet: shooting,
  threes, late free throws, turnovers; football's red zone trips with no points, downs, called-back, return and 50+ yard touchdowns. They never change the grade. fetch_espn_pbp catches up Dec 20-31 (ESPN refused those nights) until Jan 6. Admin only. Plays marks the games already on Second Wind before halftime.
- NFL has no angle (checked Jan 2): 2nd half Overs and sides at a better number made money last season and lost this season. College Football's rules lean on few games
  last season (28 Overs, 7 Unders), so they're less proven than they look.
- Next: a Follow / Fade log (Marzano, Franco: every sport; Brian Edwards: College Basketball), graded by person, sport and bet
  type; a fade never makes a play by itself. NHL: check this season's two angles on last season's intermission prices.

## Line Moves tracker (admin only; Chris, Dec 29)

- scripts/move_tracker.py (every build, about 5 seconds; never stops it) -> premium/second_half/linemoves.json; admin's Line Moves tab
  (The four · Records · Our picks) reads it through the Worker's /second/get, sport "linemoves". Every move over the site's bar, both
  seasons, follow and fade, 1 unit at the close and the best price.
- The four (SIGNALS, picked Dec 28 from about 190 cuts, so partly luck): follow NBA 1Q spreads, NBA game total down = Under, fade NFL 1H
  totals, follow NHL 1P totals. `new` counts from SINCE (Dec 29) on: judge them on that only. No due effect after a bad day.
- All moves (Chris, Dec 30: "some of them will go into the top 4 and some of them won't"): the first tab ranks every move (sport, segment,
  market; totals also moving up / down) by units the way that made money, follow or fade: green = up in both seasons with 30+ games in each,
  a gold number = the top 4 now (move_tracker.ranked), pills Made money both seasons | Every move and the sports, then the green moves on the
  board with the bet. The first four (SIGNALS) stay fixed in a closed box for the fair test. Records: All sports first, green / red cells
  (20+ games). Our picks: green tiles = bet it, red = fade it; the fade is graded at the closing line and best price (picks_block `at`,
  `sports`), never the flipped record (11% on 1-8 was 7-2 the other way). Each tile leads with the bet to make and its record (Fade our
  pick 7-2), then "N pending"; a tap opens its games, pending first, then finished, each row the side to bet (picks `open` / `rows`, `g`).
- Our picks by the move (with / none / against, and fits / goes against the four). Tracked only: no pick changes until Chris says so.

## Cup of Coffee report (admin's Dashboard; Chris, Dec 30-31)

- scripts/coffee.py (every build, about 6 seconds; never stops it) -> premium/second_half/coffee.json; the Admin tab reads it through the
  Worker's /second/get, sport "coffee" (cfLoad / cfRender). His own handicapping report, never the public site; coffee brown (.cf), used nowhere else.
- In order: afternoon games (before 5 PM ET: how many, how teams do in them), where it agrees (2+ kinds of evidence on one side, nothing against),
  last night (picks, Best Bets, parlays, live betting, outliers, the four moves, personas), parlays since launch, hot or due (last 7 game days 8+ points off
  the season, or 4+ days in a row), today (outliers, no rest / long rest, tracked moves, best and worst on this weekday, streaks).
- Outliers (coffee.OUT, tested Dec 31 over three seasons; records recounted every build): College Basketball total 10+ above a team's usual: a season high
  = Over (363-301), seen before = Under (257-191); NBA favorite laying 12+ more than usual (116-80); College Football total under both teams' season low =
  Under (32-19); NFL favorite laying 8+ more than usual (33-21). Picked from about 60 cuts, so some of it is luck: judge them on games from Dec 31 on.
- After overtime, after a shutout (Chris, Jan 1; coffee.after_part): every team's next game over three seasons (ATS and the total, game and first half /
  period; all, and with no day off), who is in the spot today (football: the next 7 days); green = up in all three seasons, 40+ bets: NBA Under after OT
  (149-116, no day off 31-17), NFL Under after OT (51-37), College Football after being shut out ATS (44-30). Football shutouts both ways. Hot or due never
  lists overtime vs regulation.
- Parlays: every posted ticket in premium/parlays/ (the All set, a ticket on two pages once), 1 unit at the posted price, a push drops out.
- Next: injuries, and the pace question (who dictates it).

## Quarterly Reports: due to turn (admin only; Chris, Jan 2)

- scripts/quarters.py (every build, before the coffee; never stops it) -> premium/second_half/quarters.json; admin's Quarterly Reports tab (qrRender,
  Worker /second/get, sport "quarters") and Cup of Coffee's "Be careful: due to turn". Every in-season sport, team and market: a record 12+ points from
  its no-vig prices, 5+ in each half of its games (NEED games), by quarter of the season; today's games (football: the next 7 days) with one; our picks
  and Best Bets that lean on one. His words: "hey, be careful here, this is due to turn the other way".
- Tested on up to three seasons a sport (data_feed/backtest/quarters.json; rerun `python3 scripts/quarters.py --test`): almost none of a hot record carries
  into the next game (23,321 next games, 51%, -576u), but the other side loses too (-1,064u). A warning, never a fade by itself. `held`: the few spots
  up in every season (60+ games, +5u); best NHL puck line on teams that keep losing it (84-53, +32.2u). `since` counts from Jan 2: the fair test.
- It never blocks or changes a pick (our picks leaning on a hot record did better than the rest), and nothing of it shows on the public site.
- Before any Best Bet goes up in a chat: run scripts/quarters.py's build(write=False) and tell Chris when a bet leans on one (Jan 2: the Kraken 1st
  Period Over went up at 30-8 with the prices saying 57%).

## Live scores (Chris, Dec 17; canvas "Live scores on Odds and Matchups", option A)
- Odds and Matchups pages only (sport.js lvStart / lvPoll / lvApply; template.html .lv*): ESPN's public scoreboard
  (site.api.espn.com, CORS open) every 30 seconds from the visitor's browser, only while a game on today's slate is
  under way (from 10 minutes before a start to 6 hours after), paused in a hidden tab. No LIVE word: the start time's
  spot reads the period and clock with a small red dot ("2nd · 4:26", phones "2Q 4:26"; NCAAB 1H / 2H, NHL 1P-3P, OT,
  2OT, SO, HT, "End 1st"; baseball "Top 5th", phones T5 / B5 / M5 / E5), "Final" (· OT) after; each team's score right
  after its name (Matchups' b.mc-sc, Odds' b.lv-sc), the trailing team muted; a Matchups card's finished segment as one
  muted line ("1Q FINAL · POR 29-23", from ESPN's linescores). Games match by ESPN id (data.json ids), NHL by the two
  team codes (LV_ALIAS). sports.SHOW_LIVE stays False everywhere else (the old red "LIVE · 2ND" text).
  Dec 18 (Chris: "on 1st Quarter it shows 42-17"): the live scores follow the card's pill: a segment pill shows that
  segment's score from ESPN's linescores (2H: the periods after the half), the corner "Final · 1Q" once it's over; the
  "1Q FINAL · ..." line is gone. Best Bets articles' TV channel is plain text (no link to Games on TV).

## Reddit cheat sheets (Chris, Dec 31)

scripts/cheat_sheets.py OUT_DIR [first start, e.g. 14:00]: a 1200x1350 card each for NHL, NBA and College Basketball (the 10 best 1st period / quarter /
half bets by last 10; last 5, season, the running streak, best odds; logo and runtoyourbets.com), for one post in r/RunToYourBets, the title "Cheat Sheets
for ...". Never part of the site build. Dec 30's got 271 views. Chris posts by hand. Informative, never bragging: no "Best Bets went 8-1" posts. A game with no saved line ends a streak (Chris, Jan 2; RUN).

Pick of the Day in r/sportsbook (Chris edited the Jan 2 draft himself: "just keeping it more simple"; he posts by hand): Record / Net Units / ROI / Last Pick, then "Basketball | NBA | 8:00 PM ET" and the
matchup, then "RTYB Pick: {bet} ({price}), 1 unit" (always "RTYB Pick" there), three short paragraphs of 3 to 6 short sentences (the case; the other side; the line and a closing thought), no "What worries me"
label, no one-line paragraphs, no injury lists, no links, "Good luck if tailing!". The full example is in the nightly "Reddit Pick of the Day" scheduled task.
