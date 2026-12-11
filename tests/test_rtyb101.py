"""RTYB 101 (Chris, Dec 10): the learning pill's words (content/rtyb101.json), the site asset,
and the page keys the client, the worker and admin agree on."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import rtyb101  # noqa: E402


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf-8') as f:
        return f.read()


class Rtyb101Test(unittest.TestCase):
    def test_content_pages(self):
        doc = json.loads(read('content', 'rtyb101.json'))
        self.assertEqual(set(doc['pages']), set(rtyb101.PAGES))
        for key, p in doc['pages'].items():
            self.assertTrue(p.get('steps'), key)
            self.assertLessEqual(len(p['steps']), rtyb101.MAX_STEPS, key)
            for s in p['steps']:
                self.assertNotRegex(s['title'] + s['text'], '[‒-―−]', key)   # plain hyphens only

    def test_asset_shows_live_only(self):
        a = rtyb101.asset({'pages': {'odds': {'show': True, 'title': 'Odds', 'steps': [{'title': 'A', 'text': 'B'}] * 9, 'live': None},
                                     'nope': {'steps': []}}})
        self.assertEqual(set(a), {'odds', '_on_index'})
        self.assertEqual(a['_on_index'], [])
        self.assertIsNone(a['odds']['live'])
        self.assertEqual(len(a['odds']['draft']['steps']), rtyb101.MAX_STEPS)

    def test_keys_agree(self):
        worker = read('worker', 'rtyb-admin-worker.js')
        keys = re.search(r'const R101_PAGES = \[([^\]]+)\]', worker).group(1)
        self.assertEqual(set(re.findall(r'"([a-z]+)"', keys)), set(rtyb101.PAGES))
        admin = read('ops-n2viaz', 'index.html')
        self.assertEqual({k for k in re.findall(r"\['([a-z]+)', '[^']+', '[^']*'\]", admin)} & set(rtyb101.PAGES), set(rtyb101.PAGES))
        client = read('scripts', 'rtyb101_client.js')
        for k in ('hub', 'odds', 'matchups', 'trends', 'streaks', 'due', 'stats', 'splits', 'days', 'combos', 'teams'):
            self.assertIn(f"'{k}'", client)
        for k in ('matchup', 'picks', 'team', 'conferences'):
            self.assertIn(f"return '{k}'", client)

    def test_on_index(self):
        # Chris, Dec 11: the all-sports index pages carry the pill only when listed; unknown keys drop
        a = rtyb101.asset({'pages': {}, 'on_index': ['picks', 'hub', 'nope']})
        self.assertEqual(a['_on_index'], ['picks'])
        worker = read('worker', 'rtyb-admin-worker.js')
        keys = re.search(r'const R101_INDEX = \[([^\]]+)\]', worker).group(1)
        self.assertEqual(set(re.findall(r'"([a-z]+)"', keys)), set(rtyb101.INDEX_PAGES))
        self.assertIn('_on_index', read('scripts', 'rtyb101_client.js'))
        self.assertIn('on_index', read('ops-n2viaz', 'index.html'))

    def test_in_access_bundle(self):
        import access
        self.assertIn('window.RTYB101', access.script())
        self.assertIn('--learn:', read('template.html'))
