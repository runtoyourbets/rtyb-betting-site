"""
Guest / Free / Premium (Chris, Dec 1), TEST MODE. The rules live in one file,
config/access.json; the build bakes it into assets/access.js (from
scripts/access_client.js), which every page loads right after the account
script (scripts/account.py adds SCRIPT_TAG). See access_client.js for the
helper (RTYBAccess) and how real accounts replace the fake parts.
"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, 'config', 'access.json')
SOURCE = os.path.join(ROOT, 'scripts', 'access_client.js')
LINECHECK = os.path.join(ROOT, 'scripts', 'linecheck_client.js')   # the Line Check badge (scripts/linecheck.py), on every page
LISTVIEW = os.path.join(ROOT, 'scripts', 'listview_client.js')   # Cards | List (Chris, Dec 9), on every page
RTYB101 = os.path.join(ROOT, 'scripts', 'rtyb101_client.js')   # RTYB 101 (Chris, Dec 10), the learning pill
TOPMOVES = os.path.join(ROOT, 'scripts', 'topmoves_client.js')   # Line Check: Top Moves (Chris, Dec 10): Odds, Home, hubs
HOMESCREEN = os.path.join(ROOT, 'scripts', 'homescreen_client.js')
BETFADE = os.path.join(ROOT, 'scripts', 'betfade_client.js')   # Best Bets analytics (Chris, Dec 13; Bet it or fade it taken down)
TOPLOCK = os.path.join(ROOT, 'scripts', 'toplock_client.js')   # Top 5, then Premium (Chris, Dec 14): the ranked boards
NEWS = os.path.join(ROOT, 'scripts', 'news_client.js')
ONETAP = os.path.join(ROOT, 'scripts', 'onetap_client.js')   # Google One Tap for guests (Chris, Dec 18)   # the Running Tab for members (Chris, Dec 15)
PREFS = os.path.join(ROOT, 'scripts', 'prefs_client.js')   # Set up your Run To Your Bets (Chris, Dec 12): sports, teams, books   # Add RTYB to your home screen (Chris, Dec 11), phones


def config():
    with open(CONFIG, encoding='utf-8') as f:
        return json.load(f)


def script():
    """assets/access.js: the helper with the config in it."""
    with open(SOURCE, encoding='utf-8') as f:
        src = f.read()
    for extra in (LINECHECK, LISTVIEW, RTYB101, TOPMOVES, HOMESCREEN, PREFS, NEWS, BETFADE, TOPLOCK, ONETAP):
        with open(extra, encoding='utf-8') as f:
            src += '\n' + f.read()
    return src.replace('__ACCESS_CONFIG__', json.dumps(config(), ensure_ascii=False, separators=(',', ':')))


def version():
    return hashlib.sha1(script().encode('utf-8')).hexdigest()[:10]


def write_asset(root=ROOT):
    with open(os.path.join(root, 'assets', 'access.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(script())


# every page: after the account script (seo.finish fills __ROOT__ with the page's depth)
SCRIPT_TAG = f'<script src="__ROOT__assets/access.js?v={version()}"></script>'
