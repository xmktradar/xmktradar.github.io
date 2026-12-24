"""Step 12b (runs after every generator has written sitemap.xml): give each sitemap URL its real <lastmod>.

The generators stamp every row with the build time. Here each page's HTML is hashed on its visible text plus JSON-LD (styles, scripts and markup removed) after removing the parts that
change on every build without the content changing (build ids, timestamps, view counter, cache busters). <lastmod>
only moves to this build's time when that hash changes. State lives in data/sitemap-lastmod.json.
URLs whose content changed in this build are written to data/indexnow-changed.json (used by tools/indexnow.py).

The bare root https://thecrowdtape.com/ is dropped from the final sitemap: on the live hosts it
sends visitors to /zh/ and its canonical is /zh/ (publish_extras.py re-adds it each build because
the generators read the build time from it). GitHub Pages cannot emit HTTP 301; Engineering Lead
adds that at the edge.

--seed: build the state from git history (oldest commit of the newest run of identical content per page).
"""
import hashlib
import json
import os
import re
import subprocess
import sys

SITE = 'https://thecrowdtape.com/'
STATE = 'data/sitemap-lastmod.json'
CHANGED = 'data/indexnow-changed.json'

STRIP = [
    re.compile(r'<style\b.*?</style>', re.S),
    re.compile(r'<script\b(?![^>]*ld\+json).*?</script>', re.S),
    re.compile(r'<nav class="lang-sw".*?</nav>', re.S),
    re.compile(r'<nav id="hot-stocks".*?</nav>', re.S),  # shared 7-day rank, same on every stock page
    re.compile(r'<nav id="popular-stocks".*?</nav>', re.S),  # previous shared row
    re.compile(r'<nav id="stock-index".*?</nav>', re.S),  # site-wide list of every stock page, reordered each build
    re.compile(r'<nav id="account-index".*?</nav>', re.S),  # site-wide list of every account page
    re.compile(r'<[^>]+>'),
    re.compile(r'\s+'),
]
VOLATILE = [
    re.compile(r'<b id="viewcount">[^<]*</b>'),
    re.compile(r'<meta name="generator" content="[^"]*">'),
    re.compile(r'build-[0-9A-Za-z_-]+'),
    re.compile(r'[?&]v=[0-9A-Za-z_-]+'),
    re.compile(r'\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?(?:Z|[+-]\d{2}:?\d{2})?'),
    re.compile(r'\b\d{1,2}:\d{2}\b'),
]


def norm_hash(b):
    s = b.decode('utf-8', 'replace')
    m = re.search(r'<main\b.*?</main>', s, re.S)
    if m:  # page content only: <main> plus structured data, not the shared header/footer chrome
        s = ''.join(re.findall(r'<script type="application/ld\+json">.*?</script>', s, re.S)) + m.group(0)
    for r in VOLATILE[:4]:
        s = r.sub('', s)
    for r in STRIP:
        s = r.sub(' ', s)
    for r in VOLATILE[4:]:
        s = r.sub('', s)
    return hashlib.sha1(s.encode()).hexdigest()[:16]


def file_of(url):
    p = url[len(SITE):]
    return (p + 'index.html') if p.endswith('/') or p == '' else p


def now_hkt():
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%dT%H:%M:%S+08:00')


def build_time(sm):
    m = re.search(r'<loc>' + re.escape(SITE) + r'</loc><lastmod>([^<]+)', sm) or re.search(r'<lastmod>([^<]+)', sm)
    return m.group(1) if m else now_hkt()


def seed(urls):
    state = {}
    for u in urls:
        # Brand homepages render consensus by JS, so their static <main> hash can
        # stay unchanged for months (zh/en lastmod stuck at 2026-10-27 while data
        # updated every 8h; Google then had no reason to recrawl the brand page,
        # GSC 2026-12-24: homepage absent for the brand query). Their content
        # really does change each build, so always stamp the build time.
        if u in (SITE + 'zh/', SITE + 'en/'):
            f = file_of(u)
            h = norm_hash(open(f, 'rb').read()) if os.path.exists(f) else None
            new_state[u] = [h, now or now_hkt()]
            changed.append(u)
            continue
        f = file_of(u)
        if not os.path.exists(f):
            continue
        cur = norm_hash(open(f, 'rb').read())
        log = subprocess.run(['git', 'log', '-n', '60', '--format=%H %cI', '--', f], capture_output=True, text=True).stdout.split('\n')
        when = None
        for line in filter(None, log):
            sha, iso = line.split(' ', 1)
            blob = subprocess.run(['git', 'show', f'{sha}:{f}'], capture_output=True).stdout
            if not blob or norm_hash(blob) != cur:
                break
            when = iso
        state[u] = [cur, when]
    return state


def iso_hkt(iso):
    # git %cI may be in any offset; keep it as-is unless it is UTC, then shift to +08:00
    from datetime import datetime, timedelta, timezone
    d = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(timezone(timedelta(hours=8)))
    return d.strftime('%Y-%m-%dT%H:%M:%S+08:00')


def main():
    sm = open('sitemap.xml', encoding='utf-8').read()
    now = build_time(sm)
    # drop the bare root row and blank lines
    sm = re.sub(r'\n\s*<url><loc>' + re.escape(SITE) + r'</loc>.*?</url>', '', sm)
    sm = re.sub(r'\n\s*\n', '\n', sm)
    # drop malformed locs (e.g. "https:" without //) so they never ship
    sm = re.sub(r'\n\s*<url><loc>(?!https://)[^<]*</loc>.*?</url>', '', sm)
    # Drop dead / non-indexable rows (GSC 2026-12-17: noindex, 404, redirect):
    # a missing file is a delisted ticker (live 404), noindex pages are e.g. the
    # /ko/ redirect stubs, and meta-refresh pages are redirects. The sitemap
    # must only list live, indexable pages; keeping a dead row here re-ships it
    # to Google on every rebuild even after the page itself is gone.
    def _dead(m):
        f = file_of(m.group(1))
        if not os.path.exists(f):
            return True
        head = open(f, encoding='utf-8', errors='replace').read(65536).lower()
        return ('name="robots" content="noindex' in head
                or "name='robots' content='noindex" in head
                or 'http-equiv="refresh"' in head
                or "http-equiv='refresh'" in head)
    _before = sm.count('<loc>')
    sm = re.sub(r'\n\s*<url><loc>(https://[^<]+)</loc>.*?</url>',
                lambda m: '' if _dead(m) else m.group(0), sm, flags=re.S)
    _dropped = _before - sm.count('<loc>')
    if _dropped:
        print(f'sitemap: dropped {_dropped} dead/noindex/redirect rows')
    urls = [u for u in re.findall(r'<loc>([^<]+)</loc>', sm) if u.startswith('https://')]
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if '--seed' in sys.argv:
        state = seed(urls)
    changed = []
    new_state = {}
    for u in urls:
        # Brand homepages render consensus by JS, so their static <main> hash can
        # stay unchanged for months (zh/en lastmod stuck at 2026-10-27 while data
        # updated every 8h; Google then had no reason to recrawl the brand page,
        # GSC 2026-12-24: homepage absent for the brand query). Their content
        # really does change each build, so always stamp the build time.
        if u in (SITE + 'zh/', SITE + 'en/'):
            f = file_of(u)
            h = norm_hash(open(f, 'rb').read()) if os.path.exists(f) else None
            new_state[u] = [h, now or now_hkt()]
            changed.append(u)
            continue
        f = file_of(u)
        h = norm_hash(open(f, 'rb').read()) if os.path.exists(f) else None
        old = state.get(u)
        if old and old[0] == h and old[1]:
            lm = old[1]
        else:
            lm = now or now_hkt()
            changed.append(u)
        if not lm:
            lm = now_hkt()
            changed.append(u)
        if lm and 'T' in lm and not lm.endswith('+08:00'):
            lm = iso_hkt(lm)
        new_state[u] = [h, lm]
    def put(m):
        u = m.group(1)
        return f'<loc>{u}</loc><lastmod>{new_state[u][1]}</lastmod>' if new_state.get(u, [0, None])[1] else m.group(0)
    # Rows a generator wrote without <lastmod> (e.g. privacy/terms) get one inserted;
    # rows that already have one get it replaced with the real value.
    sm = re.sub(r'<loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?', put, sm)
    # Priority + homes first: brand query must land on the homepage, not a stock
    # page. Google largely ignores <priority>, but order/priority state intent
    # for every other crawler and keep the homes visible at the top of the file.
    def _prio(m):
        row, u = m.group(0), m.group(1)
        if '<priority>' in row:
            return row
        rel = u[len(SITE):] if u.startswith(SITE) else u
        pr = '1.0' if rel in ('zh/', 'en/') else '0.8' if re.match(r'(zh|en)/(weekly|newsletter|about)/$', rel) else '0.6' if '/stock/' in rel else '0.5'
        return row.replace('</url>', f'<priority>{pr}</priority></url>')
    sm = re.sub(r'<url><loc>([^<]+)</loc>.*?</url>', _prio, sm, flags=re.S)
    homes = []
    for lang in ('zh', 'en'):
        m = re.search(r'\s*<url><loc>' + re.escape(SITE + lang + '/') + r'</loc>.*?</url>', sm, flags=re.S)
        if m:
            homes.append(m.group(0).strip())
            sm = sm[:m.start()] + sm[m.end():]
    if homes:
        sm = re.sub(r'(<urlset[^>]*>)', r'\1' + ''.join('\n  ' + h for h in homes), sm, count=1)
    open('sitemap.xml', 'w', encoding='utf-8').write(sm)
    json.dump(new_state, open(STATE, 'w'), indent=0, sort_keys=True)
    json.dump(sorted(changed), open(CHANGED, 'w'), indent=0)
    print(f'sitemap lastmod: {len(urls)} URLs, {len(changed)} changed this build, {len(set(v[1] for v in new_state.values()))} distinct lastmod values')


if __name__ == '__main__':
    main()
