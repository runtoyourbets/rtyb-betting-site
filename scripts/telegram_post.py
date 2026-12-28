"""
Telegram (Chris, Dec 9): posts to the Run To Your Bets channel through the bot.

The bot (made in @BotFather, admin of the channel with Post messages only) posts
with its token, the TELEGRAM_BOT_TOKEN secret on GitHub; the token never sits in
the repo. Run from .github/workflows/telegram.yml.

  python3 scripts/telegram_post.py --text "..."      a plain post
  python3 scripts/telegram_post.py --photo URL --text "..."   a social card with its caption (Chris, Dec 28)
  python3 scripts/telegram_post.py --test            a test post (Chris deletes it after)

Every post goes to data_feed/telegram_log.json (when, kind, message id), so a
re-run of a daily post can check it hasn't gone out already.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANNEL = '@RunToYourBets'
LOG = os.path.join(ROOT, 'data_feed', 'telegram_log.json')


def api(method, params, token=None):
    token = token or os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
    if not token:
        sys.exit('TELEGRAM_BOT_TOKEN is not set')
    data = urllib.parse.urlencode(params).encode('utf-8')
    req = urllib.request.Request(f'https://api.telegram.org/bot{token}/{method}', data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:   # Telegram explains the problem in the body
        out = json.loads(e.read().decode('utf-8') or '{}')
    if not out.get('ok'):
        sys.exit(f"Telegram {method} failed: {out.get('description')}")
    return out['result']


def log_post(kind, msg):
    try:
        with open(LOG, encoding='utf-8') as f:
            log = json.load(f)
    except (OSError, ValueError):
        log = []
    log.append({'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'kind': kind, 'id': msg.get('message_id')})
    with open(LOG, 'w', encoding='utf-8') as f:
        json.dump(log[-500:], f, indent=1)


def post(text, kind='post', chat=CHANNEL):
    """Send text (Telegram's HTML: <b>, <i>, <a href>) to the channel; returns the message."""
    msg = api('sendMessage', {'chat_id': chat, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})
    log_post(kind, msg)
    return msg


def photo(url, text, kind='card', chat=CHANNEL):
    """Send a picture (a public https link; Telegram fetches it) with its caption, 1,024 characters at most."""
    if not url.startswith('https://'):
        sys.exit('the picture needs a public https link')
    if len(text) > 1024:
        sys.exit(f'the caption is {len(text)} characters; Telegram takes 1,024')
    msg = api('sendPhoto', {'chat_id': chat, 'photo': url, 'caption': text, 'parse_mode': 'HTML'})
    log_post(kind, msg)
    return msg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--text')
    ap.add_argument('--photo', help='a public https link to a picture; --text is its caption')
    ap.add_argument('--review', action='store_true', help='send it to Chris privately (review_chat), not the channel')
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--updates', action='store_true', help="print the chats that messaged the bot (Chris's chat id for review_chat)")
    a = ap.parse_args()
    a.text = (a.text or '').replace('\\n', '\n') or None   # GitHub's form is one line: \\n makes a line break
    me = api('getMe', {})
    print(f"bot: @{me.get('username')}")
    if a.updates:
        seen = {}
        for u in api('getUpdates', {}):
            m = u.get('message') or u.get('my_chat_member') or {}
            c = m.get('chat') or {}
            if c.get('id'):
                seen[c['id']] = (c.get('type'), c.get('first_name') or c.get('title'), c.get('username'))
        for cid, info in seen.items():
            print(f'chat {cid}: {info}')
        if not seen:
            print('no chats yet: send /start to the bot first')
        return
    if a.test:
        msg = post('✅ Test post from the Run To Your Bets bot. This one gets deleted.', kind='test')
    elif a.photo or a.text:
        chat = CHANNEL
        if a.review:
            with open(os.path.join(ROOT, 'config', 'telegram.json'), encoding='utf-8') as f:
                chat = json.load(f)['review_chat']
        msg = photo(a.photo, a.text or '', chat=chat) if a.photo else post(a.text, chat=chat)
    else:
        sys.exit('nothing to post: --text or --test')
    print(f"posted message {msg.get('message_id')} to {'Chris privately' if a.review else CHANNEL}")


if __name__ == '__main__':
    main()
