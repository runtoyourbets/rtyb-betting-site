"""Run It Back (Chris, Dec 15): the stories come from code, the page shows only approved nights."""
from datetime import datetime, timezone
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import run_it_back as R  # noqa: E402


class FakeS:
    def team(self, slug):
        return {'short': slug.title()}

    def code(self, slug):
        return slug.upper()

    doc = {}


def night(key='nba'):
    n = object.__new__(R.Night)
    n.key, n.night, n.S, n.pbp, n.nhl = key, '2026-12-14', FakeS(), {}, {}
    n.first = {'key': '1q', 'label': '1st Quarter'}
    return n


def game(a, h, sa, sh, away_line, total, ml_a, ml_h):
    return {'id': '1', 'away': a, 'home': h, 'as': sa, 'hs': sh, 'state': 'final',
            'fo': {'game': {'ats': {'away': {'line': away_line}}, 'total': {'line': total}, 'ml': {'away': ml_a, 'home': ml_h}}}}


class Stories(unittest.TestCase):
    def test_easy_money_and_dog(self):
        n = night()
        x = n.game(game('phi', 'orl', 101, 133, -2.5, 211.5, -125, 115))
        self.assertIn('easy', x['tags'])
        self.assertIn('total_big', x['tags'])
        b = n.rows([x])
        self.assertEqual(b['easy'][0]['text'], 'Orl +2.5 won by 32')
        self.assertEqual(b['easy'][0]['pill'], ['win', 'Covered by 34.5'])
        y = n.game(game('bkn', 'det', 108, 106, 9, 211.5, 290, -330))
        self.assertIn('dog', y['tags'])
        self.assertEqual(n.rows([y])['dogs'][0]['text'], 'Bkn +290 won 108-106')

    def test_bad_beat_by_half_a_point(self):
        n = night()
        x = n.game(game('no', 'lal', 103, 111, 7.5, 225.5, 250, -280))
        self.assertIn('beat_spread', x['tags'])
        # Chris, Dec 17: a half-point miss on its own is not a bad beat
        self.assertEqual(n.rows([x])['beats'], [])

    def test_framed_from_the_winning_side(self):
        import run_it_back as r
        self.assertEqual(r.framed('Favorites (ATS)', '18-26-0'), 'Underdogs 26-18 ATS (59%)')
        self.assertEqual(r.framed('Over/Under', '25-18-0'), 'Over 25-18 (58%)')
        self.assertEqual(r.framed('Over/Under', '18-25-0'), 'Under 25-18 (58%)')
        self.assertEqual(r.framed('Favorites (ML)', '10-3-0'), 'Favorites (ML) 10-3 (77%)')
        self.assertEqual(r.framed('Home (ML)', '4-8-1'), 'Road teams (ML) 8-4 (67%)')
        self.assertEqual(r.framed('O/U 1.5', '4-0'), 'Over 1.5 4-0 (100%)')

    def test_even_totals_say_totals(self):   # Chris, Dec 28
        self.assertEqual(R.framed('Over/Under', '6-6-0'), 'Totals 6-6 (50%)')
        self.assertEqual(R.framed('O/U 1.5', '3-3'), 'Over-Under 1.5 3-3 (50%)')

    def test_streak_words(self):   # Chris, Dec 28
        w = lambda *a: R.streak_words(*a)
        x = w('nhl', 'Bruins', 'going', '1st Period', 'tot', 'all', 'O', 3, ['U', 'O', 'O', 'O'])
        self.assertEqual((x['text'], x['sub'], x['pill']), ('Bruins went Over 1.5 again in the 1st Period',
                                                            'Over 1.5 is 3-1 (75%) in the 1st Period this season', '3 straight'))
        x = w('nfl', '49ers', 'ended', '', 'su', 'all', 'W', 7, ['W'] * 7 + ['L'])
        self.assertEqual((x['text'], x['sub'], x['pill']), ("49ers' run of wins is over", 'Fell to 7-1 (ML) this season', 'Ended at 7'))
        x = w('nfl', 'Jaguars', 'improved', '', 'ats', 'all', 'W', None, ['W'] * 8 + ['L'] * 2 + ['W'])
        self.assertEqual((x['text'], x['pill']), ('Jaguars improved to 9-2 ATS', '82%'))

    def test_streaks_stop_at_the_night(self):
        n = object.__new__(R.Night)
        n.key, n.night, n.sp = 'nba', '2026-12-06', R.sports.BY_KEY['nba']
        n.S = type('S', (FakeS,), {'doc': {'teams': {'bos': {}}, 'games': {
            f'2026-12-{d:02d}': [{'id': str(d), 'away': 'bos', 'home': 'zz', 'state': 'final',
                                  'fr': {'game': {'sc': [100, 90], 'su': 'W'}}}] for d in range(1, 9)}}})()
        rows = n.streaks()
        self.assertEqual([(r['text'], r['pill']) for r in rows], [('Bos won again', '6 straight')])

    def test_late_flip_from_play_by_play(self):
        n = night()
        n.pbp = {'1': {'pre2': [110, 112], 'late': [[4, '0:03', 115, 112, 'Brunson three']], 'leaders': []}}
        x = n.game(game('ny', 'hou', 115, 112, 1.5, 230.5, 100, -115))
        self.assertIn('late_winner_flip', x['tags'])


    def late_game(self, pre2, late, sa, sh, line, total):
        n = night()
        n.pbp = {'1': {'pre2': pre2, 'late': late, 'leaders': []}}
        x = n.game(game('phi', 'mil', sa, sh, line, total, -500, 400))
        return n.rows([x])

    def test_late_over_does_the_math(self):   # Chris, Jan 2: "they needed 1 point... that game was going over"
        self.assertEqual(self.late_game([60, 72], [], 62, 74, -30.5, 133)['beats'], [])
        b = self.late_game([60, 67], [], 66, 74, -30.5, 133.5)
        self.assertEqual([(r['text'], r['pill']) for r in b['beats']],
                         [('Under 133.5 had 6.5 points to spare with 2:00 left. They scored 13', ['over', 'Over by 6.5'])])
        self.assertEqual(b['late'], [])   # never the same game twice

    def test_lost_cover_says_what_did_it(self):
        late = [[4, '1:00', 109, 101, 'x'], [4, '31.0', 113, 101, 'Dominick Barlow makes free throw 2 of 2']]
        b = self.late_game([104, 101], late, 113, 101, -11.5, 240.5)
        self.assertEqual(b['beats'][0]['text'], 'Mil +11.5: down 3 with 2:00 left, lost by 12. The Phi scored the last 9 points')
        self.assertEqual(b['late'], [])

    def test_play_words(self):
        import run_it_back as r
        self.assertEqual(r.play_words('Dominick Barlow makes free throw 2 of 2'), "Dominick Barlow's free throw")
        self.assertEqual(r.play_words('Kyler Kasper 4 Yd pass from Bear Bachmeier (Bear Bachmeier Pass to Walker Lyons for Two-Point Conversion)'),
                         "Bear Bachmeier's 4-yard touchdown pass to Kyler Kasper and a two-point conversion")

    def test_repeats_asks_for_another_try(self):
        import run_it_back as r
        self.assertEqual(r.repeats({'sports': {'nba': {'lines': ['A tough beat.']}}}), [])
        self.assertEqual(len(r.repeats({'sports': {'nba': {'lines': ['A tough beat.']}, 'nhl': {'lines': ['A bad beat.']}}})), 1)

    def test_how_it_ended(self):   # Chris, Jan 1: Utah's two late goals in the Winter Classic
        n = night('nhl')
        n.first = {'key': '1p', 'label': '1st Period'}
        row = lambda per, t, home, who: [per, t, 3, home, 0, 0, 'wrist', '1551', 9, who]
        n.nhl = {'1': {'a': 'COL', 'h': 'UTA', 'as': 1, 'hs': 2, 'ev': 'NHL Winter Classic', 'n': {'5': 'Clayton Keller'},
                       's': [row(2, 100, 0, 4), row(3, 600, 1, 5), row(3, 1115, 1, 6)]}}
        x = n.game(game('col', 'uta', 1, 2, -1.5, 6.5, -127, 116))
        self.assertEqual(x['note'], 'NHL Winter Classic')
        self.assertEqual(x['finish'], ['Uta goal by Clayton Keller with 10:00 left in the 3rd: Col 1, Uta 1',
                                       'Uta goal with 1:25 left in the 3rd: Col 1, Uta 2'])

    def test_finish_only_when_close(self):
        n = night()
        n.pbp = {'1': {'pre2': [110, 112], 'late': [[4, '0:03', 113, 112, 'Brunson three']], 'leaders': []}}
        x = n.game(game('ny', 'hou', 113, 112, 1.5, 230.5, 100, -115))
        self.assertEqual(x['finish'], ['0:03 left in regulation: Brunson three (Ny 113, Hou 112)'])
        y = n.game(game('ny', 'hou', 130, 112, 1.5, 230.5, 100, -115))
        self.assertEqual(y['finish'], [])

    def test_neutral_game_reads_vs(self):
        n = night()
        x = n.game({**game('usc', 'miss', 24, 35, 7.5, 50.5, 200, -240), 'neutral': True})
        self.assertEqual(n.row(x, '', ('win', ''), None)['matchup'], 'Usc vs Miss')


class SpecialGames(unittest.TestCase):
    def test_event_name(self):
        import nhl_pbp
        self.assertEqual(nhl_pbp.event_of({'specialEvent': {'name': {'default': 'Discover NHL Winter Classic'}}}), 'NHL Winter Classic')
        self.assertIsNone(nhl_pbp.event_of({}))


class Walkthrough(unittest.TestCase):   # Chris's Dec 15 rules
    def test_boat_race_and_came_up_short(self):
        n = night()
        n.S.segments = [{'key': '1q', 'label': '1st Quarter'}, {'key': '1h', 'label': '1st Half'}]
        g = game('wsh', 'bos', 103, 134, 7.5, 212.5, 240, -265)
        g['res'] = {'1q': {'sc': [22, 40]}, '1h': {'sc': [47, 71]}}
        g['fr'] = {'2h': {'sc': [56, 63]}}
        h = game('mia', 'chi', 125, 120, -8.5, 233.5, -330, 285)
        h['res'] = {'1q': {'sc': [27, 33]}, '1h': {'sc': [74, 57]}}
        h['fr'] = {'2h': {'sc': [51, 63]}}
        xs = [n.game(g), n.game(h)]
        st = n.segment_stories(xs)
        self.assertEqual(st['boat_races'], ['Bos'])
        self.assertEqual(st['came_up_short'][0]['team'], 'Mia')
        self.assertEqual(n.pairings(xs), {'Favorite + Over': ['Bos'], 'Dog + Over': ['Chi']})


class Pages(unittest.TestCase):
    def test_only_live_nights_get_pages(self):
        docs = [{'night': '2026-12-14', 'status': 'draft', 'headline': 'x', 'facts': {}},
                {'night': '2026-12-13', 'status': 'live', 'headline': 'Nets stun Detroit', 'dek': 'd', 'facts': {}, 'sports': {}}]
        with mock.patch.object(R, 'live_nights', return_value=[d for d in docs if d['status'] == 'live']):
            out = R.pages()
        self.assertEqual([p[0] for p in out], ['run-it-back/2026-12-13/', 'run-it-back/'])
        body = out[0][3]('../../')
        self.assertIn("Missed yesterday&#x27;s action? Let&#x27;s run it back.", body)
        self.assertIn('By RTYB Betting Staff', body)
        self.assertNotIn('CD', body)
        self.assertNotIn('onight', body)


class Holds(unittest.TestCase):
    FACTS = {'nba': {'games': [{'an': 'Pistons', 'hn': 'Thunder', 'as': 127, 'hs': 117, 'halves': [[69, 60], [58, 57]]}]}}

    def doc(self, line, **kw):
        return dict({'night': '2026-12-22', 'status': 'draft', 'headline': 'Pistons stun the Thunder', 'dek': 'Detroit won it on the road.',
                     'sports': {'nba': {'on': True, 'lines': [line]}}, 'facts': self.FACTS}, **kw)

    def run_draft(self, cur, writes):
        saved = []
        with mock.patch.object(R, 'read', return_value=cur), mock.patch.object(R, 'save', side_effect=lambda d: saved.append(dict(d))), \
                mock.patch.object(R, 'all_final', return_value=True), mock.patch.object(R, 'night_facts', return_value=self.FACTS), \
                mock.patch.object(R, 'hot', return_value=None), mock.patch.object(R, 'write', side_effect=writes) as w, \
                mock.patch.dict(R.os.environ, {'ANTHROPIC_API_KEY': 'x', 'TELEGRAM_BOT_TOKEN': ''}):
            R.draft('2026-12-22', now_utc=datetime(2026, 12, 23, 12, tzinfo=timezone.utc))
        return saved, w

    def w(self, line):
        return ('Pistons stun the Thunder', 'Detroit won it on the road.', {'nba': [line]}, 'm')

    def test_half_totals_pass_and_made_up_numbers_do_not(self):
        self.assertEqual(R.checks(self.doc('129 points at the half, 115 after it.')), [])
        self.assertEqual(R.checks(self.doc('131 points at the half.')), ['numbers not in the facts: 131'])

    def test_held_draft_goes_live_once_it_passes(self):
        saved, w = self.run_draft(self.doc('129 points at the half.', held=['numbers not in the facts: 129']), [])
        self.assertEqual((saved[0]['status'], 'held' in saved[0], w.call_count), ('live', False, 0))

    def test_held_draft_that_still_fails_and_a_plain_draft_stay(self):
        self.assertEqual(self.run_draft(self.doc('131 points.', held=['x']), [])[0], [])
        self.assertEqual(self.run_draft(self.doc('129 points.'), [])[0], [])

    def test_second_try_then_hold(self):
        saved, w = self.run_draft(None, [self.w('131 points.'), self.w('129 points.')])
        self.assertEqual((saved[-1]['status'], w.call_count), ('live', 2))
        saved, w = self.run_draft(None, [self.w('131 points.'), self.w('133 points.')])
        self.assertEqual((saved[-1]['status'], w.call_count, bool(saved[-1]['held'])), ('draft', 2, True))


class CollegeStraightUp(unittest.TestCase):
    def test_college_shows_favorites_straight_up_here_only(self):
        # Chris, Dec 30: "people probably want to see what favorites did straight up"
        import front
        n = R.Night('ncaab', '2026-12-29')
        got = {r['k']: [x['label'] for x in r['rows']] for r in n.results()}
        for k in ('1h', 'game'):
            self.assertIn('Favorites (ML)', got.get(k) or ['Favorites (ML)'])
            self.assertFalse([x for x in front.result_rows(n.S, n.night_games, k) if 'ML' in x.label])


class AllFinal(unittest.TestCase):
    """Dec 30: the feed left Akron at UMass on 'pre' all night, and the report never got written."""
    def check(self, state, now):
        import front
        g = {'state': state, 'start': '2026-12-30T23:00Z', 'odds': {'1h': {}}}
        with mock.patch.object(R.sports, 'SPORTS', [{'key': 'ncaab', 'launched': True}]), \
                mock.patch.object(front, 'Sport', return_value=mock.Mock(games=lambda d: [g])):
            return R.all_final('2026-12-30', now)

    def test_dead_feed_stops_holding(self):
        self.assertTrue(self.check('pre', datetime(2026, 12, 31, 12, tzinfo=timezone.utc)))

    def test_late_or_live_game_still_holds(self):
        self.assertFalse(self.check('pre', datetime(2026, 12, 31, 1, tzinfo=timezone.utc)))
        self.assertFalse(self.check('in', datetime(2026, 12, 31, 12, tzinfo=timezone.utc)))


if __name__ == '__main__':
    unittest.main()
