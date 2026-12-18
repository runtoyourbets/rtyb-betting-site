"""Best Bets' quick publish (Chris, Dec 18: "lets see how long it takes" - 50 minutes behind a full refresh).

Run by .github/workflows/bestbets.yml when the admin saves or publishes a Best Bets article (content/best-bets/,
assets/best-bets/): writes only the Best Bets pages (every live article, /best-bets/, each sport's /best-bets/, the
authors' pages, forwards for articles taken down, the admin's queue), finishes just those pages (titles, SEO text,
share tags, sitemap-news.xml) and plain hyphens. Home's and the hubs' Today's Best Bets rows, the sitemaps and
llms.txt come with the next refresh (every 10 minutes). A few minutes instead of a full build.
"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_site  # noqa: E402
import hyphens  # noqa: E402
import seo  # noqa: E402


def main():
    now = datetime.now(timezone.utc)
    seo.STARTED = __import__('time').time()
    with open(os.path.join(build_site.ROOT, 'template.html'), encoding='utf-8') as f:
        template = f.read()
    print('Best Bets:', build_site.write_best_bets(template, now))
    only = set(build_site.BB_DIRS)
    print('finished:', seo.finish(only=only), 'sitemap rows;', len(only), 'pages')
    print('plain hyphens:', hyphens.plain_files())


if __name__ == '__main__':
    main()
