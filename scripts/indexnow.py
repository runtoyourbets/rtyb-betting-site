"""IndexNow (Dec 4, 2026): tell Bing (and the other IndexNow engines: Yandex, Seznam, Naver)
which pages changed in this refresh, so they recrawl within minutes instead of days.

  python3 scripts/indexnow.py diff   # before the commit: sitemap.xml vs the last commit -> /tmp/indexnow.txt
  python3 scripts/indexnow.py send   # after the push: submit that list

Changed = a URL that's new in sitemap.xml or whose <lastmod> moved. At most MAX_URLS a run,
site-wide pages first (home, hubs, guides, previews), then matchup and team pages. Never fails
the refresh: any error is printed and skipped. The key file is {KEY}.txt at the site root.
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'runtoyourbets.com'
LIST = '/tmp/indexnow.txt'
MAX_URLS = 500
ENDPOINT = 'https://api.indexnow.org/indexnow'


def key():
    for f in glob.glob(os.path.join(ROOT, '*.txt')):
        k = os.path.basename(f)[:-4]
        if re.fullmatch(r'[0-9a-f]{32}', k) and open(f).read().strip() == k:
            return k
    return None


def lastmods(xml):
    out = {}
    for block in re.findall(r'<url>(.*?)</url>', xml, re.S):
        loc = re.search(r'<loc>([^<]+)</loc>', block)
        mod = re.search(r'<lastmod>([^<]+)</lastmod>', block)
        if loc:
            out[loc.group(1)] = mod.group(1) if mod else ''
    return out


DEEP_MAX = 150   # matchup and team pages a run (Chris, Dec 19: Bing indexed 11 of ~4,000 pages a day we sent)


def off_season_slugs():
    """Sports between seasons: their pages rebuild with nothing new, so Bing never hears about them."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import sports
        return [sp['slug'] for sp in sports.SPORTS if not sports.in_season(sp)]
    except Exception:   # noqa: BLE001
        return []


def changed(old, new, off=None):
    """Only pages with something new (Chris, Dec 19): articles first, then site-wide pages (home, sport pages, odds,
    trends, guides, TV), then at most DEEP_MAX matchup / team pages; nothing from an off-season sport."""
    off = off_season_slugs() if off is None else off
    urls = [u for u, m in new.items() if old.get(u) != m]
    urls = [u for u in urls if not any(u.split(HOST, 1)[-1].startswith(f'/{o}/') for o in off)]
    deep = re.compile(r'/(matchups|teams)/[^/]+/$')
    news = re.compile(r'/(best-bets|run-it-back)/[^/]+/$')
    urls.sort(key=lambda u: (not news.search(u), bool(deep.search(u)), u))   # articles first (Dec 17), then site-wide pages
    top = [u for u in urls if not deep.search(u)]
    return (top + [u for u in urls if deep.search(u)][:DEEP_MAX])[:MAX_URLS]


# every page URL lives in the index's child sitemaps (seo.SITEMAP_FILES); sitemap.xml itself was one
# list before Dec 10, so the old side reads it too (an index has no <url> entries, so it adds nothing)
FILES = ('sitemap.xml', 'sitemap-core.xml', 'sitemap-matchups.xml')


def diff():
    new, old = '', ''
    for name in FILES:
        p = os.path.join(ROOT, name)
        if os.path.exists(p):
            new += open(p, encoding='utf-8').read()
        try:
            old += subprocess.run(['git', 'show', 'HEAD:' + name], cwd=ROOT, capture_output=True,
                                  text=True, check=True).stdout
        except (subprocess.CalledProcessError, OSError):
            pass
    urls = changed(lastmods(old), lastmods(new))
    with open(LIST, 'w') as f:
        f.write('\n'.join(urls))
    print(f'indexnow: {len(urls)} changed URLs queued')


def send():
    k = key()
    if not k or not os.path.exists(LIST):
        print('indexnow: nothing to send')
        return
    urls = [u for u in open(LIST).read().split('\n') if u.startswith('https://' + HOST + '/')]
    if not urls:
        print('indexnow: no changed pages')
        return
    body = json.dumps({'host': HOST, 'key': k, 'keyLocation': f'https://{HOST}/{k}.txt', 'urlList': urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f'indexnow: sent {len(urls)} URLs ({r.status})')


if __name__ == '__main__':
    try:
        {'diff': diff, 'send': send}[sys.argv[1]]()
    except Exception as e:   # never fails the refresh
        print(f'indexnow: skipped ({e.__class__.__name__}: {e})')
