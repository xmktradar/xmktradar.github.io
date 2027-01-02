"""Fail fast when index.html no longer has the shape the Update site build relies on.

Run first in Build check (every PR) so a structural change shows a clear reason instead of a
mysterious failure deep inside the 4-hourly rebuild.

The build (slim_pages.py, sitedata.py, build_langs.py, stats.js, og.js, check.js, stock_pages.js)
needs, in the master index.html and in zh/ en/ ko/ index.html:
  1. exactly one <script type="application/json" id="dash-data"> block (no extra attributes), holding
     the data inline (full, or the slim form with "_ext" that slim_pages.py writes);
  2. the dashboard app inline as top-level code, so its functions (consGroups, rawIn, postsIn,
     dailyWindow, render, paintChrome) and TODAY are globals the build tools call;
  3. no app code moved to an external file (assets/dash-app-*.js): build_langs.py only translates
     the page itself, so an external copy would go stale in en/ko.

Also guards search-engine indexing plumbing (seo_errors): sitemap.xml is well-formed, has no
duplicate or /ko/ URLs, lists both homepages, every row carries <lastmod>, zh/en stock rows
match, counts stay sane (a wiped sitemap must go red, like the empty-consensus guard), every
listed page exists on disk; robots.txt points at the sitemap and does not block the site;
the IndexNow key file at the root matches the key tools/indexnow.py submits with.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ['index.html', 'zh/index.html', 'en/index.html']
EXACT = '<script type="application/json" id="dash-data">'
ANY_TAG = re.compile(r'<script\b[^>]*\bid="dash-data"[^>]*>')
GLOBALS = ['consGroups', 'rawIn', 'postsIn', 'dailyWindow', 'render', 'paintChrome']
# Stored stance values (tools/analyse_posts.py VALID) vs display labels: 2026-12-12 terminology
# unification renamed S_OF keys 睇好/睇淡 -> 看好/看淡, every stance read as 未表態 and the
# consensus sections went empty while cons_hist stayed correct. Display text may change;
# S_OF keys must always cover the stored values. Never rename these keys in a wording pass.
STORED_STANCE = {'睇好': 'bull', '睇淡': 'bear', '中性': 'neu'}


def fail(msgs):
    for m in msgs:
        print('::error::' + m)
    print('See tools/check_contract.py for the page structure the Update site build needs.')
    sys.exit(1)


def page_exists(href):
    path = href.split('#')[0].split('?')[0].lstrip('/')
    if not path:
        return True
    return os.path.exists(os.path.join(ROOT, path + 'index.html' if path.endswith('/') else path))


SITE = 'https://thecrowdtape.com'


def seo_errors(root=ROOT):
    """Indexing plumbing: sitemap completeness, robots.txt, IndexNow key file."""
    errs = []

    def exists(href):
        path = href.split('#')[0].split('?')[0].lstrip('/')
        if not path:
            return True
        return os.path.exists(os.path.join(root, path + 'index.html' if path.endswith('/') else path))

    sm_path = os.path.join(root, 'sitemap.xml')
    if not os.path.exists(sm_path):
        errs.append('sitemap.xml: missing (search engines discover pages from it)')
    else:
        sm = open(sm_path, encoding='utf-8').read()
        import xml.etree.ElementTree as ET
        try:
            ET.fromstring(sm)
        except ET.ParseError as e:
            errs.append('sitemap.xml: not well-formed XML (%s)' % e)
        blocks = re.findall(r'<url>(.*?)</url>', sm, re.S)
        locs = []
        for b in blocks:
            m = re.search(r'<loc>([^<]+)</loc>', b)
            if not m:
                errs.append('sitemap.xml: <url> without <loc>')
                continue
            locs.append(m.group(1))
            if '<lastmod>' not in b:
                errs.append('sitemap.xml: no <lastmod> for %s (tools/sitemap_lastmod.py should stamp every row)' % m.group(1))
        from collections import Counter
        dupes = sorted(u for u, n in Counter(locs).items() if n > 1)
        if dupes:
            errs.append('sitemap.xml: duplicate URLs: %s' % ', '.join(dupes[:10]))
        for u in locs:
            if not u.startswith(SITE + '/'):
                errs.append('sitemap.xml: URL outside %s/: %s' % (SITE, u))
            elif '/ko/' in u:
                errs.append('sitemap.xml: /ko/ URL must not be listed (Korean pages are redirects): %s' % u)
        for home in (SITE + '/zh/', SITE + '/en/'):
            if home not in locs:
                errs.append('sitemap.xml: homepage missing: %s' % home)
        if len(locs) < 500:
            errs.append('sitemap.xml: only %d URLs (expected 500+; a generator may have wiped it)' % len(locs))
        stock = {lang: {u.split('/stock/')[1] for u in locs if u.startswith('%s/%s/stock/' % (SITE, lang))}
                 for lang in ('zh', 'en')}
        for lang, tickers in stock.items():
            if len(tickers) < 100:
                errs.append('sitemap.xml: only %d %s stock URLs (expected 100+)' % (len(tickers), lang))
        if stock['zh'] != stock['en']:
            only = sorted(stock['zh'] ^ stock['en'])[:10]
            errs.append('sitemap.xml: zh/en stock rows differ, e.g. %s' % ', '.join(only))

    # Ahrefs 2026-12-09: meta length, X card, x-default, OG completeness.
    for rel, needles in (
        ('tools/stock_pages.js', ('twitter:title', 'og:site_name', 'og:locale', 'hreflang="x-default"')),
        ('tools/account_pages.js', ('twitter:title', 'og:site_name', 'og:locale', 'hreflang="x-default"')),
        ('tools/earnings_pages.py', ('twitter:card', 'twitter:title', 'og:site_name', 'hreflang="x-default"')),
        ('tools/build_langs.py', ('def seo_home', 'hreflang="x-default"')),
    ):
        p = os.path.join(root, rel)
        txt = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        for n in needles:
            if n not in txt:
                errs.append('%s: Ahrefs SEO guard missing %s' % (rel, n))
    for rel in ('zh/index.html', 'en/index.html'):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            h = open(p, encoding='utf-8').read(20000)
            t = re.search(r'<title>([^<]*)</title>', h)
            d = re.search(r'name="description" content="([^"]*)"', h)
            if not t or len(t.group(1)) > 60:
                errs.append('%s: title length %s > 60' % (rel, len(t.group(1)) if t else 0))
            if not d or not 120 <= len(d.group(1)) <= 160:
                errs.append('%s: description length %s outside 120-160' % (rel, len(d.group(1)) if d else 0))
        missing = [u for u in locs if u.startswith(SITE + '/') and not exists(u[len(SITE):])]
        if missing:
            errs.append('sitemap.xml lists missing pages: %s%s'
                        % (', '.join(missing[:10]), ' (+%d more)' % (len(missing) - 10) if len(missing) > 10 else ''))
        # GSC 2026-12-17: sitemap must not list noindex or redirect pages either
        # (/ko/ stubs are noindex+refresh by design and stay out; see ko_redirect.py).
        nonindex = []
        for u in locs:
            if not u.startswith(SITE + '/'):
                continue
            p = u[len(SITE):].lstrip('/')
            fp = os.path.join(root, p + 'index.html' if p.endswith('/') or not p else p)
            if not os.path.exists(fp):
                continue
            head = open(fp, encoding='utf-8', errors='replace').read(65536).lower()
            if 'name="robots" content="noindex' in head or 'http-equiv="refresh"' in head:
                nonindex.append(u)
        if nonindex:
            errs.append('sitemap.xml lists noindex/redirect pages: %s%s'
                        % (', '.join(nonindex[:10]), ' (+%d more)' % (len(nonindex) - 10) if len(nonindex) > 10 else ''))
        # /ko/ is intentionally noindex redirect stubs to /en/ (Korean removed
        # 2026-10-27): Google reporting them as noindex/redirect is expected and
        # they drop out of the index; robots.txt must NOT disallow /ko/, or
        # Google could never crawl the noindex. Guard the stub shape instead.
        ko_stub = os.path.join(root, 'ko', 'index.html')
        if os.path.exists(ko_stub):
            k = open(ko_stub, encoding='utf-8', errors='replace').read().lower()
            if 'noindex' not in k or 'rel="canonical"' not in k or '/en/' not in k:
                errs.append('ko/index.html: redirect stub must stay noindex with canonical to /en/')

    robots_path = os.path.join(root, 'robots.txt')
    if not os.path.exists(robots_path):
        errs.append('robots.txt: missing')
    else:
        robots = open(robots_path, encoding='utf-8').read()
        if 'Sitemap: %s/sitemap.xml' % SITE not in robots:
            errs.append('robots.txt: must contain "Sitemap: %s/sitemap.xml" (Google discovers the sitemap from it)' % SITE)
        if re.search(r'(?im)^Disallow:\s*/\s*$', robots):
            errs.append('robots.txt: blanket "Disallow: /" blocks the whole site from search engines')

    indexnow_path = os.path.join(root, 'tools', 'indexnow.py')
    key = None
    if os.path.exists(indexnow_path):
        m = re.search(r"^KEY = '([0-9a-zA-Z-]+)'", open(indexnow_path, encoding='utf-8').read(), re.M)
        key = m.group(1) if m else None
    if not key:
        errs.append('tools/indexnow.py: KEY not found; IndexNow submissions would fail')
    else:
        key_path = os.path.join(root, key + '.txt')
        if not os.path.exists(key_path):
            errs.append('IndexNow key file %s.txt: missing at site root (IndexNow rejects submissions without it)' % key)
        elif open(key_path, encoding='utf-8').read().strip() != key:
            errs.append('IndexNow key file %s.txt: content must be exactly the key' % key)
    return errs


def main():
    errs = []
    shard_posts = {}
    shard_cutoff = {}
    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            errs.append(rel + ': missing')
            continue
        s = open(path, encoding='utf-8').read()
        tags = ANY_TAG.findall(s)
        if len(tags) != 1:
            errs.append('%s: expected 1 dash-data block, found %d' % (rel, len(tags)))
            continue
        if tags[0] != EXACT:
            errs.append('%s: dash-data tag must be exactly %s (found %s); keep the data inline' % (rel, EXACT, tags[0]))
            continue
        start = s.index(EXACT) + len(EXACT)
        blob = s[start:s.index('</script>', start)]
        try:
            data = json.loads(blob.replace('<\\/', '</'))
        except ValueError as e:
            errs.append('%s: dash-data is not valid JSON (%s)' % (rel, e))
            continue
        if not isinstance(data, dict) or not data.get('meta'):
            errs.append(rel + ': dash-data has no meta; the data must stay inline')
        if re.search(r'assets/dash-app[^"\']*\.js', s):
            errs.append(rel + ': loads assets/dash-app-*.js; the app must stay inline in the page')
        m = re.search(r'const S_OF=(\{[^}]*\});', s)
        if not m:
            errs.append(rel + ': S_OF lookup missing; stance sections would be empty')
        else:
            pairs = dict(re.findall(r"'([^']+)'\s*:\s*'([^']+)'", m.group(1)))
            for k, v in STORED_STANCE.items():
                if pairs.get(k) != v:
                    errs.append("%s: S_OF must map stored stance %r to %r (found %r); "
                                "display labels 看好/看淡 are not data values" % (rel, k, v, pairs.get(k)))
            hist = data.get('cons_hist') or {}
            if hist:
                latest = hist[sorted(hist)[-1]] or {}
                if (latest.get('bull') or latest.get('bear')) and any(pairs.get(k) != v for k, v in STORED_STANCE.items()):
                    errs.append(rel + ': cons_hist latest day is non-empty but S_OF cannot read stored stances; '
                                      'frontend consensus would show empty')
        # Shard atomicity: every _ext reference must exist on disk, and the three
        # homepages must carry the same post count / cutoff. A partial publish
        # (page updated, shards not, or one language left behind) breaks the app
        # silently, so fail here instead.
        ext = data.get('_ext') if isinstance(data, dict) else None
        if isinstance(ext, dict):
            refs = []
            for k, v in ext.items():
                if k == 'order':
                    continue
                refs += v if isinstance(v, list) else [v]
            for ref in refs:
                if isinstance(ref, str) and not page_exists(ref):
                    errs.append('%s: _ext reference missing on disk: %s' % (rel, ref))
            total = 0
            for ref in ext.get('posts') or []:
                fp = os.path.join(ROOT, str(ref).lstrip('/'))
                if not os.path.exists(fp):
                    continue
                try:
                    x = json.load(open(fp, encoding='utf-8'))
                except ValueError as e:
                    errs.append('%s: post shard %s is not valid JSON (%s)' % (rel, ref, e))
                    continue
                total += len(x if isinstance(x, list) else (x.get('posts') or []))
            shard_posts[rel] = total
            shard_cutoff[rel] = (data.get('meta') or {}).get('cutoff_hkt')
        # Stock-index rows must only link pages that exist.
        for href in re.findall(r'href="(/[^"]+/stock/[^"/]+/)"', s):
            if not page_exists(href):
                errs.append('%s: stock-index links a missing page: %s' % (rel, href))
        # Hero consistency: paintHeroLive must not paint consensus counts from a
        # partially loaded post-shard set (2026-12-16 zh 28/13 vs en 13/6 because
        # en has more shards and painted earlier). It must gate on heroCovered().
        hero = re.search(r'function paintHeroLive\(\)\{(.{0,600}?)consGroups', s, re.S)
        # postsReady() (all shards loaded) is a stricter gate than heroCovered()
        # (daily window covered); either prevents partial-shard counts.
        if not hero or ('heroCovered()' not in hero.group(1) and 'postsReady()' not in hero.group(1)):
            errs.append(rel + ': paintHeroLive must gate on heroCovered() before consGroups; '
                              'partial shard loads paint inconsistent zh/en counts')
        # Stock dive must carry the one-minute conclusion + vs big numbers.
        if '一分鐘結論' not in s and 'One-minute conclusion' not in s:
            errs.append(rel + ': stock dive one-minute conclusion missing')
        # 2026-12-30: conclusion panel in 12-col grid; without full-row
        # guard it squeezes to 1 column and clips vs big numbers. v11
        # required #dive ancestor which static stock pages do not have.
        if 'alignment v12' not in s or '.grid>section.panel:has(>.ap-vs)' not in s or '#dive .grid>section.panel' in s:
            errs.append(rel + ': stock conclusion full-row guard (alignment v12, no #dive) missing')
        for name in GLOBALS:
            if not re.search(r'(^|\n)\s*(async\s+)?function\s+%s\s*\(|(^|\n)\s*(const|let|var)\s+%s\s*=' % (name, name), s):
                errs.append('%s: top-level %s() not found; the app must be inline top-level code, not wrapped in a function' % (rel, name))
                break
    if len(set(shard_posts.values())) > 1:
        errs.append('post shard counts differ across homepages (partial publish?): %r' % shard_posts)
    if len(set(shard_cutoff.values())) > 1:
        errs.append('data cutoff differs across homepages (partial publish?): %r' % shard_cutoff)
    # 2026-12-31 health check, source-level guards (generated zh/en copies
    # only pick these up on the next full rebuild, so do not check PAGES):
    # 1. weekly focus sentence must stay conditional -- a week with no
    #    concentrated name printed "0" names before.
    wk_path = os.path.join(ROOT, 'tools/weekly.py')
    wk = open(wk_path, encoding='utf-8').read() if os.path.exists(wk_path) else ''
    if wk.count("'week_focus'") < 2 or 'if focus else' not in wk:
        errs.append('tools/weekly.py: week_focus sentence must exist (zh+en) and stay '
                    'conditional on a non-empty focus list')
    if '有 {focus} 檔。名稱' in wk or 'concentrated on {focus} of them. Names' in wk:
        errs.append('tools/weekly.py: week_p must not embed the focus count '
                    'unconditionally (prints 0 in a quiet week)')
    # 2. Hero cards: a heavily one-sided split (e.g. 16 bullish / 1 bearish)
    #    must read as leaning, not plain split; definition of jointly
    #    bullish/bearish (zero opposition) is unchanged.
    master_path = os.path.join(ROOT, 'index.html')
    master = open(master_path, encoding='utf-8').read() if os.path.exists(master_path) else ''
    for needle in ('偏看好・有分歧', '偏看淡・有分歧',
                   'Leaning bullish, split', 'Leaning bearish, split',
                   'g.nb>=3*g.nr', 'g.nr>=3*g.nb'):
        if needle not in master:
            errs.append('index.html: hero leaning-split label guard missing %s' % needle)
    i18n_path = os.path.join(ROOT, 'i18n/en.json')
    i18n = open(i18n_path, encoding='utf-8').read() if os.path.exists(i18n_path) else ''
    for needle in ('"偏看好・有分歧"', '"偏看淡・有分歧"'):
        if needle not in i18n:
            errs.append('i18n/en.json: hero leaning-split translation missing %s' % needle)
    # 2027-01-02 health check guards: analysis split pick must be max-split
    # (not alphabetical first), attention calibre labelled, weekly shows
    # generated/cutoff, follow-through replaces its shell directly.
    for needle in ('Math.min(b.c.bull,b.c.bear)-Math.min(a.c.bull,a.c.bear)',
                   '不是帳號數', '資料生成', "getElementById('follow')"):
        if needle not in master:
            errs.append('index.html: 2027-01-02 health guard missing %s' % needle)
    sp_path = os.path.join(ROOT, 'tools/stock_pages.js')
    sp = open(sp_path, encoding='utf-8').read() if os.path.exists(sp_path) else ''
    for bad in ('星期一先寫', '估值同基本面'):
        if bad in sp:
            errs.append('tools/stock_pages.js: Cantonese residue %s (site zh is written Mandarin)' % bad)
    wk = open(os.path.join(ROOT, 'tools/weekly.py'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'tools/weekly.py')) else ''
    for needle in ('資料生成', '貼文截止', 'Data generated', 'Posts through'):
        if needle not in wk:
            errs.append('tools/weekly.py: weekly generated/cutoff label missing %s' % needle)
    bl = open(os.path.join(ROOT, 'tools/build_langs.py'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'tools/build_langs.py')) else ''
    if "prev_d['meta'] = master_data['meta']" not in bl:
        errs.append('tools/build_langs.py: kept_slim must sync meta from master (zh lag guard)')
    for lang in ('zh', 'en'):
        lp = os.path.join(ROOT, lang, 'index.html')
        if os.path.exists(lp):
            lh = open(lp, encoding='utf-8').read()
            if 'Math.min(b.c.bull,b.c.bear)-Math.min(a.c.bull,a.c.bear)' not in lh:
                errs.append('%s/index.html: stale generated homepage, max-split guard missing' % lang)
    if 'stats.generated' not in sp:
        errs.append('tools/stock_pages.js: stock page generated time missing')
    errs += seo_errors()
    if errs:
        fail(errs)
    print('page structure + SEO indexing plumbing ok: ' + ', '.join(PAGES))


if __name__ == '__main__':
    main()
