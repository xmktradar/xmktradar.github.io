"""Step 8c: the three daily multi-picture posts on US trading days (Tim, 2026-10-15).

Each language posts three times a day, one theme per time slot, each post a set of 4 pictures (1080x1350) plus a static IG follow/save CTA (og/cta/ig-cta-<lang>.jpg) that
the Grok bot puts on X, Threads, an Instagram post and Facebook:
  1230  today's snapshot   written by the first update after 07:00 HKT (posted 12:30 zh, 13:00 en)
  1630  bull vs bear       written by the first update after 15:00 HKT (posted 16:30 zh, 17:00 en)
  2030  before the open    written by the first update after 19:00 HKT (posted 20:30 zh, 21:00 en)
Each slot is written once per day and kept; a later slot never rewrites an earlier one. No Grok: the text comes
from the summaries already on the site. Writes data/social-posts.json "slots" (next to the older single-picture
fields, which tools/share.py still writes) and social/index.html via work/ (copied in once the pictures are drawn),
and work/carousel.json for tools/carousel.js, which draws og/c/<day>-<slot>-<lang>-<n>.jpg.
"""
import html
import os
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ranking import rank_rows
from share import (SHORT, SITE, LANGS, IG_BIO, IG_FOLLOW, attach_new_posts, clean, dedupe_handle,
                    fit_threads, fit_threads_posts, ig_cta_url, ig_tags, likes, page_url, sanitize_instagram,
                    social_page, tags, trading_day, xlen)
from sitedata import load, notice, now_hk, parse_iso, read_json, work, write_json
from utm import normalize_file, tag_posts
import video_signal

HTML = 'index.html'
SLOTS = (('1230', 7, ('12:30', '13:00', '13:30')),
         ('1630', 15, ('16:30', '17:00', '17:30')),
         ('2030', 19, ('20:30', '21:00', '21:30')))
THEME = {'1230': 'snap', '1630': 'duel', '2030': 'focus'}
TITLE = {'1230': {'zh': '今日快照', 'en': "Today's snapshot"},
         '1630': {'zh': '好淡對決', 'en': 'Bull vs bear'},
         '2030': {'zh': '開市前焦點', 'en': 'Before the open'}}
# Slots and languages that also get a motion video og/c/<day>-<slot>-<lang>.mp4 (tools/carousel_video.js, Tim 2026-10-24: 12:30 only).
VIDEO_SLOTS = tuple(x for x in os.environ.get('VIDEO_SLOTS', '1230,1630').split(',') if x)  # Tape Take + Crowd Heat (Mon–Fri ET)
# Stable show ids for the X-native short (same mp4 path). No YouTube upload.
# Sat week-tape via VIDEO_SLOTS=sat or show key.
SHOW_BY_SLOT = {'1230': 'tape-take', '1630': 'crowd-heat', 'sat': 'week-tape', 'week': 'week-tape'}

def show_id(slot):
    return SHOW_BY_SLOT.get(slot, slot)

def video_stem(day, slot, lang):
    return f'{day}-{show_id(slot)}-{lang}'

VIDEO_LANGS = tuple(x for x in os.environ.get('VIDEO_LANGS', 'en').split(',') if x)  # Tim 2026-11-04: daily Shorts/carousel video en-only (override with VIDEO_LANGS)
TARGET_DAYS = 7  # price targets from the last week
NY = ZoneInfo('America/New_York')


def now_et(now=None):
    """Timezone-aware America/New_York clock. Tests patch carousel.now_et. Not sitedata.ET (fixed UTC-4)."""
    if now is None:
        return datetime.now(NY)
    if now.tzinfo is None:
        return now.replace(tzinfo=NY)
    return now.astimezone(NY)


def _requested_slots(only=None):
    if only is None:
        only = [x for x in os.environ.get('CAROUSEL_ONLY_SLOTS', '').split(',') if x]
    if only:
        return list(only)
    return [x for x in VIDEO_SLOTS if x]


def _job_is_skip(job):
    if not isinstance(job, dict):
        return True
    if job.get('video_skip') or job.get('skip') or job.get('publishable') is False:
        return True
    signal = job.get('signal') if isinstance(job.get('signal'), dict) else {}
    return signal.get('publishable') is False


def video_missing(sl, key, now):
    """A video slot with a language's video missing is made again on later runs, until 20 minutes
    before its first post (2026-10-27: the runner had no ffmpeg at 07:05, so no video all day)."""
    if key not in VIDEO_SLOTS or not isinstance(sl, dict):
        return False
    row = next((t for k, _, t in SLOTS if k == key), None)
    if not row:
        return False  # sat Week Tape has no picture clock
    h, m = map(int, row[0].split(':'))
    if now.hour * 60 + now.minute >= h * 60 + m - 20:
        return False
    have = sl.get('video') or {}
    return any(l not in have for l in VIDEO_LANGS)


TALK = {'zh': '🗣️ 大神怎麼說', 'en': '🗣️ What the accounts say'}

ZH_PT = re.compile(r'目標價[^\d$。；，]{0,12}?(?:由\s*\$?[\d,.]+\s*(?:美元)?\s*(?:上調|下調|調)?(?:至|到)\s*)?\$?\s?(\d+(?:,\d{3})*(?:\.\d+)?)')
EN_PT = re.compile(r'(?:price target|\bPT\b)[^\d$.;]{0,25}?(?:from \$?[\d,.]+ to )?\$\s?(\d+(?:,\d{3})*(?:\.\d+)?)'
                   r'|\$(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:price target|PT\b)', re.I)

U = {
    'zh': dict(acc=lambda n: f'{n} 個帳號', bull='睇好', bear='睇淡', nb=lambda n: f'{n} 個睇好', nr=lambda n: f'{n} 個睇淡',
               swipe='👉 向左滑睇 5 張', foot='⚠️ 唔構成投資建議', follow='Follow @thecrowdtape',
               site='最新數字：thecrowdtape.com', give='☕ 支持我哋：網站底部 PayPal', posted=lambda n: f'{n} 個帳號發文',
               stocks=lambda n: f'{n} 隻股票', talk='🔥 最多人討論 Top 4', jb='🟢 共同看多', jr='🔴 共同看空', split='⚖️ 好淡分歧',
               none='今日暫時未有', vs=lambda b, r: f'{b} 好 vs {r} 淡', who='你站哪一邊？留言告訴我們', heat='📈 升溫榜（24 小時 vs 前 24 小時）',
               now=lambda a, b: f'{a} 個帳號（之前 {b}）', pt='🎯 帳號講過嘅目標價', views=lambda t: f'💬 帳號點睇 ${t}',
               hot=lambda a, b: f'24 小時內 {a} 個帳號講（之前 {b} 個）', ask='💬 一句觀點', d1='今日'),
    'en': dict(acc=lambda n: f'{n} account{"" if n == 1 else "s"}', bull='Bullish', bear='Bearish', nb=lambda n: f'{n} bullish',
               nr=lambda n: f'{n} bearish', swipe='👉 Swipe for all 5', foot='⚠️ Not investment advice', follow='Follow @thecrowdtape',
               site='Live numbers: thecrowdtape.com', give='☕ Support us: PayPal at the bottom of the site',
               posted=lambda n: f'{n} accounts posted', stocks=lambda n: f'{n} stocks', talk='🔥 Most discussed · Top 4',
               jb='🟢 Joint bullish', jr='🔴 Joint bearish', split='⚖️ Split views', none='None yet today',
               vs=lambda b, r: f'{b} bull vs {r} bear', who='Which side are you on? Tell us below 👇',
               heat='📈 Heating up (24h vs the 24h before)', now=lambda a, b: f'{a} accounts (was {b})', pt='🎯 Price targets accounts shared',
               views=lambda t: f'💬 What accounts say about ${t}', hot=lambda a, b: f'{a} accounts in 24h (was {b})',
               ask='💬 One view', d1='Today'),
}
STANCE = {'睇好': 'bull', '睇淡': 'bear', '看好': 'bull', '看淡': 'bear'}
# Picture text (also shown inside the motion videos): zh in standard written Chinese, not Cantonese (Tim, 2026-10-28).
# Captions keep using U.
PIC = {'zh': dict(U['zh'], bull='看好', bear='看空', nb=lambda n: f'{n} 個看好', nr=lambda n: f'{n} 個看空',
                  swipe='👉 向左滑看 5 張', foot='⚠️ 不構成投資建議', give='☕ 支持我們：網站底部 PayPal',
                  stocks=lambda n: f'{n} 檔股票', split='⚖️ 多空分歧', none='今天暫時沒有', vs=lambda b, r: f'{b} 多 vs {r} 空',
                  who='你站哪一邊？留言告訴我們 👇', now=lambda a, b: f'{a} 個帳號（之前 {b} 個）', pt='🎯 帳號提到的目標價',
                  views=lambda t: f'💬 帳號怎麼看 ${t}', hot=lambda a, b: f'24 小時內 {a} 個帳號提及（之前 {b} 個）', d1='今天'),
       'en': U['en']}


class Site:
    def __init__(self, d):
        self.d = d
        self.by_url = {p['url']: p for p in d['posts']}

    def av(self, h):
        return self.d['accounts'].get(h, {}).get('avatar') or self.d.get('avmini', {}).get(h, '')

    def name(self, h):
        return self.d['accounts'].get(h, {}).get('name') or h

    def text(self, p, lang, n):
        t = {'zh': p.get('zh_summary') or p.get('summary_zh'),
             'en': p.get('en_summary') or p.get('text')}[lang]
        t = re.sub(r'^\((?:Reposted|轉發)\)\s*', '', t or '')
        return clean(t, n)

    def px(self, t):
        c = [r[1] for r in (self.d.get('prices', {}).get(t) or {}).get('c', []) if r[1] is not None]
        return c[-22:], (round((c[-1] / c[-2] - 1) * 100, 2) if len(c) > 1 and c[-2] else None)


def card(site, t, rk, pills, accs=(), note=''):
    spark, d1 = site.px(t)
    return {'rk': rk, 't': t, 'pills': pills, 'avs': [site.av(h) for h in list(accs)[:4]], 'more': max(0, len(accs) - 4),
            'spark': spark, 'note': note, 'accs': list(accs)}


def qtext(site, p, lang, n):
    """A post's summary without the account's own @handle or name in front (it is already shown in bold)."""
    text = site.text(p, lang, 400)
    text = re.sub(r'^[(（](?:Reposted by|[^)）]*(?:轉發|转发))[^)）]*[)）]\s*', '', text)  # "(Reposted by @x)" lead-in
    text = re.sub(r'^(?:(?:@?' + re.escape(p['handle']) + r'|' + re.escape(site.name(p['handle'])) + r')\s*[:：]?\s*)+', '', text, flags=re.I)
    return clean(dedupe_handle(p.get('handle'), text), n)


def side_quotes(site, t, lang, skip=(), n=2):
    """Up to n featured posts on stock t for a cover, from different accounts, most liked first, leaving out posts used elsewhere."""
    ps = [p for p in site.d['posts'] if t in (p.get('tickers') or []) and p['url'] not in skip]
    ps.sort(key=lambda p: (likes(p), p.get('time_utc', '')), reverse=True)
    out = []
    for p in ps:
        text = qtext(site, p, lang, (100 if lang == 'en' else 56) * (8 if n == 1 else 5) // 5)  # a lone quote gets more room
        if len(out) < n and len(text) >= 10 and p['handle'] not in [q['acc'] for q in out]:
            out.append({'acc': p['handle'], 'av': site.av(p['handle']), 'text': text, 'url': p['url']})
    return out


def add_quotes(site, slides, lang):
    """One featured post under every stock card: an account named on the card first, most liked first, newest as tie-break;
    never the same post twice in one carousel."""
    used = {q.get('url') for sl in slides for q in sl.get('quotes') or []}
    for sl in slides:
        for sec in sl.get('secs') or []:
            for c in sec['cards']:
                ps = [p for p in site.d['posts'] if c['t'] in (p.get('tickers') or [])]
                ps.sort(key=lambda p: (p['handle'] in c.get('accs', ()), likes(p), p.get('time_utc', '')), reverse=True)
                for p in ps:
                    text = qtext(site, p, lang, 90 if lang == 'en' else 46)
                    if len(text) >= 10 and p['url'] not in used:
                        used.add(p['url'])
                        c['q'] = {'acc': p['handle'], 'av': site.av(p['handle']), 'text': text}
                        break
    return slides


def stance_pills(lang, b, r, n):
    u = PIC[lang]
    out = []
    if b:
        out.append({'c': 'g', 'x': u['nb'](b)})
    if r:
        out.append({'c': 'r', 'x': u['nr'](r)})
    return out or [{'c': 'n', 'x': u['acc'](n)}]


def cta(lang):
    u = PIC[lang]
    return [u['follow'], u['site'], u['give']]


# ---------- 12:30 today's snapshot ----------
def snap(site, s, lang, day, win):
    u = PIC[lang]
    top = s['top']
    hero = top[0] if top else None
    qs = []  # up to 2 featured posts from different accounts, most liked first
    if hero:
        ps = sorted([site.by_url[x] for x in hero.get('urls', []) if x in site.by_url], key=lambda p: -likes(p))
        for p in ps:
            if len(qs) < 2 and p['handle'] not in [x['acc'] for x in qs] and qtext(site, p, lang, 10):
                qs.append({'acc': p['handle'], 'av': site.av(p['handle']), 'text': qtext(site, p, lang, 100 if lang == 'en' else 56), 'url': p['url']})
    q = qs[0] if qs else None
    cover = {'kind': 'cover', 'kicker': TITLE['1230'][lang], 'win': win,
             'lead': {'zh': '最多人討論', 'en': 'Most mentioned'}[lang],
             'big': hero['t'] if hero else '', 'sub': u['acc'](hero['accounts']) if hero else '',
             'pills': stance_pills(lang, hero.get('bull_accounts', 0), hero.get('bear_accounts', 0), hero['accounts']) if hero else [],
             'stats': [{'c': 'b', 'l': u['posted'](s['accounts'])}, {'c': 'p', 'l': u['stocks'](s.get('tickers', 0))}],
             'quote': q, 'quotes': qs, 'swipe': u['swipe']}
    talk = {'kind': 'cards', 'secs': [{'h': u['talk'], 'cards': [
        card(site, x['t'], i + 1, stance_pills(lang, x.get('bull_accounts', 0), x.get('bear_accounts', 0), x['accounts']), x['accs'])
        for i, x in enumerate(top[:4])]}]}

    def grp(gs, side):
        return [card(site, g['t'], i + 1, stance_pills(lang, g['nb'], g['nr'], g['nb'] + g['nr']),
                     list(dict.fromkeys(r['acc'] for r in g['rows'] if r['s'] == side))) for i, g in enumerate(gs[:3])]
    joint = {'kind': 'cards', 'secs': [{'h': u['jb'], 'cards': grp(rank_rows(s['bull'], 'bull'), 'bull'), 'empty': u['none']},
                                       {'h': u['jr'], 'cards': grp(rank_rows(s['bear'], 'bear'), 'bear'), 'empty': u['none']}]}
    sp = sorted(s['split'], key=lambda g: -(g['nb'] + g['nr']))[:3]
    split = {'kind': 'cards', 'secs': [{'h': u['split'], 'cards': [
        card(site, g['t'], i + 1, [{'c': 'g', 'x': u['nb'](g['nb'])}, {'c': 'r', 'x': u['nr'](g['nr'])}],
             list(dict.fromkeys(r['acc'] for r in g['rows']))) for i, g in enumerate(sp)], 'empty': u['none']}], 'cta': cta(lang)}
    return [cover, talk, joint, split]


# ---------- 16:30 bull vs bear ----------
def duel_pick(site, s, day, used=()):
    """The most argued-over stock today (one the earlier slot did not lead with, when there is a choice), with each
    account's latest view on it; fallback: the most discussed stock."""
    groups = sorted(s['split'], key=lambda g: -(g['nb'] + g['nr']))
    groups = [g for g in groups if g['t'] not in used] + [g for g in groups if g['t'] in used]
    if groups:
        g = groups[0]
        rows, seen = [], set()
        for r in sorted(g['rows'], key=lambda r: -r.get('ms', 0)):
            if r['acc'] not in seen:
                seen.add(r['acc'])
                rows.append(r)
        return g['t'], g['nb'], g['nr'], rows
    if not s['top']:
        return None, 0, 0, []
    t = s['top'][0]['t']
    rows, seen = [], set()
    ps = [site.by_url[u] for u in s['top'][0].get('urls', []) if u in site.by_url]
    for p in sorted(ps, key=lambda p: p.get('time_utc', ''), reverse=True):
        st = STANCE.get((p.get('stance_by_ticker') or {}).get(t) or p.get('stance'), 'neutral')
        if p['handle'] not in seen:
            seen.add(p['handle'])
            rows.append({'acc': p['handle'], 's': st, 'url': p['url']})
    return t, sum(r['s'] == 'bull' for r in rows), sum(r['s'] == 'bear' for r in rows), rows


def duel_three(rows):
    """Three accounts for slides 2-4: alternate bull and bear so both sides get heard."""
    b = [r for r in rows if r['s'] == 'bull']
    r_ = [r for r in rows if r['s'] == 'bear']
    n = [r for r in rows if r['s'] not in ('bull', 'bear')]
    out = []
    while len(out) < 3 and (b or r_ or n):
        for side in (b, r_):
            if side and len(out) < 3:
                out.append(side.pop(0))
        if not b and not r_ and n and len(out) < 3:
            out.append(n.pop(0))
    return out


def duel(site, s, lang, day, win, pick):
    u = PIC[lang]
    t, nb, nr, rows = pick
    spark, d1 = site.px(t) if t else ([], None)
    cover = {'kind': 'cover', 'kicker': TITLE['1630'][lang], 'win': win,
             'lead': {'zh': '今天分歧最大', 'en': 'Most divided today'}[lang] if s['split'] else
                     {'zh': '今天討論最多', 'en': 'Most talked-about today'}[lang],
             'big': t or '', 'sub': u['vs'](nb, nr), 'bar': [nb, nr], 'spark': spark, 'd1': d1, 'd1l': u['d1'],
             'quote': None, 'swipe': u['swipe'], 'note': u['who']}
    cover['quotes'] = side_quotes(site, t, lang, skip={r['url'] for r in duel_three(rows)}, n=1) if t else []
    slides = [cover]
    for i, r in enumerate(duel_three(rows)):
        p = site.by_url.get(r['url'], {})
        slides.append({'kind': 'account', 'kicker': TITLE['1630'][lang], 't': t, 'acc': r['acc'], 'name': site.name(r['acc']),
                       'av': site.av(r['acc']), 'side': r['s'],
                       'badge': u['bull'] if r['s'] == 'bull' else (u['bear'] if r['s'] == 'bear' else {'zh': '中性', 'en': 'Neutral'}[lang]),
                       'text': dedupe_handle(r['acc'], site.text(p, lang, 330 if lang == 'en' else 170) or clean(r.get('why', ''), 170)),
                       'when': (p.get('time_hkt') or '')[5:16].replace('T', ' ').replace('-', '/') + ' HKT' if p else ''})
    while len(slides) < 4:  # fewer than three accounts: close with the call to action
        slides.append({'kind': 'cards', 'secs': [], 'cta': cta(lang)})
    return slides


# ---------- 20:30 before the open ----------
def heat(d, now):
    """Accounts mentioning each stock in the last 24 hours vs the 24 hours before."""
    a, b = {}, {}
    for p in d['posts']:
        try:
            ts = parse_iso(p['time_utc'])
        except (KeyError, ValueError):
            continue
        age = (now - ts).total_seconds() / 3600
        box = a if 0 <= age < 24 else (b if 24 <= age < 48 else None)
        if box is None:
            continue
        for t in p.get('tickers') or []:
            box.setdefault(t, set()).add(p['handle'])
    rows = [{'t': t, 'now': len(h), 'was': len(b.get(t, ())), 'accs': sorted(h)} for t, h in a.items() if len(h) >= 2]
    rows.sort(key=lambda x: (-(x['now'] - x['was']), -x['now']))
    return rows


def targets(site, now):
    """Price targets written in the summaries of the last week: ticker, price, account, newest first."""
    out, seen = [], set()
    cut = now - timedelta(days=TARGET_DAYS)
    for p in site.d['posts']:
        try:
            ts = parse_iso(p['time_utc'])
        except (KeyError, ValueError):
            continue
        if ts < cut:
            continue
        for f, rx in (('zh_summary', ZH_PT), ('en_summary', EN_PT)):
            t = p.get(f) or ''
            for m in rx.finditer(t):
                v = m.group(1) or (m.group(2) if m.lastindex and m.lastindex >= 2 else None)
                if not v:
                    continue
                pre = re.findall(r'\$([A-Z]{1,6})\b', t[max(0, m.start() - 60):m.start()])
                tk = pre[-1] if pre else (p['tickers'][0] if len(p.get('tickers') or []) == 1 else None)
                key = (p['handle'], tk)
                if not tk or key in seen:
                    continue
                seen.add(key)
                out.append({'t': tk, 'pt': v, 'acc': p['handle'], 'url': p['url'], 'ts': p['time_utc'], 'day': p.get('day', '')})
    out.sort(key=lambda x: x['ts'], reverse=True)
    one, seen_acc = [], set()  # one target per account, so a single analyst-notes post does not fill the list
    for x in out:
        if x['acc'] not in seen_acc:
            seen_acc.add(x['acc'])
            one.append(x)
    return one


def focus_pick(site, s, now, used=()):
    """Stocks heating up, leading with one the earlier slots did not lead with when there is a choice."""
    hot = heat(site.d, now)
    hot = [x for x in hot if x['t'] not in used] + [x for x in hot if x['t'] in used]
    pts = targets(site, now)[:4]
    lead = {hot[0]['t']} if hot else set()
    alt = next((x for x in s['top'] if x['t'] not in lead | set(used)), None)
    return hot, pts, alt


def views_of(site, x, lang):
    rows, seen = [], set()
    ps = [site.by_url[u] for u in x.get('urls', []) if u in site.by_url]
    for p in sorted(ps, key=lambda p: -likes(p)):
        if p['handle'] in seen or not site.text(p, lang, 10):
            continue
        seen.add(p['handle'])
        st = STANCE.get((p.get('stance_by_ticker') or {}).get(x['t']) or p.get('stance'), 'neutral')
        rows.append({'acc': p['handle'], 's': st, 'text': qtext(site, p, lang, 110 if lang == 'en' else 60), 'url': p['url']})
        if len(rows) == 3:
            break
    return rows


def focus(site, s, lang, day, win, pick):
    u = PIC[lang]
    hot, pts, alt = pick
    h0 = hot[0] if hot else None
    spark, d1 = site.px(h0['t']) if h0 else ([], None)
    q = None
    if h0:
        for p in sorted([p for p in site.d['posts'] if h0['t'] in (p.get('tickers') or [])], key=lambda p: p.get('time_utc', ''), reverse=True)[:8]:
            if qtext(site, p, lang, 10):
                q = {'acc': p['handle'], 'av': site.av(p['handle']), 'text': qtext(site, p, lang, 200 if lang == 'en' else 110), 'url': p['url']}
                break
    cover = {'kind': 'cover', 'kicker': TITLE['2030'][lang], 'win': win,
             'lead': {'zh': '升溫最快', 'en': 'Heating up fastest'}[lang],
             'big': h0['t'] if h0 else '', 'sub': u['hot'](h0['now'], h0['was']) if h0 else '', 'spark': spark, 'd1': d1, 'd1l': u['d1'],
             'quote': None, 'swipe': u['swipe']}
    cover['quotes'] = side_quotes(site, h0['t'], lang, skip={q['url']} if q else (), n=1) if h0 else []
    rise = {'kind': 'cards', 'secs': [{'h': u['heat'], 'cards': [
        card(site, x['t'], i + 1, [{'c': 'o', 'x': f"+{x['now'] - x['was']}" if x['now'] > x['was'] else '±0'}, {'c': 'n', 'x': u['now'](x['now'], x['was'])}], x['accs'])
        for i, x in enumerate(hot[:4])], 'empty': u['none']}]}
    if pts:
        third = {'kind': 'targets', 'h': u['pt'], 'rows': [
            {'t': x['t'], 'pt': x['pt'], 'acc': x['acc'], 'av': site.av(x['acc']), 'day': x['day'][5:].replace('-', '/'),
             'text': qtext(site, site.by_url[x['url']], lang, 90 if lang == 'en' else 46) if x['url'] in site.by_url else ''} for x in pts]}
    elif alt:
        third = {'kind': 'views', 'h': u['views'](alt['t']), 't': alt['t'], 'rows': [
            dict(r, av=site.av(r['acc']), badge=u['bull'] if r['s'] == 'bull' else (u['bear'] if r['s'] == 'bear' else {'zh': '中性', 'en': 'Neutral'}[lang]))
            for r in views_of(site, alt, lang)]}
    else:
        third = {'kind': 'cards', 'secs': [], 'cta': cta(lang)}
    last = {'kind': 'quote', 'h': u['ask'] + (f" · ${h0['t']}" if h0 else ''), 'quote': q, 'cta': cta(lang)}
    return [cover, rise, third, last]


# Picture 3 carries a "what the accounts say" label. The characters were dropped on 2026-10-23 (Tim: looked unprofessional).
def label_talk(slides, lang):
    slides[2]['talk'] = TALK[lang]
    return slides


# ---------- captions ----------
# Captions open with one plain sentence, the way a person would say it (Tim, 2026-10-29). tools/humanize.py
# then takes out links, emoji bullets and Cantonese, and adds the brand and disclaimer lines.
SIDE_WORD = {'zh': {'bull': '看多', 'bear': '看空', 'neutral': '中性'}, 'en': {'bull': 'Bull', 'bear': 'Bear', 'neutral': 'Neutral'}}


def duel_head(lang, t, nb, nr):
    if lang == 'zh':
        if nb and nr:
            return f'今天 ${t} 的看法最分歧：{nb} 個帳號看多，{nr} 個看空。你怎麼看？'
        return f'今天很多人在討論 ${t}，' + (f'{nb} 個帳號看多。' if nb else (f'{nr} 個帳號看空。' if nr else '大家怎麼看？'))
    if nb and nr:
        return f'${t} split the room today: {nb} accounts bullish, {nr} bearish. Where do you stand?'
    return f'Lots of talk about ${t} today' + (f', with {nb} accounts bullish.' if nb else (f', with {nr} accounts bearish.' if nr else '.'))


def focus_head(lang, h0, alt):
    if h0:
        if lang == 'zh':
            return f"開市前，${h0['t']} 的熱度升得最快：過去 24 小時有 {h0['now']} 個帳號提到，之前只有 {h0['was']} 個。"
        return f"Heading into the open, ${h0['t']} is heating up fastest: {h0['now']} accounts mentioned it in the last 24 hours, up from {h0['was']}."
    return f"開市前值得留意 ${alt['t']}，看看大家怎麼說。" if lang == 'zh' else f"One to watch before the open: ${alt['t']}. Here is what people are saying."


END = {'zh': ['👉 左右滑睇晒 5 張圖', IG_BIO['zh'], IG_FOLLOW['zh']],
       'en': ['👉 Swipe through all 5 pictures', IG_BIO['en'], IG_FOLLOW['en']]}


FB_TAP = {'zh': '👉 撳圖睇晒 4 張', 'en': '👉 Tap a picture to see all 4'}  # Facebook has no swiping


def versions(lang, head, body, tks):
    """Instagram, Facebook, Threads and X versions from a headline and body blocks (most important first)."""
    tg = tags(lang, tks)
    ig_tg = ig_tags(lang, tks)
    url = page_url(lang)
    short = SHORT[lang]
    give = f"{short['give']}{url}#donate"
    ig = sanitize_instagram('\n\n'.join([head, *body, '\n'.join(END[lang]), short['disc_long'], ig_tg]), lang)
    fb = '\n\n'.join([head, *body, f"{FB_TAP[lang]}\n{short['live']}{url}\n{give}", short['disc_long'], tg])

    def fit(blocks, limit, size, tail):
        blocks = [b for b in blocks if b]
        while True:
            txt = '\n\n'.join(blocks + [tail])
            if size(txt) <= limit or len(blocks) <= 1:
                break
            last = blocks[-1].split('\n')
            if len(last) > 1:
                blocks[-1] = '\n'.join(last[:-1])
            else:
                blocks.pop()
        while size(txt) > limit and len(blocks[0]) > 20:  # a very long headline
            blocks[0] = blocks[0][:-12].rstrip() + '…'
            txt = '\n\n'.join(blocks + [tail])
        return txt
    threads = fit_threads('\n\n'.join([b for b in [head, *body] if b] + [
        f"{short['live']}{url}\n{give}\n{short['disc']}\n{tg.split(' ')[0]}"]), lang)
    xt = [x for x in tks if re.fullmatch(r'[A-Z]{1,6}', x)]
    xtags = ' '.join([tg.split(' ')[0]] + [f'#{t}' for t in xt[:2]])
    n = 90 if lang == 'en' else 45  # X has little room: shorten each line
    xbody = ['\n'.join(clean(ln, n) for ln in body[0].split('\n'))] if body else []
    x = None
    for tail in (f"{short['live']}{url}\n{give}\n{short['disc']}\n{xtags}", f"{short['live']}{url}\n{short['disc']}\n{xtags}",
                 f"{short['live']}{url}\n{short['disc']}\n{tg.split(' ')[0]}"):
        x = fit([head, *xbody], 270, xlen, tail)
        if xlen(x) <= 270 and len(x.split('\n\n')) > 2:
            break
    return {'instagram': ig, 'threads': threads, 'x': x, 'facebook': fb}


def cap_duel(site, s, lang, day, pick):
    u = U[lang]
    t, nb, nr, rows = pick
    if not t:
        return None
    head = duel_head(lang, t, nb, nr)
    lines = []
    for r in duel_three(rows):
        p = site.by_url.get(r['url'], {})
        txt = dedupe_handle(r['acc'], site.text(p, lang, 150 if lang == 'en' else 80))
        lines.append(f"{SIDE_WORD[lang].get(r['s'], SIDE_WORD[lang]['neutral'])} @{r['acc']}：{txt}" if lang == 'zh' else
                     f"{SIDE_WORD[lang].get(r['s'], SIDE_WORD[lang]['neutral'])} @{r['acc']}: {txt}")
    return versions(lang, head, ['\n'.join(lines), u['who']], [t])


def cap_focus(site, s, lang, day, pick):
    u = U[lang]
    hot, pts, alt = pick
    if not hot and not alt:
        return None
    h0 = hot[0] if hot else None
    sep = '：' if lang == 'zh' else ': '
    head = focus_head(lang, h0, alt)
    body = []
    if hot:
        body.append('\n'.join([u['heat']] + [f"・${x['t']}{sep}{u['now'](x['now'], x['was'])}" for x in hot[:5]]))
    if pts:
        body.append('\n'.join([u['pt']] + [f"・${x['t']} ${x['pt']}（@{x['acc']}，{x['day'][5:].replace('-', '/')}）" if lang == 'zh' else
                                           f"・${x['t']} ${x['pt']} (@{x['acc']}, {x['day'][5:].replace('-', '/')})" for x in pts]))
    elif alt:
        vs = views_of(site, alt, lang)
        if vs:
            body.append('\n'.join([u['views'](alt['t'])] + [
                f"{SIDE_WORD[lang].get(r['s'], SIDE_WORD[lang]['neutral'])} @{r['acc']}{sep}{dedupe_handle(r['acc'], r['text'])}" for r in vs]))
    tks = [x['t'] for x in hot[:3]] + [x['t'] for x in pts[:2]] + ([alt['t']] if alt else [])
    return versions(lang, head, body, list(dict.fromkeys(tks)))


def slot_page(sp):
    """The three time slots at the top of /social/: 4 pictures and each platform's text."""
    out = []
    names = {'zh': '中文', 'en': 'English'}
    box = lambda title, text, n: (f'<h4>{title}</h4><textarea readonly rows="{n}">{html.escape(text)}</textarea>'
                                  '<button onclick="navigator.clipboard.writeText(this.previousElementSibling.value);this.textContent=\'已複製 ✓\'">複製</button>')
    for key, _, times in SLOTS:
        sl = sp.get('slots', {}).get(key)
        if not sl:
            out.append(f'<section class="slot"><h2>{times[0]} {TITLE[key]["zh"]}</h2><p>今日未寫好（{SLOT_HOUR[key]:02d}:05 後第一次網站更新先寫）。</p></section>')
            continue
        langs = []
        for i, lang in enumerate(LANGS):
            p = sl['posts'][lang]
            imgs = ''.join(f'<a href="{html.escape(u)}" download><img src="{html.escape(u)}" alt="{n + 1}"></a>' for n, u in enumerate(sl['images'][lang]))
            langs.append(f'<details{" open" if lang == "zh" else ""}><summary>{names[lang]}・{times[i]} 發</summary><div class="grid">{imgs}</div>'
                         f"{box('X', p['x'], 7)}{box('Threads', p['threads'], 10)}{box('Instagram', p['instagram'], 16)}"
                         + (f'<h4>Facebook 用正方形圖</h4><div class="grid">' + ''.join(f'<a href="{html.escape(u)}" download><img src="{html.escape(u)}" alt="FB {n + 1}"></a>'
                                                                              for n, u in enumerate(sl['images_fb'][lang])) + '</div>' if sl.get('images_fb') else '')
                         + f"{box('Facebook', p['facebook'], 16)}"
                         + (f'<h4>Reels 短片（IG Reels、FB Reels 用，已經有聲）</h4><video controls playsinline preload="none" src="{html.escape(sl["video"][lang])}"></video>'
                            f'<p><a href="{html.escape(sl["video"][lang])}" download>下載短片</a></p>' if (sl.get('video') or {}).get(lang) else '')
                         + (box('Facebook 電子報', p['facebook_cta'], 18) if p.get('facebook_cta') else '')
                         + (box('IG Story hashtag', p.get('story', ''), 2) if sl.get('story') else '') + '</details>')
        out.append(f'<section class="slot"><h2>{times[0]} {TITLE[key]["zh"]}</h2><p>製作時間 {sl["made_hkt"]} HKT・'
                   f'{"有 IG Story（圖喺下面每個語言嘅舊格式部分）" if sl.get("story") else "冇 IG Story"}</p>{"".join(langs)}</section>')
    css = ('<style>.slot .grid{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-top:8px}.slot .grid img{border-radius:6px}.slot video{width:240px;max-width:100%;border-radius:8px;margin-top:6px}'
           'details{margin-top:10px}summary{font-weight:700;cursor:pointer}h4{margin:12px 0 0;font-size:14px}</style>')
    return css + '<h2 style="margin-top:24px">今日三個時段（多圖帖，Grok bot 用呢度）</h2>' + ''.join(out)


SLOT_HOUR = {k: h for k, h, _ in SLOTS}


def write_page(sp, path):
    page = social_page(sp)
    block = slot_page(sp)
    if '<!--slots-->' in page:
        page = page.replace('<!--slots-->', block, 1)
    else:
        i = page.index('<section>') if '<section>' in page else page.rindex('</html>')
        page = page[:i] + block + page[i:]
    open(path, 'w', encoding='utf-8').write(page)


def _with_heat(st, site, now):
    """Copy daily/weekly windows and attach carousel.heat() `now` for the rank tie-break."""
    try:
        rows = heat(site.d, now)
    except Exception:
        rows = []
    out = dict(st)
    for key in ('daily', 'weekly'):
        window = st.get(key)
        if isinstance(window, dict):
            merged = dict(window)
            merged['heat'] = rows
            out[key] = merged
    return out


def _apply_video(job, key, day, decision):
    """Stamp a picture job with beats, or mark it skipped. Skip writes no mp4 URL."""
    show = show_id(key)
    publishable = bool(decision.get('publishable'))
    job['show'] = show
    job['mode'] = decision.get('mode') or 'skip'
    job['signal'] = {
        'publishable': publishable,
        'reason': decision.get('reason'),
        'detail': decision.get('detail') or '',
        'mode': decision.get('mode'),
        'slot': key,
        'show': show,
        'date': day,
        'lang': 'en',
    }
    if not publishable:
        job['video_skip'] = True
        job['publishable'] = False
        video_signal.write_skip(job['signal'])
        return False
    # Names are already selected. TA runs here, before beats and VO. A fetch
    # failure omits beat ②; it does not invent a fact and it does not skip the show.
    try:
        doc = video_signal.textbook_ta.publish_ta(decision)
    except Exception:
        video_signal.textbook_ta.log_ta_omit('*', 'yahoo_unavailable')
        doc = {'tickers': []}
    job['ta_facts'] = doc
    job['beats'] = video_signal.script_beats(decision, facts=doc)
    job['names'] = decision.get('names') or []
    job['publishable'] = True
    return True


def _week_tape_job(st, day):
    decision = video_signal.evaluate_slot('sat', st, date=day, lang='en')
    names = decision.get('names') or []
    lead = names[0]['t'] if names else ''
    job = {
        'slot': 'sat',
        'theme': 'week',
        'lang': 'en',
        'date': day,
        'show': 'week-tape',
        'slides': [{'kind': 'cover', 'big': lead, 'sub': ''}] if lead else [],
        'files': [],
        'skip_stills': True,
    }
    _apply_video(job, 'sat', day, decision)
    return decision, job


def _force_en_job(st, key, day):
    """EN video or skip job so CAROUSEL_FORCE still writes carousel.json. No mp4 URL."""
    decision = video_signal.evaluate_slot(key, st, date=day, lang='en')
    names = decision.get('names') or []
    lead = names[0]['t'] if names else ''
    job = {
        'slot': key,
        'theme': THEME.get(key) or ('week' if key in ('sat', 'week') else key),
        'lang': 'en',
        'date': day,
        'slides': [{'kind': 'cover', 'big': lead, 'sub': ''}] if lead else [],
        'files': [],
        'skip_stills': True,
    }
    _apply_video(job, key, day, decision)
    if _job_is_skip(job):
        job['skip_stills'] = True
        job['files'] = []
        job['slides'] = []
        job.pop('beats', None)
        job.pop('fb', None)
    return decision, job


def main():
    st = read_json(work('stats.json'))
    if not st:
        notice('carousel: no stats.json in WORK_DIR — run stats.js first', 'warning')
        return
    day, s = st['today'], st['daily']
    sp = read_json('data/social-posts.json', {})
    force = os.environ.get('CAROUSEL_FORCE') == '1'
    # Update site (no FORCE): a social-posts date mismatch or a non-trading day still
    # returns without rewriting leftover slots. FORCE is Tape Cats and must not use this.
    if not force and (sp.get('date') != day or not trading_day(day)):
        print('carousel: no posts today')
        return
    if force:
        # Show date is the America/New_York calendar day of the run, not cutoff_hkt / stats.today.
        day = now_et().date().isoformat()
    now = now_hk()
    slots = sp.get('slots') or {}
    only = [x for x in os.environ.get('CAROUSEL_ONLY_SLOTS', '').split(',') if x]
    if only:
        # Keep sibling slots (e.g. keep 1230 Tape Take when forcing 1630 Crowd Heat).
        slots = {k: v for k, v in slots.items() if k not in only}
    elif force or any(v.get('day') != day for v in slots.values()):
        slots = {}
    todo = [k for k, h, _ in SLOTS if (now.hour >= h or force) and (k not in slots or force or video_missing(slots[k], k, now))]
    # Tape Cats Shorts: only build the requested video slots (do not remake 1230 when rendering 1630).
    if only:
        todo = [k for k in todo if k in only]
    # Saturday Week Tape is a motion job, not one of the three picture slots.
    if 'sat' in VIDEO_SLOTS and (not only or 'sat' in only) and 'sat' not in todo:
        todo.append('sat')
    if force:
        for key in _requested_slots(only):
            if key not in todo:
                todo.append(key)
    if not todo:
        return
    # Slim homepages keep accounts and older posts in external files. full_data
    # puts them back so quotes and avatars match the daily tab.
    try:
        from slim_pages import full_data
        site = Site(full_data(open(HTML, encoding='utf-8').read()))
    except Exception:
        site = Site(load(HTML))
    from share import window
    win = window(s)
    jobs, written = [], []
    signal_stats = _with_heat(st, site, now)
    used = [s['top'][0]['t']] if s['top'] else []  # each slot leads with a different stock when it can
    used += [v['ticker'] for v in slots.values() if v.get('ticker')]
    for key in todo:
        if key == 'sat':
            decision, job = _week_tape_job(signal_stats, day)
            jobs.append(job)
            if decision.get('publishable'):
                names = decision.get('names') or []
                lead = names[0]['t'] if names else None
                slots['sat'] = {
                    'day': day, 'theme': 'week', 'ticker': lead,
                    'title': {'zh': '本週最多人討論', 'en': 'Week Tape'},
                    'made_hkt': now.strftime('%Y-%m-%d %H:%M'),
                    'post_at': {'en': '12:00'},
                    'story': False, 'platforms': ['x'], 'show': 'week-tape',
                    'mode': decision.get('mode'), 'images': {},
                    'video': {'en': f"{SITE}og/c/{video_stem(day, 'sat', 'en')}.mp4"},
                    'video_cover': {'en': f"{SITE}og/c/{video_stem(day, 'sat', 'en')}-cover.jpg"},
                }
            written.append('sat')
            continue
        if key == '1230':
            pick = None
        elif key == '1630':
            pick = duel_pick(site, s, day, used)
            used.append(pick[0])
        else:
            pick = focus_pick(site, s, now, used)
        made = {}
        for lang in LANGS:
            if key == '1230':
                slides = snap(site, s, lang, day, win)
                posts = dict(sp['posts'][lang])
                posts.pop('reddit', None)
                for k, see in (('instagram', END[lang][0]), ('facebook', FB_TAP[lang])):  # single-picture text, plus "swipe"/"tap" under the headline
                    posts[k] = posts[k].replace('\n\n', f'\n\n{see}\n\n', 1)
                if isinstance(posts.get('instagram'), str):
                    posts['instagram'] = sanitize_instagram(posts['instagram'], lang)
                for k, v in posts.items():
                    if isinstance(v, str):
                        posts[k] = re.sub(r'utm_campaign=(meta_one_nov28_)?daily\b', lambda m: f'utm_campaign={m.group(1) or ""}carousel-{key}', v)
            elif key == '1630':
                slides = duel(site, s, lang, day, win, pick)
                posts = cap_duel(site, s, lang, day, pick)
            else:
                slides = focus(site, s, lang, day, win, pick)
                posts = cap_focus(site, s, lang, day, pick)
            if not posts:
                break
            slides = add_quotes(site, slides, lang)
            slides = label_talk(slides, lang)
            files = [f'og/c/{day}-{key}-{lang}-{n + 1}.jpg' for n in range(4)]
            fb = [f'og/c/{day}-{key}-{lang}-{n + 1}-fb.jpg' for n in range(4)]
            jobs.append({'slot': key, 'theme': THEME[key], 'lang': lang, 'date': day, 'slides': slides, 'files': files, 'fb': fb})
            made[lang] = {
                'images': [f'{SITE}{f}' for f in files] + [ig_cta_url(lang)],
                'images_fb': [f'{SITE}{f}' for f in fb],
                'posts': posts,
            }
        if len(made) != len(LANGS):
            notice(f'{key} 時段冇足夠數據，今次唔寫', 'warning')
            continue
        times = dict(zip(LANGS, next(t for k, _, t in SLOTS if k == key)))
        lead = {'1230': s['top'][0]['t'] if s['top'] else None, '1630': pick[0] if key == '1630' else None,
                '2030': (pick[0][0]['t'] if pick[0] else (pick[2] or {}).get('t')) if key == '2030' else None}[key]
        slots[key] = {'day': day, 'theme': THEME[key], 'ticker': lead, 'title': TITLE[key], 'made_hkt': now.strftime('%Y-%m-%d %H:%M'),
                      'post_at': times, 'story': key == '1230',
                      'platforms': ['x', 'threads', 'instagram', 'instagram_story', 'facebook'] if key == '1230' else ['x', 'threads', 'instagram', 'facebook'],
                      'images': {l: made[l]['images'] for l in LANGS}, 'images_fb': {l: made[l]['images_fb'] for l in LANGS}, 'posts': {l: made[l]['posts'] for l in LANGS}}
        if key == '1230':
            slots[key]['stories'] = sp.get('stories', {})
        if key in VIDEO_SLOTS:  # tools/carousel_video_post.py drops a language whose file was not made
            decision = video_signal.evaluate_slot(key, signal_stats, date=day, lang='en')
            en_job = next((j for j in reversed(jobs) if j.get('slot') == key and j.get('lang') == 'en'), None)
            publishable = bool(en_job and _apply_video(en_job, key, day, decision))
            slots[key]['show'] = show_id(key)
            slots[key]['mode'] = decision.get('mode') or 'skip'
            if publishable:
                vlangs = [l for l in LANGS if l in VIDEO_LANGS]
                slots[key]['video'] = {l: f"{SITE}og/c/{video_stem(day, key, l)}.mp4" for l in vlangs}
                slots[key]['video_cover'] = {l: f"{SITE}og/c/{video_stem(day, key, l)}-cover.jpg" for l in vlangs}
            else:
                slots[key].pop('video', None)
                slots[key].pop('video_cover', None)
        written.append(key)
    if force:
        for key in _requested_slots(only):
            ens = [j for j in jobs if j.get('slot') == key and j.get('lang') == 'en']
            if not ens:
                _, job = _force_en_job(signal_stats, key, day)
                jobs.append(job)
                ens = [job]
            else:
                for j in ens:
                    if 'signal' not in j:
                        decision = video_signal.evaluate_slot(key, signal_stats, date=day, lang='en')
                        _apply_video(j, key, day, decision)
            if any(_job_is_skip(j) for j in ens):
                keep = ens[-1]
                keep['skip_stills'] = True
                keep['files'] = []
                keep['slides'] = []
                keep.pop('beats', None)
                keep.pop('fb', None)
                jobs = [j for j in jobs if j.get('slot') != key or j is keep]
    if not jobs:
        return
    live = any(isinstance(j, dict) and j.get('publishable') is True and not j.get('video_skip') for j in jobs)
    # A FORCE skip, or a show date that is not the social-posts date, must not clobber Update site slots.
    write_social = (not force) or (sp.get('date') == day and live)
    if force:
        # Tape Cats only needs this file. Write it before social side effects so a skip still exits 0.
        write_json(work('carousel.json'), {'date': day, 'jobs': jobs})
        if not write_social:
            return
    try:
        sp['slots'] = {k: slots[k] for k, _, _ in SLOTS if k in slots}
        if 'sat' in slots:
            sp['slots']['sat'] = slots['sat']
        sp.pop('pose_log', None)
        for key, sl in (sp.get('slots') or {}).items():
            if isinstance(sl, dict):
                sl.pop('poses', None)
            if sl.get('posts'):
                tag_posts(sl['posts'], f'carousel-{key}')
                fit_threads_posts(sl['posts'])
        # 19:05 writes the 2030 slot before the 21:00 trilingual post, so premarket is rebuilt with that day's card.
        attach_new_posts(sp, rebuild_premarket='2030' in written)
        # Update site writes carousel.json only after the social text is ready, and only when that step succeeds.
        if not force:
            write_json(work('carousel.json'), {'date': day, 'jobs': jobs})
        # The new text goes into place only after tools/carousel.js has drawn the pictures (see update-site.yml).
        write_json(work('social-posts.json'), sp, indent=1)
        normalize_file(work('social-posts.json'))
        from ig_boost import apply_social_file
        apply_social_file(work('social-posts.json'))
        sp = read_json(work('social-posts.json'))
        write_page(sp, work('social.html'))
        notice(f"社交多圖帖已寫好：{', '.join(todo)}（{SITE}social/）")
    except Exception:
        if not force:
            raise
        notice('carousel: social-posts left unchanged', 'warning')


if __name__ == '__main__':
    main()
