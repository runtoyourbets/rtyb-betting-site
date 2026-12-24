"""
Guest / Free / Premium, test mode (Chris, Dec 1): one rules file (config/access.json),
one helper (assets/access.js from scripts/access_client.js) on every page, and Picks
cards that keep the pick out of the page.
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import access  # noqa: E402
import account  # noqa: E402
import picks_pages  # noqa: E402


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.c = access.config()

    def test_states_and_default(self):
        self.assertEqual(self.c['states'], ['guest', 'free', 'premium'])
        self.assertEqual(self.c['default_state'], 'guest')

    def test_the_rules_chris_set(self):
        L = self.c['lists']
        for k in ('front.picks', 'front.trends', 'front.streaks'):   # home and every Arena: Guest - Free - Free
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 3, None))
        for k in ('index.picks', 'index.trends', 'index.streaks'):   # the index pages: Guest - Free - Premium
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 2, None))
        self.assertEqual(self.c['where']['home'], self.c['where']['hub'])   # home and the Arenas the same
        for page in ('picks', 'trends', 'streaks'):   # each index page its own rules
            self.assertTrue(self.c['where']['index:' + page])
        # sport Streaks pages (Chris, Dec 2): Top G-F-P; In Play Today and Still Running G-F-F, rest Premium
        self.assertEqual((L['sport.streaks.top']['guest'], L['sport.streaks.top']['free']), (1, 2))
        # sport Trends pages (Chris, Dec 2): each section 1 open + 2 free, in total across every badge
        kinds = ('sport.trends.matchup', 'sport.trends.team', 'sport.trends.league')
        for k in kinds:
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 3, None))
        self.assertEqual(set(self.c['budget']['kinds']), set(kinds) | {'sport.picks', 'sport.streaks.top', 'sport.streaks.inplay', 'sport.streaks.running', 'sport.streaks.longest'})   # Chris, Dec 15: Streaks and Picks follow Trends
        self.assertNotIn('trends', self.c['pools'])                  # no 5-card cap any more
        for k in kinds:
            self.assertNotIn(k, self.c['count_visible'])             # not per badge
        js = access.script()
        self.assertIn('function budgetTier', js)
        self.assertIn("'rtyb-budget:'", js)
        for k in ('sport.streaks.inplay', 'sport.streaks.running', 'sport.streaks.longest'):
            self.assertEqual((L[k]['guest'], L[k]['free'], L[k]['premium']), (1, 3, None))
        for page in ('matchups', 'odds', 'stats'):   # open to every state, nothing gated (Chris, Dec 2)
            self.assertEqual(self.c['where']['index:' + page], [])
        self.assertEqual((L['sport.trends.matchup']['guest'], L['sport.trends.team']['guest'], L['sport.trends.league']['guest']), (1, 1, 1))   # 1 open, 2 free in each section (Chris, Dec 2)
        self.assertEqual((L['sport.trends.matchup']['free'], L['sport.trends.team']['free'], L['sport.trends.league']['free']), (3, 3, 3))
        # sport Picks pages (Chris, Dec 2): Stacked 1 open + 1 free, then 2 more free across every other narrative
        self.assertEqual((L['sport.picks']['guest'], L['sport.picks']['free']), (1, 3))   # Chris, Dec 15: 4 -> 3
        self.assertIn('sport.picks', self.c['budget']['kinds'])
        self.assertEqual(self.c['budget']['per_list']['sport.picks'], 2)
        for k in ('h2h.streaks', 'team.trends', 'team.streaks'):
            self.assertEqual((L[k]['guest'], L[k]['free']), ({'page': 1}, {'page': 3}))
        for k in ('h2h.trends.matchup', 'h2h.trends.team', 'h2h.trends.league'):   # 1 of each open to a guest (Chris, Dec 3)
            self.assertEqual((L[k]['guest'], L[k]['free']), ({'page': 1}, {'page': 3}))
        for f in ('due', 'days', 'odds_settings', 'stats_recent', 'stats_sort', 'units', 'games_past', 'h2h_history', 'daily_card'):
            self.assertEqual(self.c['features'][f], 'free')

    def test_every_list_and_click_is_defined(self):
        for page, rules in self.c['where'].items():
            if page.startswith('_'):
                continue
            for kind, sel in rules:
                self.assertIn(kind, self.c['lists'], page)
        for page, rules in self.c['clicks'].items():
            if page.startswith('_'):
                continue
            for feat, sel in rules:
                self.assertIn(feat, self.c['features'], page)
        for k in self.c['features']:
            self.assertIn(k, self.c['feature_words'])


class ScriptTest(unittest.TestCase):
    def test_the_helper_carries_the_config(self):
        js = access.script()
        self.assertNotIn('__ACCESS_CONFIG__', js)
        self.assertIn('"index.picks"', js)
        for name in ('getState', 'setState', 'canSee'):
            self.assertIn(name + ':', js)

    def test_every_page_loads_it(self):
        self.assertIn('assets/access.js?v=', account.ACCOUNT_JS)


class PicksCardTest(unittest.TestCase):
    def test_the_pick_stays_out_of_the_page(self):
        class S:
            key, weekly = 'nhl', False
            badge = staticmethod(lambda slug, size, root: '')
            code = staticmethod(lambda slug: slug.upper())
        p = {'id': 'nhl|1|1p|total|hi', 'away': 'tb', 'home': 'mtl', 'start': None, 'pick': '1P Over 1.5', 'price': -125,
             'net': 6, 'tags': ['Over', 'Hot'], 'says': ['TB has gone Over in the 1st period in 19 of 26 this season (73%).']}
        html = picks_pages.card(S, p, '', lead='Over')
        for leak in ('Over 1.5', '-125', '73%', 'total', '|hi'):
            self.assertNotIn(leak, html)
        key = html.split('data-pk-key="')[1].split('"')[0]
        self.assertIn('1P Over 1.5', picks_pages.PREMIUM_BODIES[key])

    def test_premium_pick_body_stays_private(self):
        # Premium lockdown (Dec 11): only the fixed free picks' bodies go in the public picks/cards.json
        class S:
            key, weekly = 'nhl', False
            badge = staticmethod(lambda slug, size, root: '')
            code = staticmethod(lambda slug: slug.upper())
        old = picks_pages._FREE
        try:
            picks_pages._FREE = {'nhl|2|1p|total|hi'}
            base = {'away': 'tb', 'home': 'mtl', 'start': None, 'price': -125, 'net': 6, 'tags': ['Over'],
                    'says': ['TB has gone Over in 19 of 26.']}
            free = picks_pages.card(S, dict(base, id='nhl|2|1p|total|hi', pick='1P Over 1.5'), '', lead='Over')
            prem = picks_pages.card(S, dict(base, id='nhl|3|1p|total|lo', pick='1P Under 1.5'), '', lead='Over')
            kf = free.split('data-pk-key="')[1].split('"')[0]
            kp = prem.split('data-pk-key="')[1].split('"')[0]
            self.assertIn(kf, picks_pages.BODIES)
            self.assertNotIn(kp, picks_pages.BODIES)
            self.assertIn(kp, picks_pages.PREMIUM_BODIES)
            self.assertNotIn('data-pk-prem', free)
            self.assertIn('data-pk-prem', prem)
        finally:
            picks_pages._FREE = old


if __name__ == '__main__':
    unittest.main()


class RowsTest(unittest.TestCase):
    """Chris, Dec 2: home and every Arena get a Today's Picks row under Hottest Trends; row
    cards show no badges (Stacked leads with the pick's own first narrative)."""

    def test_row_lead(self):
        p = {'tags': ['Over', 'Due', 'Fresh', 'Road Weary']}
        self.assertEqual(picks_pages.row_lead('Stacked', p), 'Over')
        self.assertEqual(picks_pages.row_lead('Hot', p), 'Hot')

    def test_picks_row_sits_under_hottest_trends(self):
        src = open(os.path.join(ROOT, 'scripts', 'front.py'), encoding='utf-8').read()
        i, j = src.index("box('fv-trends'"), src.index("box('fv-picks'")
        self.assertLess(i, j)
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        self.assertIn('"trends trends" "picks picks"', css)

    def setUp(self):
        self.c = access.config()

    def test_locked_card_face(self):
        # gated content v2 (Chris, Dec 2): compact locked cards (header, a blurred line, one action),
        # a guest's Premium ghosts and strip, a free account's paywall panel and sticky bar
        js = access.script()
        for bit in ('acc-face', 'acc-b-join', 'acc-chip', 'whenLine', 'acc-strip', 'acc-paywall', 'acc-inline', 'accSticky', 'sportIcon', 'logoLine', 'slotFor', 'accBanner'):
            self.assertIn(bit, js)
        self.assertNotIn('acc-tier-', js)          # no pills or badges
        self.assertNotIn('.tw-main', js)           # the preview never copies the card's own content
        self.assertNotIn('acc-gbtn', js)           # the v1 tall cards are gone
        for old in ('Unlock this {noun}', 'Want everything?', 'Join for Free'):
            self.assertNotIn(old, js)

    def test_copy_in_one_place(self):
        cp = self.c['copy']
        self.assertEqual(cp['freeCard']['cta'], 'Join free')
        self.assertEqual(cp['premCard']['cta'], 'Unlock')
        # the locked Premium card's button (Chris, Dec 2): JOIN RTYB, the one exception; aria in full
        self.assertEqual((cp['premJoin']['cta'], cp['premJoin']['aria']), ('JOIN RTYB', 'Join Run To Your Bets'))
        self.assertEqual(cp['paywall']['cta'], 'Go Premium →')
        self.assertEqual(cp['banner']['guest']['lead'], "You're seeing a preview.")
        self.assertEqual(cp['banner']['free']['lead'], "You're on Free.")
        self.assertNotIn('premium', cp['banner'])   # no banner for Premium
        text = json.dumps(cp, ensure_ascii=False)
        self.assertNotIn(chr(0x2014), text)          # plain hyphens only
        self.assertNotIn(chr(0x2013), text)
        self.assertNotIn('- FREE', text.upper())     # no "- FREE" suffix in titles

    def test_tier_tokens_light_and_dark(self):
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        for t in ('--free:', '--free-on:', '--free-glow:', '--free-banner-bg:', '--premium:', '--premium-ink:', '--premium-on:',
                  '--premium-glow:', '--premium-banner-bg:', '--stat:', '--fs-gate-title:', '--fs-gate-btn:'):
            self.assertIn(t, css, t)
        self.assertIn('--premium-ink: #8A5A00', css)   # gold text on white: the dark gold (AA)

        self.assertEqual(self.c['phone_cards'], 2)               # phones: 2 cards a row section



NODE = shutil.which('node')


@unittest.skipUnless(NODE, 'node is not installed')
class SlotLogicTest(unittest.TestCase):
    """The gated-cards reference's table (Chris, Dec 2), run on access_client.js's slotFor()."""

    def slot(self, state, tier, seen=None):
        src = open(os.path.join(ROOT, 'scripts', 'access_client.js'), encoding='utf-8').read()
        fn = src[src.index('// SLOT-LOGIC-START'):src.index('// SLOT-LOGIC-END')]
        js = fn + '\n' + f'process.stdout.write(JSON.stringify(slotFor({json.dumps(state)}, {json.dumps(tier)}, {json.dumps(seen or {})})));'
        out = subprocess.run([NODE, '-e', js], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_the_table(self):
        T = lambda kind, tier, emph: {'kind': kind, 'tier': tier, 'emphasis': emph}
        # card 1 (open to everyone): open and neutral for every state
        for st in ('guest', 'free', 'premium'):
            self.assertEqual(self.slot(st, 'guest'), T('open', None, None))
        # Guest (soft sell): Join free cards, then quiet Premium ghosts
        self.assertEqual(self.slot('guest', 'free'), T('free-cta', 'free', 'primary'))
        self.assertEqual(self.slot('guest', 'premium'), T('prem-ghost', 'premium', 'secondary'))
        # Free (hard sell): Free-tier cards open (purple border), one Premium card, the rest behind the paywall
        self.assertEqual(self.slot('free', 'free'), T('open', 'free', 'secondary'))
        self.assertEqual(self.slot('free', 'premium'), T('prem-card', 'premium', 'primary'))
        self.assertEqual(self.slot('free', 'premium', {'premCard': True}), T('paywall', 'premium', None))
        # Premium: everything open, plain cards with no purple or gold tier borders (Chris, Dec 2)
        self.assertEqual(self.slot('premium', 'free'), T('open', None, None))
        self.assertEqual(self.slot('premium', 'premium'), T('open', None, None))

    def test_one_solid_button_a_grid(self):
        # only the first Join free card in a grid is solid; one Premium card a grid for a free account
        self.assertEqual(self.slot('guest', 'free', {'freeCta': 1})['emphasis'], 'secondary')
        self.assertEqual(self.slot('free', 'premium', {'premCard': True})['kind'], 'paywall')


@unittest.skipUnless(NODE, 'node is not installed')
class BannerLogicTest(unittest.TestCase):
    """Gated content v2 (Chris, Dec 2): the tier banner shows on the first page view of a visit,
    once per state; x closes it for the visit; Premium never sees one. Runs access_client.js's
    bannerShows() in Node over a stand-in for sessionStorage."""

    def run_js(self, body):
        src = open(os.path.join(ROOT, 'scripts', 'access_client.js'), encoding='utf-8').read()
        fn = src[src.index('// BANNER-LOGIC-START'):src.index('// BANNER-LOGIC-END')]
        js = (fn + '\nvar data = {}; var store = {get: function(k) { return data[k] || null; }, set: function(k, v) { data[k] = v; }};\n'
              'var out = [];\n' + body + '\nprocess.stdout.write(JSON.stringify(out));')
        r = subprocess.run([NODE, '-e', js], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_first_view_shows_and_the_next_page_does_not(self):
        out = self.run_js('var view1 = {}; out.push(bannerShows(store, view1, "guest")); out.push(bannerShows(store, view1, "guest"));'
                          'var view2 = {}; out.push(bannerShows(store, view2, "guest"));')
        self.assertEqual(out, [True, True, False])   # stays up on its own page view, gone on the next

    def test_dismiss_hides_it_for_the_visit(self):
        out = self.run_js('var v = {}; out.push(bannerShows(store, v, "free"));'
                          'store.set("rtyb:tierBanner:free", "dismissed"); v.free = false;'   # what x does
                          'out.push(bannerShows(store, v, "free")); out.push(bannerShows(store, {}, "free"));')
        self.assertEqual(out, [True, False, False])

    def test_a_new_state_shows_its_own_banner_once(self):
        out = self.run_js('var v = {}; out.push(bannerShows(store, v, "guest"));'
                          'out.push(bannerShows(store, v, "free"));'           # signed up mid-visit
                          'out.push(bannerShows(store, {}, "free")); out.push(bannerShows(store, {}, "guest"));')
        self.assertEqual(out, [True, True, False, False])

    def test_premium_never(self):
        self.assertEqual(self.run_js('out.push(bannerShows(store, {}, "premium"));'), [False])


class RoutesCopyTest(unittest.TestCase):
    """Gated content v2: one place for routes and every word (Chris, Dec 2)."""

    def setUp(self):
        self.c = access.config()

    def test_routes(self):
        R = self.c['routes']
        self.assertEqual({k for k in R if not k.startswith('_')}, {'register', 'login', 'pricing'})
        js = access.script()
        self.assertIn("route('login')", js)
        self.assertIn("route('pricing')", js)
        self.assertIn('getTier:', js)

    def test_v2_copy(self):
        cp = self.c['copy']
        self.assertEqual(cp['banner']['guest']['lead'], "You're seeing a preview.")
        self.assertEqual(cp['banner']['free']['cta'], 'Go Premium →')
        self.assertEqual(cp['freeCard'], {'label': 'Free with an account', 'cta': 'Join free'})
        self.assertEqual(cp['premStrip']['title'], 'More {noun}s today')
        self.assertEqual(cp['listGuest'], 'See all {team} {noun}s free')
        for f in ('due-factor', 'stats', 'past-odds', 'past-matchups'):
            self.assertIn('title', cp['feature'][f])
        self.assertEqual(cp['member'], 'Already a member?')
        self.assertEqual((self.c['gating']['guestUnlocks'], self.c['gating']['freeUnlocks']), (1, 2))
        for k in ('premStrip', 'paywall', 'stickyBar'):      # no "+X more" counts
            self.assertNotIn('+', json.dumps(cp[k]))

    def test_v2_tokens(self):
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        for t in ('--free-tint:', '--prem-tint:', '--prem-ghost:', '--prem-border:', '--scrim:', '--overlay:', '--btn-h:', '--btn-h-lg:',
                  '--fs-gate-cta:', '--fs-gate-panel:', '.acc-b-free {', '.acc-b-free-outline {', '.acc-b-prem {', '.acc-dismiss {'):
            self.assertIn(t, css, t)
        self.assertEqual(css.count('--free-tint:'), 3)       # dark, light, system light


class TeamMatchupTest(unittest.TestCase):
    """Gated content v2, Phase 3 (Chris, Dec 2): team pages and matchup pages."""

    def setUp(self):
        self.c = access.config()

    def test_past_matchups_is_a_content_gate(self):
        self.assertEqual(self.c['content_gates']['h2h'][0][:2], ['past-matchups', 'free'])
        kinds = [k for k, _ in self.c['where']['h2h']]
        self.assertNotIn('h2h.history', kinds)          # the whole section is gated now, not its rows
        for k in ('h2h.trends.matchup', 'h2h.trends.team', 'h2h.trends.league'):
            self.assertIn(k, kinds)
        self.assertIn('h2h.streaks', kinds)

    def test_page_banners_and_team_names(self):
        g = self.c['copy']['banner']['guest']
        self.assertEqual(g['leadTeam'], "You're seeing a preview of {team}.")
        self.assertEqual(g['leadMatchup'], "You're seeing a preview of this matchup.")
        js = access.script()
        for bit in ('function teamOf', 'function pageTeam', 'function gateContent', 'acc-cg', 'data-acc-login', 'acc-li'):
            self.assertIn(bit, js)
        self.assertEqual(self.c['copy']['listGuest'], 'See all {team} {noun}s free')


class ContentGateTest(unittest.TestCase):
    """Gated content v2, Phase 4 (Chris, Dec 2): whole features behind one panel (a skeleton, never the real view)."""

    def test_due_factor_and_day_of_week(self):
        c = access.config()
        self.assertNotIn('due', c['content_gates'])   # Due Factor: the first segment open, the rest Premium (Chris, Dec 2)
        a = c['actions']['due-segment']
        self.assertEqual((a['need'], a['copy']['guest'], a['copy']['free']), ('premium', 'dueGuest', 'duePremium'))
        self.assertIn(':not(:first-child)', a['selector'])
        self.assertEqual(c['copy']['duePremium']['tier'], 'premium')
        rh = c['actions']['results-2h']   # Yesterday's Results: the 2nd Half tab needs a free account
        self.assertEqual((rh['need'], sorted(rh['pages']), rh['copy']), ('free', ['home', 'hub'], 'segGuest2h'))
        self.assertIn('[data-pick="2h"]', rh['selector'])
        gs = c['actions']['games-segment']   # Matchups and Odds (Chris, Dec 3): all open today; past dates ask a guest for Game and 2nd Half
        # Dec 9: past-date pills only on Matchups; Odds keeps every segment of its open days (older days locked whole)
        self.assertEqual((gs['need'], sorted(gs['pages']), gs['copy']), ('free', ['games'], 'segGuest'))
        sh = c['actions']['second-half']   # the 2nd Half: free account everywhere but Odds (Chris, Dec 9)
        self.assertEqual((sh['need'], sh['not_pages']), ('free', ['odds']))
        self.assertIn('[data-seg="2h"]', sh['selector'])
        self.assertIn('#pageSeg[data-past] [data-seg="game"]', gs['selector'])
        self.assertIn('#pageSeg[data-past] [data-seg="2h"]', gs['selector'])
        with open(os.path.join(access.ROOT, 'assets', 'sport.js'), encoding='utf-8') as f:
            self.assertEqual(f.read().count("(past ? ' data-past' : '')"), 2)   # Matchups and Odds
        self.assertNotIn('odds-segment', c['actions'])
        self.assertNotIn('gamesPastBlocked', access.script())
        tp = c['actions']['teams-pills']   # Teams index: a guest sees the first segment; other pills and Today ask
        self.assertEqual((tp['need'], tp['pages'], tp['copy']), ('free', ['teams'], 'teamsGuest'))
        for bit in ('[data-tl-seg]:not([data-tl-free])', '[data-tm-pill]:not([data-tl-free])', '[data-tl-side]:not([data-tl-free])'):
            self.assertIn(bit, tp['selector'])
        # Chris, Dec 2: Today and Next Game are Premium; past seasons Premium; the guest's Streak cell asks, never opens the team
        td = c['actions']['today-premium']
        self.assertEqual((td['need'], td['selector'], td['copy']), ('premium', '#tlToday', {'guest': 'todayGuest', 'free': 'todayPremium'}))
        sp = c['actions']['season-premium']
        self.assertEqual(sp['need'], 'premium')
        self.assertIn('[data-tp-season="last"]', sp['selector'])
        self.assertEqual(c['content_gates']['team'], [])   # Next Game open to everyone (Chris, Dec 2)
        self.assertEqual(c['actions']['teams-streak']['need'], 'free')
        self.assertIn('function resetBlocked', access.script())
        self.assertNotIn('days', c['content_gates'])  # Stats: guests see the first segment, the rest free (Chris, Dec 2)
        st = c['actions']['stats-segment']
        self.assertEqual((st['need'], st['copy'], sorted(st['pages'])), ('free', 'statsGuest', ['splits', 'stats']))
        # Day of Week beyond the first segment is Premium, like Due Factor (Chris, Dec 2)
        dw = c['actions']['days-segment']
        self.assertEqual((dw['need'], dw['pages'], dw['copy']), ('premium', ['days'], {'guest': 'daysGuest', 'free': 'daysPremium'}))
        self.assertEqual(c['copy']['daysPremium']['tier'], 'premium')
        for attr in ('data-ss-seg', 'data-sit-seg', 'data-lg-seg', 'data-sx-seg'):
            self.assertIn('[' + attr + ']:not(:first-child)', st['selector'])
        for g in [g for gs in c['content_gates'].values() if isinstance(gs, list) for g in gs]:
            self.assertIn(g[0], c['copy']['feature'])          # one copy entry per gated feature
            self.assertIn(g[1], ('free', 'premium'))
        js = access.script()
        self.assertNotIn('Sign up free to see this', js)        # the old box is gone
        self.assertNotIn('function gateViews', js)
        self.assertIn("data-tier=\"premium\"", js)              # the Premium panel is built too


class ActionGateTest(unittest.TestCase):
    """Gated content v2, Phase 5 (Chris, Dec 2): actions that need an account."""

    def test_save_odds(self):
        c = access.config()
        a = c['actions']['save-odds']
        self.assertEqual((a['feature'], a['selector'], a['copy']), ('odds_settings', '#mbBtn', 'save'))
        self.assertIn(a['copy'], c['copy'])
        for k in ('title', 'body', 'cta', 'dismiss'):
            self.assertTrue(c['copy']['save'][k])
        # the gear is the action gate's now, not a plain click rule
        self.assertNotIn('#mbBtn', [sel for rules in c['clicks'].values() if isinstance(rules, list) for _, sel in rules])
        self.assertEqual(c['features']['odds_settings'], 'free')

    def test_gate_keeps_the_intent(self):
        js = access.script()
        for bit in ('function openGate', 'function resumeIntent', "'rtyb-intent'", 'acc-ag-sheet', 'acc-ag-grab',
                    "'&intent='", "'?next='", 'stopImmediatePropagation(); openGate('):
            self.assertIn(bit, js)


class PagerTest(unittest.TestCase):
    """Chris, Dec 2: every list of trends, streaks and picks shows 3, then More (3 more) and Less."""

    def test_three_then_more_and_less(self):
        P = access.config()['pager']
        self.assertEqual((P['first'], P['step']), (3, 3))
        for sel in ('#mx-trends .mx-lgrid', '.tt-box .tt-cards', '#league-trends .tr-cards', '#matchup-trends .mt-grid',
                    '#mx-streaks .mx-list', '#tp-streaks .mx-list', '#sportApp .sk-wgrid', '.pk-theme .pk-cards'):
            self.assertIn(sel, P['lists'])
        js = access.script()
        for bit in ('function pageLists', 'data-pg="more"', 'data-pg="less"', 'data-pg-off'):
            self.assertIn(bit, js)
        css = open(os.path.join(ROOT, 'template.html'), encoding='utf-8').read()
        self.assertIn('[data-pg-off] { display: none !important; }', css)


class ListViewTest(unittest.TestCase):
    """Cards | List (Chris, Dec 9): the switch ships in assets/access.js on every page."""
    def test_bundled(self):
        import access
        src = access.script()
        self.assertIn('RTYBListView', src)
        self.assertIn("'rtyb-view'", src)
