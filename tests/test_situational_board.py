"""The Situational Results board (assets/situational.js boardHtml, the shared
definition in assets/splits/sections.js), run in Node on every sport's saved
data (scripts/sit_check.js): Chris's Splits rebuild, Nov 30."""
import json
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {'nba': 'nba/data.json', 'nhl': 'nhl/sport.json', 'mlb': 'mlb/data.json', 'nfl': 'nfl/data.json',
         'ncaab': 'college-basketball/data.json', 'ncaaf': 'college-football/data.json', 'wnba': 'wnba/data.json'}
# words that belong to one kind of sport only: never in another's glossary
FOREIGN = {
    'basketball': ['puck', 'period', 'goalie', 'inning', 'run line', 'kickoff', 'shootout'],
    'football': ['puck', 'period', 'goalie', 'inning', 'run line', 'tip-off', 'shootout', 'back-to-back'],
    'nhl': ['quarter', 'tip-off', 'inning', 'run line', 'kickoff', 'bye'],
    'mlb': ['puck', 'period', 'quarter', 'tip-off', 'goalie', 'kickoff', 'shootout'],
}
KIND = {'nba': 'basketball', 'wnba': 'basketball', 'ncaab': 'basketball', 'nfl': 'football', 'ncaaf': 'football', 'nhl': 'nhl', 'mlb': 'mlb'}
_CACHE = {}


def board(sport):
    if sport not in _CACHE:
        out = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'sit_check.js'), sport, os.path.join(ROOT, FILES[sport])],
                             capture_output=True, text=True, encoding='utf-8', check=True)
        _CACHE[sport] = json.loads(out.stdout)
    return _CACHE[sport]


def text(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html))


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class BoardTest(unittest.TestCase):
    def test_glossary_has_no_other_sports_terms(self):
        for sport in FILES:
            g = text(board(sport)['glossary']).lower()
            self.assertIn('glossary', g, sport)
            for w in FOREIGN[KIND[sport]]:
                self.assertNotRegex(g, r'\b' + re.escape(w), f'{sport} glossary says "{w}"')

    def test_five_sections_each_mode(self):
        for sport in FILES:
            for k, b in board(sport)['boards'].items():
                for side in ('sides', 'totals'):
                    n = len(re.findall(r'class="sx-sec"', b[side]))
                    if side == 'sides' and 'no sides market' in b[side]:
                        continue   # MLB's 1st inning: NRFI / YRFI only
                    self.assertEqual(n, 5, f'{sport} {k} {side}: {n} sections')

    def test_totals_count_each_game_once(self):
        # the Day of week strip splits every game in the view by its day: in
        # Totals its records add up to the games, never twice that
        for sport in FILES:
            d = board(sport)
            for k, b in d['boards'].items():
                m = re.search(r'<h4>Day of week</h4>.*?<div class="sx-strip">(.*?)</div></div>', b['totals'], re.S)
                if not d['games'][k]:
                    continue
                self.assertTrue(m, f'{sport} {k}: no Day of week strip')
                total = sum(sum(int(x) for x in r if x) for r in re.findall(r'sx-rec nw">\(?(\d+)-(\d+)(?:-(\d+))?\)?<', m.group(1)))
                self.assertEqual(total, d['games'][k], f'{sport} {k}: Totals day strip counts {total}, {d["games"][k]} games')

    def test_start_time_windows(self):
        # Chris, Dec 31: College Basketball and the NHL split at 3, 6 and 9 PM ET, both modes, every game once
        for sport in ('ncaab', 'nhl'):
            for k, b in board(sport)['boards'].items():
                if not board(sport)['games'][k]:
                    continue
                for side in ('sides', 'totals'):
                    t = text(b[side])
                    for w in ('3 to 5:59 PM ET', '6 to 8:59 PM ET', '9 PM ET or later'):
                        self.assertIn(w, t, f'{sport} {k} {side}')
                    self.assertNotIn('Matinee', t)
                    self.assertNotIn('Afternoon', t)

    def test_no_zero_tie_column(self):
        # a view whose ties / pushes are all zero shows W-L, never 144-151-0
        # (when some row has a tie the column stays, and its zeros with it)
        for sport in FILES:
            for k, b in board(sport)['boards'].items():
                for side in ('sides', 'totals'):
                    for sec in re.findall(r'<div class="st-card sx-card.*?(?=<div class="st-card sx-card|</section>)', b[side], re.S):
                        recs = re.findall(r'sx-rec nw">\(?(\d+)-(\d+)(?:-(\d+))?\)?<', sec)
                        thirds = [r[2] for r in recs if r[2]]
                        if thirds and not any(int(t) for t in thirds):
                            # every column in the card is zero: it must be a column some other card in the view needs
                            self.assertTrue(re.search(r'sx-rec nw">\(?\d+-\d+-[1-9]\d*\)?<', b[side]), f'{sport} {k} {side}: a -0 column with no ties in the view')

    def test_full_game_moneyline_never_shows_ties(self):
        for sport in ('nba', 'nhl', 'mlb', 'ncaab', 'ncaaf', 'wnba'):
            b = board(sport)['boards'].get('game')
            if not b:
                continue
            self.assertNotIn('Moneyline<small class="sx-mhs">W-L-T', b['sides'], sport)


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class SegmentLineTest(unittest.TestCase):
    """Favorite / underdog tiers use the graded segment's OWN spread (Chris,
    Nov 30: a 1st quarter is never 8 points)."""
    def tiers(self, sport):
        js = (f"var C = require({json.dumps(os.path.join(ROOT, 'scripts', 'sit_check.js'))});"
              f"var D = JSON.parse(require('fs').readFileSync({json.dumps(os.path.join(ROOT, FILES[sport]))}, 'utf8'));"
              f"process.stdout.write(JSON.stringify(C.tiers({json.dumps(sport)}, D)));")
        return json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, encoding='utf-8', check=True).stdout)

    def test_tiers_count_the_segments_own_line(self):
        for sport in ('nba', 'wnba', 'ncaab', 'nfl', 'ncaaf'):
            for k, groups in self.tiers(sport).items():
                for rows in groups:
                    prev_hi = 0
                    for r in rows:
                        self.assertEqual(r['bad'], 0, f'{sport} {k} {r["label"]}: counted a game with no {k} line')
                        hi = re.search(r'(\d+(?:\.\d+)?)\+?$', r['label'])
                        top = None if r['label'].endswith('+') else float(hi.group(1))
                        if r['n']:
                            self.assertGreater(r['min'], prev_hi - 1e-9, f'{sport} {k} {r["label"]}')
                            if top is not None:
                                self.assertLessEqual(r['max'], top, f'{sport} {k} {r["label"]}')
                        prev_hi = top or prev_hi

    def test_no_game_sized_tiers_on_a_first_quarter(self):
        for sport in ('nba', 'wnba', 'nfl', 'ncaaf'):
            for rows in self.tiers(sport)['1q']:
                for r in rows:
                    self.assertNotRegex(r['label'], r'\b(8|7|10)\+?$', f'{sport} 1Q: {r["label"]}')
