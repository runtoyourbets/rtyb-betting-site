"""Run It Back's quick publish (Chris, Dec 23: "this need to be live last night after last game").

The refresh writes Run It Back after the site is built (it needs the build's final scores), so its page used to wait
for the next refresh. Run right after the draft step: when the newest live night has no page yet, it writes the Run It
Back pages and finishes just those, so they go out in the same run. Home's card and the sitemaps come with
the next refresh.
"""
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_it_back  # noqa: E402


def waiting():
    """The newest live night when its page isn't built yet, else None."""
    live = run_it_back.live_nights()
    if not live:
        return None
    night = live[0]['night']
    return None if os.path.exists(os.path.join(run_it_back.ROOT, 'run-it-back', night, 'index.html')) else night


def main():
    night = waiting()
    if not night:
        print('Run It Back quick publish: nothing new')
        return
    import build_site
    import hyphens
    import seo
    import staff_page
    seo.STARTED = time.time()
    print('Run It Back pages:', build_site.write_run_it_back(datetime.now(timezone.utc)))
    # the build step rewrites every night and the staff page, so all of them get finished again
    only = {d for d, *_ in run_it_back.pages()} | {staff_page.DIR.strip('/') + '/'}
    print('finished:', seo.finish(only=only), 'sitemap rows for', night)
    print('plain hyphens:', hyphens.plain_files())


if __name__ == '__main__':
    main()
