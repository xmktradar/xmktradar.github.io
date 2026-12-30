"""Step 2: fetch new posts from the tracked X accounts via the public fxtwitter API.

Writes work/new_posts.json: posts newer than meta.cutoff_hkt that are not on the site yet,
plus anything still waiting in data/pending-posts.json from an earlier run.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from sitedata import load, notice, parse_iso, read_json, work, write_json

API = 'https://api.fxtwitter.com/2/profile/{}/statuses'
STATUS = 'https://api.fxtwitter.com/2/status/{}'
BACKFILL = 800  # older site posts per run that get their original text (English page)
UA = 'TheCrowdTape/1.0 (+https://thecrowdtape.com/)'
PENDING = 'data/pending-posts.json'
FETCH_FAILED_MAX = 50
FETCH_FAILED_RATIO = 0.10


def fetch_guard_failed(failed_count, account_count):
    """True when coverage loss is too large to publish (2026-12-29: 353/499)."""
    return failed_count > FETCH_FAILED_MAX or (account_count > 0 and failed_count / account_count > FETCH_FAILED_RATIO)


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status == 204:
                    return {'results': [], 'cursor': {}}
                return json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 429) or e.code >= 500:
                # fxtwitter upstream intermittently 403/404/500s valid accounts
                # (2026-12-29: 353 failed); retry with backoff before giving up.
                if i == tries - 1 and e.code == 404:
                    return {'results': [], 'cursor': {}, 'missing': True}
                time.sleep(2 * 2 ** i)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(3 * 2 ** i)
    raise RuntimeError('fxtwitter 冇回應：' + url)


def media_of(st):
    m = st.get('media') or {}
    out = []
    for x in m.get('all') or []:
        if x.get('type') in ('video', 'gif'):
            out.append(x.get('thumbnail_url') or x.get('url'))
        else:
            out.append(x.get('url'))
    return [u for u in out if u]


def text_of(st):
    return (st.get('text') or (st.get('raw_text') or {}).get('text') or '').strip()


def normalize(st, tracked):
    """One fxtwitter status -> the shape the analyser and merger use."""
    a = st.get('author') or {}
    rb = (st.get('reposted_by') or {}).get('screen_name')
    rt = st.get('replying_to') or {}
    q = st.get('quote')
    quoted = None
    if isinstance(q, dict) and q.get('type') != 'tombstone':
        quoted = {'handle': (q.get('author') or {}).get('screen_name'), 'text': text_of(q)[:1500]}
    ts = st.get('created_timestamp')
    t = datetime.fromtimestamp(ts, timezone.utc) if ts else parse_iso(st['created_at']).astimezone(timezone.utc)
    p = {
        'id': str(st['id']),
        'handle': a.get('screen_name') or tracked,
        'name': a.get('name'),
        'type': 'repost' if rb else ('reply' if rt.get('screen_name') else 'post'),
        'reposted_by': tracked if rb else None,
        'replying_to': {'screen_name': rt.get('screen_name')} if rt.get('screen_name') else None,
        'time_utc': t.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'url': f"https://x.com/{a.get('screen_name') or tracked}/status/{st['id']}",
        'text': text_of(st)[:4000],
        'quoted': quoted,
        'media': media_of(st),
        'likes': st.get('likes'),
        'views': st.get('views'),
        'cashtags': sorted({w[1:].upper().strip('.,!?:;)') for w in text_of(st).split() if w.startswith('$') and w[1:2].isalpha()}),
    }
    p['n_media'] = len(p['media'])
    return p


def fetch_account(h, cutoff, since, have, got, tries=4, count=100, with_replies='1', use_since=True):
    cursor, pages = None, 0
    while pages < 5:
        q = {'count': count, 'with_replies': with_replies}
        q.update({'cursor': cursor} if cursor else ({'since': since} if use_since else {}))
        r = get(API.format(urllib.parse.quote(h)) + '?' + urllib.parse.urlencode(q), tries=tries)
        pages += 1
        if r.get('missing'):
            return 'missing'
        rows = r.get('results') or []
        old = False
        for e in rows:
            for st in (e.get('statuses') if e.get('type') == 'thread' else [e]):
                if not st or not st.get('id'):
                    continue
                p = normalize(st, h)
                if not p['reposted_by'] and p['handle'].lower() != h.lower():
                    continue
                if parse_iso(p['time_utc']) <= cutoff:
                    old = True
                    continue
                if p['url'].lower() in have:
                    continue
                got.setdefault(p['url'].lower(), p)
        cursor = (r.get('cursor') or {}).get('bottom')
        if old or not rows or not cursor:
            break


def main():
    d = load()
    cutoff = parse_iso(d['meta']['cutoff_hkt'])
    since = int(cutoff.timestamp())
    have = {p['url'].lower() for p in d['posts']}
    accounts = [a for a in d['tracked']['accounts'] if a.get('platform', 'x') == 'x']
    pending = read_json(PENDING, {'posts': []})['posts']
    got, failed = {}, []
    todo = [acc['handle'] for acc in accounts]
    # Round 1 all accounts; if coverage guard trips, retry only failed
    # accounts twice with cooldowns (upstream 403s are intermittent).
    # bounded: systemic outage must not eat the 90-min job cap
    # Zero-failure policy (2026-12-30): retry ANY failed account, not only
    # when guard trips. Variants shrink page / drop replies / drop since,
    # which dodge intermittent upstream 403s on heavy profiles.
    rounds = [(2,0.6,0,100,'1',True),(3,1.0,15,100,'1',True),(3,1.0,30,20,'1',True),
              (3,1.5,45,20,'0',True),(4,2.0,60,5,'0',False),(4,2.0,90,20,'1',False),
              (5,3.0,120,100,'1',True),(5,3.0,180,5,'0',False)]
    missing = []
    for rnd, (tries, pause, cooldown, count, wr, use_since) in enumerate(rounds):
        if rnd:
            if not failed:
                break
            notice(f'攞帖重試：失敗 {len(failed)}/{len(accounts)}，{cooldown} 秒後重攞（第 {rnd + 1} 輪，count={count} replies={wr}）', 'warning')
            time.sleep(cooldown)
            todo = [f.split('（')[0] for f in failed]
            failed = []
        for h in todo:
            try:
                if fetch_account(h, cutoff, since, have, got, tries=tries, count=count, with_replies=wr, use_since=use_since) == 'missing':
                    missing.append(h)
            except Exception as e:
                failed.append(f'{h}（{e}）')
            time.sleep(pause)
    if missing:
        notice('攞帖帳號不存在/私人（404重試後確認，唔計失敗）：' + '、'.join(missing), 'warning')
    for p in pending:
        if p['url'].lower() not in have:
            got.setdefault(p['url'].lower(), p)
    posts = sorted(got.values(), key=lambda p: p['time_utc'], reverse=True)
    write_json(work('new_posts.json'), {'posts': posts, 'failed': failed, 'accounts': len(accounts)})
    notice(f'攞帖：{len(accounts)} 個 X 帳號，新帖 {len(posts)} 則（包括上次未分析 {len(pending)} 則），失敗 {len(failed)} 個')
    if failed:
        notice('攞帖失敗：' + '、'.join(failed[:20]), 'warning')
    if fetch_guard_failed(len(failed), len(accounts)):
        # Fail the step: workflow must not publish a shrunken-consensus site;
        # previous live site stays up. Alert via ::error:: in notice + exit.
        notice(f'攞帖守門觸發：失敗 {len(failed)}/{len(accounts)}（>{FETCH_FAILED_MAX} 或 >{FETCH_FAILED_RATIO:.0%}），停止發布，保留舊站', 'error')
        raise SystemExit(f'fetch guard: {len(failed)}/{len(accounts)} accounts failed; refusing to publish')
    backfill_text(d)


def backfill_text(d):
    """Posts added before the English page existed have no original text; fetch some each run."""
    todo = [p for p in d['posts'] if 'text' not in p][:BACKFILL]
    got, bad = {}, 0
    for p in todo:
        try:
            st = (get(STATUS.format(p['url'].rstrip('/').split('/')[-1]), tries=2) or {}).get('status') or {}
            got[p['url'].lower()] = text_of(st)[:1500]
        except Exception:
            bad += 1
        time.sleep(0.2)
    write_json(work('text_backfill.json'), got)
    if todo:
        notice(f'補原文：{len(got)} 則，失敗 {bad} 則，仲有 {sum("text" not in p for p in d["posts"]) - len(got)} 則未補')


if __name__ == '__main__':
    main()
