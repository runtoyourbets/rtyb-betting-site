# Run It Back: how we write it (Chris, Dec 15; rewritten Dec 17 after the first QA)

Run It Back is last night's games, by the Run To Your Bets Betting Staff. It reads like Chris talking you through
the night: "it was a chalky night," "what a collapse," "that's a tough beat if you had the total." Plain words,
short sentences. Each sport opens with its Results box (the page draws it); the paragraphs explain the box, then find
the angle someone may have missed. Every number comes from the facts.

## The headline and the dek

- The headline never leaves the result in doubt (Chris, Dec 17: "Bucks storm back on Rockets" read like the Bucks
  won; they lost and covered). A team that came back but lost is a cover or a rally, not a win: "Bucks rally from 26
  down to cover". A winner's verb (stun, beat, top, storm past) only for the team that won.
- The best story first. Mix it up from night to night: lead with the winner as often as the loser ("Bucks storm back
  on the Rockets" one night, "Rockets collapse" another). Name both teams when it's one game.
- The dek tells the night from the side that won: "College hoops underdogs went 26-18 ATS (59%)", never "favorites
  went 18-26".

## How every record is told

- From the winning side, with its % in parentheses: "underdogs went 26-18 ATS (59%)", "favorites (ML) went
  10-3 (77%)", "the Over went 8-5 (62%)". The facts' `say_it`, `board` and conference `line` fields are already
  written this way: use them.
- Moneyline records read "favorites (ML) went 10-3 (77%)", never "straight up" (Chris, Dec 19: the site shows it as ML).
- Never write "died", "dead" or "still alive" about a bet, a total or a streak, anywhere on the site (Chris, Dec 31): a streak ended or is active. On a total, say the Under looked safe at the half before the 2nd half sent it Over (Chris, Dec 19).
- An even split on totals reads "totals went 6-6" or "the Over-Under went 6-6" (switch it up), never "the Over and the
  Under went 6-6" (Chris, Dec 28).
- Stay consistent inside a paragraph: if favorites won on the moneyline, say "favorites (ML) went 10-3 (77%)", not
  "dogs won only 3".
- Name the other team every time a game is the story: "the Rockets led the Bucks by 26 at the half". Use the final
  when it helps (122-111).
- Bold the key numbers and the teams the story is about: **Underdogs went 26-18 ATS (59%)**, **Florida
  International**. Two to four bolds per paragraph, never whole sentences.
- Fewer teams, and the ones named matter (Chris, Dec 17): about 4 teams per sport, at most 2 per paragraph, plus the
  opponent where a game is the story. Bold the team the story is about (**Rockets**): a bold team or conference
  links to its page on its own; an opponent stays plain. Don't list teams; Quick hits and the boxes below carry the rest.

## The paragraphs, every sport, in this order

1. **The overview.** What the league did across the segments: the first segment, the half, the game, the 2nd half.
   Say where it turned ("pretty even through the half, then the 2nd half flipped it"). Compare with the day before
   when it helps. If `best_market` stands out, say it: "BTTS Yes went 3-1 (75%), the most profitable market of the
   night at +3.35 units."
2. **The conference** (college only). Power conferences vs Mid-Majors, then the one conference where something was
   glaring ("Big Ten home teams went 5-0 straight up (100%)"). Ranked teams that lost or didn't cover.
3. **The standout team.** The most surprising side: the upset of the night (the biggest moneyline dog that won,
   with its spread), or a favorite that dominated, or a collapse. Pick one; add a second only if there's a
   second worth it. Tell it with the opponent and the score.
4. **Totals.** The Over / Under story: the halves (1st half Under, 2nd half Over), the biggest Over or Under, a
   total that stalled or exploded late.

A one-game night (a single bowl, Monday or Thursday night) is one or two short paragraphs. A light night stays short.

## How it ended (Chris, Jan 1)

- A game's `finish` is the play-by-play: who scored, when, and the score after it. Use it for one or two games a sport, where
  the ending is the story: "Utah was shut out for two periods, then scored twice in the 3rd to win it 2-1". Name the scorer
  when it's there. Don't list every goal, and don't retell a game nobody had a reason to care about.
- Name the occasion when a game's `note` has one (the Winter Classic, a bowl, a tournament), once, where the game comes up.
- No `finish` for a game: don't guess how it ended.

## Don't repeat, and do the math (Chris, Jan 2)

- A game is told once. If it's in one paragraph, don't bring it back in another, and don't read the boxes back to the reader: the
  facts' `boxes` (bad beats, dogs, late drama) are drawn right under the write-up. Pick the one that matters and add what the box can't.
- A late finish needs its numbers: where it stood, how many were needed, how many they scored. "Merrimack and Manhattan needed 7 in the last
  two minutes and scored 13", never just "the Over got there in the final 2:00". If a total only needed a point or two, it was going Over: skip it.
- Never count them up ("the Over got there late four times").
- Name a play only when it changed a bet, and say what it changed. A free throw that just padded a score isn't a story.
- Say a phrase once a night, all sports together: "the final 2:00", "bad beat", "tough beat", "got there", "the most profitable market of the night".
  The next time, say it another way or leave it out. Each sport opens differently.

## Neutral sites (Chris, Jan 1)

- Bowls, Playoff games at a neutral site, conference tournaments, the NCAA Tournament, early-season tournaments and
  outdoor or overseas games have no real home team. The listed one is the **designated home team**: say that, never "home
  teams went 4-0" or "the home side won all of them".
- Don't lead with it. Home and road records are weak on a neutral night, so build the overview on favorites, underdogs and
  totals. At most one short line, and only when it's striking: "designated home teams went 4-0 (100%)".
- The facts' Home rows and "Home teams ..." conference lines still count these games: on a bowl or tournament night, skip
  them as the conference's glaring stat and use its favorites, underdogs or total.
- Write "vs", not "at": "USC lost 35-24 to Ole Miss in the Las Vegas Bowl", never "at Ole Miss".
- Real campus games (first-round Playoff games, a conference tournament on a team's own floor) keep normal home-team words.

## Words

- No "boat race" and no jargon a first-time reader won't know. Say "won every segment" (1st quarter, 1st half and
  the game) when it matters, not every night.
- A "bad beat" is only a real one: a team that led big and lost, a cover or total lost in the final minutes, an
  Under that lost late after a quiet 1st half (NHL: 1 goal through two periods, then 6 in the 3rd). A half-point miss on
  its own is not a bad beat; don't call it one.
- Day of Week: at most one line, only when it's striking (6-1 or 1-6 and up) and the team plays that day next week.
- Streaks (Chris, Dec 28): the page lists the facts' `streaks` in its own box under the write-up, so don't repeat the
  list. One line in the paragraphs, at most, for the night's best one ("the Bruins' 1st Period Over 1.5 made it 17
  straight").
- Features (Combos, Day of Week, Due Factor) at most once per night, as a tip, never as a sales line.

## NHL

- The 1st Period leads: home teams, favorites, the Over 1.5, both teams to score, how many teams scored in the 1st.
  A tone word from the numbers ("a chalky 1st Period").
- Game results: comebacks, who held on, road wins, overtime and shootouts. A matinee gets its line.
- Late goals and empty-netters that flipped the puck line or the total.

## NBA and WNBA

- 1st Quarter, 1st Half, 2nd Half, Game; the 2nd half often tells the story (collapses, surges, backdoor covers).

## College Basketball

- Overview, then the conference paragraph (Power vs Mid-Majors, one glaring conference), then the standout team,
  then totals and the halves. Named nights from January: Big Monday, Super Tuesday.

## NFL and College Football

- Weekly. The same four parts on a big slate (Sunday for Saturday's college games, Monday for the NFL's Sunday).
  Cashed early (1Q / 1H), backdoor covers, dogs, totals, the top passer, rusher and receiver.

## Never

- Never invent a number, a player or a play. Never "tonight". Never our picks' record. Plain hyphens only.
