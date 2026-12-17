"""Google News basics (Chris, Dec 17): sitemap-news.xml, the Contact page, IndexNow's order."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import indexnow  # noqa: E402
import news_sitemap  # noqa: E402


class NewsSitemapTest(unittest.TestCase):
    def test_only_the_last_two_days(self):
        now = datetime(2026, 12, 17, 14, 0, tzinfo=timezone.utc)
        arts = [{'rel': 'nfl/best-bets/a-vs-b-2026-12-17/', 'title': 'A & B', 'published': now - timedelta(hours=3), 'updated': now},
                {'rel': 'nba/best-bets/c-vs-d-2026-12-10/', 'title': 'Old', 'published': now - timedelta(days=7), 'updated': now}]
        out = os.path.join(news_sitemap.ROOT, news_sitemap.FILE)
        keep = open(out, encoding='utf-8').read() if os.path.exists(out) else None
        try:
            with mock.patch.object(news_sitemap, 'articles', return_value=arts), mock.patch('os.path.exists', return_value=True):
                n = news_sitemap.write('https://runtoyourbets.com/', now)
            xml = open(out, encoding='utf-8').read()
        finally:
            if keep is not None:
                open(out, 'w', encoding='utf-8').write(keep)
        self.assertEqual(n, 1)
        self.assertIn('<news:title>A &amp; B</news:title>', xml)
        self.assertIn('<news:name>Run To Your Bets</news:name>', xml)
        self.assertNotIn('c-vs-d', xml)

    def test_indexnow_sends_articles_first(self):
        new = {'https://runtoyourbets.com/nba/teams/bos/': '1', 'https://runtoyourbets.com/nba/': '1',
               'https://runtoyourbets.com/nfl/best-bets/a-vs-b-2026-12-17/': '1', 'https://runtoyourbets.com/run-it-back/2026-12-16/': '1'}
        urls = indexnow.changed({}, new)
        self.assertTrue(all('/best-bets/' in u or '/run-it-back/' in u for u in urls[:2]))
        self.assertTrue(urls[-1].endswith('/teams/bos/'))

    def test_contact_page(self):
        import contact_page
        body = contact_page.body('../')
        self.assertIn('mailto:info@runtoyourbets.com', body)
        self.assertIn('"ContactPage"', body)
        self.assertTrue(110 <= len(contact_page.DESC) <= 165)


if __name__ == '__main__':
    unittest.main()
