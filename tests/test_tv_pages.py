"""Games on TV (Chris, Dec 14): one line a game, at most 2 ways to watch, national first, the league's stream as the fallback."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import tv_pages as tv  # noqa: E402


class ChannelsTest(unittest.TestCase):
    def test_two_at_most_national_first(self):
        self.assertEqual(tv.channels('nba', ['KFAA-TV', 'MavsTV', 'MyMi', 'Bucks App']), ['KFAA', 'MavsTV'])
        self.assertEqual(tv.channels('nba', ['MNMT', 'ESPN']), ['ESPN', 'Monumental Sports'])
        self.assertEqual(tv.channels('nba', ['NBA TV']), ['NBA TV', 'NBA League Pass'])

    def test_stream_when_nothing_listed(self):
        self.assertEqual(tv.channels('nba', None), ['NBA League Pass'])
        self.assertEqual(tv.channels('nhl', ['NBCSCA']), ['NBC Sports California', 'ESPN+'])
        self.assertEqual(tv.channels('ncaab', None), [])

    def test_time(self):
        self.assertEqual(tv.time_txt('2026-12-15T00:00Z'), '7:00 p.m. ET')

    def test_pages_titles_and_descriptions(self):
        for d, t, desc, build in tv.pages():
            with self.subTest(d):
                self.assertTrue(d.startswith('tv/'))
                self.assertTrue(t.endswith('| Run To Your Bets'))
                self.assertNotIn('RTYB', t + desc)
                self.assertTrue(110 <= len(desc) <= 165, (d, len(desc)))
                body = build('/')
                self.assertIn('<h1', body)
                self.assertNotIn('–', body)
                self.assertNotIn('—', body)


if __name__ == '__main__':
    unittest.main()
