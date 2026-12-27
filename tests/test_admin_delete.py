"""Admin's Delete (Chris, Dec 27): drafts we never published go, in one commit; anything that was live stays."""
import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = r"""
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os'; import { join } from 'node:path';
const f = join(mkdtempSync(join(tmpdir(), 'w-')), 'w.mjs'); writeFileSync(f, readFileSync(process.argv[2], 'utf8'));
const w = (await import('file://' + f)).default;
const files = {
  'content/best-bets/nba-2026-12-13-a-vs-b.json': { status: 'draft', published: null },
  'content/best-bets/nba-2026-12-14-c-vs-d.json': { status: 'live', published: 'x' },
  'content/best-bets/nba-2026-12-15-e-vs-f.json': { status: 'draft', published: 'x' },
  'content/recaps/nba/2026/week-9.json': { status: 'draft', published: null },
  'content/recaps/nfl/2026/week-15.json': { status: 'live', published: 'x' },
};
let trees = [], n = 0, fails = 1;
const R = (s, o) => new Response(JSON.stringify(o), { status: s });
globalThis.fetch = async (u, o = {}) => {
  n++;
  const p = new URL(u).pathname.split('/').slice(4).join('/'), m = o.method || 'GET';
  if (p.startsWith('git/ref/')) return R(200, { object: { sha: 'h' } });
  if (p.startsWith('git/commits/')) return R(200, { tree: { sha: 't' } });
  if (p === 'git/trees') { trees.push(JSON.parse(o.body).tree); return R(201, { sha: 't2' }); }
  if (p === 'git/commits') return R(201, { sha: 'c2' });
  if (p.startsWith('git/refs/') && m === 'PATCH') return fails-- > 0 ? R(422, {}) : R(200, {});
  const k = p.replace('contents/', '');
  if (k === 'assets/best-bets') return R(200, [{ type: 'dir', name: 'nba-2026-12-13-a-vs-b' }]);
  if (k === 'assets/best-bets/nba-2026-12-13-a-vs-b') return R(200, [{ type: 'file', name: '400.webp', path: k + '/400.webp' }]);
  return files[k] ? R(200, { sha: 's', content: btoa(JSON.stringify(files[k])) }) : R(404, {});
};
const env = { ADMIN_SECRET: 'pw', GITHUB_TOKEN: 'g' };
const call = async (path, body, secret = 'pw') => {
  trees = []; n = 0;
  const r = await w.fetch(new Request('https://w.dev' + path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Admin-Secret': secret, Origin: 'https://runtoyourbets.com' }, body: JSON.stringify(body) }), env, { waitUntil() {} });
  return { status: r.status, body: await r.json().catch(() => null), paths: (trees.at(-1) || []).map((x) => x.path), shas: (trees.at(-1) || []).map((x) => x.sha), n };
};
const ids = ['nba-2026-12-13-a-vs-b', 'nba-2026-12-14-c-vs-d', 'nba-2026-12-15-e-vs-f', 'nba-2026-12-16-g-vs-h'];
console.log(JSON.stringify({
  many: await call('/bestbets/delete', { ids }), live: await call('/bestbets/delete', { ids: [ids[1]] }), bad: await call('/bestbets/delete', { ids: ['../x'] }),
  rc: await call('/recaps/delete', { sport: 'nba', season: 2026, week: 9 }), rcLive: await call('/recaps/delete', { sport: 'nfl', season: 2026, week: 15 }),
  noPw: await call('/bestbets/delete', { ids: [ids[0]] }, 'wrong') }));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node')
class Delete(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 't.mjs')
            open(p, 'w', encoding='utf-8').write(JS)
            r = subprocess.run(['node', p, os.path.join(ROOT, 'worker', 'rtyb-admin-worker.js')], capture_output=True, text=True, timeout=60)
        cls.o = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {'err': r.stderr}

    def test_only_unpublished_drafts_go(self):
        m = self.o['many']
        self.assertEqual(m['paths'], ['content/best-bets/nba-2026-12-13-a-vs-b.json', 'assets/best-bets/nba-2026-12-13-a-vs-b/400.webp'])
        self.assertEqual(set(m['shas']), {None})
        self.assertEqual(m['body']['kept'], ['nba-2026-12-14-c-vs-d', 'nba-2026-12-15-e-vs-f'])   # was live, was published once
        self.assertIn('nba-2026-12-16-g-vs-h', m['body']['gone'])   # already deleted: fine

    def test_live_refused(self):
        for k in ('live', 'rcLive', 'bad'):
            self.assertEqual((self.o[k]['status'], self.o[k]['paths']), (400, []), k)

    def test_recap_draft_goes(self):
        self.assertEqual(self.o['rc']['paths'], ['content/recaps/nba/2026/week-9.json'])

    def test_needs_the_password(self):
        self.assertEqual((self.o['noPw']['status'], self.o['noPw']['paths']), (401, []))


if __name__ == '__main__':
    unittest.main()
