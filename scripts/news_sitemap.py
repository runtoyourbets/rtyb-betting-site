"""
Google News basics (Chris, Dec 17).

sitemap-news.xml: the articles published in the last 2 days (Google News reads only those), with the
news: tags (publication name and language, publication date, title). Articles are the live Best Bets
(content/best-bets) and the live Run It Back nights (content/run-it-back). robots.txt lists it next to
sitemap.xml. articles() also gives seo.finish each article's lastmod, so IndexNow sees an edit.
"""
import html
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'Run To Your Bets'
FILE = 'sitemap-news.xml'
WINDOW = timedelta(days=2)


def _when(iso):
    if not iso:
        return None
    try:
        t = datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def articles(now_utc=None):
    """[{rel, title, published, updated}] for every live article, newest first."""
    now_utc = now_utc or datetime.now(timezone.utc)
    out = []
    try:
        import best_bets
        for a in best_bets.load():
            if not best_bets.is_live(a, now_utc):
                continue
            pub = _when(a.get('published'))
            if pub:
                out.append({'rel': best_bets.page_dir(a), 'title': a.get('headline') or '', 'published': pub,
                            'updated': _when(a.get('updated')) or pub})
    except Exception as e:   # noqa: BLE001 - never stops the build
        print(f'news sitemap: best bets skipped ({e})')
    try:
        import run_it_back
        for d in run_it_back.live_nights():
            pub = _when(d.get('published'))
            if pub:
                out.append({'rel': f"{run_it_back.HUB}{d['night']}/", 'title': f"Run It Back: {d.get('headline') or ''}",
                            'published': pub, 'updated': pub})
    except Exception as e:   # noqa: BLE001
        print(f'news sitemap: run it back skipped ({e})')
    try:
        import recaps
        for d in recaps.docs():
            pub = _when(d.get('published'))
            if pub:
                out.append({'rel': recaps.rel(d), 'title': d.get('headline') or '', 'published': pub,
                            'updated': _when(d.get('updated')) or pub})
    except Exception as e:   # noqa: BLE001
        print(f'news sitemap: recaps skipped ({e})')
    out.sort(key=lambda x: x['published'], reverse=True)
    return out


def write(base, now_utc=None):
    """sitemap-news.xml; an empty urlset when nothing is new (Google accepts that). Returns the count."""
    now_utc = now_utc or datetime.now(timezone.utc)
    rows = [a for a in articles(now_utc) if now_utc - a['published'] <= WINDOW
            and os.path.exists(os.path.join(ROOT, a['rel'], 'index.html'))][:1000]
    with open(os.path.join(ROOT, FILE), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n')
        for a in rows:
            f.write(f'  <url><loc>{html.escape(base + a["rel"])}</loc><news:news><news:publication>'
                    f'<news:name>{NAME}</news:name><news:language>en</news:language></news:publication>'
                    f'<news:publication_date>{a["published"].strftime("%Y-%m-%dT%H:%M:%SZ")}</news:publication_date>'
                    f'<news:title>{html.escape(a["title"])}</news:title></news:news></url>\n')
        f.write('</urlset>\n')
    return len(rows)
