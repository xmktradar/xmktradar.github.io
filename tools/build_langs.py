"""Step 10: build the language versions /zh/ and /en/ from index.html (the Chinese master).
Korean (/ko/) was removed 2026-10-27; tools/ko_redirect.py sends old /ko/ links to /en/.

- Fixed text: i18n/<lang>.json, {"ui": {"中文片段": "translation"}, "data": {"中文": "translation"},
  "meta": {"image_alt": "..."}}. i18n/zh.json lists the Chinese UI texts (python3 tools/build_langs.py --extract).
  "ui" replaces text in the page code (longest first); "data" replaces whole strings in the data block
  (category names, roles and the like). A missing file or entry leaves the Chinese text in place.
- Changing content: English posts show en_summary with the original X text behind "See original"
  (posts without en_summary show the original text).
  summaries_<lang>, highlights_<lang>, briefings_<lang> replace the Chinese ones when present.
- Parts wrapped in <!-- zh-only --> ... <!-- /zh-only --> in index.html stay on /zh/ only and are
  left out of /en/ (the Futu invite box: only Hong Kong residents can use it).
- Every version gets <html lang>, canonical, hreflang, the language switch and absolute asset paths.
- index.html itself gets the same switch and hreflang. On thecrowdtape.com and github.io it always
  sends visitors to /zh/ (query and hash kept), not to a language-detected /en/. The hostname guard
  leaves local previews on the master. GitHub Pages cannot emit a real HTTP 301; Engineering Lead
  adds that at the edge. x-default hreflang is https://thecrowdtape.com/zh/.
- The robot stock-picking page was deleted on 2026-10-27 (Tim). /robot.html, /zh/robot.html and /en/robot.html are
  kept as tiny noindex pages that send old links to /zh/ and /en/, and leave the sitemap.
- Lighter pages: each version carries only the last LITE_DAYS of daily closes (plus the first one, for
  the one-year change) and no intraday lines; the stock page loads px/<ticker>.json (full closes and
  intraday) when opened. Account info and avatars nobody in the data refers to, and any leftover
  ko_summary, are left out. index.html keeps everything: the pipeline reads it.
  The served master is often already slim (prices live in px/, older posts in data/dash/). Rebuilding
  from that master keeps each language page's existing slim blob and its stock-index block, and an
  empty price map does not delete px/.
"""
import copy
import glob
import json
import os
import re
import sys
from datetime import date, timedelta

from sitedata import BLOCK, notice, read_json

SITE = 'https://thecrowdtape.com/'
# og image links: current SITE, or the old GitHub Pages host on pages not yet rebuilt
OG_HOST = '(?:' + re.escape(SITE) + '|https://xmktradar\\.github\\.io/)'
LANGS = {'zh': ('zh-Hant', '中'), 'en': ('en', 'EN')}
CONTENT = ('summaries', 'highlights', 'briefings')
MARK = '<!-- lang-head -->'
ZH_ONLY = re.compile(r'<!-- zh-only -->.*?<!-- /zh-only -->', re.S)
# stock_pages.js injects a Chinese row here; drop it so each language page is clean until that step re-injects.
STOCK_INDEX = re.compile(r'<!-- (stock|account)-index -->.*?<!-- \1-index -->', re.S)  # stock_pages.js / account_pages.js rows
HOT_TOP = re.compile(r'<!-- hot-top -->.*?<!-- hot-top -->', re.S)  # 熱門個股 row under the hero, also from stock_pages.js
LITE_DAYS = 45  # covers the 28-day change, sparklines and the monthly view
PX_DIR = 'px'

EN_FONTS = ('<style id="en-latin-fonts">html[lang="en"]{'
            '--f-body:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,"Noto Sans TC","PingFang TC",sans-serif!important;'
            '--f-display:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,"Noto Sans TC","PingFang TC",sans-serif!important}</style>')
# Alignment v3 (2026-12-29): one left axis. Injected into <head> by add_chrome on
# every rebuild; do not rely on a copy in generated index.html (regeneration wipes it).
ALIGN3_CSS = '''/* alignment v3 2026-12-29: real DOM, one left axis (wrap 1180) */
header.top .wrap.ap-bar{display:flex!important;flex-wrap:wrap!important;align-items:center!important;gap:0 16px!important;padding-block:8px!important}
header.top .ap-slim{display:contents!important}
header.top .ap-logo{order:1!important;flex:none!important}
header.top .ap-r{order:2!important;margin-left:auto!important;flex:none!important;display:flex!important;align-items:center!important}
header.top nav.tabs{order:3!important;flex:1 1 100%!important;width:100%!important;justify-content:flex-start!important;flex-wrap:nowrap!important;overflow-x:auto!important;scrollbar-width:none;padding:4px 0 2px!important}
.ap-hero{text-align:left!important}
.ap-hero>.wrap{display:block!important}
.ap-hero .ap-eyebrow,.ap-hero .ap-h,.ap-hero .ap-sub{max-width:880px!important;margin-left:0!important;margin-right:auto!important;text-align:left!important}
.ap-hero .ap-cta{display:flex!important;justify-content:flex-start!important;flex-wrap:wrap!important;max-width:880px!important;margin-left:0!important}
.ap-hero #hero-live.ap-live{width:100%!important;max-width:none!important;margin:22px 0 0!important;box-sizing:border-box!important;text-align:left!important}
#hero-live ol.ap-cards{display:grid!important;grid-template-columns:repeat(6,minmax(0,1fr))!important;gap:12px!important;padding:0!important;margin:0!important;list-style:none!important;width:100%!important;box-sizing:border-box!important}
#hero-live ol.ap-cards>li.ap-card{grid-column:span 2!important;padding:16px!important;box-sizing:border-box!important;text-align:left!important;min-width:0!important}
#hero-live ol.ap-cards>li.ap-card:nth-child(4),#hero-live ol.ap-cards>li.ap-card:nth-child(5){grid-column:span 3!important}
@media(max-width:640px){#hero-live ol.ap-cards{grid-template-columns:repeat(2,minmax(0,1fr))!important}#hero-live ol.ap-cards>li.ap-card{grid-column:span 1!important}#hero-live ol.ap-cards>li.ap-card:nth-child(5){grid-column:span 2!important}}
section.promo-foot.wrap{display:block!important}
section.promo-foot nav.wrap.ap-promo{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:16px!important;width:100%!important;max-width:none!important;padding-inline:0!important;box-sizing:border-box!important}
@media(max-width:640px){section.promo-foot nav.wrap.ap-promo{grid-template-columns:1fr!important}}
section.promo-foot aside.donate{display:grid!important;grid-template-columns:minmax(0,1fr) 220px!important;gap:8px 24px!important;align-items:center!important;width:100%!important;max-width:none!important;margin:12px 0!important;box-sizing:border-box!important}
section.promo-foot aside.donate .donate-tag{grid-column:1/-1!important;justify-self:start!important}
section.promo-foot aside.donate .donate-qrs{width:220px!important;max-width:220px!important;margin:0!important;justify-self:end!important}
section.promo-foot aside.donate .donate-qr img{width:100%!important;max-width:180px!important;height:auto!important}
section.promo-foot aside.donate .donate-note{grid-column:1/-1!important}
section.promo-foot aside.contact{width:100%!important;max-width:none!important;margin:12px 0!important;box-sizing:border-box!important}
@media(max-width:640px){section.promo-foot aside.donate{grid-template-columns:minmax(0,1fr)!important}section.promo-foot aside.donate .donate-qrs{justify-self:center!important}}
.wrap.foot{display:block!important;text-align:left!important}
body p,body li{text-align:left!important;text-justify:auto!important}
/* alignment final 2026-12-29 */
.ap-hero .ap-cta{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:12px!important;max-width:none!important;width:100%!important}
.ap-hero .ap-cta .ap-btn{display:flex!important;align-items:center!important;justify-content:flex-start!important;text-align:left!important;min-width:0!important;width:100%!important;box-sizing:border-box!important;padding-inline:18px!important}
@media(max-width:760px){.ap-hero .ap-cta{grid-template-columns:1fr!important}}
.hl-big,.hl-big .v,.hl-big .l{text-align:left!important}
.hl-big .v,.hl-big .l{display:block!important}
.hl-big.inline{justify-content:flex-start!important}
section.promo-foot.wrap,.wrap.foot{max-width:1180px!important;margin-inline:auto!important;box-sizing:border-box!important}
section.promo-foot aside.donate{grid-template-columns:minmax(0,1fr) 260px!important}
section.promo-foot aside.donate .donate-body{max-width:none!important;width:100%!important}
section.promo-foot aside.donate .donate-qrs{width:260px!important;max-width:260px!important;justify-self:end!important}
section.promo-foot aside.donate .donate-qr{width:100%!important;box-sizing:border-box!important}
section.promo-foot aside.donate .donate-qr img{width:100%!important;max-width:220px!important}
@media(max-width:640px){section.promo-foot aside.donate{grid-template-columns:minmax(0,1fr)!important}section.promo-foot aside.donate .donate-qrs{justify-self:center!important}}

/* alignment v5 2026-12-29 donate/footer axis: aside#donate is sibling of section.promo-foot, not inside it */
body>aside#donate.donate,aside#donate.donate{width:calc(100% - 32px)!important;max-width:1148px!important;margin:12px auto!important;box-sizing:border-box!important;display:grid!important;grid-template-columns:minmax(0,1fr) 260px!important;gap:8px 24px!important;align-items:center!important}
aside#donate.donate>.donate-body{max-width:none!important;width:100%!important;min-width:0!important}
aside#donate.donate>.donate-qrs{width:260px!important;max-width:260px!important;margin:0!important;justify-self:end!important;display:grid!important;grid-template-columns:minmax(0,1fr)!important}
aside#donate.donate .donate-qr{width:100%!important;box-sizing:border-box!important;align-items:center!important;text-align:center!important}
aside#donate.donate .donate-qr img{width:100%!important;max-width:220px!important;height:auto!important;margin-inline:auto!important}
section#promo-foot.promo-foot.wrap,footer#foot.wrap.foot{width:100%!important;max-width:1180px!important;margin-inline:auto!important;box-sizing:border-box!important;padding-inline:16px!important}
@media(max-width:640px){aside#donate.donate{grid-template-columns:minmax(0,1fr)!important}aside#donate.donate>.donate-qrs{justify-self:center!important}}
/* alignment v5 2026-12-29 weekly table/badge */
body .wrap table.wk-sum{table-layout:fixed!important;width:100%!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) th,body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) td{width:20%!important;box-sizing:border-box!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) th:first-child,body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) td:first-child{text-align:left!important;padding-left:6px!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) th:not(:first-child),body .wrap table.wk-sum:has(>thead>tr>th:nth-child(5)) td:not(:first-child){text-align:right!important;padding-right:14px!important;font-variant-numeric:tabular-nums!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(1),body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(1){width:46%!important;text-align:left!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(2),body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(2){width:18%!important;text-align:center!important}
body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(3),body .wrap table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(3){width:36%!important;text-align:center!important}
#holdings-preview h2 .wk-ex-label,.wk-get h2 .wk-ex-label{display:inline-block!important;vertical-align:middle!important;transform:translateY(4px)!important;line-height:1.5!important;margin-left:8px!important}

/* alignment v6 2026-12-29 footer one axis: donate/contact/news all 1148 (1180 wrap - 32) */
body>aside#donate.donate,body>aside#contact.contact,body>form.ct-news{width:calc(100% - 32px)!important;max-width:1148px!important;margin:12px auto!important;box-sizing:border-box!important}
/* alignment v6 2026-12-29 weekly brute-force table/badge */
body table.wk-sum{table-layout:fixed!important;width:100%!important}
body table.wk-sum th:nth-child(1),body table.wk-sum td:nth-child(1){text-align:left!important}
body table.wk-sum th:nth-child(n+2),body table.wk-sum td:nth-child(n+2){text-align:right!important;padding-right:14px!important;font-variant-numeric:tabular-nums!important}
body table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(n+2),body table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(n+2){text-align:center!important;padding-right:6px!important}
#holdings-preview h2 .wk-ex-label,.wk-get h2 .wk-ex-label{display:inline-block!important;vertical-align:middle!important;transform:translateY(11px)!important;line-height:1.2!important;margin-left:8px!important}
'''
ALIGN7_CSS = '''/* alignment v7 2026-12-29 real DOM + end-of-body: footer cards are div#m-rest children, not body children */
html body div#m-rest>aside#donate.donate,html body div#m-rest>aside#contact.contact,html body div#m-rest>form#ct-news-home.ct-news{width:calc(100% - 32px)!important;max-width:1148px!important;margin:12px auto!important;box-sizing:border-box!important}
html body div.wrap main table.wk-sum,html body div#m-rest table.wk-sum{table-layout:fixed!important;width:100%!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) th,html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) td,html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) th,html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) td{width:20%!important;box-sizing:border-box!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) th:first-child,html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) td:first-child,html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) th:first-child,html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) td:first-child{text-align:left!important;padding-left:6px!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) th:not(:first-child),html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(5)) td:not(:first-child),html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) th:not(:first-child),html body div#m-rest table.wk-sum:has(>thead>tr>th:nth-child(5)) td:not(:first-child){text-align:right!important;padding-right:14px!important;font-variant-numeric:tabular-nums!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(1),html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(1){width:46%!important;text-align:left!important;box-sizing:border-box!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(2),html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(2){width:18%!important;text-align:center!important;box-sizing:border-box!important}
html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) th:nth-child(3),html body div.wrap main table.wk-sum:has(>thead>tr>th:nth-child(3):last-child) td:nth-child(3){width:36%!important;text-align:center!important;box-sizing:border-box!important}
html body div.wrap main section#holdings-preview.wk-get h2 span.wk-ex-label,html body div.wrap main section.wk-get h2 span.wk-ex-label{display:inline-block!important;vertical-align:middle!important;transform:translateY(11px)!important;line-height:1.2!important;margin-left:8px!important}
/* alignment v9 2026-12-29 proof/paid/taste/share full width same axis */
html body section#settled-summary.wk-summary{width:100%!important;max-width:none!important;margin:22px 0 0!important;box-sizing:border-box!important;text-align:left!important}
html body section#settled-summary.wk-summary>p,html body section#settled-summary.wk-summary>div{max-width:none!important;width:100%!important;box-sizing:border-box!important}
html body section#settled-summary .wk-paywall a[href*="buy.stripe.com"]{display:inline-flex!important;align-items:center!important;background:var(--accent,#2d48c9)!important;color:#fff!important;border:1px solid var(--accent,#2d48c9)!important;border-radius:999px!important;padding:14px 26px!important;margin:8px 0 4px!important;font:600 17px/1.25 var(--f-body)!important;text-decoration:none!important;box-shadow:0 6px 18px rgba(45,72,201,.28)!important}
html body section#settled-summary p.ct-taste{display:flex!important;flex-wrap:wrap!important;align-items:center!important;gap:10px 14px!important;margin:14px 0!important}
html body section#settled-summary p.ct-taste>a{font-size:14.5px!important}
html body section#settled-summary button.ct-share-card{width:auto!important;min-width:0!important;max-width:none!important;padding:8px 16px!important;margin:0!important;border-radius:999px!important;background:transparent!important;box-shadow:none!important;font-size:13.5px!important;line-height:1.3!important;cursor:pointer!important}
@media(max-width:640px){html body section#settled-summary .wk-paywall a[href*="buy.stripe.com"]{width:100%!important;justify-content:center!important;box-sizing:border-box!important}}
/* alignment v10 2026-12-30 mobile: restore m-pin fixed nav (v3 display:contents broke it), cards full-width, pagination below header */
@media(max-width:734px){
html.m-pin body header.top .ap-slim{display:flex!important;position:fixed!important;top:0!important;left:0!important;right:0!important;z-index:70!important;flex-wrap:nowrap!important;align-items:center!important;gap:4px!important;box-sizing:border-box!important;min-height:calc(48px + env(safe-area-inset-top,0px))!important;padding:env(safe-area-inset-top,0px) 10px 0!important;background:var(--navbg,#fbfbfd)!important;border-bottom:1px solid var(--line,#e3e3e8)!important;overflow:visible!important}
html.m-pin body header.top .wrap.ap-bar{height:0!important;min-height:0!important;padding:0!important;overflow:visible!important}
html.m-pin body .ap-slim .ap-logo{order:0!important;flex:1 1 auto!important;min-width:0!important;display:flex!important;align-items:center!important;gap:6px!important;overflow:hidden!important}
html.m-pin body .ap-slim .ap-logo .brand{white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;font-size:17px!important}
html.m-pin body .ap-slim .ap-r{order:0!important;flex:0 0 auto!important;margin-left:auto!important;display:flex!important;align-items:center!important;gap:2px!important}
html.m-pin body #m-rest>nav.tabs{display:flex!important;flex-wrap:wrap!important;gap:8px!important;width:auto!important;flex:none!important;overflow:visible!important;padding:8px 16px 10px!important;justify-content:flex-start!important;position:relative!important;z-index:1!important}
html body .bk-top{position:static!important;z-index:auto!important;margin-top:14px!important;scroll-margin-top:calc(var(--slim-h,48px) + 8px)!important;flex-wrap:wrap!important}
html body #view{scroll-margin-top:calc(var(--slim-h,48px) + 8px)!important}
html,body{overflow-x:hidden!important;max-width:100%!important}
.ap-hero>.wrap,.wrap{box-sizing:border-box!important;max-width:100%!important}
#hero-live ol.ap-cards{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}
#hero-live ol.ap-cards>li.ap-card{grid-column:span 1!important;min-width:0!important;overflow:visible!important;padding:14px!important}
#hero-live ol.ap-cards>li.ap-card:nth-child(5){grid-column:span 2!important}
#hero-live .ap-card .ap-live-tk,#hero-live .ap-card .ap-live-side,#hero-live .ap-card .ap-live-counts{display:block!important;min-width:0!important;overflow-wrap:anywhere!important;line-height:1.35!important}
.ap-vs{gap:16px!important}.ap-vs b{font-size:48px!important}
}
@media(max-width:560px){
#hero-live ol.ap-cards{grid-template-columns:minmax(0,1fr)!important}
#hero-live ol.ap-cards>li.ap-card,#hero-live ol.ap-cards>li.ap-card:nth-child(4),#hero-live ol.ap-cards>li.ap-card:nth-child(5){grid-column:span 1!important;width:100%!important}
}
/* alignment v12 2026-12-30 stock conclusion: v11 required #dive ancestor, but static stock pages strip ids and have no #dive, so lower duplicate card stayed 1-column narrow overflowing; match any grid */
html body .grid>section.panel:has(>.ap-vs){grid-column:1/-1!important;min-width:0!important;box-sizing:border-box!important;overflow:visible!important}
html body .grid>section.panel:has(>.ap-vs) .ap-vs{flex-wrap:wrap!important;gap:12px 28px!important;min-width:0!important}
html body .grid>section.panel:has(>.ap-vs) .ap-vs>div{min-width:0!important}
html body .grid>section.panel:has(>.ap-vs) .ap-vs b{font-size:clamp(44px,8vw,64px)!important;white-space:nowrap!important}
html body .grid>section.panel:has(>.ap-vs) .ap-vs span{display:block!important;white-space:nowrap!important}
html body .ct-concl{box-sizing:border-box!important;width:calc(100% - 32px)!important;max-width:1148px!important;margin:8px auto 0!important;overflow:visible!important}
html body .ct-concl .ct-vs{flex-wrap:wrap!important;gap:12px 28px!important}
html body .ct-concl .ct-vs b{font-size:clamp(44px,8vw,56px)!important;white-space:nowrap!important}
html body .ct-concl .ct-vs span{display:block!important;white-space:nowrap!important}
'''
SWITCH_CSS = ('.lang-sw{display:flex;gap:4px;margin:6px 0 2px}.lang-sw a{font:600 12.5px/1 var(--f-body);'
              'padding:5px 10px;border:1px solid var(--line);border-radius:999px;color:var(--muted);'
              'text-decoration:none;background:var(--surface)}.lang-sw a[aria-current]{color:var(--accent);'
              'border-color:var(--accent);background:var(--accent-soft)}'
              # English labels run longer than Chinese: let event tags wrap on phones
              '#dive>.lang-sw{position:static;justify-content:flex-start;margin:8px 16px 4px;clear:both}'
              '@media(max-width:600px){.flag{white-space:normal;max-width:100%;flex-wrap:wrap}.tk:has(.flag){white-space:normal!important;max-width:100%}html:not([lang^=zh]) td:not(:first-child) .note{white-space:normal}}'
              '/* alignment 2026-12-29 */''body p,body li{text-align:left!important;text-justify:auto}''nav,.site-nav,.lang-sw{align-items:center!important}.site-nav a,.lang-sw a{display:inline-flex;align-items:center;min-height:32px;line-height:1.2}''table{table-layout:fixed;max-width:100%}th,td{vertical-align:middle}td:not(:first-child),th:not(:first-child){text-align:center}''input[type=email],button{min-height:44px}img{max-width:100%}')


CJ = '\u3000-\u303f\u3400-\u9fff\uff00-\uffef'
RUN = re.compile(r'[%s](?:[^<>`\'"\n{}$\\|]*[%s）」』])?' % (CJ, CJ))


def fragments(code):
    """(start, end, text) for every run of Chinese UI text in the page code: HTML text, string pieces
    between ${...}, attribute values. Comments and regular expressions (code logic) are skipped."""
    c = blank_comments(code)
    made = set(re.findall(r"(?:return\s*|[{,]\s*l:)'([^'\n]{1,40})'", c))  # labels the code itself returns and compares
    out = []
    for m in RUN.finditer(c):
        a, b = m.start(), m.end()
        while b > a and c[b - 1] == ' ':
            b -= 1
        t = c[a:b]
        if not re.search('[\u4e00-\u9fff]', t):
            continue
        if (a and c[a - 1] in '/|(') or c[b:b + 1] in ('|', ')', '/'):
            continue  # inside a regular expression
        if (c[b:b + 2] == "':" and c[a - 2:a] in ("{'", ",'")) or (re.search(r"[!=]==\s*'$", c[max(0, a - 6):a]) and t not in made):
            continue  # a lookup key or a value the code compares with data, not display text
        out.append((a, b, t))
    return out


def code_values(code):
    """Chinese strings the page code compares with data values ('睇好':..., x==='負面新聞'): keep them in the data."""
    made = set(re.findall(r"(?:return\s*|[{,]\s*l:)'([^'\n]{1,40})'", code))
    found = re.findall(r"[{,]'([^'\n]{1,40})':", code) + re.findall(r"[!=]==\s*'([^'\n]{1,40})'", code)
    return {x for x in found if re.search('[\u4e00-\u9fff]', x) and x not in made}


PUNCT = {'（': ' (', '）': ')', '：': ': ', '，': ', ', '；': '; ', '、': ', ', '。': '. ', '「': '“', '」': '”',
         '・': ' · ', '＋': '+', '／': ' / ', '｜': ' | '}


def blank_comments(code):
    def blank(m):
        return re.sub(r'[^\n]', ' ', m.group())
    c = re.sub(r'<!--.*?-->', blank, code, flags=re.S)
    c = re.sub(r'/\*.*?\*/', blank, c, flags=re.S)
    return re.sub(r'(?m)(^|[\s;{}),])//[^\n]*', lambda m: m.group(1) + ' ' * (len(m.group()) - len(m.group(1))), c)


def translate(code, ui):
    if not ui:
        return code
    parts, last = [], 0
    for a, b, t in fragments(code):
        if t in ui:
            parts += [code[last:a], ui[t]]
            last = b
    code = ''.join(parts) + code[last:]
    # Chinese punctuation left between translated pieces (outside comments and regular expressions)
    c, parts, last = blank_comments(code), [], 0
    for m in re.finditer('[%s]' % ''.join(PUNCT), c):
        a = m.start()
        if c[a - 1:a] in '[|/(' or c[a + 1:a + 2] in ']|/':
            continue
        parts += [code[last:a], PUNCT[m.group()]]
        last = a + 1
    return ''.join(parts) + code[last:]


def localize_news(html, lang):
    """Newsletter forms follow the page language (data-lang and the hidden lang field)."""
    def one(form):
        block = form.group(0)
        block = re.sub(r'\bdata-lang="[^"]*"', f'data-lang="{lang}"', block, count=1)
        block = re.sub(r'(name="lang"\s+value=")[^"]*"', rf'\g<1>{lang}"', block, count=1)
        return block
    return re.sub(r'<form\b[^>]*\bct-news\b[^>]*>.*?</form>', one, html, flags=re.S)


def lang_pick_js(storage_expr):
    """JS that sets `l` from localStorage, else referrer /en|/zh, else the browser language.
    Unknown languages fall back to English. A stored "ko" (removed 2026-10-27) counts as unset.
    Repo-root redirects do not call this. / and the unprefixed stubs always go to /zh/."""
    return (f'var l;try{{l={storage_expr}}}catch(_){{}}if(l!=="zh"&&l!=="en")l=0;'
            'if(!l){var r=document.referrer||"",m=r.match(/\/(zh|en)(?:\/|$)/);if(m)l=m[1]}'
            'if(!l){var n=(navigator.languages||[navigator.language||""]).join(",").toLowerCase();'
            'l=/^zh|,zh/.test(n)?"zh":"en"}')


def root_redirect_script(segment):
    """Hostname-guarded location.replace straight to /zh/<segment>/ (query and hash kept).

    GitHub Pages cannot emit a real HTTP 301. This script is the live-host half of the
    repo-side stand-in used by with_root_redirect. A true HTTP 301 has to be added at
    the edge by Engineering Lead. Do not add wrangler, _redirects, or Cloudflare files.
    """
    seg = segment.strip('/')
    if not re.fullmatch(r'[a-z]+(?:/[a-z]+)*', seg):
        raise ValueError(segment)
    return ('<script>(function(){if(!/(github\\.io|thecrowdtape\\.com)$/.test(location.hostname))return;'
            f'location.replace("/zh/{seg}/"+location.search+location.hash)'
            '})();</script>')


def with_root_redirect(_html, segment):
    """Thin repo-root document that always goes to /zh/<segment>/.

    Callers still pass the full Chinese page. That body is not written at the
    repo-root path: the full page stays only under /zh/ and /en/. Every caller
    (about, tools, support, advertise, newsletter, earnings, checklist/earnings)
    gets this always-/zh/ stub. There is no language detect to /en/.

    GitHub Pages cannot emit a real HTTP 301. The stub is the repo-side stand-in:
    hostname-guarded location.replace (query and hash kept), a meta refresh, and
    rel=canonical to the Chinese URL. A true HTTP 301 has to be added at the edge
    by Engineering Lead. Do not add wrangler, _redirects, or Cloudflare files.
    """
    seg = segment.strip('/')
    script = root_redirect_script(seg)
    target = f'/zh/{seg}/'
    url = f'{SITE}zh/{seg}/'
    return (
        '<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex">'
        f'<link rel="canonical" href="{url}">'
        f'<meta http-equiv="refresh" content="0;url={target}">'
        '<title>The Crowd Tape</title>'
        f'{script}</head>'
        f'<body><p><a href="{target}">The Crowd Tape</a></p></body></html>\n')


def head_tags(cur):
    # Root (/) stays the Chinese master (build_langs.py reads it; no-JS crawlers still see it).
    # Canonical is /zh/. On thecrowdtape.com and github.io the master always location.replace's
    # to /zh/ (query and hash kept), not a language detect. The hostname guard leaves local
    # previews on the master. GitHub Pages cannot emit a real HTTP 301; Engineering Lead adds
    # that at the edge. x-default hreflang is /zh/ on /, /zh/ and /en/.
    # Sitemap omits the bare root (see tools/sitemap_lastmod.py). Homepage sitemap rows have
    # no x-default; do not add one.

    alt = ''.join(f'<link rel="alternate" hreflang="{LANGS[k][0]}" href="{SITE}{k}/">' for k in LANGS)
    alt += f'<link rel="alternate" hreflang="x-default" href="{SITE}zh/">'
    canon = f'<link rel="canonical" href="{SITE}{cur or "zh"}/">'
    js = ('<script>(function(){var k="ct-lang";document.addEventListener("click",function(e){'
          'var a=e.target.closest&&e.target.closest(".lang-sw a");if(!a)return;'
          'try{localStorage.setItem(k,a.dataset.lang)}catch(_){}'
          'e.preventDefault();location.href=a.getAttribute("href")+location.search+location.hash});'
          # the stock page is an overlay (#dive) that covers the header: give it its own copy of the switch
          'new MutationObserver(function(){var d=document.getElementById("dive"),n=document.querySelector("header .lang-sw");'
          'if(d&&n&&!d.querySelector(".lang-sw"))d.insertBefore(n.cloneNode(true),d.firstChild)})'
          '.observe(document.documentElement,{childList:true,subtree:true})')
    if cur in LANGS:  # remember the page language (the switch writes ct-lang; other pages read it)
        js += f';try{{localStorage.setItem(k,"{cur}")}}catch(_){{}}'
    if cur is None:  # root master: on the live hosts always go to /zh/ (not a language detect)
        js += (';function ctFixRoot(root){(root||document).querySelectorAll("a[href]").forEach(function(a){'
               'var h=a.getAttribute("href")||"";'
               'if(/^(tools|support|about|advertise|newsletter|earnings)\\//.test(h))a.setAttribute("href","/zh/"+h)})}'
               'document.addEventListener("DOMContentLoaded",function(){ctFixRoot(document)});'
               'new MutationObserver(function(){ctFixRoot(document)}).observe(document.documentElement,{childList:true,subtree:true});'
               'if(!/(github\\.io|thecrowdtape\\.com)$/.test(location.hostname))return;'
               'location.replace("/zh/"+location.search+location.hash)')
    js += '})();</script>'
    return f'{MARK}{canon}{alt}<style>{SWITCH_CSS}</style>{js}{MARK}'


def switch(cur):
    on = ' aria-current="page"'
    links = ''.join(f'<a href="/{k}/" data-lang="{k}"{on if k == (cur or "zh") else ""}>{lab}</a>'
                    for k, (_, lab) in LANGS.items())
    return f'<nav class="lang-sw" aria-label="Language">{links}</nav>'


BRAND_LD = ('"name":"The Crowd Tape","alternateName":["Crowd Tape","thecrowdtape.com"],'
            '"url":"https://thecrowdtape.com/"')
SAME_AS = ('"sameAs":["https://www.threads.com/@thecrowdtape",'
           '"https://www.facebook.com/profile.php?id=61597515485092",'
           '"https://x.com/thecrowdtape"],')


def brand_schema(s):
    """Brand entity signals (2026-12-24: brand query returned stock pages, not
    the homepage). Enrich the master WebSite/Organization JSON-LD with
    alternateName + sameAs so Google can tie the name to this site. Idempotent."""
    if 'alternateName' not in s:
        s = s.replace('"name":"The Crowd Tape","url":"https://thecrowdtape.com/"', BRAND_LD)
    if 'sameAs' not in s:
        s = s.replace('"@type":"Organization","@id":"https://thecrowdtape.com/#org",',
                      '"@type":"Organization","@id":"https://thecrowdtape.com/#org",' + SAME_AS, 1)
    return s


def improve_home(s, lang):
    """2026-12-29 review: honest proof, paid value, email taste, share CTA.
    Idempotent; runs every rebuild so generated pages keep it."""
    if 'ct-proof-note' in s:
        return s
    if lang == 'en':
        proof = ('<p class="wk-sum-note ct-proof-note">Honest read: this is one week '
                 '(74 entries). Averaging -0.8% vs $QQQ does not prove an edge, and one '
                 'week is a small sample with wide variance. We publish it anyway, '
                 'wins and losses, so you can judge the record yourself.</p>')
        paid = ('<p class="wk-paywall ct-paid-value">Paid unlocks the full settled list '
                'with the account count behind every name, plus the Monday brief with '
                'your holdings checked against the crowd. Free shows 2 names. '
                'US$1.99/month, 14-day free trial.</p>'
                '<p class="ct-taste"><a href="#ct-news-home">Not ready to pay? Get the free '
                'pre-market email taste first</a> · '
                '<button type="button" class="ct-share-card" '
                'onclick="if(navigator.share){navigator.share({title:document.title,url:location.href})}else if(navigator.clipboard){navigator.clipboard.writeText(location.href);this.textContent=\'Link copied\'}">'
                'Share this card</button></p>')
    else:
        proof = ('<p class="wk-sum-note ct-proof-note">老實講：這只是一週樣本（74 次列入），'
                 '平均相對 $QQQ -0.8%，不證明有優勢，單週波動也大。我們照樣公開，'
                 '贏輸都寫，你自己判斷這份紀錄值不值得信。</p>')
        paid = ('<p class="wk-paywall ct-paid-value">付費解鎖完整已結算名單，每檔附背後帳號數，'
                '加星期一簡報逐檔對照你的持倉。免費只看 2 檔。每月 USD 1.99，14 日免費試用。</p>'
                '<p class="ct-taste"><a href="#ct-news-home">未想付費？先免費訂閱開市前電郵試味</a> · '
                '<button type="button" class="ct-share-card" '
                'onclick="if(navigator.share){navigator.share({title:document.title,url:location.href})}else if(navigator.clipboard){navigator.clipboard.writeText(location.href);this.textContent=\'已複製連結\'}">'
                '分享這張成績卡</button></p>')
    # proof note right after settled table note, before free rows
    s, n = re.subn(r'(<div class="wk-free-rows">)', proof + r'\1', s, count=1)
    # paid value + taste/share after existing paywall paragraph
    s, m = re.subn(r'(<p class="wk-paywall">.*?</p>)', r'\1' + paid, s, count=1, flags=re.S)
    # safe weight trim: lazy-load images below the fold
    s = re.sub(r'<img (?![^>]*loading=)', '<img loading="lazy" decoding="async" ', s)
    return s


def add_chrome(s, cur):
    """Head tags and the switch; safe to run again on a page that already has them."""
    s = brand_schema(s)
    s = re.sub(re.escape(MARK) + '.*?' + re.escape(MARK), '', s, flags=re.S)
    s = re.sub(r'<link rel="canonical"[^>]*>', '', s)
    s = re.sub(r'<style id="ct-align3">.*?</style>\n?', '', s, flags=re.S)
    s = re.sub(r'<style id="ct-align7">.*?</style>\n?', '', s, flags=re.S)
    s = s.replace('</head>', head_tags(cur) + '<style id="ct-align3">\n' + ALIGN3_CSS + '\n' + ALIGN7_CSS + '\n</style></head>', 1)
    # alignment v7: repeat at end of body so it wins over body-injected
    # styles (apple-home/book-mode/ct-share) regardless of head order
    s = s.replace('</body>', '<style id="ct-align7">\n' + ALIGN7_CSS + '\n</style></body>', 1)
    s = re.sub(r'<nav class="lang-sw".*?</nav>', '', s, flags=re.S)
    if '<span class="ap-lang">' in s:  # Apple-style top bar (2026-10-27): the switch sits in the bar
        return s.replace('<span class="ap-lang">', '<span class="ap-lang">' + switch(cur), 1)
    s = s.replace('<div class="views">', switch(cur) + '<div class="views">', 1)
    return s


def overlay(zh, tr):
    if isinstance(zh, dict) and isinstance(tr, dict):
        if all(isinstance(v, list) for v in zh.values()):  # summaries: {daily: [...], weekly: [...]}
            return {k: overlay(v, tr.get(k)) for k, v in zh.items()}
        return {**zh, **tr}  # highlights by day
    if isinstance(zh, list) and isinstance(tr, list):  # items matched by date (and window)
        key = lambda x: (x.get('date'), json.dumps(x.get('win'), sort_keys=True)) if isinstance(x, dict) else None  # noqa: E731
        by = {key(x): x for x in tr}
        out = [by.get(key(x), x) for x in zh]
        return out
    return zh if tr is None else tr


CJK = re.compile(r'[\u3400-\u9fff]')
LATIN = re.compile(r'[A-Za-z]')


TYPOS = {'\u770b\u6dE9': '\u770b\u6de1'}  # 2026-11-01 patrol: writeups wrote 看(淩) for 看淡 (bearish)


def fix_typos(s):
    for a, b in TYPOS.items():
        s = s.replace(a, b)
    return s


def looks_zh(o):
    """True when an item's visible text is still mostly Chinese (an untranslated copy)."""
    txt = re.sub(r'<[^>]*>|https?://\S+|\$[A-Za-z.]+|@\w+', ' ', json.dumps(o, ensure_ascii=False))
    c, l = len(CJK.findall(txt)), len(LATIN.findall(txt))
    return c > 40 and c > l * 0.5


def shown(o):
    """Hide untranslated copies. Gap days (empty cards + gap_note) ARE shown so the day is not blank
    (2026-11-02 UX: 10/29 had coverage but no SuperGrok write-up)."""
    if not isinstance(o, dict):
        return True
    if o.get('gap'):
        return True
    return not o.get('untranslated')


def translated_only(zh, tr):
    """Non-Chinese pages: keep only items that have a translation (2026-11-01 patrol: old briefings,
    summaries and highlights showed in Chinese on /en/). Untranslated items are left out, not shown in Chinese.
    Gap-only highlight days are kept when the EN pack marks gap (with an English gap_note)."""
    if isinstance(zh, dict) and all(isinstance(v, list) for v in zh.values()):  # summaries
        tr = tr if isinstance(tr, dict) else {}
        return {k: translated_only(v, tr.get(k)) for k, v in zh.items()}
    if isinstance(zh, dict):  # highlights by day
        tr = tr if isinstance(tr, dict) else {}
        out = {}
        for k, v in tr.items():
            if k not in zh or not shown(v):
                continue
            if v.get('gap') or not looks_zh(v):
                out[k] = v
        return out
    if isinstance(zh, list):
        tr = tr if isinstance(tr, list) else []
        key = lambda x: (x.get('date'), json.dumps(x.get('win'), sort_keys=True)) if isinstance(x, dict) else None  # noqa: E731
        by = {key(x): x for x in tr}
        return [by[key(x)] for x in zh if key(x) in by and shown(by[key(x)]) and not looks_zh(by[key(x)])]
    return zh if tr is None else tr


def px_name(t):
    return re.sub(r'[^A-Za-z0-9.\-]', '_', t)  # same as the page's loadPx()


def write_px(d):
    """px/<ticker>.json: full daily closes and intraday lines, loaded by the stock page."""
    os.makedirs(PX_DIR, exist_ok=True)
    keep = set()
    for t, p in (d.get('prices') or {}).items():
        intra = (d.get('intraday') or {}).get(t)
        if not p.get('c') and not intra:
            continue
        f = os.path.join(PX_DIR, px_name(t) + '.json')
        keep.add(f)
        with open(f, 'w', encoding='utf-8') as fh:
            json.dump({'c': p.get('c') or [], 'intra': intra}, fh, ensure_ascii=False, separators=(',', ':'))
    if not keep:
        # The served master is slim (no full closes). An empty keep must not wipe px/.
        return 0
    for f in glob.glob(os.path.join(PX_DIR, '*.json')):
        if f not in keep:
            os.remove(f)
    return len(keep)


def handles_in(o, out):
    if isinstance(o, dict):
        for v in o.values():
            handles_in(v, out)
    elif isinstance(o, list):
        for v in o:
            handles_in(v, out)
    elif isinstance(o, str):
        if len(o) <= 40:
            out.add(o.lstrip('@').lower())
        out.update(h.lower() for h in re.findall(r'@(\w{1,30})', o))
    return out


def lighten(d):
    """Leave out what a visitor doesn't need on first load (see the note at the top)."""
    prices = {}
    for t, p in (d.get('prices') or {}).items():
        c = p.get('c') or []
        p = dict(p)
        if c:
            lim = (date.fromisoformat(c[-1][0]) - timedelta(days=LITE_DAYS)).isoformat()
            i = max([k for k, r in enumerate(c) if r[0] <= lim], default=0)  # from the last close at or before the limit
            short = c[:1] + c[max(i, 1):]
            if len(short) < len(c) or (d.get('intraday') or {}).get(t):
                p['c'], p['lite'] = short, 1
        prices[t] = p
    d['prices'] = prices
    d.pop('intraday', None)
    for p in d.get('posts') or []:
        p.pop('ko_summary', None)
    used = handles_in({k: v for k, v in d.items() if k not in ('accounts', 'avmini')}, set())
    for k in ('accounts', 'avmini'):
        if isinstance(d.get(k), dict):
            d[k] = {h: v for h, v in d[k].items() if h.lower() in used}
    return d


def swap_data(d, lang, fixed):
    d = copy.deepcopy(d)
    for k in CONTENT:  # translated items replace the Chinese ones; untranslated items are dropped on non-zh pages
        if lang != 'zh' and k in d:
            d[k] = translated_only(d.get(k), d.get(f'{k}_{lang}'))
        elif d.get(f'{k}_{lang}'):
            d[k] = overlay(d.get(k), d[f'{k}_{lang}'])
        if lang == 'zh' and isinstance(d.get(k), dict) and not all(isinstance(v, list) for v in d[k].values()):
            d[k] = {kk: v for kk, v in d[k].items() if shown(v)}  # drop untranslated; keep gap days
    for p in d['posts']:
        alt = (p.get('en_summary') or p.get('text')) if lang == 'en' else None
        if lang == 'en' and p.get('en_summary') and p.get('text'):
            p['orig'] = p['text']  # shown behind "See original"
            p['truncated'] = False
        if lang != 'zh':
            p.pop('ticker_notes', None)  # short Chinese reasons; the page falls back to the summary above
            for k in ('basis', 'horizon', 'theme'):
                if p.get(k) in fixed:
                    p[k] = fixed[p[k]]
        if lang != 'en':
            p.pop('en_summary', None)
        if alt:
            p['zh_summary'] = alt
            if 'summary_zh' in p:
                p['summary_zh'] = alt
        elif lang != 'zh':
            # no translation and no original text yet: show nothing rather than Chinese on en
            p['zh_summary'] = ''
            if 'summary_zh' in p:
                p['summary_zh'] = ''

    if lang != 'zh':  # auto earnings tags from tools/update_prices.py carry a Chinese note
        for f in ((d.get('macro') or {}).get('flags') or []):
            m = re.match(r'(\d+)/(\d+)（美國時間）公布季度業績(，預計日期未經公司確認)?（Yahoo Finance）$', f.get('note') or '')
            if m:
                est = bool(m.group(3))
                f['note'] = f'Quarterly results {m.group(1)}/{m.group(2)} (US time){", date estimated, not confirmed by the company" if est else ""} (Yahoo Finance)'

    # Locale-specific meta.warnings (master stores Chinese from merge_posts).
    if lang == 'en':
        localized = []
        for w in (d.get('meta') or {}).get('warnings') or []:
            s = str(w)
            m = re.match(r'未分析[:：]\s*(\d+)\s*則新帖等待 Grok 分析', s)
            if m:
                localized.append(f'Unanalyzed: {m.group(1)} new posts waiting for Grok analysis')
                continue
            m = re.match(r'Unanalyzed[:：]\s*(\d+)', s, re.I)
            if m:
                localized.append(f'Unanalyzed: {m.group(1)} new posts waiting for Grok analysis')
                continue
            m = re.match(r'取得帖失敗[:：]\s*(.+)', s)
            if m:
                localized.append('Fetch failed: ' + m.group(1))
                continue
            localized.append(s)
        d.setdefault('meta', {})['warnings'] = localized

    def walk(o):
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return fixed.get(o, o) if isinstance(o, str) else o
    if fixed:
        posts = d.pop('posts')
        d = walk(d)
        d['posts'] = posts
    for k in list(d):
        if re.match(r'^(%s)_(en|ko)$' % '|'.join(CONTENT), k):
            del d[k]  # the other languages' copies are not needed on this page
    return d


FAQ_LD = re.compile(r'(<script type="application/ld\+json" id="faq-ld">)(.*?)(</script>)', re.S)


def faq_ld(master, s, lang, ui):
    """The FAQ JSON-LD holds whole Chinese sentences: translate each question and answer as one string
    (the fragment pass splits them at punctuation) and set inLanguage."""
    m, o = FAQ_LD.search(master), FAQ_LD.search(s)
    if not m or not o:
        return s
    d = json.loads(m.group(2))
    d['inLanguage'] = LANGS[lang][0]
    for q in d.get('mainEntity') or []:
        q['name'] = ui.get(q['name'], q['name'])
        a = q.get('acceptedAnswer') or {}
        a['text'] = ui.get(a.get('text', ''), a.get('text', ''))
    blob = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return s[:o.start(2)] + blob + s[o.end(2):]


OG_LOCALE = {'zh': 'zh_HK', 'en': 'en_US'}


def og_locale(s, lang):
    """Point og:locale at this page. A later rebuild must not leave /en/ on zh_HK."""
    loc = OG_LOCALE[lang]
    if re.search(r'<meta property="og:locale" content="', s):
        return re.sub(r'(<meta property="og:locale" content=")[^"]*"', rf'\g<1>{loc}"', s, count=1)
    needle = '<meta property="og:type" content="website">'
    if needle in s:
        return s.replace(needle, needle + f'\n<meta property="og:locale" content="{loc}">', 1)
    return s


SEO_HOME = {
    'zh': ('The Crowd Tape｜500 個美股帳號共同看好／看淡',
           'The Crowd Tape 每 8 小時整理 X 上 500 個美股、宏觀分析與市場快訊帳號的最新觀點，列出共同看好、共同看淡與好淡分歧的股票，附每個帳號的立場、表態理由與原始帖文連結，免費查看，今日市場共識一目了然、隨時查看，不構成投資建議。'),
    'en': ('The Crowd Tape | 500 US-stock accounts, bullish or bearish?',
           'Every 8 hours The Crowd Tape tallies 500 US-stock accounts on X: jointly bullish, jointly bearish and split names, with counts and posts. Free.'),
}

def seo_home(s, lang):
    """Ahrefs 2026-12-09: title too long / description too short or long.
    Keep homepage title <=60 and description 120-160 chars, OG/Twitter in sync."""
    title, desc = SEO_HOME[lang]
    s = re.sub(r'<title>[^<]*</title>', f'<title>{title}</title>', s, count=1)
    for pat in (r'(<meta name="description" content=")[^"]*',
                r'(<meta property="og:description" content=")[^"]*',
                r'(<meta name="twitter:description" content=")[^"]*'):
        s = re.sub(pat, lambda m: m.group(1) + desc, s, count=1)
    for pat in (r'(<meta property="og:title" content=")[^"]*',
                r'(<meta name="twitter:title" content=")[^"]*'):
        s = re.sub(pat, lambda m: m.group(1) + title, s, count=1)
    if 'og:site_name' not in s:
        s = s.replace('<meta property="og:type"', '<meta property="og:site_name" content="The Crowd Tape">\n<meta property="og:type"', 1)
    return s

def twitter_text(s):
    """One twitter:title and one twitter:description, copied from this page's og:title and
    og:description, immediately after og:description and before twitter:card."""
    if not (re.search(r'<meta property="og:title" content="([^"]*)"', s)
            and re.search(r'<meta property="og:description" content="([^"]*)">', s)):
        return s
    s = re.sub(r'[ \t]*<meta name="twitter:(?:title|description)" content="[^"]*"\s*/?>\n?', '', s)
    title = re.search(r'<meta property="og:title" content="([^"]*)"', s)
    desc = re.search(r'<meta property="og:description" content="([^"]*)">', s)
    block = ('\n<meta name="twitter:title" content="' + title.group(1) + '">'
             '\n<meta name="twitter:description" content="' + desc.group(1) + '">')
    return s[:desc.end()] + block + s[desc.end():]


def kept_slim(prev, master_data):
    """Slim language pages were cut by slim_pages after translation, so each language keeps a
    different inline prefix. Re-lightening the already-slim master would copy one prefix onto all
    three and rewrite _ext. Keep the page's blob until a full (non-slim) master is built."""
    if not (isinstance(master_data, dict) and isinstance(master_data.get('_ext'), dict)):
        return None
    m = BLOCK.search(prev or '')
    if not m:
        return None
    try:
        prev_d = json.loads(m.group(2).replace('<\\/', '</'))
    except json.JSONDecodeError:
        return None
    if not (isinstance(prev_d, dict) and isinstance(prev_d.get('_ext'), dict)):
        return None
    # Keep the slim prefix, but never let its meta lag the master: a stale
    # generated_hkt/cutoff made zh look a rebuild behind en (2027-01-02).
    if isinstance(master_data.get('meta'), dict):
        prev_d['meta'] = master_data['meta']
        return json.dumps(prev_d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return m.group(2)


SETTLED_HOME = re.compile(r'<!-- settled-home -->.*?<!-- /settled-home -->', re.S)


def _page_exists(href):
    path = href.split('#')[0].split('?')[0].lstrip('/')
    if not path:
        return True
    return os.path.exists(path + 'index.html' if path.endswith('/') else path)


def prune_index_blocks(stock, lang, master):
    """Preserved stock/account index rows go stale when a rebuild runs without
    stock_pages.js/account_pages.js (e.g. inbox-lite): pages deleted on disk
    stayed linked (16 dead tickers) and newer pages never appeared (27 missing).
    Drop links whose page is gone, append existing stock pages the row missed
    (master row order first), and fix the counts."""
    master_order = re.findall(r'href="/zh/stock/([^/"]+)/"', master)
    out = []
    for m in STOCK_INDEX.finditer(stock):
        block, kind = m.group(0), m.group(1)
        kept = []
        def _keep(a):
            href = a.group(1)
            if _page_exists(href):
                kept.append(href)
                return a.group(0)
            return ''
        block = re.sub(r'<a href="(/[^"]+/)">[^<]*</a> ?', _keep, block)
        if kind == 'stock':
            have = {h.rstrip('/').rsplit('/', 1)[-1] for h in kept}
            on_disk = set()
            base = os.path.join(lang, 'stock')
            if os.path.isdir(base):
                on_disk = {d for d in os.listdir(base)
                           if os.path.exists(os.path.join(base, d, 'index.html'))}
            missing = [t for t in master_order if t in on_disk and t not in have]
            missing += sorted(on_disk - have - set(missing))
            if missing:
                links = ' '.join(f'<a href="/{lang}/stock/{t}/">{t}</a>' for t in missing)
                block = block.replace('</details>', ' ' + links + '</details>', 1)
                kept += [f'/{lang}/stock/{t}/' for t in missing]
        n = len(kept)
        block = re.sub(r'(<summary><b>[^<]*</b>)(?:（\d+）| \(\d+\))',
                       lambda mm: mm.group(1) + (f'（{n}）' if lang == 'zh' else f' ({n})'),
                       block, count=1)
        out.append(block)
    return ''.join(out)


def prune_hot(hot):
    return re.sub(r'<a href="(/[^"]+/)">.*?</a>', lambda a: a.group(0) if _page_exists(a.group(1)) else '', hot)


def prune_sitemap_dead(sm):
    """Drop sitemap rows whose page is not on disk (deleted stock/earnings
    pages lingered when their generator step failed or did not run)."""
    def _keep(m):
        loc = re.search(r'<loc>' + re.escape(SITE) + r'([^<]*)</loc>', m.group())
        if not loc or not loc.group(1):
            return m.group(0)
        return m.group(0) if _page_exists('/' + loc.group(1)) else ''
    return re.sub(r'\s*<url>.*?</url>', _keep, sm, flags=re.S)


def ensure_sitemap_rows(sm, gen):
    """Static pages no generator lists: alerts + tools compare (both languages)."""
    for sub in ('alerts/', 'board/', 'tools/compare/stock-analysis-vs-simply-wall-st-vs-tipranks/'):
        if not all(os.path.exists(f'{k}/{sub}index.html') for k in LANGS):
            continue
        alt = ''.join(f'<xhtml:link rel="alternate" hreflang="{LANGS[k][0]}" href="{SITE}{k}/{sub}"/>' for k in LANGS) + f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}zh/{sub}"/>'
        for k in LANGS:
            if f'<loc>{SITE}{k}/{sub}</loc>' not in sm:
                row = f'\n  <url><loc>{SITE}{k}/{sub}</loc><lastmod>{gen}</lastmod><changefreq>monthly</changefreq>{alt}</url>'
                sm = sm.replace('</urlset>', row + '\n</urlset>', 1)
    return sm


def build(lang, master):
    dest = f'{lang}/index.html'
    prev = open(dest, encoding='utf-8').read() if os.path.exists(dest) else ''
    stock = prune_index_blocks(''.join(m.group(0) for m in STOCK_INDEX.finditer(prev)), lang, master)
    master = STOCK_INDEX.sub('', master)
    hot = HOT_TOP.search(prev)
    hot = prune_hot(hot.group(0)) if hot else ''
    master = HOT_TOP.sub('', master)
    # weekly.py fills settled-home on zh/en only; a rebuild without it (inbox-lite)
    # must keep the filled table instead of reverting to the master's empty markers.
    settled = SETTLED_HOME.search(prev)
    settled = settled.group(0) if settled and '<!-- /settled-home -->' not in settled.group(0).split('-->', 1)[1].lstrip()[:24] else ''
    if lang != 'zh':
        master = ZH_ONLY.sub('', master)
    # one tagline per language (avoid near-duplicates)
    master = re.sub(r'<p class="brand-sub-zh">.*?</p>', '', master, count=1)
    tr = read_json(f'i18n/{lang}.json', {}) if lang != 'zh' else {}
    tr = tr if isinstance(tr, dict) else {}
    m = BLOCK.search(master)
    d = json.loads(m.group(2).replace('<\\/', '</'))
    keys = code_values(master[:m.start(2)] + master[m.end(2):])
    fixed = {k: v for k, v in (tr.get('data') or {}).items() if k not in keys}
    blob = kept_slim(prev, d)
    if blob is None:
        blob = json.dumps(lighten(swap_data(d, lang, fixed)), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    blob = fix_typos(blob)
    code = master[:m.start(2)], master[m.end(2):]
    out = [translate(part, tr.get('ui') or {}) for part in code]
    s = out[0] + blob + out[1]
    s = re.sub(r'<html lang="[^"]*"', f'<html lang="{LANGS[lang][0]}"', s, count=1)
    if lang == 'en':  # 2026-10-29: CJK fonts draw ’ full-width ("week’ s"); put Latin fonts first on /en/
        s = s.replace('</head>', EN_FONTS + '</head>', 1)
    s = faq_ld(master, s, lang, {**(tr.get('data') or {}), **(tr.get('ui') or {})})
    s = re.sub(r'(<meta property="og:url" content=")[^"]*', rf'\g<1>{SITE}{lang}/', s, count=1)
    s = og_locale(s, lang)
    s = s.replace('href="/zh/feed.xml"', f'href="/{lang}/feed.xml"', 1)
    s = s.replace('href="/zh/weekly/#', f'href="/{lang}/weekly/#')
    s = s.replace('href="/zh/weekly/"', f'href="/{lang}/weekly/"')
    # Hero subscribe goes straight to Stripe (no extra /weekly/ click).
    # Only the ap-btn-ghost anchor with an exact weekly/Stripe href matches;
    # the settled-sample anchor keeps its /weekly/#settled-sample href.
    hero_cta = ('<a class="ap-btn ap-btn-ghost" data-cta="hero_subscribe" '
                'href="https://buy.stripe.com/cNi14n728cpmb1mfw92cg04" '
                f"onclick=\"if(window.gtag)gtag('event','cta_click',{{cta:'hero_subscribe',lang:'{lang}'}})\">")
    s, hero_n = re.subn(
        r'<a class="ap-btn ap-btn-ghost"(?: data-cta="hero_subscribe")? '
        r'href="(?:/(?:zh|en)/weekly/|https://buy\.stripe\.com/[^"]+)"'
        r'(?: onclick="[^"]*")?>',
        hero_cta, s, count=1)
    if hero_n != 1:
        raise SystemExit(f'{lang}/index.html: hero subscribe CTA not found for Stripe rewrite')
    if lang == 'en':
        # hkWhy's Chinese replacements are dead on /en/ (it returns first) and
        # would make a source search for 買進 / 本益比 fail the English page.
        s = s.replace(
            "function hkWhy(s){s=String(s||'');if(PAGE_LANG==='en')return s;return s.replace(/買進/g,'買入').replace(/本益比/g,'市盈率').replace(/視頻/g,'影片').replace(/信息/g,'資訊').replace(/質量/g,'質素')}",
            "function hkWhy(s){return String(s||'')}",
            1,
        )
        # Classifier regexes are not shown. Keep the match, drop the literal
        # characters so an English-page search for 買進 / 本益比 stays at 0.
        s = s.replace('/買進|', '/\\u8cb7\\u9032|', 1)
        s = s.replace('|本益比|', '|\\u672c\\u76ca\\u6bd4|', 1)
    alt = (tr.get('meta') or {}).get('image_alt')
    if alt:  # the Chinese alt text changes every day; other versions use a fixed description
        s = re.sub(r'(<meta (?:property="og|name="twitter):image:alt" content=")[^"]*', lambda m: m.group(1) + alt, s)
    if lang != 'zh':  # own share picture (tools/og.js); else latest-<lang>; Chinese og/<day>.png only if neither exists
        def og_for(m):
            stem, ext = m.group(1), m.group(2)
            dated = f'{stem}-{lang}{ext}'
            if os.path.exists(dated):
                return SITE + dated
            latest = f'og/latest-{lang}{ext}'
            return SITE + latest if os.path.exists(latest) else SITE + stem + ext
        s = re.sub(OG_HOST + r'(og/[\d-]+)(\.png)', og_for, s)
    s = seo_home(s, lang)
    s = twitter_text(s)
    s = re.sub(r'''(["'(])assets/''', r'\1/assets/', s)
    s = improve_home(s, lang)
    s = add_chrome(s, lang)
    s = localize_news(s, lang)
    if stock and '<!-- stock-index -->' not in s and '<!-- account-index -->' not in s:
        # stock_pages.js / account_pages.js inject these per language. A rebuild must not drop them.
        needle = '<footer class="wrap foot"'
        s = s.replace(needle, stock + needle, 1) if needle in s else s.replace('</body>', stock + '</body>', 1)
    if hot and '<!-- hot-top -->' not in s:
        slot = '<div id="hot-slot"></div>'
        if slot in s:
            s = s.replace(slot, hot + slot, 1)
        else:
            s = s.replace('<nav class="wrap ap-promo"', hot + '<nav class="wrap ap-promo"', 1)
    if settled:
        s = SETTLED_HOME.sub(lambda _: settled, s, count=1)
    # Stance guard after translation: S_OF keys are stored data values, never display
    # labels; a wording pass renaming them emptied every consensus section (2026-12-12).
    m_s = re.search(r'const S_OF=(\{[^}]*\});', s)
    pairs = dict(re.findall(r"'([^']+)'\s*:\s*'([^']+)'", m_s.group(1))) if m_s else {}
    for k, v in {'睇好': 'bull', '睇淡': 'bear', '中性': 'neu'}.items():
        if pairs.get(k) != v:
            raise SystemExit(f'{lang}/index.html: S_OF must map stored stance {k!r} to {v!r} after build_langs (found {pairs.get(k)!r})')
    os.makedirs(lang, exist_ok=True)
    open(f'{lang}/index.html', 'w', encoding='utf-8').write(s)
    if lang == 'zh':
        return 0
    m = BLOCK.search(s)
    code = s[:m.start(2)] + s[m.end(2):]
    return len({t for _, _, t in fragments(code)} - code_values(code))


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


ROBOT_REDIRECTS = {'robot.html': 'zh/', 'zh/robot.html': 'zh/', 'en/robot.html': 'en/'}


def robot_redirect(target):
    url = SITE + target
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex"><link rel="canonical" href="{url}">'
            f'<meta http-equiv="refresh" content="0;url={url}"><title>The Crowd Tape</title>'
            f'<script>location.replace("{url}"+location.search+location.hash)</script></head>'
            f'<body><p><a href="{url}">The Crowd Tape</a></p></body></html>\n')


def write_robot_redirects():
    """The robot page is gone. Old links land on the language homepage."""
    for path, target in ROBOT_REDIRECTS.items():
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        open(path, 'w', encoding='utf-8').write(robot_redirect(target))


def sitemap(gen):
    sm = open('sitemap.xml', encoding='utf-8').read()
    if not gen:
        prev = re.search(r'<loc>' + re.escape(SITE) + r'zh/</loc><lastmod>([^<]+)', sm)
        gen = prev.group(1) if prev else ''
    sm = re.sub(r'\s*<url><loc>' + re.escape(SITE) + r'(zh|en|ko)/</loc>.*?</url>', '', sm, flags=re.S)
    sm = re.sub(r'\s*<url><loc>' + re.escape(SITE) + r'(?:(?:en|ko)/)?robot\.html</loc>.*?</url>', '', sm, flags=re.S)
    if 'xmlns:xhtml' not in sm:
        sm = sm.replace('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
                        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">')
    alt = ''.join(f'<xhtml:link rel="alternate" hreflang="{LANGS[k][0]}" href="{SITE}{k}/"/>' for k in LANGS)
    rows = ''.join(f'\n  <url><loc>{SITE}{k}/</loc><lastmod>{gen}</lastmod><changefreq>hourly</changefreq><priority>1.0</priority>{alt}</url>' for k in LANGS)
    sm = re.sub(r'(<urlset[^>]*>)', lambda m: m.group(1) + rows, sm, count=1)
    sm = ensure_sitemap_rows(prune_sitemap_dead(sm), gen)
    open('sitemap.xml', 'w', encoding='utf-8').write(dedupe_sitemap(sm))


def extract():
    """Write i18n/zh.json: every Chinese UI text in the page code, the list translators work from."""
    s = open('index.html', encoding='utf-8').read()
    m = BLOCK.search(s)
    seen = {}
    for part in (s[:m.start(2)], s[m.end(2):]):
        part = re.sub(r'<meta (?:property="og|name="twitter):image:alt"[^>]*>', '', part)
        for _, _, t in fragments(part):
            seen.setdefault(t, None)
    os.makedirs('i18n', exist_ok=True)
    json.dump(list(seen), open('i18n/zh.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(seen), 'texts')


def main():
    if sys.argv[1:] == ['--extract']:
        return extract()
    master = open('index.html', encoding='utf-8').read()
    master = improve_home(master, 'zh')
    master = add_chrome(master, None)
    open('index.html', 'w', encoding='utf-8').write(master)
    n_px = write_px(json.loads(BLOCK.search(master).group(2).replace('<\\/', '</')))
    left = {k: build(k, master) for k in LANGS}
    write_robot_redirects()
    gen = re.search(r'<loc>' + re.escape(SITE) + r'</loc><lastmod>([^<]+)', open('sitemap.xml', encoding='utf-8').read())
    sitemap(gen.group(1) if gen else '')
    notice(f'語言版本：/zh/ /en/ 已生成，股價檔 {n_px} 個'
           + ''.join(f'；{k} 版介面仍有 {n} 段中文未翻譯' for k, n in left.items() if n))


if __name__ == '__main__':
    main()
