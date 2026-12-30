"""
Picks engine v2 (Chris's spec, Dec 1): the rules that decide a pick, its
tags and its grade (scripts/picks_v2.py, config/picks_rules.json).
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import picks_v2 as P  # noqa: E402

R = P.rules()


def g(odds=None, res=None):
    return {'id': 1, 'away': 'a', 'home': 'h', 'start': '2026-12-01T00:00Z', 'state': 'final',
            'odds': odds or {}, 'res': res or {}}


class TagsTest(unittest.TestCase):
    def test_market_tags(self):
        self.assertEqual(P.market_tags('total', 'hi', 6.5, -110), ['Over'])
        self.assertEqual(P.market_tags('btts', 'hi', None, 145), ['Over', 'Plus'])   # BTTS Yes +145 = Over · Plus
        self.assertEqual(P.market_tags('ml3', 'tie', None, 210), ['Plus'])           # 1P Tie +210 = Plus
        self.assertEqual(P.market_tags('ats', 'home', -6.5, -110), ['Chalk'])        # laying points
        self.assertEqual(P.market_tags('ats', 'away', 6.5, -110), ['Plus'])          # getting points
        self.assertEqual(P.market_tags('ml', 'away', None, -150), ['Chalk'])
        self.assertEqual(P.market_tags('rfi', 'lo', None, -140), ['Under'])          # NRFI


class RulesTest(unittest.TestCase):
    def test_lean_and_streak(self):
        self.assertEqual(P.lean('total', list('OOOOU'), R), 'O')
        self.assertIsNone(P.lean('total', list('OOOU'), R))                         # 5+ games
        self.assertEqual(P.lean('ml', list('WWWLT'), R), 'W')                        # 3 of 5, ties count
        self.assertEqual(P.streak(list('LWWW')), ('W', 3))
        self.assertEqual(P.streak(list('WWP')), (None, 0))                           # a push ends it

    def test_score_caps_team_splits_and_counts_league_once(self):
        items = [{'e': 'E6', 'sel': 'hi', 'pts': 1, 'team': 'away'}, {'e': 'E6', 'sel': 'hi', 'pts': 1, 'team': 'home'},
                 {'e': 'E6', 'sel': 'hi', 'pts': 1, 'team': 'home'}, {'e': 'E5', 'sel': 'hi', 'pts': 2, 'team': None},
                 {'e': 'E5', 'sel': 'hi', 'pts': 2, 'team': None}]
        pts, keep = P.score(items, 'hi', R)
        self.assertEqual(pts, 4)   # 2 team splits + one League Trend

    def test_caps_per_game(self):
        mk = lambda i, net, sel: {'id': str(i), 'sport': 'nba', 'game': '1', 'date': 'd', 'start': 's', 'seg': str(i), 'mkt': 'total' if sel in ('hi', 'lo') else 'ml', 'sel': sel, 'net': net}
        out = P.cap([mk(1, 4, 'lo'), mk(2, 7, 'away'), mk(3, 5, 'home'), mk(4, 6, 'hi')], R)
        self.assertEqual([p['id'] for p in out], ['2', '4', '3'])   # up to 3 a game (Chris, Dec 1: more cards)

    def test_one_pick_per_side(self):
        # Chris, Dec 14: Merrimack got the 1H spread, the game spread and the game ML; only the strongest stays
        mk = lambda i, seg, mkt, sel, net: {'id': str(i), 'sport': 'ncaab', 'game': '9', 'date': 'd', 'start': 's', 'seg': seg, 'mkt': mkt, 'sel': sel, 'net': net}
        out = P.cap([mk(1, '1h', 'ats', 'home', 5), mk(2, 'game', 'ats', 'home', 4), mk(3, 'game', 'ml', 'home', 6),
                     mk(4, '1h', 'total', 'hi', 3), mk(5, 'game', 'total', 'hi', 2)], R)
        self.assertEqual([p['id'] for p in out], ['3', '4'])


    def test_a_line_that_already_moved_our_way_is_skipped(self):
        # Chris, Dec 30: those picks went 34-52 in December; against us, or no move, still posts
        import os
        p = lambda mkt, sel, line, seg='1h', **k: dict({'sport': 'nba', 'date': '2027-01-05', 'away': 'NO', 'home': 'DET', 'seg': seg, 'mkt': mkt, 'sel': sel, 'line': line}, **k)
        f = os.path.join(P.ROOT, 'nba', 'odds', '2027-01-05.json')
        og = {'away': 'NO', 'home': 'DET', 'open': {'1h': {'ats': {'away': {'line': 5.5}, 'home': {'line': -5.5}}, 'total': {'line': 113.5}}}}
        c = {f: {('no', 'det'): og}}
        late = lambda q: P.too_late(q, R, dict(c))
        self.assertEqual(late(p('ats', 'home', -7)), 1.5)      # we'd lay more than the open
        self.assertEqual(late(p('ats', 'away', 4.5)), 1.0)     # we'd get less
        self.assertIsNone(late(p('ats', 'away', 7)))           # moved against us: a better number
        self.assertIsNone(late(p('ats', 'home', -6)))          # under the bar
        self.assertEqual(late(p('total', 'hi', 115)), 1.5)
        self.assertEqual(late(p('total', 'lo', 112)), 1.5)
        self.assertIsNone(late(p('total', 'lo', 115)))
        self.assertIsNone(late(p('ats', 'home', -7, date='2026-12-30')))   # from Dec 31 on
        self.assertNotIn('late', P.public_log({'picks': {}, 'late': {'x': 1}}, __import__('datetime').datetime(2027, 1, 5)))


class GradeTest(unittest.TestCase):
    def test_results(self):
        x = g(res={'1q': {'sc': [30, 27], 'su': 'W', 'ats': 'L', 'tot': 'O'}})
        self.assertEqual(P.result(x, '1q', 'ml', 'away'), 'W')
        self.assertEqual(P.result(x, '1q', 'ml', 'home'), 'L')
        self.assertEqual(P.result(x, '1q', 'ats', 'home'), 'W')
        self.assertEqual(P.result(x, '1q', 'total', 'lo'), 'L')
        tie = g(res={'1p': {'sc': [1, 1], 'su': 'T'}})
        self.assertEqual(P.result(tie, '1p', 'ml3', 'tie'), 'W')
        self.assertEqual(P.result(tie, '1p', 'ml', 'away'), 'P')   # a 2-way ML tie is a push

    def test_units_at_the_posted_price(self):
        self.assertAlmostEqual(P.units('W', -110), 0.9091, places=4)
        self.assertEqual(P.units('W', 150), 1.5)
        self.assertEqual(P.units('L', 150), -1.0)
        self.assertEqual(P.units('P', -110), 0.0)

    def test_only_real_prices(self):
        x = g(odds={'1q': {'ats': {'away': {'line': 2.5}, 'home': {'line': -2.5, 'price': -110}}}})
        self.assertEqual(P.options(x, '1q', 'ats'), [('home', -2.5, -110)])   # no price, no pick (never -110)


class ConfigTest(unittest.TestCase):
    def test_every_threshold_is_in_the_config(self):
        for key in ('points', 'lean', 'rider', 'situational', 'due', 'projection', 'starter', 'caps', 'tiers', 'per_game', 'per_sport_day'):
            self.assertIn(key, R)
        self.assertEqual(R['caps'], {'chalk_segment': -200, 'chalk_game': -250, 'plus_max': 400})
        self.assertEqual(R['tiers'], {'A': 6, 'B': 4})


if __name__ == '__main__':
    unittest.main()


class PagesTest(unittest.TestCase):
    """The Picks pages (Chris, Dec 1): leans as stories by theme; Spot is off."""

    def test_spot_is_off_and_the_situational_narratives_are_on(self):
        # Spot stays Chris's (his own journey); the situational spots come back as
        # Fresh / Tired / Home Cooking / Road Weary (Chris, Dec 1)
        import picks_pages
        self.assertNotIn('Spot', P.TAGS)
        self.assertNotIn('Spot', [t for t, _ in picks_pages.THEMES])
        self.assertNotIn('E6', R.get('drop_evidence') or [])
        for t in ('Fresh', 'Tired', 'Home Cooking', 'Road Weary'):
            self.assertIn(t, P.TAGS)
            self.assertIn(t, [x for x, _ in picks_pages.THEMES])
        self.assertEqual({tag for tag, _ in P.SPOTS.values()}, {'Fresh', 'Tired', 'Home Cooking', 'Road Weary'})

    def test_only_narrated_leans_still_to_start(self):
        import picks_pages
        from datetime import datetime, timezone
        now = datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc)
        base = {'sport': 'nba', 'net': 5, 'agree': 3, 'status': 'pending', 'says': ['x']}
        log = {'picks': {'a': dict(base, id='a', start='2026-12-02T00:00Z'),
                         'b': dict(base, id='b', start='2026-12-01T14:00Z'),          # started
                         'c': dict(base, id='c', start='2026-12-02T00:00Z', says=None)}}   # no narrative
        self.assertEqual([p['id'] for p in picks_pages.todays(log, now)['nba']], ['a'])

    def test_league_trend_sentences(self):
        self.assertEqual(P.league_say({'title': 'Over: divisional games', 'w': 41, 'l': 24, 'rate': 0.63}),
                         'League trend: divisional games have gone Over, 41-24 (63%) this season.')
        self.assertEqual(P.league_say({'title': 'Fade big underdogs', 'w': 64, 'l': 19, 'rate': 0.77}),
                         'League trend: fading big underdogs is 64-19 (77%) this season.')


class SportWordsTest(unittest.TestCase):
    """Each sport in its own words (Chris, Dec 1): no Puck Line outside the NHL, no Run Line
    outside MLB, BTTS only in the NHL, NRFI / YRFI only in MLB."""

    def test_line_words(self):
        self.assertEqual(P.line_words('NJ has covered the 1st-period spread in 7 of 10.', 'nhl'),
                         'NJ has covered the 1st-period puck line in 7 of 10.')
        self.assertEqual(P.line_words('NYY F5 RL -0.5', 'mlb'), 'NYY F5 Run Line -0.5')
        self.assertEqual(P.line_words('MIA 1Q Spread -0.5', 'nba'), 'MIA 1Q Spread -0.5')

    def test_theme_lines(self):
        import picks_pages
        for key in ('nba', 'wnba', 'ncaab', 'nfl', 'ncaaf', 'nhl', 'mlb'):
            text = ' '.join(picks_pages.theme_def(t, key) for t, _ in picks_pages.THEMES)
            self.assertEqual('BTTS' in text, key == 'nhl', key)
            self.assertEqual('RFI' in text, key == 'mlb', key)
            self.assertEqual('puck line' in text, key == 'nhl', key)
            self.assertEqual('run line' in text, key == 'mlb', key)


class IndexTest(unittest.TestCase):
    def test_one_lean_from_each_of_the_first_three_themes_no_team_twice(self):
        import picks_pages
        mk = lambda i, a, h, tags: {'id': i, 'away': a, 'home': h, 'tags': tags, 'net': 5}
        leans = [mk('1', 'a', 'b', ['Over', 'Hot']), mk('2', 'a', 'b', ['Under']), mk('3', 'c', 'd', ['Under', 'Plus']),
                 mk('4', 'e', 'f', ['Chalk']), mk('5', 'g', 'h', ['Plus'])]
        self.assertEqual([p['id'] for _, p in picks_pages.index_leans(leans)], ['1', '3', '4'])   # Over, Under (not a-b again), Chalk


class CardTextTest(unittest.TestCase):
    """The cards (Chris, Dec 1): percent then record, in bold; no Matchup reasons; no
    "The other side"; in start order."""

    def test_percent_then_record(self):
        import picks_pages
        self.assertEqual(picks_pages.numbers('COL has won the 1st period in 16 of 26 this season.'),
                         'COL has won the 1st period in <strong class="pk-num">62% (16-10)</strong> of games this season.')
        self.assertEqual(picks_pages.numbers('MIA has covered in 9 of its last 10 (90%).'),
                         'MIA has covered in <strong class="pk-num">90% (9-1)</strong> of its last 10.')
        self.assertEqual(picks_pages.numbers('League trend: fading big underdogs is 384-92 (81%) this season.'),
                         'League trend: fading big underdogs is <strong class="pk-num">81% (384-92)</strong> this season.')

    def test_no_matchup_reasons_and_time_order(self):
        import picks_pages
        p = {'says': ['Matchup: both teams lean Over (Fireworks).', 'a', 'b'], 'other': 'x'}
        self.assertEqual(picks_pages.reasons_of(p), ['a', 'b'])
        xs = [{'id': '1', 'start': '2026-12-02T03:00Z', 'net': 9}, {'id': '2', 'start': '2026-12-02T00:00Z', 'net': 4}]
        self.assertEqual([p['id'] for p in picks_pages.by_time(xs)], ['2', '1'])


class NoRepeatsTest(unittest.TestCase):
    def test_one_record_per_team_per_bet(self):
        # Chris, Dec 1: "a lot of duplicate bullets"
        import picks_pages
        p = {'says': ['DAL has been tied after the 1st period in 11 of 26 this season (42%).',
                      'League trend: home underdog games have ended tied, 64-94 (41%) this season.',
                      'DAL has been tied after the 1st period in 5 of its last 10 (50%).',
                      'DAL has been tied after the 1st period in 5 of its last 10 (50%).',
                      'SEA has been tied after the 1st period in 9 of 25 this season (36%).',
                      'DAL has been tied after 3 straight 1st periods.']}
        self.assertEqual(picks_pages.reasons_of(p), [p['says'][0], p['says'][1], p['says'][4], p['says'][5]])


class StoryTest(unittest.TestCase):
    """The card (Chris, Dec 1): every narrative it carries, Stacked at 3+, and a short story
    in the lead narrative's voice, its own kind of sentence first, two teams' same record merged."""

    def test_merge_two_teams(self):
        import picks_pages
        got = picks_pages.merge(['ANH has gone Over in the 1st period in 20 of 28 this season (71%).',
                                 'MIN has gone Over in the 1st period in 19 of 29 this season.'])
        self.assertEqual(got, ['ANH has gone Over in the 1st period in 20 of 28 this season (71%), and MIN in 19 of 29.'])
        self.assertIn('<strong class="pk-num">66% (19-10)</strong>', picks_pages.numbers(got[0]))

    def test_lead_sentence_first_and_stacked(self):
        import picks_pages
        p = {'tags': ['Over', 'Due', 'Fresh', 'Road Weary'], 'says': ['TB has gone Over in the 1st period in 19 of 26 this season (73%).',
                                                       'TB has gone Over in the 1st period in 8 of 8 with more rest than the opponent.']}
        xs = picks_pages.reasons_of(p)
        self.assertEqual(len(xs), 2)   # a spot is not the same record as the season
        self.assertTrue(picks_pages.of_kind(xs[1], 'Fresh'))
        # Stacked (Chris, Dec 15): 3+ personas and the move (Line Check: Agree)
        base = {'mkt': 'total', 'sel': 'hi', 'lines': ['TB 1P Over, season badge 73%'], 'evidence': ['E2']}
        self.assertTrue(picks_pages.stacked(dict(p, id='s1', lc=True, **base)))
        self.assertFalse(picks_pages.stacked(dict(p, id='s2', lc=False, **base)))   # no move
        self.assertFalse(picks_pages.stacked(dict(p, id='s3', lc=True, tags=[], mkt='total', sel='hi', lines=[], evidence=[])))


class PlainTextTest(unittest.TestCase):
    def test_no_labels_no_opener(self):
        # Chris, Dec 1: no "Shootout spot." opener, no "League trend:" / "Due:" label
        import picks_pages
        self.assertEqual(picks_pages.plain('League trend: divisional games have gone Under, 40-26 (61%) this season.'),
                         'Divisional games have gone Under, 40-26 (61%) this season.')
        self.assertEqual(picks_pages.plain('Due: league-wide, 1st period Overs have hit 48% over the last 7 days.'),
                         'League-wide, 1st period Overs have hit 48% over the last 7 days.')
        self.assertFalse(hasattr(picks_pages, 'VOICE'))


class BadgesTest(unittest.TestCase):
    def test_badges_only_in_the_stacked_section(self):
        # Chris, Dec 1: "If I click on Over... I only see Over cards... no pills on each card"
        import picks_pages

        class S:
            key, weekly = 'nhl', False
            badge = staticmethod(lambda slug, size, root: '')
            code = staticmethod(lambda slug: slug.upper())
        p = {'away': 'tb', 'home': 'mtl', 'start': None, 'pick': '1P Over 1.5', 'price': -125, 'net': 6, 'id': 'x',
             'tags': ['Over', 'Due', 'Fresh', 'Road Weary'], 'says': ['TB has gone Over in the 1st period in 19 of 26 this season (73%).']}
        self.assertIn('pk-nar', picks_pages.card(S, p, '', lead='Stacked'))
        over = picks_pages.card(S, p, '', lead='Over')
        self.assertNotIn('class="pk-nar" ', over)         # no badges in view under Over...
        self.assertIn('pk-nar pk-nar-lock', over)          # ...only on a locked card (Guest / Free / Premium)


class AllDayTest(unittest.TestCase):
    """Chris, Dec 1: games don't drop off. The sport pages put started games at the bottom;
    the index keeps 3 a sport, the latest started games filling in late at night."""

    def lean(self, i, start, a, h, tags=('Over', 'Hot')):
        return {'id': i, 'sport': 'nhl', 'game': i, 'date': '2026-12-01', 'start': start, 'away': a, 'home': h,
                'tags': list(tags), 'net': 5, 'agree': 2, 'status': 'pending', 'says': ['x']}

    def test_started_games_stay_for_the_day(self):
        import picks_pages
        from datetime import datetime, timezone

        class Sp:
            key, weekly, doc = 'nhl', False, {}
        now = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)   # 11 PM ET, Dec 1
        log = {'picks': {'a': self.lean('a', '2026-12-02T00:00Z', 'x', 'y'),
                         'b': dict(self.lean('b', '2026-12-02T03:30Z', 'p', 'q'), status='W'),
                         'c': dict(self.lean('c', '2026-11-30T00:00Z', 'm', 'n'), date='2026-11-29')}}
        got = picks_pages.todays(log, now, {'nhl': Sp()})
        self.assertEqual(sorted(p['id'] for p in got['nhl']), ['a', 'b'])   # today's, started or graded; not Sunday's

    def test_started_at_the_bottom_and_index_fills_with_the_latest(self):
        import picks_pages
        from datetime import datetime, timezone
        now = datetime(2026, 12, 2, 3, 15, tzinfo=timezone.utc)   # 10:15 PM ET
        xs = [self.lean('1', '2026-12-02T00:00Z', 'a', 'b'), self.lean('2', '2026-12-02T03:00Z', 'c', 'd'),
              self.lean('3', '2026-12-02T03:30Z', 'e', 'f', ('Under', 'Rider')), self.lean('4', '2026-12-02T04:00Z', 'g', 'h', ('Chalk', 'Due'))]
        self.assertEqual([p['id'] for p in picks_pages.by_stack(xs, now)], ['3', '4', '1', '2'])
        got = sorted(p['id'] for _, p in picks_pages.index_leans(xs, now))
        self.assertEqual(got, ['2', '3', '4'])   # 10:30 and 11:00 still to come, then the 10:00 game

    def test_a_retired_narrative_never_shows(self):
        import picks_pages
        p = self.lean('1', None, 'a', 'b', ('Under', 'Hot', 'Rider', 'Spot'))
        self.assertEqual(picks_pages.narratives(p), ['Under', 'Hot', 'Rider'])   # Spot dropped; 3, so not Stacked


class LateGamesTest(unittest.TestCase):
    """Chris, Dec 30: a midnight pick said "SEA 13 straight" while Seattle was playing the game that ended it."""
    NOW = P.datetime(2026, 12, 30, 5, 6, tzinfo=P.timezone.utc)   # 12:06 AM ET

    def season(self, state, weekly=False, start='2026-12-30T02:40:00Z', team='SEA'):
        s = P.Season.__new__(P.Season)
        s.weekly = weekly
        s.games = [{'id': 1, 'away': 'PHI', 'home': team, 'start': start, 'state': state, '_d': '2026-12-29'}]
        return s

    TONIGHT = {'id': 2, 'away': 'SEA', 'home': 'VAN', 'start': '2026-12-31T02:30:00Z', 'state': 'pre', '_d': '2026-12-30'}

    def test_waits_for_last_night(self):
        self.assertTrue(P.held(self.season('in'), self.TONIGHT, '2026-12-30', self.NOW))
        self.assertFalse(P.held(self.season('final'), self.TONIGHT, '2026-12-30', self.NOW))

    def test_daily_sports_wait_for_the_whole_night_football_for_its_teams(self):
        self.assertTrue(P.held(self.season('in', team='ANH'), self.TONIGHT, '2026-12-30', self.NOW))
        self.assertFalse(P.held(self.season('in', weekly=True, team='ANH'), self.TONIGHT, '2026-12-30', self.NOW))
        self.assertTrue(P.held(self.season('pre', weekly=True, start='2026-12-31T18:00:00Z'), self.TONIGHT, '2026-12-30', self.NOW))

    def test_a_stuck_game_never_holds_the_picks(self):
        self.assertFalse(P.held(self.season('in', start='2026-12-29T00:00:00Z'), self.TONIGHT, '2026-12-30', self.NOW))

    def test_reasons_keep_up_the_bet_stays(self):
        q = {'pick': '1P Over 1.5', 'line': 1.5, 'price': -145, 'posted': 'x', 'net': 9, 'says': ['SEA 13 straight']}
        self.assertTrue(P.freshen(q, {'pick': '1P Over 2', 'line': 2, 'price': -140, 'posted': 'y', 'net': 7, 'says': ['SEA 29 of 37']}))
        self.assertEqual((q['pick'], q['line'], q['price'], q['posted']), ('1P Over 1.5', 1.5, -145, 'x'))
        self.assertEqual((q['net'], q['says']), (7, ['SEA 29 of 37']))


class PublicLogTest(__import__('unittest').TestCase):
    """Premium lockdown (Dec 11): a pick joins the public record once its game starts."""
    def test_unstarted_picks_stay_private(self):
        import picks_v2
        from datetime import datetime, timezone
        log = {'v': 2, 'picks': {'a': {'status': 'pending', 'start': '2026-12-12T00:00Z'},
                                 'b': {'status': 'W', 'start': '2026-12-10T00:00Z'},
                                 'c': {'status': 'pending', 'start': '2026-12-11T20:00Z'}}}
        out = picks_v2.public_log(log, datetime(2026, 12, 11, 23, tzinfo=timezone.utc))
        self.assertEqual(sorted(out['picks']), ['b', 'c'])
