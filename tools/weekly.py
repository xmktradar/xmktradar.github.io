# TODO: restore 14-day free-trial copy once Stripe trial is confirmed enabled on the payment link.
"""Write the weekly sales page in Chinese and English.

Writes zh/weekly/index.html and en/weekly/index.html. /weekly/ redirects to
the Chinese page and keeps the query and hash. The subscription is the Monday
brief plus the names to watch. It is not a second product.

The subscribe button links to the Stripe Payment Link for USD 5/month
(same tab). The tracked-account count is len(tracked.accounts) from the
Chinese master dash-data in index.html.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import pay_moments

SITE = 'https://thecrowdtape.com/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYMENT_LINK = 'https://buy.stripe.com/cNiaEXfyE8961qM83H2cg02'
PAID_API = 'https://crowdtape-newsletter.vercel.app/api/paid'
HOLDINGS_API = 'https://crowdtape-newsletter.vercel.app/api/holdings'
REDIRECT = '<script>(function(){location.replace("/zh/weekly/"+location.search+location.hash)})();</script>'
DASH = re.compile(r'<script type="application/json" id="dash-data">(.*?)</script>', re.S)
# Placeholder copy and lookalikes that must not return. A billing-portal id can
# resemble a Payment Link id; only PAYMENT_LINK is allowed.
FORBIDDEN = (
    'Checkout 尚未接通',
    '唔會收費',
    '#checkout-placeholder',
    'cta-wait',
    'wait-note',
    'aria-disabled',
    'donate.stripe.com',
    'tip-usd-5',
    'billing.stripe.com',
    'invoice.stripe.com',
    'paypal.com',
    'application/ld+json',
    'price_',
)


def dash():
    master = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = DASH.search(master)
    if not m:
        raise SystemExit('index.html has no dash-data block')
    return json.loads(m.group(1).replace('<\\/', '</'))


def account_count():
    """Official roster size: len(tracked.accounts) in index.html dash-data.

    index.html is the Chinese master. zh/index.html can lag it, so do not read that copy.
    """
    data = dash()
    accounts = (data.get('tracked') or {}).get('accounts')
    if not isinstance(accounts, list) or not accounts:
        raise SystemExit('dash-data has no tracked.accounts')
    return len(accounts)


def pct(value):
    if value is None:
        return '—'
    return f'{"+" if value > 0 else ""}{value * 100:.1f}%'


def sample_html(t):
    """Eight redacted slots. No tickers and no numbers from the public scorecard."""
    parts = [
        f'<h2>{t["sample_h"]}</h2>',
        f'<p>{t["sample_p"]}</p>',
    ]
    for n in range(1, 9):
        parts.append(
            f'<div class="wk-row"><span class="wk-t">{n}. $____</span>'
            f'<span class="wk-side">{t["sample_side"]}</span>'
            f'<span class="wk-meta">{t["sample_meta"]}</span></div>'
        )
    return ''.join(parts)


def vs_html(t, label, value):
    if not isinstance(value, (int, float)):
        return f'{label} {t["unchecked"]}'
    word = t['beat'] if value > 0 else t['miss'] if value < 0 else t['flat']
    klass = 'wk-up' if value > 0 else 'wk-dn' if value < 0 else ''
    return f'<span class="{klass}">{label} {pct(value)} {word}</span>'


def by_move(row):
    """Highest price gain first, biggest drop last. Missing prices go last."""
    ret = row.get('ret')
    if not isinstance(ret, (int, float)):
        return (1, 0, str(row.get('ticker') or ''))
    return (0, -ret, str(row.get('ticker') or ''))


def public_settled():
    """Latest public settled week, plus this-week context for the scorecard."""
    data = dash()
    hist = data.get('cons_hist') or {}
    out = {
        'hist': hist,
        'today': None,
        'pub_start': None,
        'pub_end': None,
        'pub_rows': [],
        'avg': None,
        'spy_avg': None,
        'hit': '—',
        'current': [],
        'start': None,
        'end': None,
        'bulls': 0,
        'bears': 0,
    }
    if not hist:
        return out
    today = max(hist)
    out['today'] = today
    eps = pay_moments.episodes(hist)
    start = pay_moments.monday(today)
    end = pay_moments.plus_days(start, 6)
    current = pay_moments.week_rows(eps, start, end)
    out['start'] = start
    out['end'] = end
    out['current'] = current
    out['bulls'] = sum(1 for row in current if row['side'] == 'bull')
    out['bears'] = sum(1 for row in current if row['side'] == 'bear')
    ft_path = os.path.join(ROOT, 'data', 'followthrough.json')
    ft = {}
    if os.path.isfile(ft_path):
        ft = json.load(open(ft_path, encoding='utf-8'))
    pub_start, pub_rows = pay_moments.public_score(ft, today)
    if pub_start and pub_rows:
        pub_end = pay_moments.plus_days(pub_start, 6)
        xs = [row['xs'] for row in pub_rows if isinstance(row.get('xs'), (int, float))]
        spy_xs = [row['xs_spy'] for row in pub_rows if isinstance(row.get('xs_spy'), (int, float))]
        directional = [
            row for row in pub_rows
            if row.get('side') in ('bull', 'bear')
            and isinstance(row.get('xs'), (int, float))
            and isinstance(row.get('xs_spy'), (int, float))
        ]
        hits = [row for row in directional if row['xs'] > 0 and row['xs_spy'] > 0]
        out['pub_start'] = pub_start
        out['pub_end'] = pub_end
        settled_account_counts(pub_rows)
        out['pub_rows'] = pub_rows
        out['avg'] = sum(xs) / len(xs) if xs else None
        out['spy_avg'] = sum(spy_xs) / len(spy_xs) if spy_xs else None
        out['hit'] = f'{round(100 * len(hits) / len(directional))}%' if directional else '—'
    return out


def span_for(t, start, end):
    if t['lang'] == 'zh':
        return pay_moments.zh_span(start, end)
    return f'{start.month}/{start.day}–{end.month}/{end.day}'



STANCE_SIDE = {'睇好': 'bull', '看好': 'bull', '睇淡': 'bear', '看淡': 'bear'}


def settled_account_counts(pub_rows):
    """Distinct accounts on each settled row's side in its signal window.

    Counts come from the posts chunks (latest stance per account/ticker),
    so "most bullish / most bearish" is by people, not price move.
    Missing chunks leave n_acc at 0 and selection falls back to price move.
    """
    for row in pub_rows:
        row['n_acc'] = 0
    try:
        hist = json.load(open(os.path.join(ROOT, 'data', 'consensus-history.json'), encoding='utf-8')).get('days') or {}
        ext = (dash().get('_ext') or {}).get('posts') or []
    except Exception:
        return
    windows = {}
    wanted = set()
    for row in pub_rows:
        signal = str(row.get('signal') or '')[:10]
        win = (hist.get(signal) or {}).get('window') or [signal, signal]
        windows[(signal, str(row.get('ticker') or ''))] = (str(win[0])[:16], str(win[-1])[:16])
        wanted.add(str(row.get('ticker') or ''))
    if not windows:
        return
    lo = min(w[0] for w in windows.values())
    hi = max(w[1] for w in windows.values())
    latest = {}
    for rel in ext:
        path = os.path.join(ROOT, str(rel).lstrip('/'))
        if not os.path.isfile(path):
            continue
        try:
            posts = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        for post in posts if isinstance(posts, list) else []:
            when = str(post.get('time_hkt') or '')[:16]
            if not (lo <= when <= hi) or post.get('promo'):
                continue
            acc = post.get('reposted_by') or post.get('handle')
            if not acc:
                continue
            by_ticker = post.get('stance_by_ticker') if isinstance(post.get('stance_by_ticker'), dict) else {}
            tickers = {str(t).replace('$', '').upper() for t in (post.get('tickers') or [])}
            tickers |= {str(t).replace('$', '').upper() for t in by_ticker}
            for ticker in tickers & wanted:
                raw = None
                for key, value in by_ticker.items():
                    if str(key).replace('$', '').upper() == ticker:
                        raw = value
                        break
                side = STANCE_SIDE.get(raw) or (STANCE_SIDE.get(post.get('stance')) if not by_ticker else None)
                if side not in ('bull', 'bear'):
                    continue
                for (signal, want_ticker), (win_lo, win_hi) in windows.items():
                    if want_ticker != ticker or not (win_lo <= when <= win_hi):
                        continue
                    key = (signal, ticker, acc)
                    if key not in latest or when >= latest[key][0]:
                        latest[key] = (when, side)
    for row in pub_rows:
        signal = str(row.get('signal') or '')[:10]
        ticker = str(row.get('ticker') or '')
        row['n_acc'] = sum(
            1 for (sig, tick, _acc), (_when, side) in latest.items()
            if sig == signal and tick == ticker and side == row.get('side')
        )


def top_settled_rows(pub_rows):
    """Free preview: most accounts bullish + most accounts bearish (max 2)."""
    shown = []
    for side in ('bull', 'bear'):
        candidates = [row for row in pub_rows if row.get('side') == side]
        if not candidates:
            continue
        def rank(row, side=side):
            ret = row.get('ret') if isinstance(row.get('ret'), (int, float)) else 0
            return (row.get('n_acc') or 0, ret if side == 'bull' else -ret, str(row.get('ticker') or ''))
        shown.append(max(candidates, key=rank))
    return shown


PAID_JS_KEYS = ('lang', 'bull', 'bear', 'split', 'paid_loading', 'paid_denied', 'paid_error')


PAID_JS = '(function(){\nvar S=__STRINGS__,API="__API__",HAPI="__HAPI__";\nvar box=document.currentScript.previousElementSibling;if(!box)return;\nvar form=box.querySelector(".ct-paid-form"),msg=box.querySelector(".ct-paid-msg"),out=box.querySelector(".ct-paid-out");\nfunction esc(x){return String(x==null?"":x).split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;").split(String.fromCharCode(34)).join("&quot;")}\nfunction render(d){var html="";\n(d.blocks||[]).forEach(function(b){\nif(b.kind==="subject")html+=\'<h3 style="margin:18px 0 6px;font-size:17px">\'+esc(b.text)+"</h3>";\nelse if(b.kind==="h")html+=\'<h3 style="margin:18px 0 6px;font-size:16px">\'+esc(b.text)+"</h3>";\nelse if(b.kind==="p"){html+=\'<p style="margin:6px 0;font-size:14px;line-height:1.55">\'+esc(b.text);\n(b.links||[]).forEach(function(l){if(/^https:\\/\\//.test(l.href||""))html+=\' <a href="\'+esc(l.href)+\'" target="_blank" rel="noopener noreferrer">\'+esc(l.label)+"</a>"});\nhtml+="</p>";}\nelse if(b.kind==="row"){var cls=b.side==="bull"?"wk-side wk-up":b.side==="bear"?"wk-side wk-dn":"wk-side";var lab=b.side==="bull"?S.bull:b.side==="bear"?S.bear:S.split;\nhtml+=\'<div class="wk-row"><span class="wk-t">\'+esc(b.ticker)+\'</span><span class="\'+cls+\'">\'+lab+\'</span><span class="wk-meta">\'+esc(b.meta)+"</span></div>";}\nelse if(b.kind==="table"){html+=\'<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px"><thead><tr>\'+(b.head||[]).map(function(x){return \'<th style="text-align:left;padding:2px 10px 2px 0">\'+esc(x)+"</th>"}).join("")+"</tr></thead><tbody>"+\n(b.rows||[]).map(function(r){return "<tr>"+r.map(function(x){return \'<td style="padding:2px 10px 2px 0">\'+esc(x)+"</td>"}).join("")+"</tr>"}).join("")+"</tbody></table></div>";}\n});\nout.innerHTML=html;out.hidden=false;\nvar sec=box.closest("section");if(sec){var free=sec.querySelector(".wk-free-rows");if(free)free.hidden=true;var pw=sec.querySelector(".wk-paywall");if(pw)pw.hidden=true;}}\nfunction unlock(email,holdings,quiet){msg.hidden=false;msg.textContent=S.paid_loading;\nfetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:email,lang:S.lang,holdings:holdings||""})})\n.then(function(r){return r.json().then(function(j){return{status:r.status,j:j}})})\n.then(function(x){if(x.status===200&&x.j.ok){msg.hidden=true;try{localStorage.setItem("ct-paid-email",email);if(holdings)localStorage.setItem("ct-paid-holdings",holdings)}catch(e){}\nif(holdings)fetch(HAPI,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:email,holdings:holdings})}).catch(function(){});\nrender(x.j);}\nelse if(x.status===403){msg.textContent=S.paid_denied;if(quiet){try{localStorage.removeItem("ct-paid-email")}catch(e){}}}\nelse msg.textContent=S.paid_error;})\n.catch(function(){msg.textContent=S.paid_error;});}\nform.addEventListener("submit",function(e){e.preventDefault();var d=Object.fromEntries(new FormData(form));if(d.website)return;unlock(String(d.email||"").trim(),String(d.holdings||"").trim(),false)});\ntry{var em=localStorage.getItem("ct-paid-email"),ho=localStorage.getItem("ct-paid-holdings")||"";\nif(em){form.email.value=em;if(ho)form.holdings.value=ho;unlock(em,ho,true);}}catch(e){}\n})();\n'


def paid_unlock_html(t):
    """Paid-content unlock: email verified server-side against the paid
    Resend segment (Stripe webhook maintains it). No paid rows are embedded
    in this static page; /api/paid returns them only for a paid email."""
    strings = json.dumps({k: t[k] for k in PAID_JS_KEYS}, ensure_ascii=False)
    script = PAID_JS.replace('__STRINGS__', strings).replace('__API__', PAID_API).replace('__HAPI__', HOLDINGS_API)
    return (
        '<div class="ct-paid" style="margin:14px 0 0;padding:14px 16px;border:1px solid var(--line,#ddd);border-radius:16px">'
        f'<p style="margin:0 0 6px;font-weight:700">{t["paid_h"]}</p>'
        f'<p style="margin:0 0 10px;font-size:14px">{t["paid_intro"]}</p>'
        '<form class="ct-paid-form">'
        f'<label style="display:block;margin:0 0 8px;font-size:14px">{t["email_label"]}<br>'
        '<input type="email" name="email" required autocomplete="email" placeholder="you@example.com" '
        'style="width:100%;max-width:420px;box-sizing:border-box;margin-top:4px;padding:10px 12px;border-radius:12px;border:1px solid var(--line,#ddd);font:inherit"></label>'
        f'<label style="display:block;margin:0 0 10px;font-size:14px">{t["paid_hold_label"]}<br>'
        f'<input type="text" name="holdings" maxlength="80" placeholder="' + t['paid_hold_ph'] + '" autocomplete="off" '
        'style="width:100%;max-width:420px;box-sizing:border-box;margin-top:4px;padding:10px 12px;border-radius:12px;border:1px solid var(--line,#ddd);font:inherit"></label>'
        '<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">'
        f'<button type="submit" style="min-height:44px;padding:10px 20px;border:0;border-radius:999px;background:var(--accent,#0a7a3e);color:#fff;font:inherit;font-weight:700;cursor:pointer">{t["paid_btn"]}</button>'
        f' <a href="{PAYMENT_LINK}">{t["settled_paywall_cta"]}</a>'
        '<p class="ct-paid-msg" role="status" hidden style="margin:10px 0 0;font-size:14px"></p>'
        '</form><div class="ct-paid-out" hidden></div></div>'
        '<script>' + script + '</script>'
    )


def ticker_rows_html(t, pub_rows, paywall_href=None):
    parts = ['<div class="wk-free-rows">']
    ordered = top_settled_rows(pub_rows)
    for row in ordered:
        ticker = str(row.get('ticker') or '')
        if row.get('side') == 'bull':
            side = f'<span class="wk-side wk-up">{t["bull"]}</span>'
        elif row.get('side') == 'bear':
            side = f'<span class="wk-side wk-dn">{t["bear"]}</span>'
        else:
            side = f'<span class="wk-side">{t["split"]}</span>'
        bits = []
        if row.get('n_acc'):
            bits.append(t['acc_bull' if row.get('side') == 'bull' else 'acc_bear'].format(n=row['n_acc']))
        bits.append(f'{t["price"]} {pct(row.get("ret"))}')
        xs_v = row.get('xs')
        spy_v = row.get('xs_spy')
        if ticker != 'QQQ':
            bits.append(vs_html(t, t['vs_qqq'], xs_v))
        if ticker != 'SPY':
            bits.append(vs_html(t, t['vs_spy'], spy_v))
        parts.append(
            f'<div class="wk-row"><span class="wk-t">{ticker}</span>{side}'
            f'<span class="wk-meta">{" · ".join(bits)}</span></div>'
        )
    hidden = len(pub_rows) - len(ordered)
    parts.append('</div>')
    if hidden > 0:
        href = paywall_href or PAYMENT_LINK
        parts.append(
            f'<p class="wk-paywall">{t["settled_paywall"].format(n=hidden)} '
            f'<a href="{href}">{t["settled_paywall_cta"]}</a></p>'
        )
    parts.append(paid_unlock_html(t))
    return ''.join(parts), ordered


def footnote_html(t):
    note = t['summary_note']
    href = '/zh/weekly/' if t['lang'] == 'zh' else '/en/weekly/'
    if t['lang'] == 'zh':
        note = note.replace('每週頁', f'<a href="{href}">每週頁</a>', 1)
    else:
        note = note.replace('weekly page', f'<a href="{href}">weekly page</a>', 1)
    return f'<p class="wk-sum-note">{note}</p>'


def summary_table_html(t, settled, *, homepage=False):
    parts = ['<section class="wk-summary" id="settled-summary">', f'<h2>{t["summary_h"]}</h2>']
    if settled['pub_start'] and settled['pub_rows']:
        span = span_for(t, settled['pub_start'], settled['pub_end'])
        n = len(settled['pub_rows'])
        parts.append('<div class="wk-sum-wrap"><table class="wk-sum"><thead><tr>')
        for col in ('summary_col_period', 'summary_col_n', 'summary_col_qqq', 'summary_col_spy', 'summary_col_both'):
            parts.append(f'<th>{t[col]}</th>')
        parts.append('</tr></thead><tbody><tr>')
        parts.append(f'<td>{span}</td>')
        parts.append(f'<td>{t["summary_n"].format(n=n)}</td>')
        parts.append(f'<td>{t["summary_avg"].format(v=pct(settled["avg"]))}</td>')
        parts.append(f'<td>{t["summary_avg"].format(v=pct(settled["spy_avg"]))}</td>')
        parts.append(f'<td>{settled["hit"]}</td>')
        parts.append('</tr></tbody></table></div>')
        parts.append(footnote_html(t))
        if homepage:
            rows, _ = ticker_rows_html(t, settled['pub_rows'], paywall_href=PAYMENT_LINK)
            parts.append(rows)
            parts.append('<p>付費週報每月 USD 5：<a href="/zh/weekly/#track-archive">公開成績紀錄</a> · <a href="/zh/weekly/#settled-sample">試閱一期完整範例</a> · <a href="/zh/weekly/#holdings-preview">持倉對照</a> · <a href="/zh/weekly/#faq-h">取消方法</a></p>' if t['lang']=='zh' else '<p>Paid weekly, USD 5/month: <a href="/en/weekly/#track-archive">public track record</a> · <a href="/en/weekly/#settled-sample">read a full sample issue</a> · <a href="/en/weekly/#holdings-preview">holdings comparison</a> · <a href="/en/weekly/#faq-h">how to cancel</a></p>')
    else:
        parts.append(f'<p>{t["no_settled"]}</p>')
    parts.append('</section>')
    return ''.join(parts)


def settled_sample_html(t):
    """Fixed settled sample restored from public Weekly digest #4 and #3.

    Not the original email, not live current-week names, and not a holdings form.
    """
    if t['lang'] == 'zh':
        body = (
            '<h2>週報・潛力觀察（已結算樣本）</h2>'
            '<p class="wk-sample-label">此為已結算樣本，不是當時電郵原文，不是投資建議。電郵不叫人買，也不叫人賣。</p>'
            '<p>期間：2026年11月9日至15日</p>'
            '<p>本週一句話：239 個帳號、1,743 則帖文，看好 701、看淡 330。</p>'
            '<p>方向最齊：$AMD（共同看好，14 好 0 淡，63 次提及）</p>'
            '<p>意見最分裂：$NVDA（16 好 36 淡，703 次提及）</p>'
            '<p>跟上期（11月2日至8日）：帳號由 84 增至 239，帖文由 557 增至 1,743；共同看好由 $SPCX 改為 $AMD，共同看淡由 $ASTS 改為 $MSTR。兩期覆蓋帳號數不同，規模不要直接當同一口徑。</p>'
            '<p>整體好淡方向唔用嚟報勝率；準唔準睇下面逐隻結算，同 QQQ／SPY 逐隻對照。</p>'
            '<p>潛力觀察（當時新列入，現已滿十個交易日）：用來對照持倉，不是買入名單。納入條件是上一次共同看好其後十個交易日同時跑贏 QQQ 和 SPY，不是業績承諾。</p>'
            '<ol>'
            '<li>$AMZN 共同看好 股價 -4.3% · 相對 QQQ -0.2% 跑輸 · 相對 SPY -0.3% 跑輸</li>'
            '<li>$ARM 共同看好 股價 -5.2% · 相對 QQQ -1.0% 跑輸 · 相對 SPY -1.1% 跑輸</li>'
            '<li>$LITE 共同看好 股價 -8.7% · 相對 QQQ -4.5% 跑輸 · 相對 SPY -4.6% 跑輸</li>'
            '<li>$AMD 共同看好 股價 -10.8% · 相對 QQQ -6.7% 跑輸 · 相對 SPY -6.8% 跑輸</li>'
            '<li>$SHOP 共同看好 股價 -11.7% · 相對 QQQ -7.5% 跑輸 · 相對 SPY -7.6% 跑輸</li>'
            '</ol>'
            '<p>共 5 次列入。相對 QQQ 平均 -4.0%，相對 SPY 平均 -4.1%。當中 0% 同時跑贏兩個指數。</p>'
            '<h3>範例：一隻點入選、點結算 — $AMD</h3>'
            '<p>入選原因：嗰期 $AMD 係方向最齊嘅共同看好，14 個帳號看好、0 個看淡，63 次提及；同時符合付費篩選規則——上一次共同看好其後十個交易日同時跑贏 QQQ 同 SPY（data/followthrough.json 記錄嗰次相對 QQQ +13.2%、相對 SPY +13.2%）。</p>'
            '<p>風險提示：週報冇目標價、冇止蝕位，唔係叫你買。篩選只係揀「上次跑贏過」嘅名，唔保證今次再跑贏；入選之後十個交易日就係結算點。</p>'
            '<p>結算結果：入選後十個交易日，$AMD 股價 -10.8%，相對 QQQ -6.7% 跑輸，相對 SPY -6.8% 跑輸。呢個範例特登揀輸嘅一次，等你俾錢之前睇清楚篩選唔係保證。</p>'
        )
    else:
        body = (
            '<h2>Weekly brief and names to watch (settled sample)</h2>'
            '<p class="wk-sample-label">This is a settled sample, not the original email, and not investment advice. The email does not say buy or sell.</p>'
            '<p>Period: 9–15 Nov 2026</p>'
            '<p>The week in one line: 239 accounts, 1,743 posts, 701 bullish vs 330 bearish.</p>'
            '<p>Most agreed: $AMD (jointly bullish, 14 bull / 0 bear, 63 mentions)</p>'
            '<p>Most divided: $NVDA (16 bull / 36 bear, 703 mentions)</p>'
            '<p>Change from last issue (2–8 Nov): Accounts 84 to 239, posts 557 to 1,743; lead jointly bullish name moved from $SPCX to $AMD, jointly bearish from $ASTS to $MSTR. Coverage is not the same size, so do not read the two issues as one consistent sample.</p>'
            "<p>The overall crowd direction is not used as a win rate; judge it from the settled name-by-name results below, each compared with QQQ/SPY.</p>"
            '<p>Names to watch (newly listed then; ten session closes now in): For comparing with what you hold, not a buy list. Inclusion required that the previous joint bullish call beat both QQQ and SPY over the following ten sessions. That is a filter, not a performance promise.</p>'
            '<ol>'
            '<li>$AMZN jointly bullish Price -4.3% · vs QQQ -0.2% behind · vs SPY -0.3% behind</li>'
            '<li>$ARM jointly bullish Price -5.2% · vs QQQ -1.0% behind · vs SPY -1.1% behind</li>'
            '<li>$LITE jointly bullish Price -8.7% · vs QQQ -4.5% behind · vs SPY -4.6% behind</li>'
            '<li>$AMD jointly bullish Price -10.8% · vs QQQ -6.7% behind · vs SPY -6.8% behind</li>'
            '<li>$SHOP jointly bullish Price -11.7% · vs QQQ -7.5% behind · vs SPY -7.6% behind</li>'
            '</ol>'
            '<p>5 listings. Average versus QQQ -4.0%, average versus SPY -4.1%. 0% beat both indexes.</p>'
            '<h3>Sample: how one name got in, and how it settled — $AMD</h3>'
            '<p>Why it was picked: that issue $AMD was the most agreed jointly bullish name, 14 accounts bullish and 0 bearish across 63 mentions. It also passed the paid filter — the previous joint bullish call beat both QQQ and SPY over the following ten sessions (data/followthrough.json records +13.2% versus QQQ and +13.2% versus SPY for that earlier call).</p>'
            '<p>Risk note: the brief sets no price target and no stop-loss, and does not say buy. The filter only selects names that beat the indexes last time; it does not promise they will again. Settlement is simply where the price stands ten sessions after listing.</p>'
            '<p>Settlement: ten sessions after listing, $AMD was -10.8% in price, -6.7% versus QQQ and -6.8% versus SPY, behind both. This sample deliberately shows a losing case, so you can see before paying that the filter is not a guarantee.</p>'
        )
    return '<section class="wk" id="settled-sample">' + body + '</section>'


def _load_json(rel):
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        return {}
    try:
        return json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def holdings_preview_html(t):
    """Example holdings note (NVDA/AAPL) built from the repo data files.

    Direction comes from the latest day in data/consensus-history.json and the
    last settled joint-bullish result from data/followthrough.json. These are
    example holdings only; nothing here says they are in the paid list.
    """
    hist = (_load_json(os.path.join('data', 'consensus-history.json')).get('days') or {})
    ft = _load_json(os.path.join('data', 'followthrough.json'))
    rows = ft.get('rows') or []
    latest = max(hist) if hist else None
    snap = hist.get(latest) or {} if latest else {}
    parts = [
        '<section class="wk-get" id="holdings-preview">',
        f'<h2>{t["preview_h"]} <span class="wk-ex-label">{t["preview_label"]}</span></h2>',
        f'<p>{t["preview_p"].format(date=latest or t["unchecked"])}</p>',
    ]
    for ticker in ('NVDA', 'AAPL'):
        if ticker in (snap.get('bull') or []):
            direction = t['bull']
        elif ticker in (snap.get('bear') or []):
            direction = t['bear']
        elif ticker in (snap.get('split') or []):
            direction = t['split']
        else:
            direction = t['preview_none']
        settled = [row for row in rows
                   if row.get('ticker') == ticker and row.get('side') == 'bull'
                   and isinstance(row.get('xs'), (int, float))]
        if settled:
            last = max(settled, key=lambda row: str(row.get('signal') or ''))
            prior = t['preview_prior'].format(
                date=str(last.get('signal') or '')[:10],
                qqq=pct(last.get('xs')), spy=pct(last.get('xs_spy')))
        else:
            prior = t['preview_no_prior']
        parts.append(
            f'<div class="wk-row"><span class="wk-t">${ticker}</span>'
            f'<span class="wk-side">{direction}</span>'
            f'<span class="wk-meta">{prior}</span></div>'
        )
    parts.append(f'<p>{t["preview_note"]}</p>')
    parts.append('</section>')
    return ''.join(parts)


def archive_html(t):
    """Per-week settled record for the paid filter, rebuilt from repo data.

    Same selection rule as the Monday email (pay_moments.email_rows): newly
    listed jointly bullish names, at most eight, whose previous joint bullish
    call beat both QQQ and SPY over ten sessions. Only weeks where every
    selected name has a settled row in data/followthrough.json are shown, and
    only aggregates — no tickers — so unsettled or current names never leak.
    This is a reconstruction from the current data files, not the original
    emails.
    """
    hist = (_load_json(os.path.join('data', 'consensus-history.json')).get('days') or {})
    ft = _load_json(os.path.join('data', 'followthrough.json'))
    settled = {}
    for row in ft.get('rows') or []:
        settled[(row.get('ticker'), row.get('side'), str(row.get('signal') or '')[:10])] = row
    weeks = {}
    for row in pay_moments.episodes(hist):
        weeks.setdefault(pay_moments.monday(row['d']), []).append(row)
    entries = []
    for start in sorted(weeks):
        seen, uniq = set(), []
        for row in weeks[start]:
            key = (row.get('t'), row.get('side'))
            if key not in seen:
                seen.add(key); uniq.append(row)
        chosen = pay_moments.email_rows(uniq, ft)
        if not chosen:
            continue
        rows = [settled.get((row['t'], row['side'], row['d'])) for row in chosen]
        if not all(rows):
            continue
        entries.append((start, rows))
    parts = [
        '<section class="wk-get" id="track-archive">',
        f'<h2>{t["archive_h"]}</h2>',
        f'<p>{t["archive_p"].format(asof=str(ft.get("as_of") or t["unchecked"]))}</p>',
    ]
    if not entries:
        parts.append(f'<p>{t["no_settled"]}</p></section>')
        return ''.join(parts)
    total = [row for _, rows in entries for row in rows]
    avg_qqq = sum(row['xs'] for row in total) / len(total)
    avg_spy = sum(row['xs_spy'] for row in total) / len(total)
    both = round(100 * sum(1 for row in total if row['xs'] > 0 and row['xs_spy'] > 0) / len(total))
    parts.append('<p>' + t['archive_total'].format(
        weeks=len(entries), n=len(total), qqq=pct(avg_qqq), spy=pct(avg_spy), both=f'{both}%') + '</p>')
    parts.append('<div class="wk-sum-wrap"><table class="wk-sum"><thead><tr>')
    for col in ('summary_col_period', 'summary_col_n', 'summary_col_qqq',
                'summary_col_spy', 'summary_col_both'):
        parts.append(f'<th>{t[col]}</th>')
    parts.append('</tr></thead><tbody>')
    for start, rows in reversed(entries):
        span = span_for(t, start, pay_moments.plus_days(start, 6))
        w_qqq = sum(row['xs'] for row in rows) / len(rows)
        w_spy = sum(row['xs_spy'] for row in rows) / len(rows)
        w_both = round(100 * sum(1 for row in rows if row['xs'] > 0 and row['xs_spy'] > 0) / len(rows))
        parts.append(
            f'<tr><td>{span}</td><td>{t["summary_n"].format(n=len(rows))}</td>'
            f'<td>{t["summary_avg"].format(v=pct(w_qqq))}</td>'
            f'<td>{t["summary_avg"].format(v=pct(w_spy))}</td><td>{w_both}%</td></tr>'
        )
    parts.append('</tbody></table></div>')
    parts.append(f'<p>{t["archive_note"]}</p>')
    parts.append('</section>')
    return ''.join(parts)


def scorecard_html(t, settled=None):
    """Public settled week, sorted by price move. No current-week tickers."""
    if settled is None:
        settled = public_settled()
    if not settled['hist']:
        return f'<section class="wk"><p>{t["no_hist"]}</p></section>'
    today = settled['today']
    start = settled['start']
    end = settled['end']
    current = settled['current']
    bulls = settled['bulls']
    bears = settled['bears']
    pub_start = settled['pub_start']
    pub_rows = settled['pub_rows']
    parts = ['<section class="wk" id="settled">', sample_html(t)]
    ordered = []
    if pub_start and pub_rows:
        span = span_for(t, pub_start, settled['pub_end'])
        parts.append(f'<h2>{t["settled_h"]} · {span}</h2>')
        parts.append(
            f'<p>{t["settled_p"].format(n=len(pub_rows), avg=pct(settled["avg"]), spy=pct(settled["spy_avg"]), hit=settled["hit"])}</p>'
        )
        rows, ordered = ticker_rows_html(t, pub_rows, paywall_href=PAYMENT_LINK)
        parts.append(rows)
    else:
        parts.append(f'<h2>{t["settled_h"]}</h2><p>{t["no_settled"]}</p>')
    parts.append('</section>')
    parts.append(settled_sample_html(t))
    parts.append('<section class="wk" id="this-week">')
    span = span_for(t, start, end)
    parts.append(f'<h2>{t["week_h"]} · {span}</h2>')
    mentions, posts_by_day = pay_moments.load_mentions()
    focus = pay_moments.focus_rows(current, mentions, posts_by_day)
    shown = today
    if t['lang'] == 'zh' and today and len(str(today)) >= 10:
        shown = f'{int(str(today)[5:7])}月{int(str(today)[8:10])}日'
    tot = max(1, bulls + bears)
    zh = t['lang'] == 'zh'
    parts.append(
        '<style>.wk-vs{display:flex;align-items:center;justify-content:center;gap:28px;text-align:center;margin:8px 0}.wk-vs b{display:block;font-size:56px;line-height:1}.wk-vs span{font-size:13px;color:var(--mut,#666)}.wk-bar{display:flex;height:10px;border-radius:99px;overflow:hidden;margin:0 auto 12px;max-width:520px}.wk-bar i.up{background:#127a3a}.wk-bar i.dn{background:#c2410c}</style>'
        f'<div class="wk-vs"><div><b class="wk-up">{bulls}</b><span>{"共同看好" if zh else "jointly bullish"}</span></div><div>vs</div><div><b class="wk-dn">{bears}</b><span>{"共同看淡" if zh else "jointly bearish"}</span></div></div>'
        f'<div class="wk-bar" aria-hidden="true"><i class="up" style="width:{round(bulls/tot*100)}%"></i><i class="dn" style="width:{round(bears/tot*100)}%"></i></div>'
    )
    parts.append(t['week_p'].format(today=shown, bulls=bulls, bears=bears, focus=len(focus)))
    parts.append('</section>')
    html = ''.join(parts)
    public = {str(row.get('ticker') or '') for row in pub_rows}
    public.add('QQQ')
    public.add('SPY')
    leaked = sorted({row['t'] for row in current if row['t'] not in public})
    # The settled sample may legally name historical tickers that also appear
    # in the current unpublished week. Scan the rest of the page only.
    scan = re.sub(
        r'<section\b[^>]*\bid="settled-sample"[^>]*>.*?</section>',
        '',
        html,
        flags=re.S,
    )
    for ticker in leaked:
        # Lower case counts as part of a word. Otherwise ticker P matches PingFang, Plex and Pro, and the whole site update stops before prices are published.
        if len(ticker) < 2:
            continue
        if re.search(r'(?<![A-Za-z0-9])' + re.escape(ticker) + r'(?![A-Za-z0-9])', scan):
            raise SystemExit('weekly page leaked a current-week name: ' + ticker)

    if len(ordered) > 2:
        raise SystemExit('settled free preview must show at most 2 rows (most bullish + most bearish)')
    return html


HOME_MARK_START = '<!-- settled-home -->'
HOME_MARK_END = '<!-- /settled-home -->'


def fill_home_region(path, inner):
    html = open(path, encoding='utf-8').read()
    start = html.find(HOME_MARK_START)
    end = html.find(HOME_MARK_END)
    if start < 0 or end < 0 or end < start:
        raise SystemExit(path + ' is missing settled-home markers')
    new = html[:start] + HOME_MARK_START + '\n' + inner + '\n' + html[end:]
    if new != html:
        open(path, 'w', encoding='utf-8').write(new)
        print(path)


def inject_homepage_tables(settled):
    """Fill generated language homepages only.

    The Chinese master keeps empty markers so build_langs + test_no_cjk do not
    need short i18n keys that would collide with dash-data or Follow-through
    copy (期間, 相對 QQQ, 跑贏).
    """
    fill_home_region(os.path.join(ROOT, 'zh/index.html'), summary_table_html(ZH, settled, homepage=True))
    fill_home_region(os.path.join(ROOT, 'en/index.html'), summary_table_html(EN, settled, homepage=True))



ZH = {
    'lang': 'zh', 'html_lang': 'zh-Hant', 'canon': SITE + 'zh/weekly/', 'home': '/zh/',
    'zh_current': 'aria-current="page"', 'en_current': '',
    'title': '週報・潛力觀察｜The Crowd Tape',
    'desc': '星期一電郵有週報，另加最多八隻做多的名字。上週新列入看好，上一次看好之後跑贏 QQQ，也跑贏 SPY。名稱只寫在電郵。每月 USD 5。不是投資建議。',
    'nav_label': '網站', 'lang_label': '語言', 'nav_home': '今日共識', 'nav_weekly': '週報', 'nav_about': '關於', 'nav_privacy': '私隱政策', 'nav_terms': '使用條款', 'nav_tools': '工具', 'nav_support': '支持我們', 'nav_news': '電子報', 'nav_alerts': '共識警報', 'aff_tag': '推廣',
    'futu_link': ' · <a href="https://invest.futuhk.com/invite-centre_share?lang=zh-hk&invite_code=MMKAXKFN&inviter=15056112&channel=1287&subchannel=1&global_content=%7B%22promote_content%22%3A%2230%22%2C%22promote_id%22%3A16069%2C%22promote_type%22%3A1%2C%22sub_promote_id%22%3A14%2C%22invite%22%3A15056112%7D" rel="sponsored nofollow noopener" target="_blank" data-tool="futu">富途牛牛 <span class="aff-tag">推廣</span></a>',
    'h1': '週報・潛力觀察',
    'checkout_ok': '訂閱已完成。下星期一早上開始收到週報，以及最多八隻潛力觀察。',
    'lead': '今日共識名單免費。付費主打潛力觀察名單：最多八隻，名稱只寫喺星期一電郵，連簡報、持倉對照、歷史變化同全部已結算成績，目標週一十分鐘睇完重點。已訂閱可喺下面輸入付款電郵即時睇全部付費內容。納入條件係：上一次共同看好，其後十個交易日同時跑贏 QQQ 同 SPY。呢個係篩選規則，唔係業績承諾。唔係投資建議。',
    'get_h': '訂閱後，每星期一你會收到',
    'get1': '潛力觀察名單主打：最多八隻做多的名字，上週新列入共同看好，而且上一次看好之後十個交易日跑贏 QQQ，也跑贏 SPY。名稱只寫在電郵，用來對照你的持倉，不是買入名單。',
    'get2': '你自己的持倉，最多八隻，對照這一期群眾怎麼講。沒有填的話，週報仍會寄出，只是沒有那封持倉對照。',
    'get3': '週報本身，目標十分鐘睇完：本週一句話、方向最齊同最分裂嘅股票（分散度）、跟上期變化、QQQ／SOX 同重點股情緒 vs 股價對照，連下週觀察門檻同財報日子。',
    'cta': '訂週報・潛力觀察，每月 USD 5（隨時可取消）',
    'pricing_note': '每月 USD 5，約每日 USD 0.17，隨時取消。手機電郵／網頁睇，中英版同步，唔使裝 app。今日共識免費；付費買歷史變化同已結算成績檔案。',
    'trust_line': 'Stripe 安全付款・隨時取消・取消後用到期日',
    'faq_section': '<section aria-labelledby="faq-h"><h2 id="faq-h">常見問題</h2>'
    '<h3>共識係咩？</h3><p>網站追蹤 500 個美股相關帳號，統計佢哋共同看好／看淡邊啲股票。共識係群眾意見統計，唔係買賣訊號。</p>'
    '<h3>幾耐更新一次？</h3><p>網站每 8 小時重建一次，香港時間約 03:00、11:00、19:00 更新。</p>'
    '<h3>取消點運作？</h3><p>隨時取消，唔使打電話：用 Stripe 付款收據入面嘅管理訂閱連結取消，或者電郵 grokbottimli@gmail.com，寫明你付款時用嘅電郵，要求取消訂閱。取消後用到已付期尾，之後唔再扣款。留意：週報電郵入面嘅退訂連結只係停電郵，唔等於取消訂閱；要停收費，請跟上面步驟做。</p>'
    '<h3>持倉資料點用？</h3><p>只用嚟寄持倉對照電郵，唔會出售；想刪除可電郵 grokbottimli@gmail.com。</p>'
    '<h3>500 個帳號同帖文數有咩分別？</h3><p>500 係追蹤名單嘅帳號數（499 個喺 X、1 個喺 Truth Social），唔係每日都有帖。每期實際計入嘅係嗰星期有發帖嘅帳號，帖文同提及數會大好多（例如範例期 239 個帳號、1,743 則帖文）。共識按每個帳號最新立場計，唔係按帖文量計，所以唔好將帖文數當帳號數。</p>'
    '<h3>手機睇到嗎？有英文版嗎？流程複唔複雜？</h3><p>手機電郵同網頁都睇到，唔使裝 app；中文版同英文版內容同步。流程好簡單：撳訂閱按鈕完成訂閱，星期一早上收電郵，持倉可填可唔填。</p>'
    '<h3>係投資建議嗎？</h3><p>唔係。所有內容只供參考，唔構成投資建議，唔叫人買賣，買賣決定同風險由你自己承擔。</p></section>',
    'cmp_h': '免費同付費有咩分別',
    'cmp_free_h': '免費', 'cmp_paid_h': '付費（每月 USD 5：歷史同成績檔案）',
    'cmp_r1': '今日共同看好／看淡名單', 'cmp_r1f': '✓', 'cmp_r1p': '✓',
    'cmp_r2': '歷史共識變化、連續入榜同已結算成績檔案', 'cmp_r2f': '—', 'cmp_r2p': '✓',
    'cmp_r3': '最多八隻經篩選觀察名單（名稱只寫在電郵）', 'cmp_r3f': '—', 'cmp_r3p': '✓',
    'cmp_r4': '你自己持倉逐隻對照群眾點講', 'cmp_r4f': '—', 'cmp_r4p': '✓（填咗持倉先有）',
    'explain_h': '點解原始共識跑輸，仲要篩選？',
    'explain_p': '老實講：首頁公開嘅原始共同看好已結算成績，平均相對 QQQ 約 -2.6%、勝率約 41%（以首頁最新數字為準）。即係「多人一齊看好」本身唔係買入理由，免費名單係俾你睇群眾講緊咩，唔係叫你跟。付費週報做多一步篩選：只揀上一次共同看好、其後十個交易日同時跑贏 QQQ 同 SPY、而且今期新列入嘅名，再對照你嘅持倉。篩選唔保證之後跑贏，上面已結算樣本就示範過跑輸嘅情況；我哋公開成績，係等你俾錢之前自己判斷值唔值。',
    'form_lang': 'zh',
    'news_label': '免費睇群眾好淡 · 開市前盤勢訊號',
    'news_btn': '電郵領取',
    'news_note': '免費 · 唔會 spam · 隨時取消',
    'form_lead': '請用付款時的電郵，填最多八隻持倉。填了的話，星期一另寄一封，只寫這八隻。沒填的話，週報仍會寄出。持倉資料只用來寄這封對照電郵，不會出售；想刪除的話，電郵 grokbottimli@gmail.com 聯絡我們即可。',
    'email_label': '付款電郵', 'hold_label': '持倉，最多八隻', 'save_btn': '儲存持倉',
    'saved': '已儲存。下星期一另有一封寫這八隻。週報仍會寄出。',
    'save_fail': '未能儲存。請用付款同一個電郵再試一次。',
    'save_later': '未能儲存。請稍後再試。',
    'includes': '追蹤 {{accounts}} 個帳號。週報和潛力觀察是同一次訂閱，不是另買一份。電郵不叫人買，也不叫人賣。',
    'inc1': '上一期沒有出現的名稱，不會寫成上一期是零',
    'inc2': '成績逐隻同 QQQ／SPY 對照，贏輸照列',
    'inc3': '下一期只追問這一期寫過的名稱',
    'inc4': '潛力觀察不是保證再升。條件只是上一次做多之後跑贏 QQQ 和 SPY，而且這一期才新列入',
    'fit': '適合已經持有美股、想每星期知道群眾在講什麼、又不想自己逐隻核對的人。下星期一早上開始寄出。',
    'disclaimer': '免責：內容只供參考，不構成投資建議。投資涉及風險，包括可能損失本金。',
    'aff_title': '聯盟推廣連結聲明',
    'aff_body': '本站部分連結屬聯盟推廣連結。你經由連結註冊或購買，我們可能獲得佣金，你無需多付。佣金不會影響好淡統計。本站內容不構成投資建議。',
    'back': '返回首頁',
    'sample_h': '潛力觀察，最多八隻',
    'sample_p': '這八隻都是做多。上週才被寫成共同看好；上一次看好之後，十個交易日跑贏了 QQQ，也跑贏了 SPY。星期一用來看看這段升勢還在不在，再對照你自己的持倉。名稱只寫在電郵，不列在這一頁。',
    'sample_side': '共同看好',
    'sample_meta': '上一次做多，十個交易日跑贏 QQQ 和 SPY。這一期新列入。',
    'no_hist': '共識紀錄暫時讀不到。',
    'settled_h': '已結算成績',
    'summary_h': '已結算成績（最近一週）',
    'summary_col_period': '期間',
    'summary_col_n': '列入次數',
    'summary_col_qqq': '相對 QQQ',
    'summary_col_spy': '相對 SPY',
    'summary_col_both': '同時跑贏兩個指數',
    'summary_n': '{n} 次',
    'summary_avg': '平均 {v}',
    'summary_note': '列入唔等於下次會再升。完整規則同細則見每週頁。',
    'sample_label': '此為已結算樣本，不是當時電郵原文，不是投資建議。電郵不叫人買，也不叫人賣。',
    'settled_p': '以下是最近一個已滿十個交易日的星期，共 {n} 次列入。相對 QQQ 平均 {avg}，相對 SPY 平均 {spy}。當中 {hit} 同時跑贏兩個指數。免費只顯示最多人看好同最多人看淡合共最多 2 隻，其餘連同簡報、篩選名單、持倉對照同歷史變化係付費內容，已訂閱輸入付款電郵即可睇全部。看淡若顯示跑贏，是指那次看淡之後股價弱過指數，不是股價上升。不是投資建議。',
    'acc_bull': '{n} 個帳號看好', 'acc_bear': '{n} 個帳號看淡',
    'settled_paywall': '其餘 {n} 隻已結算成績係付費內容。', 'settled_paywall_cta': '每月 USD 5 睇完整歷史同成績檔案',
    'bull': '共同看好', 'bear': '共同看淡', 'split': '分歧',
    'price': '股價', 'vs_qqq': '相對 QQQ', 'vs_spy': '相對 SPY', 'beat': '跑贏', 'miss': '跑輸', 'flat': '持平', 'unchecked': '未核',
    'no_settled': '暫時沒有已結算的星期。',
    'week_h': '今個星期',
    'week_p': '<p>截至 {today}，本週新列入<span class="wk-up">共同看好</span> {bulls} 隻、<span class="wk-dn">共同看淡</span> {bears} 隻。其中討論較集中的有 {focus} 隻。名稱只寫在星期一電郵，這不是即將爆發的名單。不是投資建議。</p>',
    'anchor_holdings': '持倉對照預覽', 'anchor_sample': '免費完整範例週報', 'anchor_archive': '已結算存檔',
    'trust_block': '<section class="wk-get" id="before-you-pay"><h2>俾錢之前，先睇證據</h2><ul><li><a href="#track-archive">公開成績紀錄</a>：過去幾期列入嘅股票之後跑贏定跑輸 QQQ／SPY，贏同輸都照列，累積週數、列入次數同同時跑贏兩個指數嘅比例都寫明。</li><li><a href="#settled-sample">試閱一期完整範例週報</a>：免費睇晒成期點寫，包括一隻入選之後跑輸嘅結算。</li><li><a href="#holdings-preview">持倉對照範例</a>：填最多八隻你嘅持倉，逐隻睇群眾共同看好、共同看淡定分歧，同上星期比有咩變化。</li><li><a href="/zh/newsletter/">過去週報存檔</a>：過去每一期都喺電子報存檔，先睇舊期點寫。</li><li><a href="#faq-h">取消方法</a>：隨時取消，步驟寫喺下面常見問題，唔使打電話。</li></ul><p>數據來源同方法：追蹤名單有 500 個美股相關帳號；每期只計嗰星期有發帖嘅帳號，所以每期帳號數會變，帖文／提及數通常大過帳號數好多，兩者唔好混淆。共識按每個帳號最新立場計，唔按帖文量計。「共同看好／看淡」即係至少兩個帳號同一方向、零個反對。呢個係共識統計，唔係投資建議，唔叫人買賣。每月 USD 5，約每日 USD 0.17，付款由 Stripe 處理。</p></section>',
    'cmp_extra_rows': '<tr><td>公開成績紀錄同完整範例週報</td><td>✓（總數同範例）</td><td>✓（逐隻全部）</td></tr><tr><td>過去週報存檔入口</td><td>✓</td><td>✓</td></tr><tr><td>價格對照：情緒同股價同向定背離、引文連原帖連結</td><td>—</td><td>✓</td></tr><tr><td>分散度：方向最齊／最分裂、好淡帳號比例</td><td>—</td><td>✓</td></tr><tr><td>下週觀察門檻同財報日子，下期對照有冇應驗</td><td>—</td><td>✓</td></tr><tr><td>手機電郵／網頁、中英版同步</td><td>✓</td><td>✓</td></tr>',
    'attract_block': '<section class="wk-get" id="why-subscribe"><h2>點解值得訂？一版睇晒</h2><div class="wk-cards"><div class="wk-card"><b>潛力名單主打</b><p>最多八隻，名稱只寫喺星期一電郵。入選要上次共同看好後十個交易日同時跑贏 QQQ 同 SPY，今期新列入先算。唔係買入名單。</p></div><div class="wk-card"><b>週一十分鐘</b><p>唔使自己逐隻翻 500 個帳號。星期一早上電郵整理好重點，目標十分鐘內睇完：名單、持倉對照、邊度變咗。</p></div><div class="wk-card"><b>情緒 vs 股價</b><p>QQQ／SOX 同重點股本週升跌對照群眾好淡：同向定背離，一眼睇到，唔使自己拼圖。</p></div><div class="wk-card"><b>分散度</b><p>方向最齊同意見最分裂嘅股票分開寫，連好淡帳號比例。齊心定分歧，唔同讀法。</p></div><div class="wk-card"><b>下週門檻＋財報</b><p>下週邊啲日子有財報、情緒要變到咩程度先算轉向，預先寫明；下期逐項對照有冇應驗。</p></div><div class="wk-card"><b>每月 USD 5</b><p>約每日 USD 0.17。今日共識名單照舊免費，付費買歷史變化、已結算成績檔案同星期一簡報。</p></div><div class="wk-card"><b>手機＋中英</b><p>手機電郵同網頁都睇到，唔使裝 app；中文版同英文版內容同步，揀啱你嘅語言。</p></div><div class="wk-card"><b>流程簡單</b><p>撳訂閱按鈕完成訂閱，星期一早上收電郵；持倉最多八隻可填可唔填，唔填週報照寄。</p></div><div class="wk-card"><b>過去週報存檔</b><p><a href="/zh/newsletter/">電子報存檔</a>有過去每一期，先睇舊期點寫，再決定訂唔訂。</p></div><div class="wk-card"><b>累積樣本公開</b><p><a href="#track-archive">已結算存檔</a>寫明累積幾多週、幾多次列入、同時跑贏 QQQ／SPY 嘅比例；樣本仲細，唔當長期勝率。</p></div></div><h3>週報精華（真範例，已結算）</h3><div class="wk-cards"><div class="wk-card"><b>範例期規模</b><p>2026年11月9日至15日：239 個帳號、1,743 則帖文，看好 701、看淡 330。</p></div><div class="wk-card"><b>方向最齊：$AMD</b><p>共同看好 14 好 0 淡，63 次提及；其後十個交易日股價 -10.8%，相對 QQQ -6.7% 跑輸。範例特登揀輸嘅一次。</p></div><div class="wk-card"><b>意見最分裂：$NVDA</b><p>16 好 36 淡，703 次提及。分歧唔等於共同看好，週報會分開寫。</p></div><div class="wk-card"><b>嗰期結算</b><p>潛力觀察共 5 次列入，相對 QQQ 平均 -4.0%、相對 SPY 平均 -4.1%，0% 同時跑贏兩個指數。篩選唔保證跑贏。</p></div></div><p>以上精華嚟自下面<a href="#settled-sample">已結算範例週報</a>，唔係今期名單，唔係投資建議，唔叫人買賣。</p></section>',
    'preview_h': '你嘅持倉，逐隻對照群眾點講', 'preview_label': '範例持倉',
    'preview_p': '呢個先係週報最值錢嘅部分：你填最多八隻自己嘅持倉，星期一另寄一封，逐隻講今期群眾係共同看好、共同看淡定分歧，上次同類已結算又點。以下用 NVDA 同 AAPL 做範例持倉，方向係 {date} 共識紀錄，唔代表佢哋喺付費名單入面。',
    'preview_none': '今期未列入共同看好／看淡',
    'preview_prior': '上次共同看好已結算（{date} 訊號，十個交易日）：相對 QQQ {qqq}，相對 SPY {spy}。星期一封信會講明你嘅持倉今期有冇新列入，冇就照直寫冇。',
    'preview_no_prior': '上次共同看好未有已結算紀錄，星期一封信會照直寫明。',
    'preview_note': '私隱：持倉資料只用來寄呢封對照電郵，不會出售；想刪除，電郵 grokbottimli@gmail.com 即可。填持倉嘅表格喺下面，唔填週報照寄。',
    'archive_h': '長期已結算存檔（付費篩選規則）',
    'archive_p': '以下每一週都用返星期一電郵同一條篩選規則重算：上週新列入共同看好、最多八隻，而且上一次共同看好其後十個交易日同時跑贏 QQQ 同 SPY；入選後十個交易日結算。只列全部入選名都已結算嘅星期，只出總數唔出名，未結算同今期嘅名唔會喺度出現。數據截至 {asof}，係按現有數據檔重算，唔係當時電郵原文。原始數據：<a href="/data/followthrough.json">followthrough.json</a>、<a href="/data/consensus-history.json">consensus-history.json</a>；過往期數見<a href="/zh/newsletter/">電子報存檔</a>。',
    'archive_total': '累積樣本：合共 {weeks} 週（期）、{n} 次列入，相對 QQQ 平均 {qqq}，相對 SPY 平均 {spy}，當中 {both} 同時跑贏兩個指數。樣本期數仲少，唔好當長期勝率。',
    'archive_note': '老實講樣本仲好細：只有幾週、每週最多八次列入，早期週追蹤帳號數同而家唔同（例如範例嗰期由 84 個增至 239 個），唔好將幾週數字當長期勝率。重算用現有數據檔：入選當時上一次紀錄未必已經結算，而家重算會用返結算後嘅數字，所以同當時電郵實際名單可能有出入。篩選唔保證之後跑贏，範例週報入面就有成週跑輸嘅紀錄。不是投資建議。',
    'paid_h': '付費內容（已訂閱即時睇全部）',
    'paid_intro': '每月 USD 5。星期一早上 09:00（香港時間）寄送週報電郵，已訂閱亦可即時喺呢度睇全部。付費版包括：<br>• 價格對照：QQQ／SOX 同重點股本週升跌，情緒同股價同向定背離<br>• 成績逐隻：上期列入股票逐隻回報，跑贏定跑輸 QQQ／SPY，連全部已結算成績同帳號數<br>• 潛力觀察名單：最多八隻，附上次跑贏幅度<br>• 持倉對照：你最多八隻持倉嘅好淡比例同變化<br>• 引文連原帖連結：博主點講，撳入去睇原文<br>• 下週觀察門檻：財報日同情緒轉變標準，下期對照有冇應驗<br>輸入付款電郵驗證訂閱後顯示。',
    'paid_hold_label': '你嘅持倉，最多八隻（可留空，會用返之前儲存嘅）',
    'paid_hold_ph': '輸入代號，逗號分隔',
    'paid_btn': '驗證電郵，睇全部付費內容',
    'paid_loading': '驗證緊訂閱同生成內容…',
    'paid_denied': '呢個電郵未有有效訂閱。請用付款時嘅電郵，或每月 USD 5 訂閱後再試。',
    'paid_error': '暫時未能載入付費內容，請稍後再試。',
    'paid_brief_h': '星期一簡報（自動生成）',
    'paid_watch_h': '篩選觀察名單・潛力觀察',
    'paid_hold_h': '持倉對照',
    'paid_hist_h': '歷史變化（最近 14 個共識日）',
    'paid_settled_h': '全部已結算成績（共 {n} 隻）',
    'paid_asof': '數據截至 {date}',
    'paid_new_week': '本週至今新列入：共同看好 {bull} 隻、共同看淡 {bear} 隻。',
    'paid_most_bull': '方向最齊・看好',
    'paid_most_bear': '方向最齊・看淡',
    'paid_most_divided': '意見最分裂',
    'paid_counts_na': '帳號數暫時未核，唔報方向最齊。',
    'paid_vs_weekago': '同 {date} 比較：',
    'paid_added': '新入',
    'paid_dropped': '跌出',
    'paid_watch_rule': '規則：本週至今新列入共同看好，而且上一次共同看好其後十個交易日同時跑贏 QQQ 同 SPY，最多八隻。用來對照持倉，不是買入名單。',
    'paid_watch_empty': '本週至今未有符合篩選規則嘅名稱，今次不列。',
    'paid_listed': '{date} 新列入',
    'paid_prev': '上次共同看好（{date} 訊號）十個交易日',
    'paid_hold_empty': '未填持倉。喺上面填最多八隻，再撳驗證，就會逐隻對照。',
    'paid_status_none': '今期未列入共同看好／看淡／分歧',
    'paid_newly': '本週 {date} 新列入',
    'paid_not_newly': '本週未有新列入',
    'paid_days14': '最近 14 個共識日：看好 {bull} 日、看淡 {bear} 日',
    'paid_last_bull': '上次共同看好已結算',
    'paid_last_bear': '上次共同看淡已結算',
    'paid_no_record': '未有已結算紀錄',
    'paid_repeat_bull': '重複入榜・共同看好（日數）',
    'paid_repeat_bear': '重複入榜・共同看淡（日數）',
    'paid_streak': '連續 {n} 日',
    'paid_settled_summary': '最近已結算一週共 {n} 次列入，相對 QQQ 平均 {qqq}，相對 SPY 平均 {spy}，當中 {hit} 同時跑贏兩個指數。',
    'paid_note': '內容由系統按最新數據自動生成，唔係投資建議，電郵同呢度都唔叫人買賣。',
    'count': '{n} 個帳號',
}


EN = {
    'lang': 'en', 'html_lang': 'en', 'canon': SITE + 'en/weekly/', 'home': '/en/',
    'zh_current': '', 'en_current': 'aria-current="page"',
    'title': 'Weekly brief and names to watch | The Crowd Tape',
    'desc': 'Monday\'s email is a written brief plus at most eight bullish names. Newly listed as bullish last week, after the previous bullish call beat QQQ and also beat SPY. Tickers are only in the email. USD 5 a month. Not investment advice.',
    'nav_label': 'Site', 'lang_label': 'Language', 'nav_home': 'Today', 'nav_weekly': 'Weekly', 'nav_about': 'About', 'nav_privacy': 'Privacy', 'nav_terms': 'Terms', 'nav_tools': 'Tools', 'nav_support': 'Support', 'nav_news': 'Newsletter', 'nav_alerts': 'Consensus alerts', 'aff_tag': 'Affiliate',
    'futu_link': '',
    'h1': 'Weekly brief and names to watch',
    'checkout_ok': 'You are subscribed. From next Monday morning you get the brief, plus at most eight names to watch.',
    'lead': 'Today\'s consensus list is free. Paid leads with the names to watch: at most eight, tickers only in the Monday email, plus the brief, holdings check, history and the full settled track record, built to read in about ten minutes on Monday. Subscribers can enter their payment email below to see all paid content now. A name is included only if the last joint bullish call beat both QQQ and SPY over the following ten sessions. That is an inclusion filter, not a performance promise. Not investment advice.',
    'get_h': 'What you get every Monday',
    'get1': 'Names to watch, front and centre: up to eight bullish names, newly listed as jointly bullish last week, whose previous bullish call beat QQQ and also beat SPY over ten sessions. Tickers only in the email, for comparing with what you hold, not a buy list.',
    'get2': 'Your own holdings, up to eight, set against what the crowd said that week. If you leave them blank, the brief still goes out. You just do not get the separate holdings note.',
    'get3': 'The brief itself, built for a ten-minute Monday read: one line on the week, most agreed and most divided names (dispersion), change from last issue, sentiment versus price on QQQ/SOX and key stocks, plus next-week thresholds and earnings dates.',
    'cta': 'Get the Monday brief — USD 5 a month (cancel any time)',
    'pricing_note': 'USD 5/month, about USD 0.17 a day, cancel any time. Read by email or on the web on your phone, in Chinese or English, no app to install. Today\'s consensus is free; paid adds history and the settled track record.',
    'trust_line': 'Secure payment by Stripe · Cancel any time · Access runs to the end of the paid period',
    'faq_section': '<section aria-labelledby="faq-h"><h2 id="faq-h">FAQ</h2>'
    '<h3>What is the consensus?</h3><p>We track 500 US-stock accounts and count which stocks they jointly favour or oppose. It is a crowd-opinion statistic, not a buy or sell signal.</p>'
    '<h3>How often is it updated?</h3><p>The site rebuilds every 8 hours, at about 03:00, 11:00 and 19:00 Hong Kong time.</p>'
    '<h3>How does cancellation work?</h3><p>Cancel any time, no phone call: use the manage-subscription link in your Stripe payment receipt, or email grokbottimli@gmail.com from your payment email asking to cancel. Access runs to the end of the paid period and you will not be charged again. Note: the unsubscribe link in the weekly email only stops the email; it does not cancel billing. To stop charges, follow the steps above.</p>'
    '<h3>How are my holdings used?</h3><p>Only to send your holdings comparison email. Never sold. Email grokbottimli@gmail.com to have them deleted.</p>'
    '<h3>What is the difference between 500 accounts and the post count?</h3><p>500 is the tracked roster (499 on X, 1 on Truth Social), not the number posting every day. Each issue counts only accounts that posted that week, while posts and mentions run much higher (the sample issue had 239 accounts and 1,743 posts). Consensus uses each account’s latest stance, not post volume, so do not read a post count as an account count.</p>'
    '<h3>Can I read it on my phone? Is there a Chinese edition? Is signup complicated?</h3><p>Yes, by email or on the web on your phone, with no app to install; the Chinese and English editions carry the same content. Signup is simple: tap subscribe, finish checkout, and the email arrives Monday morning. Holdings are optional.</p>'
    '<h3>Is this investment advice?</h3><p>No. Everything here is for reference only and is not investment advice and not a buy or sell call. Your decisions and risks are your own.</p></section>',
    'cmp_h': 'Free vs paid',
    'cmp_free_h': 'Free', 'cmp_paid_h': 'Paid (USD 5/month: history + track record)',
    'cmp_r1': "Today's jointly bullish / bearish list", 'cmp_r1f': '✓', 'cmp_r1p': '✓',
    'cmp_r2': 'Consensus history, repeat listings and settled track record', 'cmp_r2f': '—', 'cmp_r2p': '✓',
    'cmp_r3': 'Up to eight filtered names to watch (tickers only in the email)', 'cmp_r3f': '—', 'cmp_r3p': '✓',
    'cmp_r4': 'Your own holdings checked against what the crowd said', 'cmp_r4f': '—', 'cmp_r4p': '✓ (if you enter holdings)',
    'explain_h': 'If raw consensus lags, why filter it?',
    'explain_p': 'Honestly: the settled raw joint-bullish results published on the homepage average about -2.6% versus QQQ with about a 41% win rate (see the homepage for the latest figures). "Many accounts agree" is not by itself a reason to buy; the free list shows what the crowd is saying, not what to follow. The paid brief adds one filter: names newly listed as jointly bullish whose previous joint bullish call beat both QQQ and SPY over the following ten sessions, checked against your holdings. The filter does not promise future outperformance — the settled sample below shows a losing case — and we publish the record so you can judge before paying.',
    'form_lang': 'en',
    'news_label': 'Get the crowd\'s bull vs bear · tape tells before the open',
    'news_btn': 'Email me the notes',
    'news_note': 'No spam. Unsubscribe anytime.',
    'form_lead': 'Use the email you paid with. Enter up to eight holdings. If you do, Monday also sends a separate note on just these eight. If you leave this blank, the brief still goes out. Holdings are only used to send that note and are never sold; email grokbottimli@gmail.com to have them deleted.',
    'email_label': 'Payment email', 'hold_label': 'Holdings, up to eight', 'save_btn': 'Save holdings',
    'saved': 'Saved. Next Monday also sends a note on these eight. The brief still goes out.',
    'save_fail': 'Not saved. Use the same email you paid with and try again.',
    'save_later': 'Not saved. Try again later.',
    'includes': 'Tracking {{accounts}} accounts. The brief and the names to watch are one subscription, not a second purchase. The email does not say buy or sell.',
    'inc1': 'A name that was not on last issue is not written as zero for last issue',
    'inc2': 'Name-by-name results versus QQQ/SPY, wins and losses alike',
    'inc3': 'The next issue only follows up on names already written this issue',
    'inc4': 'Names to watch are not a promise they rise again. The only rule is that the last bullish call beat QQQ and SPY, and the name is newly listed this issue',
    'fit': 'For people who already hold US stocks and want a weekly picture of what the crowd said, without checking every name themselves. The email starts next Monday morning.',
    'disclaimer': 'Disclaimer: for reference only, not investment advice. Investing involves risk, including loss of principal.',
    'aff_title': 'Affiliate links',
    'aff_body': 'Some links are affiliate links. If you sign up or buy through them, we may earn a commission at no extra cost to you. Commission does not change the bullish or bearish counts. This is not investment advice.',
    'back': 'Back to the homepage',
    'sample_h': 'Names to watch, at most eight',
    'sample_p': 'These eight are bullish names. They were newly marked jointly bullish last week, and the previous bullish call beat QQQ and also beat SPY over ten sessions. On Monday you can see whether that rise is still there, then compare it with what you hold. Tickers are only in the email, not on this page.',
    'sample_side': 'Jointly bullish',
    'sample_meta': 'The last bullish call beat QQQ and SPY over ten sessions. Newly listed this issue.',
    'no_hist': 'The consensus record is not available.',
    'settled_h': 'Settled results',
    'summary_h': 'Settled results (latest week)',
    'summary_col_period': 'Period',
    'summary_col_n': 'Listings',
    'summary_col_qqq': 'vs QQQ',
    'summary_col_spy': 'vs SPY',
    'summary_col_both': 'Beat both indexes',
    'summary_n': '{n}',
    'summary_avg': 'average {v}',
    'summary_note': 'A listing does not mean it will rise next time. Full rules and details are on the weekly page.',
    'sample_label': 'This is a settled sample, not the original email, and not investment advice. The email does not say buy or sell.',
    'settled_p': 'This is the latest week that already has ten session closes: {n} listings. Average versus QQQ {avg}, average versus SPY {spy}. {hit} beat both indexes. Free shows only the most bullish and most bearish names, at most 2 in total; the rest, plus the brief, watchlist, holdings comparison and history, is paid content. Subscribers enter their payment email to see it all. If a bearish name shows as ahead, the stock lagged the index after that bearish call. It does not mean the stock rose. Not investment advice.',
    'acc_bull': '{n} accounts bullish', 'acc_bear': '{n} accounts bearish',
    'settled_paywall': 'The other {n} settled results are paid content.', 'settled_paywall_cta': 'USD 5/month for the full history and track record',
    'bull': 'Jointly bullish', 'bear': 'Jointly bearish', 'split': 'Split',
    'price': 'Price', 'vs_qqq': 'vs QQQ', 'vs_spy': 'vs SPY', 'beat': 'ahead', 'miss': 'behind', 'flat': 'flat', 'unchecked': 'not checked',
    'no_settled': 'No settled week yet.',
    'week_h': 'This week',
    'week_p': '<p>As of {today}, this week newly listed <span class="wk-up">jointly bullish</span> {bulls} and <span class="wk-dn">jointly bearish</span> {bears}. Discussion was more concentrated on {focus} of them. Names are only in Monday\'s email. This is not a list of stocks about to surge. Not investment advice.</p>',
    'anchor_holdings': 'Holdings preview', 'anchor_sample': 'Free full sample report', 'anchor_archive': 'Settled archive',
    'trust_block': '<section class="wk-get" id="before-you-pay"><h2>See the evidence before you pay</h2><ul><li><a href="#track-archive">Public track record</a>: how names listed in past issues did versus QQQ/SPY, wins and losses alike, with cumulative weeks, listings and the share that beat both indexes.</li><li><a href="#settled-sample">Read one full sample issue</a>: free, including a settled name that lagged.</li><li><a href="#holdings-preview">Holdings comparison preview</a>: enter up to eight of your holdings and see, name by name, whether the crowd is jointly bullish, jointly bearish or split, and what changed since last week.</li><li><a href="/en/newsletter/">Past issues archive</a>: every past issue is in the newsletter archive, so you can see how it reads first.</li><li><a href="#faq-h">How to cancel</a>: cancel any time; the steps are in the FAQ below, no phone call needed.</li></ul><p>Data source and method: the tracked roster is 500 US-stock accounts; each issue counts only accounts that posted that week, so the account count varies, and post/mention counts run much higher than account counts — do not confuse the two. Consensus uses each account’s latest stance, not post volume. Jointly bullish/bearish means at least two accounts in the same direction and none against. This is a consensus statistic, not investment advice and not a buy or sell call. USD 5 a month, about USD 0.17 a day, payments handled by Stripe.</p></section>',
    'cmp_extra_rows': '<tr><td>Public track record and full sample issue</td><td>✓ (totals and sample)</td><td>✓ (every name)</td></tr><tr><td>Past issues archive</td><td>✓</td><td>✓</td></tr><tr><td>Price check: sentiment versus price, quotes with original-post links</td><td>—</td><td>✓</td></tr><tr><td>Dispersion: most agreed / most divided, bullish-bearish account splits</td><td>—</td><td>✓</td></tr><tr><td>Next-week thresholds and earnings dates, checked next issue</td><td>—</td><td>✓</td></tr><tr><td>Phone email/web, Chinese and English editions</td><td>✓</td><td>✓</td></tr>',
    'attract_block': '<section class="wk-get" id="why-subscribe"><h2>Why subscribe? The short version</h2><div class="wk-cards"><div class="wk-card"><b>Names to watch, front and centre</b><p>At most eight names, tickers only in the Monday email. A name must be newly listed and its previous joint bullish call must have beaten both QQQ and SPY over ten sessions. Not a buy list.</p></div><div class="wk-card"><b>Ten minutes on Monday</b><p>No need to read 500 accounts yourself. The Monday email is built to be read in about ten minutes: the names, your holdings check, and what changed.</p></div><div class="wk-card"><b>Sentiment vs price</b><p>Weekly moves in QQQ/SOX and key stocks set against crowd bullish/bearish counts, so agreement and divergence are visible at a glance.</p></div><div class="wk-card"><b>Dispersion</b><p>The most agreed and the most divided names are written separately, with bullish/bearish account splits. Consensus and disagreement read differently.</p></div><div class="wk-card"><b>Next-week thresholds and earnings</b><p>Earnings dates and the sentiment change that would count as a turn are stated in advance, then checked name by name next issue.</p></div><div class="wk-card"><b>USD 5 a month</b><p>About USD 0.17 a day. Today’s consensus list stays free; paid adds history, the settled track record and the Monday brief.</p></div><div class="wk-card"><b>Phone, Chinese and English</b><p>Read it by email or on the web on your phone, no app to install; the Chinese and English editions carry the same content.</p></div><div class="wk-card"><b>Simple to start</b><p>Tap subscribe, finish checkout, and the email arrives Monday morning. Holdings (up to eight) are optional; leave them blank and the brief still goes out.</p></div><div class="wk-card"><b>Past issues archive</b><p>The <a href="/en/newsletter/">newsletter archive</a> lists every past issue, so you can see how it reads before subscribing.</p></div><div class="wk-card"><b>Cumulative sample, in public</b><p>The <a href="#track-archive">settled archive</a> states cumulative weeks, listings and the share that beat both QQQ and SPY; the sample is still small, not a long-run win rate.</p></div></div><h3>Brief highlights (real settled sample)</h3><div class="wk-cards"><div class="wk-card"><b>Sample issue scale</b><p>9–15 Nov 2026: 239 accounts, 1,743 posts, 701 bullish vs 330 bearish.</p></div><div class="wk-card"><b>Most agreed: $AMD</b><p>Jointly bullish, 14 bullish and 0 bearish across 63 mentions; ten sessions later the stock was -10.8%, -6.7% versus QQQ. The sample deliberately shows a losing case.</p></div><div class="wk-card"><b>Most divided: $NVDA</b><p>16 bullish vs 36 bearish across 703 mentions. A split is not joint bullish, and the brief writes it separately.</p></div><div class="wk-card"><b>That issue, settled</b><p>Five names to watch, averaging -4.0% versus QQQ and -4.1% versus SPY, with 0% beating both indexes. The filter is not a guarantee.</p></div></div><p>These highlights come from the <a href="#settled-sample">settled sample issue</a> below. They are not this week’s names, not investment advice, and not a buy or sell call.</p></section>',
    'preview_h': 'Your holdings, checked name by name against the crowd', 'preview_label': 'Example holdings',
    'preview_p': 'This is the part worth paying for: enter up to eight of your own holdings and Monday sends a separate note on just those names — jointly bullish, jointly bearish or split this issue, and how the last settled call went. NVDA and AAPL below are example holdings; the direction is the {date} consensus record, and it does not mean either name is in the paid list.',
    'preview_none': 'Not listed as jointly bullish or bearish this issue',
    'preview_prior': 'Last settled joint bullish call ({date} signal, ten sessions): {qqq} versus QQQ, {spy} versus SPY. Monday\'s note says plainly whether your holding was newly listed this issue, and says so when it was not.',
    'preview_no_prior': 'No settled joint bullish call on record yet; Monday\'s note says so plainly.',
    'preview_note': 'Privacy: holdings are only used to send that note and are never sold; email grokbottimli@gmail.com to have them deleted. The holdings form is below; leave it blank and the brief still goes out.',
    'archive_h': 'Long-term settled archive (paid filter rule)',
    'archive_p': 'Every week below is rebuilt with the same selection rule as the Monday email: newly listed as jointly bullish last week, at most eight names, and the previous joint bullish call beat both QQQ and SPY over the following ten sessions; settlement is ten sessions after listing. Only weeks where every selected name has settled are shown, as aggregates with no tickers, so unsettled and current names never appear here. Data as of {asof}, reconstructed from the current data files, not the original emails. Raw data: <a href="/data/followthrough.json">followthrough.json</a>, <a href="/data/consensus-history.json">consensus-history.json</a>; past issues are in the <a href="/en/newsletter/">newsletter archive</a>.',
    'archive_total': 'Cumulative sample: {weeks} weeks (issues) and {n} listings, averaging {qqq} versus QQQ and {spy} versus SPY, with {both} beating both indexes. The sample is still only a few issues, not a long-run win rate.',
    'archive_note': 'Honestly, the sample is still small: a handful of weeks, at most eight listings each, and early weeks tracked fewer accounts than today (the sample issue alone grew from 84 to 239), so do not read a few weeks as a long-run win rate. The rebuild uses today\'s data files: a previous call that had not settled yet at listing time is counted with its settled result now, so the rebuilt list can differ from the email actually sent that week. The filter does not promise future outperformance — the sample report above includes a week that lagged across the board. Not investment advice.',
    'paid_h': 'Paid content (subscribers see it all now)',
    'paid_intro': 'USD 5/month. The weekly brief is emailed on Monday at 09:00 Hong Kong time, and subscribers can also see it all here now. Paid includes:<br>• Price check: weekly moves in QQQ/SOX and key stocks, and whether sentiment and price agree or diverge<br>• Stock-by-stock results: returns for the previous issue names versus QQQ/SPY, plus all settled results with account counts<br>• Potential watchlist: up to eight names, with how much they beat the benchmarks last time<br>• Holdings comparison: bullish/bearish split and change for up to eight of your holdings<br>• Quotes with original-post links: what bloggers said, tap through to the source<br>• Next-week thresholds: earnings dates and sentiment-change markers, checked against next issue<br>Enter your payment email to verify your subscription.',
    'paid_hold_label': 'Your holdings, up to eight (optional; saved holdings are used if blank)',
    'paid_hold_ph': 'Tickers, comma-separated',
    'paid_btn': 'Verify email and show all paid content',
    'paid_loading': 'Verifying your subscription and generating content…',
    'paid_denied': 'No active subscription for this email. Use the email you paid with, or subscribe for USD 5/month and try again.',
    'paid_error': 'Paid content could not be loaded. Try again later.',
    'paid_brief_h': 'Monday brief (auto-generated)',
    'paid_watch_h': 'Filtered watchlist — names to watch',
    'paid_hold_h': 'Holdings comparison',
    'paid_hist_h': 'History (latest 14 consensus days)',
    'paid_settled_h': 'All settled results ({n} names)',
    'paid_asof': 'Data as of {date}',
    'paid_new_week': 'Newly listed this week so far: {bull} jointly bullish, {bear} jointly bearish.',
    'paid_most_bull': 'Most agreed bullish',
    'paid_most_bear': 'Most agreed bearish',
    'paid_most_divided': 'Most divided',
    'paid_counts_na': 'Account counts are not checked yet, so no most-agreed name is shown.',
    'paid_vs_weekago': 'Versus {date}:',
    'paid_added': 'added',
    'paid_dropped': 'dropped',
    'paid_watch_rule': 'Rule: newly listed as jointly bullish this week so far, and the previous joint bullish call beat both QQQ and SPY over ten sessions. At most eight. For comparing with your holdings, not a buy list.',
    'paid_watch_empty': 'No name passes the filter this week so far, so none is listed.',
    'paid_listed': 'listed {date}',
    'paid_prev': 'previous joint bullish call ({date} signal), ten sessions',
    'paid_hold_empty': 'No holdings entered. Enter up to eight above and verify again to compare them name by name.',
    'paid_status_none': 'not listed as jointly bullish, bearish or split this issue',
    'paid_newly': 'newly listed {date} this week',
    'paid_not_newly': 'not newly listed this week',
    'paid_days14': 'latest 14 consensus days: bullish {bull} days, bearish {bear} days',
    'paid_last_bull': 'last settled joint bullish',
    'paid_last_bear': 'last settled joint bearish',
    'paid_no_record': 'no settled record',
    'paid_repeat_bull': 'Repeat listings, jointly bullish (days)',
    'paid_repeat_bear': 'Repeat listings, jointly bearish (days)',
    'paid_streak': '{n} days in a row',
    'paid_settled_summary': 'Latest settled week: {n} listings, average {qqq} versus QQQ, average {spy} versus SPY, {hit} beat both indexes.',
    'paid_note': 'Auto-generated from the latest data. Not investment advice; neither the email nor this page says buy or sell.',
    'count': '{n} accounts',
}


def page(template, text, accounts, scorecard, summary_table='', archive='', holdings_preview=''):
    html = template
    for key, value in text.items():
        if key in ('lang',):
            continue
        html = html.replace('{{' + key + '}}', value)
    html = html.replace('{{lang}}', text['html_lang'])
    html = html.replace('{{accounts}}', str(accounts))
    html = html.replace('{{scorecard}}', scorecard)
    html = html.replace('{{summary_table}}', summary_table)
    html = html.replace('{{archive}}', archive)
    html = html.replace('{{holdings_preview}}', holdings_preview)
    return html


def with_zh_redirect(html):
    """Root /weekly/ always goes to /zh/weekly/. Not the language-detect script."""
    if '</head>' not in html:
        raise SystemExit('weekly template has no </head>')
    return html.replace('</head>', REDIRECT + '</head>', 1)


def write(path, html):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(html)
    print(path)


def dedupe_sitemap(sm):
    """One <url> per <loc>; the last copy wins."""
    found = []
    for m in re.finditer(r'\s*<url>.*?</url>', sm, flags=re.S):
        loc = re.search(r'<loc>([^<]*)</loc>', m.group())
        found.append((m, loc.group(1) if loc else None))
    last = {}
    for i, (_, loc) in enumerate(found):
        if loc is not None:
            last[loc] = i
    out, pos = [], 0
    for i, (m, loc) in enumerate(found):
        if loc is not None and last[loc] != i:
            out.append(sm[pos:m.start()])
            pos = m.end()
    out.append(sm[pos:])
    return ''.join(out)


def now_hkt():
    return datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%dT%H:%M:%S+08:00')


def sitemap():
    """Add only the ZH weekly URL. lastmod matches support.py when the bare
    root row is present (publish_extras.py stamps it during Update site).
    """
    path = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.exists(path):
        return
    sm = open(path, encoding='utf-8').read()
    root = re.search(r'<loc>' + re.escape(SITE) + r'</loc><lastmod>([^<]+)', sm)
    prev = re.search(r'<loc>' + re.escape(SITE) + r'zh/weekly/</loc><lastmod>([^<]+)</lastmod>', sm)
    if root:
        last = root.group(1)
    elif prev:
        last = prev.group(1)
    else:
        last = now_hkt()
    sm = re.sub(
        r'\s*<url><loc>' + re.escape(SITE) + r'(?:(?:zh|en|ko)/)?weekly/</loc>.*?</url>',
        '', sm, flags=re.S)
    alt = (
        f'<xhtml:link rel="alternate" hreflang="zh-Hant" href="{SITE}zh/weekly/"/>'
        f'<xhtml:link rel="alternate" hreflang="en" href="{SITE}en/weekly/"/>'
        f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}zh/weekly/"/>'
    )
    rows = (
        f'\n  <url><loc>{SITE}zh/weekly/</loc><lastmod>{last}</lastmod>'
        f'<changefreq>monthly</changefreq>{alt}</url>'
        f'\n  <url><loc>{SITE}en/weekly/</loc><lastmod>{last}</lastmod>'
        f'<changefreq>monthly</changefreq>{alt}</url>'
    )
    sm = re.sub(r'\s*</urlset>\s*$', rows + '\n</urlset>\n', sm, count=1)
    sm = dedupe_sitemap(sm)
    if not sm.endswith('\n'):
        sm += '\n'
    open(path, 'w', encoding='utf-8').write(sm)
    print('sitemap weekly')


def check(html, root_html, en_html, accounts):
    if '畎' in html or '畎' in en_html:
        raise SystemExit('weekly page still has 畎; use 畀')
    for doc in (html, en_html):
        if doc.count('<h1') != 1:
            raise SystemExit('weekly page must have one h1')
        cta = re.search(r'<a\b[^>]*\bhref="' + re.escape(PAYMENT_LINK) + r'"[^>]*>', doc)
        if not cta:
            raise SystemExit('weekly CTA must use the Stripe Payment Link')
        if 'target=' in cta.group(0):
            raise SystemExit('weekly CTA must be a same-tab subscribe link')
        missed = re.findall(r'\{\{[a-z0-9_]+\}\}', doc)
        if missed:
            raise SystemExit('weekly page has unfilled placeholders: ' + ', '.join(missed))
        for bad in FORBIDDEN:
            if bad in doc:
                raise SystemExit('weekly page must not contain ' + bad)
        if 'https://crowdtape-newsletter.vercel.app/api/paid' not in doc:
            raise SystemExit('weekly page is missing the paid-content unlock endpoint')
        if 'class="ct-paid-form"' not in doc:
            raise SystemExit('weekly page is missing the paid-content unlock form')
        if 'action="https://crowdtape-newsletter.vercel.app/api/subscribe"' not in doc:
            raise SystemExit('weekly page is missing the free newsletter subscribe form')
        if 'challenges.cloudflare.com/turnstile/v0/api.js' not in doc:
            raise SystemExit('weekly page is missing Turnstile')
        if 'data-sitekey="0x4AAAAAAF1CD19oqPdgLqWt"' not in doc:
            raise SystemExit('weekly page is missing the Turnstile sitekey')
        if 'name="src" value="weekly"' not in doc:
            raise SystemExit('weekly subscribe form must set src=weekly')
        form_at = doc.find('class="ct-news"')
        cta_at = doc.find('class="lead-cta"')
        mail_at = doc.find('id="book-mail"')
        if not (0 <= cta_at < form_at < mail_at):
            raise SystemExit('free newsletter form must sit after the paid CTA and before the holdings form')
    if f'{accounts} 個' not in html:
        raise SystemExit('Chinese weekly page is missing the tracked account count')
    if f'{accounts} accounts' not in en_html:
        raise SystemExit('English weekly page is missing the tracked account count')
    if '/en/weekly/' not in html or '/zh/weekly/' not in en_html:
        raise SystemExit('weekly pages must link to each other')
    if '對倉' in html or '對倉' in en_html:
        raise SystemExit('subscription name is no longer 對倉')
    if '潛力觀察' not in html or 'names to watch' not in en_html:
        raise SystemExit('weekly page is missing the subscription name')
    if html.find('class="wk-get"') > html.find('class="lead-cta"'):
        raise SystemExit('what you get must sit above the subscribe button')
    if '你會收到' not in html or 'What you get' not in en_html:
        raise SystemExit('weekly page must say what the subscriber gets')
    if '不是另買一份' not in html or 'not a second purchase' not in en_html:
        raise SystemExit('one subscription must include the brief')
    if '<a class="btn"' in html.split('id="settled"')[-1].split('id="this-week"')[0]:
        raise SystemExit('do not put the subscribe button inside a stock row')
    if '今日共識名單免費' not in html or "Today's consensus list is free" not in en_html:
        raise SystemExit('weekly lead must use the approved hero copy')
    if '唔係業績承諾' not in html or 'not a performance promise' not in en_html:
        raise SystemExit('weekly lead must say the rule is not a performance promise')
    if '已結算成績（最近一週）' not in html or 'Settled results (latest week)' not in en_html:
        raise SystemExit('weekly page missing settled summary title')
    if '列入唔等於下次會再升' not in html or 'does not mean it will rise next time' not in en_html:
        raise SystemExit('weekly page missing settled summary footnote')
    if '週報・潛力觀察（已結算樣本）' not in html or 'Weekly brief and names to watch (settled sample)' not in en_html:
        raise SystemExit('weekly page missing settled sample')
    if '不是當時電郵原文' not in html or 'not the original email' not in en_html:
        raise SystemExit('settled sample must be labeled as not the original email')
    if '唔用嚟報勝率' not in html or 'not used as a win rate' not in en_html:
        raise SystemExit('settled sample must not use crowd direction as a win rate')
    if html.find('class="wk-summary"') < html.find('class="lead-cta"'):
        raise SystemExit('settled summary must sit under the subscribe button')
    if html.find('id="book-mail"') < html.find('class="wk-summary"'):
        raise SystemExit('settled summary must sit above the holdings form')
    if html.count('$____') != 8 or en_html.count('$____') != 8:
        raise SystemExit('weekly page must keep eight redacted name slots')
    for doc in (html, en_html):
        for anchor in ('href="#holdings-preview"', 'href="#settled-sample"', 'href="#track-archive"',
                       'id="holdings-preview"', 'id="track-archive"',
                       '/data/followthrough.json', '/data/consensus-history.json'):
            if anchor not in doc:
                raise SystemExit('weekly page missing ' + anchor)
        if doc.find('id="holdings-preview"') > doc.find('class="lead-cta"'):
            raise SystemExit('holdings preview must sit above the subscribe button and generic pitch')
        if doc.find('href="#settled-sample"') > doc.find('class="lead-cta"'):
            raise SystemExit('sample report link must sit near the top, above the subscribe button')
    if '範例持倉' not in html or 'Example holdings' not in en_html:
        raise SystemExit('holdings preview must be labelled as example holdings')
    if '不會出售' not in html or 'never sold' not in en_html:
        raise SystemExit('holdings privacy note missing')
    if '範例：一隻點入選、點結算' not in html or 'Sample: how one name got in' not in en_html:
        raise SystemExit('worked sample example missing')
    if '冇目標價、冇止蝕位' not in html or 'no price target and no stop-loss' not in en_html:
        raise SystemExit('worked example must say there is no target or stop-loss')
    for marker in ('id="why-subscribe"', '週一十分鐘', '約每日 USD 0.17', '/zh/newsletter/', '累積樣本'):
        if marker not in html:
            raise SystemExit('weekly page missing ' + marker)
    for marker in ('id="why-subscribe"', 'Ten minutes on Monday', 'about USD 0.17 a day', '/en/newsletter/', 'Cumulative sample'):
        if marker not in en_html:
            raise SystemExit('English weekly page missing ' + marker)
    if REDIRECT not in root_html:
        raise SystemExit('root weekly redirect missing')


def main():
    os.chdir(ROOT)
    accounts = account_count()
    template = open(os.path.join(ROOT, 'tools', 'weekly.html'), encoding='utf-8').read()
    settled = public_settled()
    zh = page(template, ZH, accounts, scorecard_html(ZH, settled), summary_table_html(ZH, settled),
              archive_html(ZH), holdings_preview_html(ZH))
    en = page(template, EN, accounts, scorecard_html(EN, settled), summary_table_html(EN, settled),
              archive_html(EN), holdings_preview_html(EN))
    root_html = with_zh_redirect(zh)
    check(zh, root_html, en, accounts)
    write('zh/weekly/index.html', zh)
    write('en/weekly/index.html', en)
    write('weekly/index.html', root_html)
    inject_homepage_tables(settled)
    sitemap()
    print('accounts', accounts)


if __name__ == '__main__':
    main()
