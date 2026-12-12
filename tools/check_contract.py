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
        for name in GLOBALS:
            if not re.search(r'(^|\n)\s*(async\s+)?function\s+%s\s*\(|(^|\n)\s*(const|let|var)\s+%s\s*=' % (name, name), s):
                errs.append('%s: top-level %s() not found; the app must be inline top-level code, not wrapped in a function' % (rel, name))
                break
    if len(set(shard_posts.values())) > 1:
        errs.append('post shard counts differ across homepages (partial publish?): %r' % shard_posts)
    if len(set(shard_cutoff.values())) > 1:
        errs.append('data cutoff differs across homepages (partial publish?): %r' % shard_cutoff)
    sm_path = os.path.join(ROOT, 'sitemap.xml')
    if os.path.exists(sm_path):
        sm = open(sm_path, encoding='utf-8').read()
        for loc in re.findall(r'<loc>https://thecrowdtape\.com(/[^<]*)</loc>', sm):
            if loc != '/' and not page_exists(loc):
                errs.append('sitemap.xml lists a missing page: %s' % loc)
    if errs:
        fail(errs)
    print('page structure ok: ' + ', '.join(PAGES))


if __name__ == '__main__':
    main()
