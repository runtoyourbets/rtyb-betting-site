"""
/contact/ (Chris, Dec 17; Google News basics): how to reach Run To Your Bets. The email, the social accounts
(sports.SOCIALS), what to write about, the 21+ line. ContactPage data. Linked from the footer's Contact.
"""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = 'contact'
EMAIL = 'info@runtoyourbets.com'
TITLE = 'Contact Run To Your Bets'
DESC = ('Contact Run To Your Bets: email us about your account, a stat or line that looks wrong, a sport you want covered, '
        'or a partnership. We read every message.')

TOPICS = [
    ('Your account or Premium', 'Sign-in trouble, billing, canceling or switching plans. Include the email on your account.'),
    ('A number that looks wrong', 'Send the page link and what you expected to see. We check every report against the scores and lines.'),
    ('A sport, segment or stat you want', 'Tell us what you bet and what would help. That\u2019s how most of the site got built.'),
    ('Partnerships and press', 'Sportsbooks, creators and media: tell us who you are and what you have in mind.'),
]


def body(root):
    esc = html.escape
    topics = ''.join(f'<li><b>{esc(t)}:</b> {esc(d)}</li>' for t, d in TOPICS)
    socials = ' &middot; '.join(f'<a href="{esc(h)}" rel="noopener">{esc(n)}</a>' for n, h in sports.SOCIALS)
    ld = {'@context': 'https://schema.org', '@type': 'ContactPage', 'name': TITLE, 'description': DESC,
          'mainEntity': {'@type': 'Organization', 'name': 'Run To Your Bets', 'email': EMAIL,
                         'sameAs': [h for _, h in sports.SOCIALS],
                         'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer support', 'email': EMAIL,
                                          'availableLanguage': 'English'}}}
    return (f'<article class="hp-sec dp-piece legal ct-page"><div class="dp-body">'
            f'<h1>{esc(TITLE)}</h1>'
            f'<p>The fastest way to reach us is email: <a href="mailto:{EMAIL}">{EMAIL}</a>. We read every message.</p>'
            f'<h2>What to write about</h2><ul>{topics}</ul>'
            f'<h2>Follow along</h2><p>{socials}</p>'
            f'<h2>More about us</h2><p><a href="{root}about/">Why Run To Your Bets</a> &middot; '
            f'<a href="{root}how-to-use/">How to use the site</a> &middot; <a href="{root}betting-guides/">Betting Guides</a></p>'
            '<p>21+. Please bet responsibly. If you or someone you know has a gambling problem, call 1-800-GAMBLER.</p>'
            f'</div><script type="application/ld+json">{json.dumps(ld)}</script></article>')


def write(page, status, logo_svg):
    root = '../'
    out = page(f'{TITLE} | Run To Your Bets', DESC, body(root), status, depth=root).replace('__LOGO_SVG__', logo_svg)
    os.makedirs(os.path.join(ROOT, SLUG), exist_ok=True)
    with open(os.path.join(ROOT, SLUG, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(out)
