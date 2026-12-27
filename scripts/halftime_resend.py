"""Send the last N Halftime Plays (graded where the final is in) to the plays group (config/telegram.json plays_chat).
Chris, Dec 21: a test for the new group. Reads premium/second_half/halftime_results.json (the private repo, checked out
by telegram.yml). Run: Actions > Telegram post > kind "plays"."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sports           # noqa: E402
import telegram_post    # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pr(p):
    return f'+{p}' if p and p > 0 else f'{p}'


def main(n=5):
    cfg = json.load(open(os.path.join(ROOT, 'config', 'telegram.json')))
    chat = cfg.get('plays_chat') or cfg['review_chat']
    path = os.path.join(ROOT, 'premium', 'second_half', 'halftime_results.json')
    if not os.path.exists(path):
        sys.exit('no halftime_results.json (is the private repo checked out?)')
    plays = (json.load(open(path)).get('plays') or [])[:n]
    if not plays:
        sys.exit('no plays saved yet')
    word = {'W': '✅ Won', 'L': '❌ Lost', 'P': '➖ Push'}
    out = [f'🧪 Test: the last {len(plays)} Halftime Plays (how they\'ll look here)']
    for p in plays:
        sp = sports.BY_KEY.get(p.get('sport')) or {}
        res = word.get(p.get('res'), '⏳ Not graded yet')
        u = p.get('u')
        res += f' ({u:+.2f}u)' if isinstance(u, (int, float)) and p.get('res') else ''
        size = '1 unit' if (p.get('size') or 1) == 1 else '½ unit'
        out.append(f"PLAY · {sp.get('label', p.get('sport', ''))} · {p.get('game', '')} · {p.get('day', '')}\n"
                   f"{p.get('bet', '')} ({p.get('edge', '')} points better than expected)\n"
                   f"Same as {p.get('ticket', '')} ({pr(p.get('price'))}), {size}, {p.get('books') or 0} books\n"
                   f"Why: {'; '.join(p.get('rules') or [])}\nResult: {res}")
    text = '\n\n---\n\n'.join(out)
    telegram_post.api('sendMessage', {'chat_id': chat, 'text': text[:3900], 'disable_web_page_preview': 'true'})
    print(f'sent {len(plays)} plays to {chat}')


if __name__ == '__main__':
    main()
