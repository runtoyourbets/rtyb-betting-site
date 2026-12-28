"""Conference pages (scripts/conferences.py, Dec 7): conference games only,
the team's conference-game count, streaks and rematches."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import conferences as C  # noqa: E402
import sports  # noqa: E402

TEAMS = {'a': {'conference': 'Big Ten Conference'}, 'b': {'conference': 'Big Ten Conference'},
         'c': {'conference': 'Big Ten Conference'}, 'x': {'conference': 'Southeastern Conference'}}


def game(away, home, ats, tot, su='W', state='final', start='2026-12-01T00:00Z'):
    return {'away': away, 'home': home, 'state': state, 'start': start, 'neutral': False,
            'odds': {'1h': {'ats': {'away': {'line': -2.5}, 'home': {'line': 2.5}}}},
            'res': {'1h': {'sc': [30, 25], 'su': su, 'ats': ats, 'tot': tot, 'u': {'ats': [0.91, -1.0], 'tot': [0.91, -1.0], 'su': [0.5, -1.0]}}},
            'fr': {'game': {'sc': [70, 60], 'su': su, 'ats': ats, 'tot': tot, 'u': {'ats': [0.91, -1.0], 'tot': [0.91, -1.0], 'su': [0.5, -1.0]}}}}


class ConferenceTest(unittest.TestCase):
    def season(self):
        games = {'2026-12-01': [game('a', 'b', 'W', 'O', start='2026-12-01T00:00Z'), game('a', 'x', 'W', 'O')],
                 '2026-12-03': [game('c', 'a', 'L', 'O', start='2026-12-03T00:00Z')],
                 '2026-12-05': [game('b', 'a', 'L', 'O', start='2026-12-05T00:00Z')],
                 '2026-12-20': [game('b', 'a', None, None, state='pre', start='2026-12-20T00:00Z')]}
        return C.Season(sports.BY_KEY['ncaab'], TEAMS, games, 'Big Ten Conference')

    def test_conference_games_only(self):
        S = self.season()
        self.assertEqual(S.members, ['a', 'b', 'c'])
        self.assertEqual(len(S.finals), 3)   # a @ x (SEC) left out
        a = S.team_rows()['a']
        self.assertEqual(a['gp'], 3)
        # a: covered at b (away W), covered vs c (c lost as away, so home a won), covered vs b (b lost as away)
        self.assertEqual(a['ats'].rec(), '3-0-0')
        self.assertEqual(a['tot'].rec(), '3-0-0')

    def test_streaks_and_rematches(self):
        S = self.season()
        self.assertIn((3, 'a', '1H covers'), S.streaks())
        self.assertIn((3, 'a', '1H Overs'), S.streaks())
        rm = S.rematches('2026-12-07')
        self.assertEqual(len(rm), 1)
        self.assertEqual(rm[0][1][0], '2026-12-01')   # the first meeting

    def test_matchups_today_needs_odds_ahead_needs_our_teams(self):
        # Chris, Dec 28: today only games with odds; the days ahead keep the schedule (Dec 26) for two of our teams
        from unittest import mock
        g = lambda a, h, nb: {'away': a, 'home': h, 'nb': nb, 'state': 'pre'}
        xs = [('2026-12-28', g('zz', 'a', 0)), ('2026-12-28', g('b', 'a', 0)), ('2026-12-28', g('x', 'a', 9)),
              ('2026-12-29', g('zz', 'a', 0)), ('2026-12-29', g('zz', 'a', 9)), ('2026-12-29', g('x', 'a', 0))]
        S = type('S', (), {'doc': {'teams': {'a': {}, 'b': {}, 'x': {}}}, 'matchups': 'm/'})()
        seen = []
        with mock.patch.object(C, 'future_games', return_value=xs), mock.patch.object(C, 'MATCHUPS', 9), \
                mock.patch.object(C.front, 'game_lined', lambda s, x: x['nb'] >= 2), \
                mock.patch.object(C.front, 'slate_card', lambda s, d, x, *r, **k: seen.append((d[-2:], x['away'], x['nb'])) or ''):
            C.matchups_block({}, S, ['a'], 'SEC', 'sec', '2026-12-28', None, '')
        self.assertEqual(seen, [('28', 'x', 9), ('29', 'zz', 9), ('29', 'x', 0)])
        with open(os.path.join(C.ROOT, 'assets', 'sport.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn('return enoughBooks(g.nb) || onSchedule(g);', js)
        self.assertIn('return enoughBooks(oddsBookCount(g));', js)   # Odds still needs 2+ books

    def test_launch_list(self):
        # every conference has a page (Chris, Dec 8): the Power 5 first, then the rest
        self.assertEqual([x[0] for x in C.LAUNCH['ncaab']][:5], ['acc', 'big-ten', 'big-12', 'big-east', 'sec'])
        self.assertEqual(len(C.LAUNCH['ncaab']), 31)
        self.assertEqual(len({x[0] for x in C.LAUNCH['ncaab']}), 31)   # no two share a slug
        self.assertEqual([x[0] for x in C.LAUNCH['ncaabase']][:4], ['acc', 'big-ten', 'big-12', 'sec'])
        self.assertEqual([C.group_of({'key': 'ncaaf'}, c) for c in ('Big Ten Conference', 'Pac-12 Conference')], ['power', 'mid'])
        confs = {t.get('conference') for t in C.read_json(os.path.join(C.ROOT, 'data_seed', 'teams', 'ncaab.json'), {}).get('teams', [])}
        for _, _, conf in C.LAUNCH['ncaab']:
            self.assertIn(conf, confs)
        # College Football: all 10 FBS conferences (Dec 7)
        self.assertEqual(len(C.LAUNCH['ncaaf']), 10)   # every FBS conference (Dec 7)
        confs = {t.get('conference') for t in C.read_json(os.path.join(C.ROOT, 'data_seed', 'teams', 'ncaaf.json'), {}).get('teams', [])}
        for slug, _, conf in C.LAUNCH['ncaaf']:
            self.assertIn(conf, confs)
            self.assertEqual(C.conf_slug(conf), slug)


if __name__ == '__main__':
    unittest.main()


class ConfLogoTest(unittest.TestCase):
    def test_logo_or_chip(self):
        import icons
        idx = icons.logo_index('conf')
        out = C.conf_logo('acc', 'ACC', 56, '__ROOT__/')
        if 'acc' in idx:
            self.assertIn('assets/logos/conf/acc.png', out)
        else:
            self.assertIn('cf-logo-txt', out)
            self.assertIn('ACC', out)


class ConfPageTest(unittest.TestCase):
    def test_slug_rule_matches_the_pages(self):
        # assets/sport.js confSlug uses the same rule: a More link's ?conf= picks the dropdown
        for slug, _, conf in C.LAUNCH['ncaab']:
            self.assertEqual(C.conf_slug(conf), slug)

    def test_tourney_games(self):
        games = {'2026-03-10': [{'note': 'Big Ten Tournament - Final', 'start': '2026-03-10T20:00Z'},
                                {'note': 'Big East Tournament - Final', 'start': '2026-03-10T20:00Z'}],
                 '2026-03-08': [{'note': 'Big Ten Tournament - Semifinal', 'start': '2026-03-08T20:00Z'}]}
        xs = C.tourney_games(games, 'Big Ten')
        self.assertEqual([g['note'] for _, g in xs], ['Big Ten Tournament - Semifinal', 'Big Ten Tournament - Final'])
        self.assertEqual(len(C.tourney_games(games, 'Big 12')), 0)


class LeadersTest(unittest.TestCase):
    def test_non_conference_and_conference(self):
        teams = {'a': {'conference': 'Big Ten Conference'}, 'b': {'conference': 'Big Ten Conference'},
                 'x': {'conference': 'Southeastern Conference'}}
        games = {'2026-12-01': [game('a', 'b', 'W', 'O'), game('a', 'x', 'W', 'U')]}
        for g in games['2026-12-01']:
            g['odds']['1h']['total'] = {'line': 70.5}   # an Over counts only with a total posted
        sp = sports.BY_KEY['ncaab']
        non = C.leader_rows(sp, teams, games, '1h', 'non')
        self.assertEqual(non['big-ten']['ats'].rec(), '1-0-0')   # a covered vs x (SEC)
        self.assertEqual(non['sec']['ats'].rec(), '0-1-0')
        conf = C.leader_rows(sp, teams, games, '1h', 'conf')
        self.assertEqual(conf['big-ten']['fav'].rec(), '1-0-0')  # a -2.5 at b covered
        self.assertEqual(conf['big-ten']['over'].rec(), '1-0-0')
        self.assertEqual(conf['sec']['over'].n, 0)


class ConfLogoListTest(unittest.TestCase):
    def test_every_conference_page_has_a_logo_to_fetch(self):
        import fetch_sport_logos as F
        for key, confs in C.LAUNCH.items():
            for slug, _, _ in confs:
                self.assertIn(slug, F.CONF_LOGOS, f'{key} {slug}')


class AboutTest(unittest.TestCase):
    def test_every_football_conference_has_a_breakdown_and_every_school_a_state(self):
        sp = sports.BY_KEY['ncaaf']
        st = C.read_json(C.STATES, {})
        teams = {t['slug']: t for t in C.read_json(os.path.join(C.ROOT, 'data_seed', 'teams', 'ncaaf.json'), {}).get('teams', [])}
        for slug, _, conf in C.LAUNCH['ncaaf']:
            members = [s for s, t in teams.items() if t.get('conference') == conf]
            text = C.breakdown(sp, slug, members)
            self.assertTrue(text, slug)
            self.assertNotIn('{{', text)
            for m in members:
                self.assertIn(m, st, f'{slug}: {m} has no state in content/conferences/states.json')


class NavTest(unittest.TestCase):
    def test_conferences_next_to_teams_for_every_sport_with_pages(self):
        self.assertEqual(set(sports.CONF_SPORTS), set(C.LAUNCH))
        for key in C.LAUNCH:
            secs = [x[0] for x in sports.page_links(key)]
            self.assertEqual(secs[secs.index('teams') + 1], 'conferences')
        self.assertNotIn('conferences', [x[0] for x in sports.page_links('nba')])
