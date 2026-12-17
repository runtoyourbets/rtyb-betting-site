# Picks of the Day: the rules

Draft rules for review (Chris, Dec 17). Open questions are at the bottom. The parlay formula is still being worked out.

## What it is

A short dated article per sport, written by the RTYB Betting Staff, that pulls the best early-segment plays off the
Picks board and says why each one made it. The Picks pages stay as they are; this is the daily write-up on top of them.
Fully automated: it drafts, runs its checks and publishes on its own (same as Run It Back).

## Byline

- By RTYB Betting Staff, linked to /betting-staff/. Never CD or DJ: those bylines are for opinion pieces.
- Every Picks of the Day article is listed on the staff page.

## Early segments only

Full-game lines never appear as picks. At most they show as context ("the 1st Half line is 4 points shorter than the game").

| Sport | Segments |
|---|---|
| NBA | 1st Quarter, 1st Half |
| College basketball | 1st Half |
| NHL | 1st Period |
| NFL | 1st Quarter, 1st Half |
| College football | 1st Quarter, 1st Half |
| MLB, college baseball (when they start) | First 5 innings, 1st inning |
| WNBA (when it starts) | 1st Quarter, 1st Half |

## How many, and when

- **Daily sports** (NBA, NHL, college basketball, MLB, WNBA): one article per sport per day.
- **NFL:** one article per week. It posts Thursday morning, covers the whole week and updates itself as games are graded.
- **College football:** one article per bowl day in bowl season and CFP rounds, one per week in the regular season.
- **The floor:** a sport needs 3 or more games with a qualifying pick. Below that, no article that day. Never a 1-game article.
- **Publish time:** 10:00 AM ET (daily sports), Thursday 10:00 AM ET (NFL week). After the morning line moves settle.

## Titles and URLs

The segment comes right after the sport, which is how people search it.

| Kind | Title | URL |
|---|---|---|
| Daily | NBA 1st Quarter Picks Today: Thursday, Dec 17 | /nba/picks/2026-12-17/ |
| Daily | NHL 1st Period Picks Today: Thursday, Dec 17 | /nhl/picks/2026-12-17/ |
| Daily | College Basketball 1st Half Picks Today: Thursday, Dec 17 | /college-basketball/picks/2026-12-17/ |
| NFL week | NFL Week 15 1st Half Picks & Predictions | /nfl/picks/2026-week-15/ |
| Bowl day | College Football Bowl 1st Half Picks: Friday, Dec 18 | /college-football/picks/2026-12-18/ |

- When the sport has two segments, the title names the one with more picks. The other is a section inside.
- The dek names the count and the headliner: "5 picks tonight, led by a Stacked 1st Quarter play on the Knicks."

## Which picks make it

1. Only today's posted picks from the Picks board (picks_log_v2), early segments only, games not yet started.
2. One pick per game. When a game has two, keep the higher one in this order.
3. The order: Stacked first, then by tier (A, then B), then by points, then by win rate.
4. **Daily:** up to 5 picks. **NFL week:** up to 8. **Bowl day:** every bowl game that has a pick.
5. The pick's line and price are frozen at publish time, the number the trends were checked against.

## What each pick shows

- The matchup with logos and start time, linked to its matchup page.
- The bet: segment, market, line and price (for example: Knicks 1st Quarter -1.5 (-110)).
- Its persona badges (Stacked, Hot, Rider and so on) with the same icons as the Picks page.
- **The one-line why:** the single strongest trend behind it, framed from the winning side with the % in parentheses.
  Example: "The Knicks are 14-4 ATS (78%) in the 1st Quarter at home."
- The win-rate color, same scale as the Picks page.

## The article

1. Label (sport, Picks of the Day), headline, dek, byline, published time.
2. The picks, in the order above.
3. One short paragraph tying the card together (for example: three of five picks are home favorites in the 1st Quarter).
   Bold the teams. No more than 3 sentences.
4. Links: the sport's Picks page, Trends, Odds, Best Bets for the same games, the matchup pages.
5. 21+ line.

## Writing rules

- Plain hyphens only, no en or em dashes.
- Records framed from the side that won, with the % in parentheses.
- Every number in the text must come from the facts (same check as Run It Back).
- No "lock", "guaranteed" or "can't lose". A pick is a lean backed by numbers.
- Never copy or mention another site's picks.

## Auto-publish checks

The article publishes on its own unless a check fails. Then it stays a draft and Telegram pings Chris.
- Headline 10-90 characters, dek 20-180.
- At least 3 picks, every one an early segment, every game not yet started.
- Every number in the text appears in the facts.
- No en or em dashes, no banned words.

## No records (Chris, Dec 17)

- The records shown are the trends behind each pick, before the game. Never a record of our own picks, on the
  article, the staff page, the Picks pages or anywhere else (same as Best Bets: best_bets.SHOW_RECORD False).
- No win / loss marks on past articles. The reader decides whether to follow or fade.
- The one exception: the persona win rate % on the Picks pages (What Kind of Bettor Are You?) stays (Chris, Dec 17).
- Picks are still graded quietly in the data, so we can see what's working. That never shows on the site.

## Where it shows up

- The news sitemap and IndexNow, the minute it publishes.
- The Telegram morning card (one link per sport).
- The sport's Picks page (a "Today's Picks of the Day" link at the top) and the staff page.

## Parlay of the Day (formula to come)

- Title: "1st Half Parlay of the Day: Thursday, Dec 17" (cross-sport). NFL weekly: "NFL Week 15 1st Half Parlay Picks".
- URL: /parlays/2026-12-17/ and /nfl/parlays/2026-week-15/.
- Early segments only, one leg per game, never two legs from the same game (many books won't take correlated legs).
- Same byline, checks and sitemap as Picks of the Day. No record shown.
- Still to decide: how legs are chosen, how many legs, odds range, free or Premium.

## Open questions for this afternoon

1. Free or Premium: are all the picks free, or the first few free (the Picks page shows 3 free)?
2. Publish time: 10:00 AM ET, or earlier for the Telegram card at 8:00?
3. The floor: is 3 games with a pick right, or higher for college basketball (huge slates)?
4. The parlay formula.
