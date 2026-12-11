"""
Alerts to Chris (Dec 11): a private Telegram message from @RunToYourBetsBot to the review chat
(config/telegram.json review_chat), the same chat the morning draft goes to. Used by the refresh
job when a run fails or when the link check had to hold pages back. Never fails the run: no token,
no chat or Telegram down, it prints the message and exits 0.

    python3 scripts/alert.py "message"          plain text
    python3 scripts/alert.py --file path        the file's text (skipped when the file is empty or missing)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, 'config', 'telegram.json')


def send(text):
    text = (text or '').strip()
    if not text:
        return False
    print('ALERT:', text)
    try:
        with open(CONFIG, encoding='utf-8') as f:
            chat = json.load(f).get('review_chat')
        token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
        if not chat or not token:
            print('alert not sent: no review_chat or TELEGRAM_BOT_TOKEN')
            return False
        import urllib.parse
        import urllib.request
        data = urllib.parse.urlencode({'chat_id': chat, 'text': text[:3900], 'disable_web_page_preview': 'true'}).encode()
        with urllib.request.urlopen(urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage', data=data), timeout=20) as r:
            ok = json.load(r).get('ok')
        print('alert sent' if ok else 'alert not sent')
        return bool(ok)
    except Exception as e:   # an alert must never break the run
        print(f'alert not sent: {e}')
        return False


def main(argv):
    if len(argv) >= 2 and argv[0] == '--file':
        try:
            with open(argv[1], encoding='utf-8') as f:
                send(f.read())
        except OSError:
            pass
    else:
        send(' '.join(argv))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
