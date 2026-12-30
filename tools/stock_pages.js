// Step 11: static stock pages /<lang>/stock/<TICKER>/ for search engines, from the built /zh/ /en/ pages.
// Usage: node tools/stock_pages.js
//
// - Which stocks: mentioned by MIN_ACCOUNTS or more tracked accounts in the last 28 days (the page's own POSTS),
//   ticker confirmed. Pages of stocks that drop out are deleted and leave the sitemap.
// - Content: the page's own stock view (openDive) rendered in each language. The live TradingView card
//   (external script) is not copied. A plain iframe (no script) loads the chart from
//   s.tradingview.com/widgetembed — visible with no click. The build-time SVG from px/<slug>.json
//   stays visible under that iframe (smaller); omitted if the px file is missing.
//   A button at the bottom opens the interactive page (/<lang>/#stock/<TICKER>).
//   Readable without JS. One inline script runs the newsletter A/B test; the box stays hidden for variant A
//   and when JS is off.
// - Avatars are written once to av/<hash>.<ext> and shared by every page.
// - Each language page gets one hot-stocks row (top 30 by distinct valid posts in the 7*24h
//   before the data cutoff) and a "stock pages" link row just above the footer. The root Chinese
//   master (served at / before the language redirect) gets the same zh row, links to /zh/stock/...
//   sitemap.xml lists a stock page only when that ticker has at least 2 mentions in the 30*24h
//   before the cutoff. Quieter pages stay on the site; they are only left out of the sitemap.
// - Finally opens a few pages at desktop and phone width; fails on sideways overflow or missing text.
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { start, pageUrl } = require('./local_server');
const { buildPxChartFromFile } = require('./px_chart.js');
const { rankHot, sitemapTickers, PROMO_SRC } = require('./hot_stocks.js');

const SITE = 'https://thecrowdtape.com/';
const EMBED = require('./embed.js');
const LANGS = { zh: 'zh-Hant', en: 'en' };
const MIN_ACCOUNTS = 2;
const AV_DIR = 'av';
const MARK = '<!-- stock-index -->';
const T = {
  zh: {
    index: '個股頁面',
    top: '回到頂部',
    open: '打開互動版（含走勢圖）',
    home: '首頁',
    embed: '嵌入此卡片',
    advice: '不構成投資建議。本頁只整理公開貼文，供參考。',
    tools: '工具',
    support: '支持我們',
    news: '電子報',
    promo: '推廣',
    tv: '用 TradingView 看圖表',
    bullName: '看多帳號',
    bearName: '看空帳號',
    menName: '提及帳號',
    dsName: t => `X 帳號對 $${t} 的看多／看空統計`,
    dsDesc: (t, s) => `追蹤帳號對 $${t} 的最新立場，資料窗 ${s.from} 至 ${s.to}（香港時間）。看多帳號 ${s.bull}、看空帳號 ${s.bear}、提及帳號 ${s.mentions}。不構成投資建議。`,
    title: (t, nm, c) => `${t}${nm ? `（${nm}）` : ''} 股價／討論：看多 ${c.bull}・看空 ${c.bear}・中性 ${c.neu}｜The Crowd Tape`,
    desc: (t, n, c) => `過去 28 天有 ${n} 個追蹤帳號提及 $${t}：看多 ${c.bull}、中性 ${c.neu}、看空 ${c.bear}、未表態 ${c.none}。查看每個帳號的最新觀點、理由與原帖，每 8 小時更新，不構成投資建議。`,
    related: '相關股票',
    hot: '熱門個股',
    hotNote: '近 7 日提及次數',
    faqHow: (t, s) => ({ q: `目前有多少個追蹤帳號對 $${t} 看多或看空？`, a: `在 ${s.from} 至 ${s.to}（香港時間）的資料窗內，看多 ${s.bull} 個帳號、看空 ${s.bear} 個帳號；共有 ${s.mentions} 個帳號提及。數字來自公開貼文整理，不構成投資建議。` }),
    faqWhat: (t, s) => ({ q: `$${t} 個股頁的資料從哪裡來？`, a: `本頁彙整追蹤帳號在 X（及個別 Truth Social）上提及 $${t} 的公開貼文立場，約每 8 小時更新。只反映已收錄帳號的公開言論。` }),
    pxCap: '近 6 個月日收市價（Yahoo Finance）。非即時報價。',
    pxAria: t => `$${t} 近 6 個月收市價`,
    chartTitle: t => `$${t} TradingView 走勢圖`,
  },
  en: {
    index: 'Stock pages',
    top: 'Back to top',
    open: 'Open the interactive page (with chart)',
    home: 'Home',
    embed: 'Embed this',
    advice: 'Not investment advice. This page only summarises public posts.',
    tools: 'Tools',
    support: 'Support us',
    news: 'Newsletter',
    promo: 'Promotion',
    tv: 'View charts on TradingView',
    bullName: 'Bullish accounts',
    bearName: 'Bearish accounts',
    menName: 'Mentioning accounts',
    dsName: t => `X-account bull/bear stats for $${t}`,
    dsDesc: (t, s) => `Latest stance of each tracked account that mentioned $${t}. Data window ${s.from} to ${s.to} (Hong Kong time). Bullish accounts: ${s.bull}. Bearish accounts: ${s.bear}. Mentioning accounts: ${s.mentions}. Not investment advice.`,
    title: (t, nm, c) => `${t} stock sentiment on X | The Crowd Tape`,
    desc: (t, n, c) => `${n} tracked X accounts mentioned $${t} in the last 28 days: ${c.bull} bullish, ${c.bear} bearish, ${c.neu} neutral. Latest views and original posts. Not investment advice.`,
    related: 'Related stocks',
    hot: 'Hot stocks',
    hotNote: 'mentions, last 7 days',
    faqHow: (t, s) => ({ q: `How many tracked accounts are bullish or bearish on $${t}?`, a: `In the ${s.from} to ${s.to} (HKT) window: ${s.bull} bullish and ${s.bear} bearish; ${s.mentions} accounts mentioned it. Figures summarise public posts only — not investment advice.` }),
    faqWhat: (t, s) => ({ q: `Where does the $${t} page data come from?`, a: `This page aggregates public posts about $${t} from tracked accounts on X (and a few on Truth Social), refreshed about every 8 hours. It only reflects those accounts' public views.` }),
    pxCap: 'Daily close, last ~6 months (Yahoo Finance). Not a live quote.',
    pxAria: t => `$${t} closing price, last 6 months`,
    chartTitle: t => `$${t} TradingView chart`,
  },
};

// Newsletter A/B box (nl-stock-2026-10). en copy lives in i18n/en.json under "nl".
// i18n/zh.json is a list of UI strings, so the Chinese block stays here.
const NL_ENDPOINT = 'https://crowdtape-newsletter.vercel.app/api/subscribe';
const NL_ZH = {
  aria: '訂閱每日觀點並領取財報清單',
  title: '免費：每天收到這檔股票的 X 觀如何變化化',
  note: '隨時退訂・不構成投資建議・訂閱後開啟財報清單',
  label: '電郵地址',
  placeholder: '你的電郵',
  button: '免費訂閱',
  ok: '謝謝！正在開啟免費財報清單…',
};
const NL_CSS = `/* The Crowd Tape — newsletter signup box (A/B). Scoped to .ct-nl. Uses site :root vars only; no bull/bear colours. */
.ct-nl{margin-top:12px;display:flex;align-items:center;gap:6px 10px;flex-wrap:wrap;
  padding:10px 12px;border:1px solid var(--line-strong,var(--line));border-radius:12px;background:var(--accent-soft);
  font-family:var(--f-body);color:var(--ink);box-sizing:border-box}
.ct-nl[hidden]{display:none}
/* narrow column (desktop c4 panel ~280px): stack text over form */
.ct-nl{container-type:inline-size}
@container (max-width:420px){.ct-nl__txt,.ct-nl__f{flex-basis:100%}}
.ct-nl__txt{flex:1 1 220px;min-width:0;line-height:1.35}
.ct-nl__t{font-size:14px;line-height:18px;font-weight:700;margin:0}
.ct-nl__n{font-size:11px;line-height:14px;color:var(--muted);margin:2px 0 0}
.ct-nl__f{display:flex;gap:6px;flex:0 1 330px;min-width:0;margin:0}
.ct-nl__in{flex:1 1 auto;min-width:0;height:32px;padding:0 10px;font:inherit;font-size:13px;color:var(--ink);
  background:var(--surface);border:1px solid var(--line);border-radius:8px;box-sizing:border-box}
.ct-nl__in:focus{outline:2px solid var(--accent);outline-offset:0;border-color:var(--accent)}
.ct-nl__btn{height:32px;padding:0 16px;font:inherit;font-size:13px;font-weight:700;white-space:nowrap;
  color:#fff;background:var(--accent);border:0;border-radius:8px;cursor:pointer}
.ct-nl__btn:hover{filter:brightness(1.08)}
.ct-nl__ok{font-size:12.5px;color:var(--accent);margin:0}
.ct-nl .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.ct-nl-end{display:block;margin:16px 16px 0;padding:16px 18px;border:2px solid var(--accent);border-radius:16px;
  background:var(--accent-soft);box-sizing:border-box;font-family:var(--f-body);color:var(--ink)}
.ct-nl-end__t{margin:0 0 4px;font-size:17px;line-height:1.3;font-weight:700;letter-spacing:-.01em}
.ct-nl-end__n{margin:0 0 12px;font-size:13px;line-height:1.45;color:var(--mut,var(--muted))}
.ct-nl-end__n a{font-weight:700}
.ct-nl-end__f{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0}
.ct-nl-end__in{flex:1 1 180px;min-width:0;height:40px;padding:0 14px;font:inherit;font-size:15px;color:var(--ink);
  background:var(--surface,var(--panel));border:1px solid var(--line);border-radius:999px;box-sizing:border-box}
.ct-nl-end__in:focus{outline:2px solid var(--accent);outline-offset:0;border-color:var(--accent)}
.ct-nl-end__btn{height:40px;padding:0 18px;font:inherit;font-size:14px;font-weight:700;white-space:nowrap;
  color:#fff;background:var(--accent);border:0;border-radius:999px;cursor:pointer}
.ct-nl-end__btn:hover{filter:brightness(1.08)}
.ct-nl-end__ok{font-size:14px;color:var(--accent);margin:0}
.ct-nl-end .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.ct-nl-end .cf-turnstile{flex:1 0 100%;margin-top:4px}.ct-nl .cf-turnstile{flex:1 0 100%;margin-top:4px}.ct-nl-end input[name=website]{position:absolute!important;left:-9999px!important;width:1px!important;height:1px!important;opacity:0}
@media (max-width:600px){
  .ct-nl{gap:6px;padding:8px}
  .ct-nl__txt{flex-basis:100%}
  .ct-nl__f{flex:1 1 100%}
  .ct-nl-end{margin:14px 12px 0;padding:14px}
}
`;
const NL_SNIPPET = `<aside class="ct-nl" data-ab="B" data-ab-test="nl-stock-2026-10" data-ticker="{{TICKER}}" aria-label="{{nl.aria}}" hidden>
  <div class="ct-nl__txt">
    <p class="ct-nl__t">{{nl.title}}</p>
    <p class="ct-nl__n">{{nl.note}}</p>
  </div>
  <form class="ct-nl__f" action="{{NEWSLETTER_ENDPOINT}}" method="post">
    <label class="sr" for="ct-nl-email">{{nl.label}}</label>
    <input class="ct-nl__in" id="ct-nl-email" type="email" name="email" required autocomplete="email" placeholder="{{nl.placeholder}}">
    <input type="hidden" name="lang" value="{{LANG}}"><input type="hidden" name="src" value="stock-{{TICKER}}">
    <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="cf-turnstile" data-sitekey="0x4AAAAAAF1CD19oqPdgLqWt"></div>
    <button class="ct-nl__btn" type="submit">{{nl.button}}</button>
  </form>
</aside>`;
const NL_CACHE = { zh: NL_ZH };
function nlCopy(lang) {
  if (!NL_CACHE[lang]) {
    const data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n', lang + '.json'), 'utf8'));
    if (!data.nl) throw new Error('i18n/' + lang + '.json has no nl block');
    NL_CACHE[lang] = data.nl;
  }
  return NL_CACHE[lang];
}
function nlMarkup(lang, ticker) {
  const nl = nlCopy(lang);
  return NL_SNIPPET
    .split('{{TICKER}}').join(esc(ticker))
    .split('{{LANG}}').join(lang)
    .split('{{NEWSLETTER_ENDPOINT}}').join(NL_ENDPOINT)
    .split('{{nl.aria}}').join(esc(nl.aria))
    .split('{{nl.title}}').join(esc(nl.title))
    .split('{{nl.note}}').join(esc(nl.note))
    .split('{{nl.label}}').join(esc(nl.label))
    .split('{{nl.placeholder}}').join(esc(nl.placeholder))
    .split('{{nl.button}}').join(esc(nl.button));
}
// Right after the balanced <div class="kpis k4"> inside section.c4.panel, before .tablewrap.
function insertAfterKpis(html, box) {
  const sec = html.indexOf('<section class="c4 panel">');
  if (sec < 0) return html;
  const start = html.indexOf('<div class="kpis k4"', sec);
  if (start < 0) return html;
  const secEnd = html.indexOf('</section>', start);
  if (secEnd < 0) return html;
  let depth = 0, i = start;
  while (i < secEnd) {
    const open = html.indexOf('<div', i);
    const close = html.indexOf('</div>', i);
    if (close < 0 || close >= secEnd) return html;
    if (open !== -1 && open < close) {
      depth++;
      i = open + 4;
    } else {
      depth--;
      i = close + 6;
      if (depth === 0) {
        const out = html.slice(0, i) + '\n' + box + '\n' + html.slice(i);
        const boxAt = out.indexOf('class="ct-ledger"', sec);
        const sectionClose = out.indexOf('</section>', boxAt);
        const table = out.indexOf('<div class="tablewrap"', boxAt);
        if (boxAt < 0 || sectionClose < 0 || boxAt > sectionClose) return html;
        if (table !== -1 && table < sectionClose && !(boxAt < table)) return html;
        return out;
      }
    }
  }
  return html;
}
function loadLedger() {
  try {
    return JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'followthrough.json'), 'utf8'));
  } catch (e) {
    return { rows: [] };
  }
}
function ledgerPct(v) {
  if (typeof v !== 'number' || !isFinite(v)) return '—';
  return (v > 0 ? '+' : '') + (v * 100).toFixed(1) + '%';
}
function latestSettled(ft, ticker) {
  const out = {};
  for (const row of (ft && ft.rows) || []) {
    if (row.ticker !== ticker || (row.side !== 'bull' && row.side !== 'bear')) continue;
    if (typeof row.xs !== 'number') continue;
    const signal = String(row.signal || '').slice(0, 10);
    if (signal.length !== 10) continue;
    if (!out[row.side] || signal > out[row.side].signal) out[row.side] = row;
  }
  return out;
}
function settledHistory(ft, ticker) {
  return ((ft && ft.rows) || [])
    .filter(row => row.ticker === ticker && (row.side === 'bull' || row.side === 'bear')
      && typeof row.xs === 'number' && String(row.signal || '').slice(0, 10).length === 10
      && /^\d{4}-\d{2}-\d{2}$/.test(String(row.signal).slice(0, 10)))
    .slice()
    .sort((a, b) => String(b.signal).localeCompare(String(a.signal)));
}
function historyMarkup(lang, ticker, ft) {
  const rows = settledHistory(ft, ticker);
  if (!rows.length) return '';
  const bulls = rows.filter(r => r.side === 'bull').length;
  const bears = rows.length - bulls;
  const wins = rows.filter(r => r.xs > 0).length;
  const zh = lang === 'zh';
  const head = zh
    ? `<h3>$${esc(ticker)} 共同看好／看淡歷史成績</h3><p>已結算共 ${rows.length} 次：共同看好 ${bulls} 次、共同看淡 ${bears} 次；10 個交易日相對 QQQ 跑贏 ${wins}/${rows.length} 次。</p>`
    : `<h3>$${esc(ticker)} consensus history and follow-through</h3><p>${rows.length} settled episodes: ${bulls} consensus bullish, ${bears} consensus bearish; beat QQQ over 10 sessions ${wins}/${rows.length} times.</p>`;
  const cols = zh ? ['日期', '方向', '10 日股價', '相對 QQQ', '相對 SPY'] : ['Date', 'Direction', '10-session price', 'vs QQQ', 'vs SPY'];
  const body = rows.map(r => {
    const dir = zh ? (r.side === 'bull' ? '共同看好' : '共同看淡') : (r.side === 'bull' ? 'Consensus bullish' : 'Consensus bearish');
    return `<tr><td>${esc(String(r.signal).slice(0, 10))}</td><td>${dir}</td><td>${ledgerPct(r.ret)}</td><td>${ledgerPct(r.xs)}</td><td>${ledgerPct(r.xs_spy)}</td></tr>`;
  }).join('');
  const note = zh ? '不構成投資建議。' : 'Not investment advice.';
  return `<div class="ct-history">${head}<div class="tablewrap"><table><thead><tr>${cols.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table></div><p>${note}</p></div>`;
}
function ledgerMarkup(lang, ticker, ft) {
  const found = latestSettled(ft, ticker);
  const lines = [];
  for (const side of ['bull', 'bear']) {
    const row = found[side];
    if (!row) continue;
    const xs = row.xs;
    const ret = ledgerPct(row.ret);
    const xsTxt = ledgerPct(xs);
    const signal = String(row.signal).slice(0, 10);
    const month = Number(signal.slice(5, 7));
    const day = Number(signal.slice(8, 10));
    if (lang === 'zh') {
      const word = side === 'bull' ? '共同看好' : '共同看淡';
      const cls = side === 'bull' ? 'up' : 'dn';
      const beat = xs > 0 ? '，跑贏' : xs < 0 ? '，跑輸' : '';
      lines.push(`<p>上一次<span class="${cls}">${word}</span>（${month}月${day}日）10 日股價 ${ret}，相對 QQQ ${xsTxt}${beat}。</p>`);
    } else {
      const word = side === 'bull' ? 'Consensus bullish' : 'Consensus bearish';
      const cls = side === 'bull' ? 'up' : 'dn';
      const beat = xs > 0 ? ', ahead of QQQ' : xs < 0 ? ', behind QQQ' : '';
      lines.push(`<p>Last <span class="${cls}">${word}</span> (${day} ${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][month - 1]}): 10-session price ${ret}, versus QQQ ${xsTxt}${beat}.</p>`);
    }
  }
  const note = lang === 'zh' ? '不是投資建議。' : 'Not investment advice.';
  const rows = ['bull', 'bear'].map(side => found[side]).filter(Boolean);
  const lagged = rows.filter(row => row.xs < 0).sort((a, b) => a.xs - b.xs);
  const picked = lagged[0] || rows.slice().sort((a, b) => String(b.signal).localeCompare(String(a.signal)))[0];
  const href = lang === 'zh' ? '/zh/weekly/' : '/en/weekly/';
  const btn = '<a class="ct-ledger-btn" href="' + href + '">' + (lang === 'zh' ? '訂週報・潛力觀察（每月 USD 1.99）' : 'Weekly brief and names to watch (USD 1.99/month)') + '</a>';
  let pay;
  if (!picked) {
    pay = lang === 'zh'
      ? `<p>${esc(ticker)} 未有已結算紀錄。如果你持有，下一次轉成共同看好或共同看淡，星期一先寫。 ${btn}</p>`
      : `<p>${esc(ticker)} has no settled result yet. If you hold it, the Monday email covers the next time it turns bullish or bearish together. ${btn}</p>`;
  } else {
    const abs = ledgerPct(Math.abs(picked.xs)).replace('+', '');
    if (lang === 'zh') {
      const word = picked.side === 'bull' ? '看好' : '看淡';
      const beat = picked.xs < 0 ? '跑輸' : picked.xs > 0 ? '跑贏' : '持平';
      pay = `<p>${esc(ticker)} 上次齊聲${word}${beat} ${abs}。如果你持有，下一次轉成共同看好或共同看淡，星期一先寫。 ${btn}</p>`;
    } else {
      const word = picked.side === 'bull' ? 'bullish' : 'bearish';
      const beat = picked.xs < 0 ? 'lagged QQQ by' : picked.xs > 0 ? 'beat QQQ by' : 'matched QQQ at';
      pay = `<p>${esc(ticker)} last turned ${word} together and ${beat} ${abs}. If you hold it, the Monday email covers the next turn. ${btn}</p>`;
    }
  }
  const label = lang === 'zh' ? '已結算成績' : 'Settled result';
  const empty = lang === 'zh' ? '未有已結算紀錄。' : 'No settled 10-session result yet.';
  const body = lines.length ? lines.join('') : `<p>${empty}</p>`;
  return `<aside class="ct-ledger" aria-label="${label}"><style>.ct-ledger{margin:12px 0;padding:10px 12px;border-radius:12px;background:var(--surface,#fff);font-size:14px;line-height:1.55}.ct-ledger p{margin:0 0 6px}.ct-ledger p:last-child{margin:0}.ct-ledger .up{color:#127a3a;font-weight:700}.ct-ledger .dn{color:#c2410c;font-weight:700}.ct-ledger a.ct-ledger-btn{display:inline-flex;box-sizing:border-box;margin:6px 0 0;padding:8px 12px;border-radius:999px;background:#0071e3;color:#fff;font-weight:700;text-decoration:none}@media (prefers-color-scheme:dark){.ct-ledger .up{color:#3dd68c}.ct-ledger .dn{color:#ff7a59}}</style>${body}${historyMarkup(lang, ticker, ft)}${pay}<p>${note}</p></aside>`;
}
// One-minute conclusion at the top of every stock page: verdict + counts from the
// same stats the title/meta use, so it refreshes on every rebuild. No new numbers.
function conclusionMarkup(lang, ticker, stats) {
  const s = stats || {};
  const bull = s.bull || 0, bear = s.bear || 0, neu = s.neu || 0, none = s.none || 0;
  const mentions = s.mentions != null ? s.mentions : bull + bear + neu + none;
  const from = s.from || '', to = s.to || '';
  let verdict, cls;
  if (bull >= 2 && bull > bear) { verdict = lang === 'zh' ? '共同看多' : 'jointly bullish'; cls = 'up'; }
  else if (bear >= 2 && bear > bull) { verdict = lang === 'zh' ? '共同看空' : 'jointly bearish'; cls = 'dn'; }
  else if (bull && bear) { verdict = lang === 'zh' ? '好淡分歧' : 'split between bullish and bearish'; cls = ''; }
  else { verdict = lang === 'zh' ? '樣本不足，未形成共識' : 'not enough stances for a consensus yet'; cls = ''; }
  const t = esc(ticker);
  const head = lang === 'zh' ? '一分鐘結論' : 'One-minute conclusion';
  const line = lang === 'zh'
    ? `$${t} 目前<span class="${cls}">${verdict}</span>：${bull} 個帳號看多、${bear} 個看空、${neu} 個中性、${none} 個未表態（共 ${mentions} 個帳號提及${from && to ? `，資料窗 ${esc(from)} 至 ${esc(to)} HKT` : ''}）。`
    : `$${t} is currently <span class="${cls}">${verdict}</span>: ${bull} accounts bullish, ${bear} bearish, ${neu} neutral, ${none} with no stated stance (${mentions} accounts mentioning it${from && to ? `, data window ${esc(from)} to ${esc(to)} HKT` : ''}).`;
  const note = lang === 'zh'
    ? '每個帳號只計最新立場，約每 8 小時更新。這個是群眾在說什麼，不是買賣建議；向下看每個帳號的理由與原帖。'
    : 'Each account counts once, by its latest stance, refreshed about every 8 hours. This is what the crowd is saying, not a buy or sell signal; scroll down for each account\u2019s reasoning and original posts.';
  const tot=Math.max(1,bull+bear);
  const vs=`<div class="ct-vs"><div><b class="up">${bull}</b><span>${lang==='zh'?'個帳號看好':'accounts bullish'}</span></div><div class="ct-vs-x">vs</div><div><b class="dn">${bear}</b><span>${lang==='zh'?'個帳號看淡':'accounts bearish'}</span></div></div><div class="ct-bar" aria-hidden="true"><i class="up" style="width:${Math.round(bull/tot*100)}%"></i><i class="dn" style="width:${Math.round(bear/tot*100)}%"></i></div>`;
  return `<section class="ct-concl" aria-label="${head}"><style>.ct-concl{box-sizing:border-box;width:calc(100% - 32px);max-width:1148px;margin:8px auto 0;padding:14px 16px;overflow:visible;border-radius:16px;background:var(--panel,#fff);font-size:15px;line-height:1.55}.ct-concl h2{margin:0 0 6px;font-size:17px}.ct-concl p{margin:0 0 6px}.ct-concl p:last-child{margin:0;color:var(--mut);font-size:13.5px}.ct-concl .up{color:#127a3a;font-weight:700}.ct-concl .dn{color:#c2410c;font-weight:700}.ct-vs{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:12px 28px;text-align:center;margin:4px 0 10px}.ct-vs>div{min-width:0}.ct-vs b{display:block;font-size:clamp(44px,8vw,56px);line-height:1;white-space:nowrap}.ct-vs span{display:block;font-size:13px;color:var(--mut);white-space:nowrap}.ct-vs-x{font-weight:700;color:var(--mut)}.ct-bar{display:flex;height:10px;border-radius:99px;overflow:hidden;margin:0 auto 12px;max-width:520px}.ct-bar i.up{background:#127a3a}.ct-bar i.dn{background:#c2410c}@media (prefers-color-scheme:dark){.ct-concl .up{color:#3dd68c}.ct-concl .dn{color:#ff7a59}}</style><h2>${head}</h2>${vs}<p>${line}</p><p>${note}</p>${tickerSearchMarkup(lang)}</section>`;
}


// The rendered dive body carries its own one-minute conclusion panel
// (section.panel > .ap-vs). Static pages already show conclusionMarkup()
// full-width at the top, so strip the body's duplicate panel; otherwise
// the same 23 vs 3 card appears twice and the lower one can clip in the grid.
function stripDuplicateConclusion(body) {
  return String(body || '').replace(
    /<section class="[^"]*\bpanel\b[^"]*"[^>]*>\s*<h2>(?:一分鐘結論|One-minute conclusion)<\/h2>\s*<div class="ap-vs"[\s\S]*?<\/section>\s*/g,
    '');
}

// Ticker search: jump to that stock page when one exists, else the interactive
// homepage view for the ticker. No ticker list is embedded (854 pages stay lean).
function tickerSearchMarkup(lang) {
  const label = lang === 'zh' ? '搜尋其他股票代號' : 'Search another ticker';
  const ph = lang === 'zh' ? '輸入代號，例如 NVDA' : 'Ticker, e.g. NVDA';
  const btn = lang === 'zh' ? '搜尋' : 'Search';
  return `<form class="ct-tksearch" data-lang="${lang}" role="search" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px">`
    + `<label class="sr" for="ct-tk-q">${label}</label>`
    + `<input id="ct-tk-q" type="search" placeholder="${ph}" aria-label="${label}" autocomplete="off" autocapitalize="characters" spellcheck="false" enterkeyhint="go" style="flex:1 1 160px;min-width:0;box-sizing:border-box;padding:9px 14px;border:1px solid var(--line);border-radius:999px;background:var(--bg,#fff);color:inherit;font:inherit;font-size:16px">`
    + `<button type="submit" style="padding:9px 18px;border:0;border-radius:999px;background:#0071e3;color:#fff;font:inherit;font-weight:700;cursor:pointer">${btn}</button></form>`
    + `<script>(function(){var f=document.currentScript.previousElementSibling;if(!f)return;f.addEventListener('submit',function(e){e.preventDefault();var lang=f.getAttribute('data-lang')||'zh';var v=(f.querySelector('input').value||'').trim().toUpperCase().replace(/^\\$/,'');if(!/^[A-Z0-9.\\-]{1,12}$/.test(v))return;var page='/'+lang+'/stock/'+encodeURIComponent(v)+'/';var home='/'+lang+'/#stock/'+encodeURIComponent(v);if(window.fetch){fetch(page,{method:'HEAD'}).then(function(r){location.href=r.ok?page:home}).catch(function(){location.href=home})}else{location.href=page}})} )();</script>`;
}
function checklistGo(lang, campaign, token) {
  var u = 'https://thecrowdtape.com/' + lang + '/checklist/earnings/?utm_source=site&utm_medium=cta&utm_campaign=' + campaign;
  if (token) u += '&t=' + encodeURIComponent(token);
  return u;
}
function nlScript(ok, lang) {
  const okLit = JSON.stringify(esc(ok)).replace(/</g, '\\u003c');
  const goLit = JSON.stringify(checklistGo(lang, 'stock_kpi')).replace(/</g, '\\u003c');
  return `<script>(function(){
var aside=document.querySelector('aside.ct-nl');
if(!aside)return;
var T=aside.getAttribute('data-ticker')||'';
var langIn=aside.querySelector('input[name="lang"]');
var lang=langIn?langIn.value:'';
var m=document.cookie.match(/(?:^|; )ct_ab_nl=([AB])(?:;|$)/);
var cur=m?m[1]:'';
var q='';
try{q=new URLSearchParams(location.search).get('ab')||'';}catch(e){}
var v,set=false;
if(q==='A'||q==='B'){v=q;set=true;}
else if(cur==='A'||cur==='B')v=cur;
else{v=Math.random()<0.5?'A':'B';set=true;}
if(set)document.cookie='ct_ab_nl='+v+'; Max-Age=2592000; path=/; SameSite=Lax';
aside.dataset.ab=v;
aside.removeAttribute('hidden'); // always show signup; A/B kept for analytics only
if(window.gtag){
  gtag('set','user_properties',{nl_ab:v});
  gtag('event','ab_exposure',{experiment:'nl-stock-2026-10',variant:v,ticker:T});
}
if(v==='B'&&window.IntersectionObserver){
  var seen=false;
  var io=new IntersectionObserver(function(ents){
    if(seen)return;
    for(var i=0;i<ents.length;i++){
      if(ents[i].isIntersecting&&ents[i].intersectionRatio>=0.5){
        seen=true;io.disconnect();
        if(window.gtag)gtag('event','newsletter_view',{variant:'B',ticker:T,lang:lang});
        return;
      }
    }
  },{threshold:0.5});
  io.observe(aside);
}
var form=aside.querySelector('form.ct-nl__f');
if(!form)return;
var OK=${okLit};
var GO=${goLit};
form.addEventListener('submit',function(e){
  e.preventDefault();
  if(form.getAttribute('data-sending'))return;
  var d=new FormData(form);
  var tok=d.get('cf-turnstile-response')||'';
  if(!tok)return;
  form.setAttribute('data-sending','1');
  fetch(form.action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:d.get('email'),lang:d.get('lang'),src:d.get('src'),website:d.get('website')||'','cf-turnstile-response':tok})})
    .then(function(r){return r.json();})
    .then(function(j){
      if(!j||!j.ok){form.removeAttribute('data-sending');return;}
      form.outerHTML='<p class="ct-nl__ok">'+OK+'<\\/p>';
      if(window.gtag)gtag('event','newsletter_signup',{variant:'B',ticker:T,lang:d.get('lang'),src:'stock'});
      if(j.token){location.assign(GO+(GO.indexOf('?')>=0?'&':'?')+'t='+encodeURIComponent(j.token));}
    })
    .catch(function(){form.removeAttribute('data-sending');});
});
})();</script>`;
}
function stockFooterCta(lang, ticker) {
  const checkRel = '/' + lang + '/checklist/earnings/?utm_source=site&utm_medium=cta&utm_campaign=stock_footer';
  const newsRel = '/' + lang + '/newsletter/?utm_source=site&utm_medium=cta&utm_campaign=stock_footer';
  const go = checklistGo(lang, 'stock_footer');
  let aria, title, note, label, placeholder, button, ok, bad, more;
  if (lang === 'zh') {
    aria = '免費領取財報解讀清單 · 開市前盤勢訊號';
    title = '免費領取財報解讀清單 · 開市前盤勢訊號';
    note = '訂閱後即開清單；不會濫發，隨時取消。';
    label = '電郵地址';
    placeholder = '你的電郵';
    button = '電郵領取清單';
    ok = '謝謝！正在開啟免費財報清單…';
    bad = '電郵地址有誤，請再試。';
    more = '或者直接打開 <a href="' + checkRel + '">財報解讀清單</a> · <a href="' + newsRel + '">電子報</a>。';
  } else {
    aria = 'Get the free earnings checklist · tape tells before the open';
    title = 'Get the free earnings checklist · tape tells before the open';
    note = 'Email signup opens the checklist. No spam. Unsubscribe anytime.';
    label = 'Email address';
    placeholder = 'you@email.com';
    button = 'Email me the checklist';
    ok = 'Thanks! Opening your free earnings checklist…';
    bad = 'Please check the email address and try again.';
    more = 'Or open the <a href="' + checkRel + '">earnings checklist</a> · <a href="' + newsRel + '">newsletter</a>.';
  }
  const fid = 'ct-nl-end-' + String(ticker).replace(/[^A-Za-z0-9.\-]/g, '_').toLowerCase();
  const okLit = JSON.stringify(ok).replace(/</g, '\\u003c');
  const badLit = JSON.stringify(bad).replace(/</g, '\\u003c');
  const goLit = JSON.stringify(go).replace(/</g, '\\u003c');
  return (
    '<aside class="ct-nl-end" data-src="footer" data-ticker="' + esc(ticker) + '" aria-label="' + esc(aria) + '">' +
    '<p class="ct-nl-end__t">' + esc(title) + '</p>' +
    '<p class="ct-nl-end__n">' + esc(note) + ' ' + more + '</p>' +
    '<form class="ct-nl-end__f" action="' + NL_ENDPOINT + '" method="post">' +
    '<label class="sr" for="' + fid + '">' + esc(label) + '</label>' +
    '<input class="ct-nl-end__in" id="' + fid + '" type="email" name="email" required autocomplete="email" placeholder="' + esc(placeholder) + '">' +
    '<input type="hidden" name="lang" value="' + lang + '">' +
    '<input type="hidden" name="src" value="footer">' +
    '<input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">' +
    '<div class="cf-turnstile" data-sitekey="0x4AAAAAAF1CD19oqPdgLqWt"></div>' +
    '<button class="ct-nl-end__btn" type="submit">' + esc(button) + '</button>' +
    '</form>' +
    '<script>(function(){var ok=' + okLit + ',bad=' + badLit + ',go=' + goLit + ';' +
    'var f=document.currentScript.previousElementSibling;if(!f||f.tagName!=="FORM")return;' +
    'f.addEventListener("submit",function(e){e.preventDefault();if(f.getAttribute("data-sending"))return;' +
    'var d=new FormData(f);var tok=d.get("cf-turnstile-response")||"";if(!tok){f.insertAdjacentHTML("afterend","<p class=\\"ct-nl-end__ok\\">"+bad+"<\\/p>");return;}f.setAttribute("data-sending","1");' +
    'fetch(f.action,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:d.get("email"),lang:d.get("lang"),src:d.get("src"),website:d.get("website"),"cf-turnstile-response":tok})})' +
    '.then(function(r){return r.json()}).then(function(j){if(!j||!j.ok){f.removeAttribute("data-sending");f.insertAdjacentHTML("afterend","<p class=\\"ct-nl-end__ok\\">"+bad+"<\\/p>");return;}' +
    'f.outerHTML="<p class=\\"ct-nl-end__ok\\">"+ok+"<\\/p>";if(window.gtag)gtag("event","newsletter_signup",{lang:d.get("lang"),src:d.get("src")||"footer"});if(j.token){location.assign(go+(go.indexOf("?")>=0?"&":"?")+"t="+encodeURIComponent(j.token));}})' +
    '.catch(function(){f.removeAttribute("data-sending");});});})();</script>' +
    '</aside>'
  );
}


const slug = t => t.replace(/[^A-Za-z0-9.\-]/g, '_');  // same as px/ file names
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
// tv_symbols values are "EXCHANGE:CODE" (same map as the homepage tvCard). Both parts must be a symbol token.
const TV_PART = /^[A-Z0-9.!_-]+$/i;
// Symbol pages that TradingView answers 404 for (checked 2026-10-21). PSKY is in tv_symbols as
// NASDAQ:PSKY, but that symbol page 404s, so the link and the widget both skip the exchange prefix
// and use the plain ticker (chart/?symbol=PSKY, widget symbol=PSKY).
// The same plain ticker is used when tv_symbols has no entry (SPX, VIX, NDX, RUT, TNX, FMCC, FNMA,
// ES_F, TCBI) or the code is not a symbol token. NYSE is stored as NYSE:^NYA; "^" is not a token,
// so the widget symbol is NYSE, matching the chart-link fallback.
const TV_SYMBOL_404 = new Set(['PSKY']);
// Widget page language. Checked 2026-10-26 against s.tradingview.com/widgetembed: zh_TW → zh-Hant,
// en → en.
const TV_LOCALE = { zh: 'zh_TW', en: 'en' };
const TV_FRAME_HOSTS = ['https://s.tradingview.com', 'https://www.tradingview.com'];

function tvMappedSymbol(ticker, symbols) {
  const sym = !TV_SYMBOL_404.has(ticker) && symbols && symbols[ticker];
  const parts = typeof sym === 'string' ? sym.split(':') : [];
  // TradingView writes share classes with a dot: NYSE:BRK.B, not the NYSE:BRK-B stored in tv_symbols.
  if (parts.length === 2) parts[1] = parts[1].replace(/-/g, '.');
  if (parts.length === 2 && TV_PART.test(parts[0]) && TV_PART.test(parts[1])) {
    return { symbol: parts[0] + ':' + parts[1], fallback: false };
  }
  return { symbol: ticker, fallback: true };
}
function tvChartLink(ticker, symbols) {
  const mapped = tvMappedSymbol(ticker, symbols);
  if (!mapped.fallback) {
    const parts = mapped.symbol.split(':');
    return {
      href: 'https://www.tradingview.com/symbols/'
        + encodeURIComponent(parts[0]) + '-' + encodeURIComponent(parts[1])
        + '/?aff_id=1172819',
      fallback: false,
    };
  }
  return {
    href: 'https://www.tradingview.com/chart/?symbol=' + encodeURIComponent(ticker) + '&aff_id=1172819',
    fallback: true,
  };
}
// Plain iframe URL. No external script, and no aff_id (that stays on the symbol/chart links).
// Param names match tv.js generateUrl / widgetembed extractWidgetSettings (2026-10-26): the widget
// reads the query string (it overrides the hash). hide_side_toolbar=1 hides the drawing bar;
// allow_symbol_change=0 locks the symbol.
function tvWidgetSrc(ticker, symbols, lang) {
  const q = new URLSearchParams({
    symbol: tvMappedSymbol(ticker, symbols).symbol,
    interval: 'D',
    theme: 'light',
    style: '1',
    timezone: 'Asia/Hong_Kong',
    hide_side_toolbar: '1',
    allow_symbol_change: '0',
    locale: TV_LOCALE[lang] || 'en',
  });
  return 'https://s.tradingview.com/widgetembed/?' + q.toString();
}
function tvChartBlock(lang, ticker, symbols, svg) {
  const src = tvWidgetSrc(ticker, symbols, lang);
  const title = T[lang].chartTitle(ticker);
  const frame = `<div class="tv-embed"><iframe class="tv-frame" title="${esc(title)}" src="${esc(src)}" loading="eager" width="100%" height="420" frameborder="0"></iframe></div>`;
  const fallback = svg ? `<div class="px-fallback">${svg}</div>` : '';
  return `<section class="c12 panel tv-chart">${frame}${fallback}</section>`;
}
// Stock pages have no CSP meta today. If one is present, the widget iframe needs these hosts.
function ensureTvFrameSrc(html) {
  return html.replace(/<meta\b[^>]*http-equiv=(["'])Content-Security-Policy\1[^>]*>/gi, tag => {
    const m = tag.match(/\bcontent=(["'])([\s\S]*?)\1/i);
    if (!m) return tag;
    let csp = m[2];
    if (/frame-src\s/i.test(csp)) {
      csp = csp.replace(/frame-src([^;]*)/i, (all, rest) => {
        let hosts = rest;
        for (const h of TV_FRAME_HOSTS) if (!hosts.includes(h)) hosts += ' ' + h;
        return 'frame-src' + hosts;
      });
    } else {
      csp = csp.replace(/\s*;?\s*$/, '') + '; frame-src ' + TV_FRAME_HOSTS.join(' ');
    }
    return tag.replace(m[2], csp);
  });
}
// Keep "</" out of inline JSON so the closing script tag cannot be forged by a string.
const jsonLd = obj => JSON.stringify(obj).replace(/<\//g, '<\\/');
// generated_hkt is "YYYY-MM-DD HH:MM" in Hong Kong time. Other values are already ISO from the data.
const asModified = s => /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(s) ? s.replace(' ', 'T') + ':00+08:00' : s;

function graph(lang, t, url, meta, stats) {
  const home = `${SITE}${lang}/`;
  const L = T[lang];
  const dataset = {
    '@type': 'Dataset',
    name: L.dsName(t),
    description: L.dsDesc(t, stats),
    url,
    creator: { '@type': 'Organization', name: 'The Crowd Tape', url: SITE },
    license: SITE,
    isAccessibleForFree: true,
    temporalCoverage: `${stats.from}/${stats.to}`,
    variableMeasured: [
      { '@type': 'PropertyValue', name: L.bullName, value: stats.bull },
      { '@type': 'PropertyValue', name: L.bearName, value: stats.bear },
      { '@type': 'PropertyValue', name: L.menName, value: stats.mentions },
    ],
  };
  const modified = asModified(stats.modified || '');
  if (modified) dataset.dateModified = modified;
  const faqs = [L.faqHow(t, stats), L.faqWhat(t, stats)].filter(x => x && x.q && x.a);
  const faqPage = faqs.length ? {
    '@type': 'FAQPage',
    mainEntity: faqs.map(f => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: { '@type': 'Answer', text: f.a },
    })),
  } : null;
  return {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'WebPage',
        url,
        name: meta.title,
        inLanguage: LANGS[lang],
        isPartOf: { '@type': 'WebSite', name: 'The Crowd Tape', url: SITE },
        ...(modified ? { dateModified: modified } : {}),
      },
      {
        '@type': 'BreadcrumbList',
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: L.home, item: home },
          { '@type': 'ListItem', position: 2, name: L.index, item: home + '#stock-index' },
          { '@type': 'ListItem', position: 3, name: t, item: url },
        ],
      },
      dataset,
      ...(faqPage ? [faqPage] : []),
    ],
  };
}

// 回到頂部: same button as the homepage. On phones it sits in the corner; body text is inset so the button does not cover it.
function toTop(label) {
  return `<button type="button" class="to-top" aria-label="${esc(label)}" title="${esc(label)}">↑</button>
<style>.to-top{position:fixed;right:24px;bottom:calc(24px + env(safe-area-inset-bottom,0px));z-index:30;width:42px;height:42px;padding:0;border-radius:999px;border:1px solid var(--line-strong);background:var(--panel);color:var(--tx-strong);font:700 19px/1 var(--f-body);cursor:pointer;box-shadow:0 3px 10px rgba(59,47,37,.15);opacity:0;pointer-events:none;transition:opacity .2s}
.to-top.on{opacity:1;pointer-events:auto}
@media(max-width:734px){.to-top{right:8px;bottom:calc(8px + env(safe-area-inset-bottom,0px));width:40px;height:40px}}</style>
<script>(function(){var b=document.querySelector('.to-top');if(!b)return;var on=false,q=false;
function u(){q=false;var s=scrollY>innerHeight;if(s!==on){on=s;b.classList.toggle('on',s)}}
addEventListener('scroll',function(){if(!q){q=true;requestAnimationFrame(u)}},{passive:true});u();
b.addEventListener('click',function(){scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})})})();</script>`;
}

function futuLink(lang, placement, tagged) {
  if (lang !== 'zh') return '';
  const href = 'https://invest.futuhk.com/invite-centre_share?lang=zh-hk&invite_code=MMKAXKFN&inviter=15056112&channel=1287&subchannel=1&global_content=%7B%22promote_content%22%3A%2230%22%2C%22promote_id%22%3A16069%2C%22promote_type%22%3A1%2C%22sub_promote_id%22%3A14%2C%22invite%22%3A15056112%7D';
  const label = tagged ? '富途牛牛 <span class="pj-tag">推廣</span>' : '富途牛牛';
  return `<a href="${href}" rel="sponsored nofollow noopener" target="_blank" data-tool="futu" data-placement="${placement}">${label}</a>`;
}

function shell(master, lang, t, list, body, meta, stats, tvHref) {
  const head = master.slice(0, master.indexOf('<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script></head>'));
  const styles = (head.match(/<style[^>]*>[\s\S]*?<\/style>/g) || []).join('\n');
  const ga = (head.match(/<script async src="https:\/\/www\.googletagmanager\.com[^>]*><\/script>\s*<script>window\.dataLayer[\s\S]*?<\/script>/) || [''])[0];
  const fonts = (head.match(/<link rel="(?:preconnect|stylesheet)"[^>]*>/g) || []).join('');
  // Same short bar as the homepage. Do not put the hero sentence in the sticky header (it made the bar ~164px and covered the page).
  const brandName = ((master.match(/<h1 class="brand">([\s\S]*?)<\/h1>/) || ['', 'The Crowd Tape'])[1] || 'The Crowd Tape').replace(/<[^>]+>/g, '').trim() || 'The Crowd Tape';
  const logo = `<a class="ap-logo" href="/${lang}/"><img src="/apple-touch-icon.png" alt="" width="22" height="22"><p class="brand">${esc(brandName)}</p></a>`;
  // 儲存網站 (Tim, 2026-10-23): the same button, tip and script as the built page, already in this language
  // Apple-style look (2026-10-27): the homepage's theme block, so stock pages share its colours, font and dark mode
  const apple = (master.match(/<style id="apple-home">[\s\S]*?<\/style>/) || [''])[0];
  const save = (master.match(/<!-- save-site -->[\s\S]*?<!-- \/save-site -->/) || [''])[0];
  const saveBtn = save ? (master.match(/<button type="button" class="save-site"[\s\S]*?<\/button>/) || [''])[0] : '';
  const url = `${SITE}${lang}/stock/${slug(t)}/`;
  const alt = Object.entries(LANGS).map(([k, h]) => `<link rel="alternate" hreflang="${h}" href="${SITE}${k}/stock/${slug(t)}/">`).join('')
    + `<link rel="alternate" hreflang="x-default" href="${SITE}zh/stock/${slug(t)}/">`;
  const sw = Object.keys(LANGS).map(k => `<a href="/${k}/stock/${slug(t)}/"${k === lang ? ' aria-current="page"' : ''}>${{ zh: '中', en: 'EN' }[k]}</a>`).join('');
  return ensureTvFrameSrc(`<!DOCTYPE html>
<html lang="${LANGS[lang]}"${apple ? '' : ' data-theme="light"'}><head>
${ga}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#fbf6ec"><meta name="apple-mobile-web-app-title" content="Crowd Tape">
<meta name="robots" content="index,follow,max-image-preview:large">
<title>${esc(meta.title)}</title>
<meta name="description" content="${esc(meta.desc)}">
<meta property="og:title" content="${esc(meta.title)}">
<meta property="og:description" content="${esc(meta.desc)}">
<meta property="og:url" content="${url}">
<meta property="og:type" content="article">
<meta property="og:image" content="${SITE}og/latest${lang === 'zh' ? '' : '-' + lang}.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="${SITE}og/latest${lang === 'zh' ? '' : '-' + lang}.png">
<link rel="canonical" href="${url}">${alt}
<script type="application/ld+json">${jsonLd(graph(lang, t, url, meta, stats))}</script>
${fonts}
${styles}
<style>
html{scroll-padding-top:64px}
.ap-logo{text-decoration:none}
header.ap-top .ap-bar{flex-wrap:nowrap;align-items:center;gap:16px;min-height:52px;padding-top:0!important;padding-bottom:0!important}
header.ap-top .site-nav{display:flex;flex-wrap:nowrap;align-items:center;gap:14px;margin:0;min-width:0}
header.ap-top .site-nav a,header.ap-top .site-nav .save-site{box-sizing:border-box;max-width:100%;border:0;background:none;color:var(--tx);font:400 14px/1 var(--f-body);padding:0;text-decoration:none;white-space:nowrap}
header.ap-top .ap-r{display:flex;align-items:center;margin-left:auto}
header.ap-top .lang-sw{position:static!important;float:none!important;inset:auto!important;display:flex;gap:2px;margin:0!important}
@media(max-width:734px){header.ap-top{position:fixed;top:0;left:0;right:0;z-index:40;width:100%}header.ap-top .ap-bar{flex-wrap:wrap;align-items:center;gap:2px 8px;row-gap:2px;padding-inline:10px;min-height:44px}header.ap-top .ap-logo{order:1;flex:1 1 auto;height:auto;min-height:44px;min-width:max-content}header.ap-top .ap-logo .brand{white-space:nowrap;overflow:visible;text-overflow:clip}header.ap-top .ap-r{order:2;flex:0 0 auto;margin-left:auto}header.ap-top .site-nav{order:3;flex:1 1 100%;min-width:100%;flex-wrap:wrap;align-items:center;gap:2px 12px}header.ap-top .nav-donate,header.ap-top .ap-don{display:none}main.stock-static{padding-top:var(--stock-hd,104px);scroll-margin-top:0}html{scroll-padding-top:var(--stock-hd,104px)}.ct-ledger,.ct-ledger-btn{scroll-margin-top:calc(var(--stock-hd,104px) + 8px)}main.stock-static :is(h1,h2,h3,p,li,.advice,.ct-ledger,.post,.money-bar){padding-inline-end:56px}main.stock-static :is(.post,.ct-ledger) :is(h1,h2,h3,p,li){padding-inline-end:0}}
main.stock-static{scroll-margin-top:64px}
.stock-static{padding-top:8px}.stock-static .back{text-decoration:none;display:inline-block}
.advice{margin:8px 16px 0;padding:10px 12px;border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:0 12px 12px 0;background:var(--accent-soft);font-size:14px;line-height:1.45}
.open-live{display:flex;justify-content:center;margin:8px 0 40px}.open-live a{font:600 15px/1 var(--f-body);padding:12px 20px;border-radius:999px;
background:var(--accent);color:#fff;text-decoration:none}
.site-nav .save-site{height:auto;min-height:44px;min-width:44px;padding:8px 10px;display:inline-flex;align-items:center;gap:4px;box-sizing:border-box;cursor:pointer}
.money-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;box-sizing:border-box;max-width:100%;min-width:0;margin:8px 16px 0;padding:8px 10px;border:1px dashed var(--line-strong);border-radius:12px;background:var(--panel);font-size:13px;font-weight:700}
.money-bar a,.tv-line a{color:var(--ink);text-decoration:none}
.money-bar .pj-tag,.tv-line .pj-tag,.foot .pj-tag{display:inline-block;font-size:10.5px;font-weight:700;letter-spacing:.04em;color:var(--mut);border:1px solid var(--line-strong);border-radius:999px;padding:1px 8px;line-height:1.4}
.tv-line{margin:12px 16px 8px;font-size:14px;line-height:1.45;overflow-wrap:anywhere;max-width:100%}
.foot a{font-weight:700}
.px-chart{display:block;width:100%;max-width:100%;height:auto;overflow:hidden;box-sizing:border-box}
.px-sec{box-sizing:border-box;max-width:100%;overflow:hidden}
.px-chart text{fill:var(--ink);font-size:11px;font-family:var(--f-data,system-ui,sans-serif)}
.px-cap{margin:6px 0 0;max-width:100%;overflow-wrap:anywhere}
.tv-chart{box-sizing:border-box;max-width:100%;min-width:0;overflow-x:auto;overflow-y:hidden}
.tv-embed{display:block;width:100%;max-width:100%;min-width:0;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:thin}
.tv-frame{display:block;width:100%;height:420px;border:0;box-sizing:border-box}
@media(max-width:734px){.tv-frame{min-width:600px;max-width:none}}
@media(min-width:735px){.tv-frame{min-width:0;max-width:100%}.tv-embed,.tv-chart{overflow:hidden}}
@media(max-width:480px){.tv-frame{height:320px}}
.tv-chart .px-fallback{margin-top:10px;max-width:100%;min-width:0;overflow:hidden}
.tv-chart .px-sec{border:0;padding:0;background:transparent;box-shadow:none}
.tv-chart .px-chart{max-height:140px}
${NL_CSS}
/* alignment v12 stock static: duplicate conclusion stripped from body (stripDuplicateConclusion); CSS kept as fallback full-row guard */
main.stock-static .grid>section.panel:has(>.ap-vs){grid-column:1/-1!important;min-width:0!important;box-sizing:border-box!important;overflow:visible!important}
main.stock-static .grid>section.panel:has(>.ap-vs) .ap-vs{flex-wrap:wrap!important;gap:12px 28px!important;min-width:0!important}
main.stock-static .grid>section.panel:has(>.ap-vs) .ap-vs>div{min-width:0!important}
main.stock-static .grid>section.panel:has(>.ap-vs) .ap-vs b{font-size:clamp(44px,8vw,64px)!important;white-space:nowrap!important}
main.stock-static .grid>section.panel:has(>.ap-vs) .ap-vs span{display:block!important;white-space:nowrap!important}
.sx-avs .lb.b{color:var(--bull-ink)}.sx-avs .lb.r{color:var(--bear-ink)}.av-h{display:none!important}
</style>
${apple}${apple ? `<style>header.ap-top{background:var(--navbg)!important;-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px)}
header.ap-top .ap-logo .brand{font:600 17px/1 var(--f-display);color:var(--tx);margin:0}
header.ap-top .lang-sw a{border:0!important;background:none!important;color:var(--mut);font:500 13px/1 var(--f-body);padding:0 4px;min-width:44px;min-height:44px;box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center}
header.ap-top .lang-sw a[aria-current]{background:none!important;color:var(--tx-strong)!important;font-weight:700}
header.ap-top .site-nav a.nav-donate{background:var(--accent)!important;color:#fff!important;border-radius:999px;padding:7px 14px;font-weight:600}
.stock-static .money-bar{display:flex!important;border:0;background:var(--panel);border-radius:16px}
.advice{border:0;border-radius:16px}.open-live a{font-weight:500}</style>` : ''}
</head>
<body>
<header class="top ap-top"><div class="wrap ap-bar">${logo}<nav class="site-nav" aria-label="${esc(T[lang].promo)}"><a class="ap-tools" href="/${lang}/tools/">${esc(T[lang].tools)}</a><a class="nav-donate ap-don" href="/${lang}/support/">${esc(T[lang].support)}</a>${saveBtn}</nav><div class="ap-r"><nav class="lang-sw" aria-label="Language">${sw}</nav></div></div></header>
<main class="stock-static">${conclusionMarkup(lang, t, stats)}<nav class="money-bar" aria-label="${esc(T[lang].promo)}"><span class="pj-tag">${esc(T[lang].promo)}</span><a href="/${lang}/tools/">${esc(T[lang].tools)}</a><a href="/${lang}/support/">${esc(T[lang].support)}</a><a href="https://www.tradingview.com/?aff_id=1172819" rel="sponsored noopener" target="_blank" data-tool="tradingview" data-placement="money-bar">TradingView</a><a href="https://www.stockrover.com/thecrowdtape" rel="sponsored nofollow noopener" target="_blank" data-tool="stockrover" data-placement="money-bar">Stock Rover</a><a href="https://optionstrat.com/thecrowdtape" rel="sponsored nofollow noopener" target="_blank" data-tool="optionstrat" data-placement="money-bar">OptionStrat</a>${futuLink(lang, 'money-bar', false)}</nav><p class="advice" role="note">${esc(T[lang].advice)}</p>${body}
<p class="tv-line"><span class="pj-tag">${esc(T[lang].promo)}</span> <a href="${esc(tvHref)}" rel="sponsored noopener" target="_blank" data-tool="tradingview" data-ticker="${esc(t)}">${esc(T[lang].tv)}</a></p>
${stockFooterCta(lang, t)}
<aside class="aff-article" data-tool="stockrover" style="margin:12px 16px 0;padding:14px 16px;border:1px dashed var(--line-strong);border-radius:14px;background:var(--panel)">
<p style="margin:0 0 6px;font-weight:700">${lang==='zh'?'想核對估值同基本面？用 Stock Rover 試':'Want to check valuation and fundamentals? Try Stock Rover'} <span class="pj-tag">${esc(T[lang].promo)}</span></p>
<p style="margin:0 0 10px;font-size:13px;color:var(--mut)">${lang==='zh'?'聯盟連結；你無需多付。佣金不影響好淡統計。':'Affiliate link; you pay nothing extra. Commission does not affect bull/bear stats.'}</p>
<a href="https://www.stockrover.com/thecrowdtape?utm_source=thecrowdtape&amp;utm_medium=article&amp;utm_campaign=stockrover" rel="sponsored nofollow noopener" target="_blank" data-tool="stockrover" data-placement="article" data-ticker="${esc(t)}" style="font-weight:700">${lang==='zh'?'打開 Stock Rover':'Open Stock Rover'}</a>
</aside>
<div class="open-live"><a href="/${lang}/#stock/${encodeURIComponent(t)}">${esc(T[lang].open)}</a></div>
${indexRow(lang, list)}</main>
<footer class="wrap foot"><p><a href="/${lang}/tools/">${esc(T[lang].tools)}</a> · <a href="/${lang}/support/">${esc(T[lang].support)}</a> · <a href="/${lang}/newsletter/?utm_source=site&amp;utm_medium=cta&amp;utm_campaign=stock_footer">${esc(T[lang].news)}</a> · <a href="/${lang}/embed/?t=${encodeURIComponent(t)}&amp;utm_source=stock&amp;utm_medium=footer&amp;utm_campaign=embed" class="embed-link">${esc(T[lang].embed)}</a> · <a href="https://www.tradingview.com/?aff_id=1172819" rel="sponsored noopener" target="_blank" data-tool="tradingview">TradingView <span class="pj-tag">${esc(T[lang].promo)}</span></a> · <a href="https://www.stockrover.com/thecrowdtape" rel="sponsored nofollow noopener" target="_blank" data-tool="stockrover">Stock Rover <span class="pj-tag">${esc(T[lang].promo)}</span></a> · <a href="https://optionstrat.com/thecrowdtape" rel="sponsored nofollow noopener" target="_blank" data-tool="optionstrat">OptionStrat <span class="pj-tag">${esc(T[lang].promo)}</span></a>${futuLink(lang, 'footer', true) ? ' · ' + futuLink(lang, 'footer', true) : ''}</p></footer>
<script>document.addEventListener('click',function(e){var a=e.target&&e.target.closest&&e.target.closest('a[href]');if(!a||typeof gtag!=='function')return;var u=a.href,h='';try{h=new URL(u).hostname.toLowerCase()}catch(err){return}var tool=a.getAttribute('data-tool');if(tool||h==='tradingview.com'||h.endsWith('.tradingview.com')){var aff={tool:(tool||'tradingview').toLowerCase(),lang:document.documentElement.lang||''};var ticker=a.getAttribute('data-ticker');if(ticker)aff.ticker=ticker;gtag('event','affiliate_click',aff);}if(h==='x.com'||h.endsWith('.x.com')||h==='twitter.com'||h.endsWith('.twitter.com'))gtag('event','x_outbound',{link_url:u,page:'stock',lang:document.documentElement.lang||'',transport_type:'beacon'})});</script>
${nlScript(nlCopy(lang).ok, lang)}
${save}
${toTop(T[lang].top)}
<script id="mread-stock-js">(function(){var h=document.querySelector('header.ap-top');function size(){if(!h)return;var px=Math.ceil(h.getBoundingClientRect().height);if(px<44)px=52;document.documentElement.style.setProperty('--stock-hd',px+'px');document.documentElement.style.scrollPaddingTop=px+'px'}if(h){size();addEventListener('resize',size)}var SHOW=24;function clamp(root){(root||document).querySelectorAll('.sx-avs .g,.sd-avs .g').forEach(function(g){if(g.dataset.avc)return;var links=[].filter.call(g.children,function(n){return n.tagName==='A'});if(links.length<=SHOW+2)return;g.dataset.avc='1';links.slice(SHOW).forEach(function(a){a.classList.add('av-h')});var b=document.createElement('button');b.type='button';b.className='more-btn cl-more av-more';var n=links.length-SHOW;b.textContent=/^en/i.test(document.documentElement.lang||'')?('Show '+n+' more'):('再顯示 '+n+' 項');b.addEventListener('click',function(){links.forEach(function(a){a.classList.remove('av-h')});b.remove()});g.appendChild(b)})}function letter(img){if(!img||img.tagName!=='IMG'||img.dataset.avdone)return;img.dataset.avdone='1';var t=img.getAttribute('title')||img.getAttribute('alt')||'';var ch=((t.replace(/^@/,'').trim()||'?')[0]||'?').toUpperCase();var d=document.createElement('span');d.className=img.className;d.setAttribute('aria-hidden','true');d.textContent=ch;if(img.parentNode)img.replaceWith(d)}function bind(root){(root||document).querySelectorAll('img.sx-av,img.av,img.post-av,img.ap-av,img.xh-av').forEach(function(img){if(img.dataset.avb)return;img.dataset.avb='1';img.addEventListener('error',function(){letter(img)});if(img.complete&&img.naturalWidth===0)letter(img)})}function run(){clamp(document);bind(document)}if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',run);else run()})();</script>
</body></html>
`);
}

// The long list of every stock page sits folded so phones don't scroll past hundreds of tickers (Tim, 2026-10-21);
// the links stay in the HTML for search engines.
function loadSectors() {
  try { return JSON.parse(fs.readFileSync('data/sectors.json', 'utf8')); } catch (_) { return {}; }
}

/** Related tickers from the current stock list, 6–10, ordered by mention count.
 * Same-sector peers first (data/sectors.json only covers part of the list); when a
 * ticker has no sector or fewer than 6 peers, fill with the most-mentioned other
 * tickers so every stock page carries related-stock internal links. */
function relatedTickers(t, list, sectors) {
  const sec = (sectors[t] || {}).sector;
  const peers = sec
    ? list.filter(([x]) => x !== t && (sectors[x] || {}).sector === sec).map(([x]) => x)
    : [];
  if (peers.length >= 6) return peers.slice(0, 10);
  const seen = new Set([t, ...peers]);
  for (const [x] of list) {
    if (peers.length >= 6) break;
    if (!seen.has(x)) { peers.push(x); seen.add(x); }
  }
  return peers;
}

function relatedBlock(lang, t, list, sectors) {
  const peers = relatedTickers(t, list, sectors);
  if (!peers.length) return '';
  const links = peers.map(x => `<a href="/${lang}/stock/${slug(x)}/">${esc(x)}</a>`).join(' ');
  return `<nav class="related-stocks wrap" aria-label="${esc(T[lang].related)}" style="font-size:13px;line-height:1.7;padding:8px 16px 16px"><b>${esc(T[lang].related)}</b> · ${links}</nav>`;
}

// Filled once from the page's POSTS (rankHot) before any index row is written.
let HOT = [];

function hotBlock(lang) {
  if (!HOT.length) return '';
  const links = HOT.filter(x => pageExists(lang, x.t)).map(x => `<a href="/${lang}/stock/${slug(x.t)}/">${esc(x.t)} ${x.n}</a>`).join(' ');
  return `<nav id="hot-stocks" class="wrap hot-stocks" aria-label="${esc(T[lang].hot)}" style="font-size:13px;line-height:1.8;padding:10px 16px 4px"><b>${esc(T[lang].hot)}</b> <small style="font-size:11px;font-weight:400;color:var(--muted)">${esc(T[lang].hotNote)}</small> · ${links}</nav>`;
}

const FOOT = '<footer class="wrap foot" id="foot">';

// 熱門個股 at the top of the homepage (Tim, 2026-10-27): one scrolling row of pills under the hero
const HOT_MARK = '<!-- hot-top -->';
const PROMO = '<nav class="wrap ap-promo"';

function pageExists(lang, t) { return fs.existsSync(path.join(lang, 'stock', slug(t), 'index.html')); }

function hotTop(lang) {
  if (!HOT.length) return '';
  const links = HOT.filter(x => pageExists(lang, x.t)).map(x => `<a href="/${lang}/stock/${slug(x.t)}/">${esc(x.t)} <span>${x.n}</span></a>`).join('');
  return `<nav id="hot-stocks" class="wrap hot-top" aria-label="${esc(T[lang].hot)}"><p class="ht-h"><b>${esc(T[lang].hot)}</b> <small>${esc(T[lang].hotNote)}</small></p><div class="ht-row">${links}</div></nav>`;
}

function withStockIndex(html, lang, list) {
  let s = html.replace(new RegExp(MARK + '[\\s\\S]*?' + MARK), '').replace(new RegExp(HOT_MARK + '[\\s\\S]*?' + HOT_MARK), '');
  if (!s.includes(FOOT)) {
    console.log('::warning::no footer for stock index, skip index row');
    return html;
  }
  const SLOT = '<div id="hot-slot"></div>';
  const top = s.includes(SLOT) || s.includes(PROMO);
  if (s.includes(SLOT)) s = s.replace(SLOT, HOT_MARK + hotTop(lang) + HOT_MARK + SLOT);
  else if (s.includes(PROMO)) s = s.replace(PROMO, HOT_MARK + hotTop(lang) + HOT_MARK + PROMO);
  const PROMO_FOOT = '<section class="promo-foot wrap" id="promo-foot"';
  const row = MARK + indexRow(lang, list, top) + MARK;
  // Keep the single footer promo after the stock index, not pushed back into the page.
  if (s.includes(PROMO_FOOT)) return s.replace(PROMO_FOOT, row + PROMO_FOOT);
  return s.replace(FOOT, row + FOOT);
}

function indexRow(lang, list, noHot) {
  // Only link pages that exist on disk for this language.
  const tickers = list.map(x => Array.isArray(x) ? x[0] : x).filter(t => pageExists(lang, t));
  const links = tickers.map(t => `<a href="/${lang}/stock/${slug(t)}/">${esc(t)}</a>`).join(' ');
  return (noHot ? '' : hotBlock(lang))
    + `<nav id="stock-index" class="wrap stock-index" aria-label="${esc(T[lang].index)}" style="font-size:12.5px;line-height:2;color:var(--muted);padding:12px 16px 28px">`
    + `<details><summary><b>${esc(T[lang].index)}</b>${lang === 'zh' ? `（${tickers.length}）` : ` (${tickers.length})`}</summary>${links}</details></nav>`;
}

// One <url> per <loc>; the last copy wins.
function dedupeSitemap(sm) {
  const found = [];
  for (const m of sm.matchAll(/\s*<url>[\s\S]*?<\/url>/g)) {
    const loc = (m[0].match(/<loc>([^<]*)<\/loc>/) || [])[1];
    found.push([m, loc]);
  }
  const last = new Map();
  found.forEach(([, loc], i) => { if (loc !== undefined) last.set(loc, i); });
  let out = '', pos = 0;
  found.forEach(([m, loc], i) => {
    if (loc !== undefined && last.get(loc) !== i) {
      out += sm.slice(pos, m.index);
      pos = m.index + m[0].length;
    }
  });
  return out + sm.slice(pos);
}

function avatars(html, seen) {
  return html.replace(/src="(data:image\/(png|jpe?g|webp|gif);base64,([^"]+))"/g, (m, uri, ext, b64) => {
    const h = crypto.createHash('sha1').update(b64).digest('hex').slice(0, 12);
    const f = `${h}.${ext === 'jpeg' ? 'jpg' : ext}`;
    if (!seen.has(f)) {
      seen.add(f);
      fs.writeFileSync(path.join(AV_DIR, f), Buffer.from(b64, 'base64'));
    }
    return `src="/${AV_DIR}/${f}" loading="lazy"`;
  });
}

if (require.main === module) {
(async () => {
  // 2026-12-20: this step took 1h13m in run #2382; the 90m job cap cancelled before
  // Publish 8 runs in a row. Self-limit (default 10m, STOCK_PAGES_BUDGET_MIN overrides):
  // 2026-12-21: the 35m deadline checks still let this step run 51-73m (runs #2394/#2395),
  // because a single browser evaluate/transfer can block past the deadline. A hard watchdog
  // therefore exits 0 at budget+2m so Publish still runs; unwritten pages keep old versions.
  // tickers are sorted hottest-first, pages not reached keep their previous version,
  // and the rest of the build still publishes. Avatar cleanup is skipped when cut short
  // so old pages never lose their avatar files.
  const bail = e => { console.log('::warning::股票網頁生成失敗，保留舊頁先發布：' + String((e && e.stack) || e).split('\n').slice(0, 3).join(' | ')); process.exit(0); };
  process.on('unhandledRejection', bail);
  process.on('uncaughtException', bail);
  const BUDGET_MS = Math.max(1, Number(process.env.STOCK_PAGES_BUDGET_MIN) || 10) * 60000;
  const DEADLINE = Date.now() + BUDGET_MS;
  setTimeout(() => { console.log('::warning::股票網頁硬上限到，保留舊頁先發布'); process.exit(0); }, BUDGET_MS + 120000).unref();
  let cutShort = false;
  const { chromium } = require('playwright');
  const root = path.resolve(__dirname, '..');
  const srv = await start(root);
  const b = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
  fs.mkdirSync(AV_DIR, { recursive: true });
  const seen = new Set();
  let list = null;
  let sitemapCounts = null;
  let tvSymbols = null;
  let todayData = null;
  const fallbackTickers = [];
  let fallbackPages = 0;
  const urls = [];
  const sectors = loadSectors();
  const ledger = loadLedger();
  for (const lang of Object.keys(LANGS)) {
    const file = path.resolve(lang, 'index.html');
    const p = await b.newPage();
    const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    await p.route('**/*', route => {
      const u = route.request().url();
      if (u.startsWith(srv.origin) || u.startsWith('file:')) route.continue();
      else route.abort();
    });
    await p.goto(pageUrl(srv.origin, root, file) + '#daily', { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => typeof openDive === 'function' && typeof POSTS !== 'undefined');
    await p.evaluate(async () => {
      if (window.__loadCore) await window.__loadCore();
      if (window.__loadAllPosts) await window.__loadAllPosts();
      if (window.__postsFailed) throw new Error('older posts failed to load');
    });
    if (!tvSymbols) tvSymbols = await p.evaluate(() => D.tv_symbols || {});
    if (!todayData) todayData = await p.evaluate(() => {
      const ch = D.cons_hist || {};
      const day = Object.keys(ch).sort().pop() || '';
      const v = ch[day] || {};
      return { day, generated: (D.meta && D.meta.generated_hkt) || '', bull: v.bull || [], bear: v.bear || [] };
    });
    if (!list) {
      // Facts only: distinct valid POSTS rows for tickers that have a page. rankHot applies the window.
      const packed = await p.evaluate(([min, promoSrc]) => {
        const promoRe = new RegExp(promoSrc, 'i');
        const lim = addDays(TODAY, -27), m = {};
        POSTS.forEach(x => { if (x.d >= lim) (m[x.t] = m[x.t] || new Set()).add(x.acc) });
        const list = Object.entries(m).filter(([t, s]) => s.size >= min && !UNC(t)).map(([t, s]) => [t, s.size])
          .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
        const pages = new Set(list.map(x => x[0]));
        const cut = (typeof CUT === 'number' && isFinite(CUT)) ? CUT : (Date.parse((D.meta && D.meta.cutoff_hkt) || '') || 0);
        const idOf = new Map();
        let seq = 0;
        const rows = [];
        for (const x of POSTS) {
          if (!pages.has(x.t) || typeof x.ms !== 'number' || !isFinite(x.ms)) continue;
          const post = x.p;
          let id = post ? idOf.get(post) : undefined;
          if (id == null) {
            id = (post && post.url) || x.url || ('#' + seq++);
            if (post) idOf.set(post, id);
          }
          const text = String((post && (post.text || post.en_summary)) || '');
          rows.push({ t: x.t, ms: x.ms, id, page: true, acc: x.acc, promo: !!(post && post.promo) || promoRe.test(text) });
        }
        return { list, cutoffMs: cut, rows };
      }, [MIN_ACCOUNTS, PROMO_SRC]);
      list = packed.list;
      HOT = rankHot(packed.rows, packed.cutoffMs, 7, 30);
      sitemapCounts = {};
      for (const [t] of list) sitemapCounts[t] = 0;
      for (const x of rankHot(packed.rows, packed.cutoffMs, 30, packed.rows.length + 1)) sitemapCounts[x.t] = x.n;
    }
    const names = list.map(x => x[0]);
    const pages = [];
    for (let ci = 0; ci < names.length; ci += 20) {
      if (Date.now() > DEADLINE) break;
      const chunk = names.slice(ci, ci + 20);
      pages.push(...(await p.evaluate(({ names, lang, deadline }) => names.map(t => {
      if (Date.now() > deadline) return null;
      try { openDive(t);
      const el = document.getElementById('dive').cloneNode(true);
      el.querySelectorAll('.tv-card,.lang-sw,script').forEach(x => x.remove());
      const ch = el.querySelector('#chart');
      if (ch) {
        const sec = ch.closest('section');
        const dim = sec.previousElementSibling;
        if (dim && dim.classList.contains('dim')) dim.setAttribute('data-px-dim', t);
        sec.outerHTML = '<!--px-chart:' + t + '-->';
      }
      const back = el.querySelector('button.back');
      if (back) back.outerHTML = `<a class="back" href="/${lang}/">${back.innerHTML}</a>`;
      el.querySelectorAll('button.tk[data-tk]').forEach(x => { x.outerHTML = `<a class="${x.className}" href="#stock/${encodeURIComponent(x.dataset.tk)}">${x.innerHTML}</a>` });
      el.querySelectorAll('[id]').forEach(x => x.removeAttribute('id'));
      const v = [...el.querySelectorAll('.kpis .kpi .v')].map(x => parseInt(x.textContent, 10) || 0);
      const pr = (D.prices || {})[t];
      const name = pr && pr.name ? pr.name : ((D.overrides || {})[t] || {}).name || '';
      const c = { bull: v[0] || 0, neu: v[1] || 0, none: v[2] || 0, bear: v[3] || 0 };
      const rows = POSTS.filter(x => x.t === t).sort((a, b) => a.ms - b.ms);
      const from = rows.length ? rows[0].d : TODAY;
      const to = TODAY;
      const last = rows.length ? rows[rows.length - 1] : null;
      let modified = last && last.p && last.p.time_utc ? String(last.p.time_utc) : '';
      if (!modified && D.meta) modified = D.meta.cutoff_hkt || D.meta.generated_hkt || '';
      return { t, name, c, html: el.innerHTML, from, to, modified, mentions: c.bull + c.neu + c.none + c.bear };
      } catch (e) { return null; }
    }), { names: chunk, lang, deadline: DEADLINE })).filter(Boolean));
    }
    if (pages.length < names.length) {
      cutShort = true;
      console.log(`::warning::股票網頁 ${lang} 超過時間預算，今次更新 ${pages.length}/${names.length} 隻，其餘保留舊頁，下次再續`);
    }
    if (errs.length) console.log('::warning::股票網頁生成時有錯誤（保留舊頁照發布）：' + errs.join('；'));
    const master = fs.readFileSync(file, 'utf8');
    const have = new Set(names.map(slug));
    const dir = path.join(lang, 'stock');
    fs.mkdirSync(dir, { recursive: true });
    for (const d of fs.readdirSync(dir)) if (!have.has(d)) fs.rmSync(path.join(dir, d), { recursive: true, force: true });
    const n = Object.fromEntries(list);
    for (const pg of pages) {
      if (Date.now() > DEADLINE) {
        cutShort = true;
        console.log(`::warning::股票網頁 ${lang} 寫入超過時間預算，停喺 ${pg.t}，其餘保留舊頁，下次再續`);
        break;
      }
      let body = pg.html.replace(/href="#stock\/([^"]+)"/g, (m, k) => {
        const tk = decodeURIComponent(k);
        return names.includes(tk) ? `href="/${lang}/stock/${slug(tk)}/"` : `href="/${lang}/#stock/${k}"`;
      }).replace(/href="#(account\/[^"]+)"/g, `href="/${lang}/#$1"`);
      body = stripDuplicateConclusion(body);
      body = avatars(body, seen);
      const svg = buildPxChartFromFile(root, pg.t, T[lang].pxCap, T[lang].pxAria(pg.t));
      // Iframe fills the old chart slot. The SVG stays under it when the px file exists.
      // The "recent changes" heading stays too: the iframe is there even with no SVG.
      body = body.replace('<!--px-chart:' + pg.t + '-->', tvChartBlock(lang, pg.t, tvSymbols, svg));
      const boxed = insertAfterKpis(body, ledgerMarkup(lang, pg.t, ledger));
      if (boxed === body) {
        console.log('::warning::股票網頁沒有電子報位置，跳過呢頁保留舊版：' + lang + '/' + pg.t);
        continue;
      }
      body = boxed + relatedBlock(lang, pg.t, list, sectors);
      const meta = { title: T[lang].title(pg.t, pg.name, pg.c), desc: T[lang].desc(pg.t, n[pg.t], pg.c) };
      const stats = { bull: pg.c.bull, bear: pg.c.bear, neu: pg.c.neu, none: pg.c.none, mentions: pg.mentions, from: pg.from, to: pg.to, modified: pg.modified };
      const link = tvChartLink(pg.t, tvSymbols);
      if (link.fallback) {
        fallbackPages++;
        if (!fallbackTickers.includes(pg.t)) fallbackTickers.push(pg.t);
      }
      fs.mkdirSync(path.join(dir, slug(pg.t)), { recursive: true });
      fs.writeFileSync(path.join(dir, slug(pg.t), 'index.html'), shell(master, lang, pg.t, names, body, meta, stats, link.href));
      urls.push(`${lang}/stock/${slug(pg.t)}/`);
      if (lang === 'en') { fs.mkdirSync('embed', { recursive: true }); fs.writeFileSync(path.join('embed', slug(pg.t) + '.html'), EMBED.card(pg.t, slug(pg.t), pg.name, pg.c, pg.to)); }
    }
    { const hd = master.slice(0, master.indexOf('</head>'));
      const ga = (hd.match(/<script async src="https:\/\/www\.googletagmanager\.com[^>]*><\/script>\s*<script>window\.dataLayer[\s\S]*?<\/script>/) || [''])[0];
      fs.mkdirSync(path.join(lang, 'embed'), { recursive: true });
      fs.writeFileSync(path.join(lang, 'embed', 'index.html'), EMBED.howto(lang, ga, names.includes('NVDA') ? 'NVDA' : slug(names[0]))); }
    if (lang === 'en') {
      // /embed/index.html is a thin redirect to /zh/embed/, not a ticker card.
      // GitHub 管理員 should keep running this stock_pages step so rootStub() is rewritten and not deleted.
      fs.mkdirSync('embed', { recursive: true });
      fs.writeFileSync(path.join('embed', 'index.html'), EMBED.rootStub());
      if (todayData) {
        fs.writeFileSync(path.join('embed', 'today.html'), EMBED.today('zh', todayData));
        fs.writeFileSync(path.join('embed', 'today-en.html'), EMBED.today('en', todayData));
      }
      for (const f of fs.readdirSync('embed')) {
        if (f === 'index.html' || f === 'today.html' || f === 'today-en.html') continue;
        if (f.endsWith('.html') && !have.has(f.slice(0, -5))) fs.rmSync(path.join('embed', f));
      }
    }
    // link row above the footer of the language page (idempotent: drop any previous marked row first)
    fs.writeFileSync(file, withStockIndex(master, lang, list));
    await p.close();
  }
  // Root / is the Chinese master. Same zh row as /zh/, links stay /zh/stock/...
  if (list) {
    const rootFile = path.join(root, 'index.html');
    fs.writeFileSync(rootFile, withStockIndex(fs.readFileSync(rootFile, 'utf8'), 'zh', list));
  }
  if (!cutShort) for (const f of fs.readdirSync(AV_DIR)) if (!seen.has(f)) fs.rmSync(path.join(AV_DIR, f));

  // sitemap: drop old stock rows, add the current ones
  let sm = fs.readFileSync('sitemap.xml', 'utf8').replace(/\s*<url><loc>[^<]*\/stock\/[^<]*<\/loc>[\s\S]*?<\/url>/g, '');
  const siteEsc = SITE.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const gen = (sm.match(new RegExp('<loc>' + siteEsc + '</loc><lastmod>([^<]+)')) || [])[1]
    || (sm.match(/<lastmod>([^<]+)<\/lastmod>/) || [])[1]
    || new Date().toLocaleString('sv-SE', {timeZone: 'Asia/Hong_Kong'}).replace(' ', 'T') + '+08:00';
  const keep = new Set(sitemapTickers(sitemapCounts, 2));
  const smList = list.filter(([t]) => keep.has(t) && Object.keys(LANGS).every(k => pageExists(k, t)));
  console.log(`sitemap: ${smList.length} stock tickers kept, ${list.length - smList.length} left out (<2 mentions / 30d)`);
  const rows = smList.map(([t]) => {
    const alt = Object.entries(LANGS).map(([k, h]) => `<xhtml:link rel="alternate" hreflang="${h}" href="${SITE}${k}/stock/${slug(t)}/"/>`).join('');
    return Object.keys(LANGS).map(k => `  <url><loc>${SITE}${k}/stock/${slug(t)}/</loc><lastmod>${gen}</lastmod><changefreq>daily</changefreq>${alt}</url>`).join('\n');
  }).join('\n');
  sm = sm.replace(/\s*<url><loc>[^<]*\/embed\/<\/loc>[\s\S]*?<\/url>/g, '');
  const ealt = Object.entries(LANGS).map(([k, h]) => `<xhtml:link rel="alternate" hreflang="${h}" href="${SITE}${k}/embed/"/>`).join('');
  const erows = Object.keys(LANGS).map(k => `  <url><loc>${SITE}${k}/embed/</loc><lastmod>${gen}</lastmod><changefreq>daily</changefreq>${ealt}</url>`).join('\n');
  sm = dedupeSitemap(sm.replace('</urlset>', rows + '\n' + erows + '\n</urlset>'));
  fs.writeFileSync('sitemap.xml', sm);

  const nvdaPx = path.join(root, 'px', 'NVDA.json');
  const nvdaPage = path.join(root, 'en', 'stock', 'NVDA', 'index.html');
  if (fs.existsSync(nvdaPx) && fs.existsSync(nvdaPage)) {
    const nvdaHtml = fs.readFileSync(nvdaPage, 'utf8');
    if (!nvdaHtml.includes('class="px-chart"')) {
      console.log('::warning::en/stock/NVDA/ missing <svg class="px-chart">');
    }
    const frame = (nvdaHtml.match(/<iframe\b[^>]*class="tv-frame"[^>]*>/) || [''])[0];
    if (!frame.includes('s.tradingview.com/widgetembed/') || frame.includes('aff_id')) {
      console.log('::warning::en/stock/NVDA/ missing TradingView iframe (or iframe has aff_id)');
    }
  }

  // check a few pages at desktop and phone width
  const bad = [];
  for (const u of [urls[0], urls[Math.floor(urls.length / 2)], urls[urls.length - 1]].filter(Boolean)) {
    for (const w of [1280, 390]) {
      const p = await b.newPage({ viewport: { width: w, height: 844 }, javaScriptEnabled: false });
      await p.route(/^https?:/, r => r.abort());
      await p.goto('file://' + path.resolve(u, 'index.html'));
      const info = await p.evaluate(() => {
        const frame = document.querySelector('iframe.tv-frame');
        const r = frame ? frame.getBoundingClientRect() : null;
        return {
          ovf: document.documentElement.scrollWidth > innerWidth + 1,
          len: document.body.innerText.length,
          frameH: r ? Math.round(r.height) : 0,
          frameW: r ? Math.round(r.width) : 0,
          vw: innerWidth,
        };
      });
      const expectH = w <= 480 ? 320 : 420;
      // #369: @media (max-width: 734px) sets .tv-frame { min-width: 600px }.
      // That width scrolls inside .tv-embed / .tv-chart, so a ~600px frame on a
      // <=734px viewport is valid when page-level overflow (info.ovf) is false.
      const narrowMinFrame = info.vw <= 734 && Math.abs(info.frameW - 600) <= 2;
      const frameWOk = info.frameW > 100 && (info.frameW <= info.vw + 1 || narrowMinFrame);
      const ok = !info.ovf && info.len > 500 && Math.abs(info.frameH - expectH) <= 2 && frameWOk;
      console.log(`${ok ? 'ok ' : 'BAD'} ${w}px ${u}`, info.ovf ? 'overflow' : '', info.len, 'frame', info.frameW + 'x' + info.frameH);
      if (!ok) bad.push(`${w}px ${u}`);
      await p.close();
    }
  }
  await b.close();
  srv.server.close();
  console.log('tv fallback pages ' + fallbackPages + ' tickers ' + fallbackTickers.join(','));
  console.log(`股票網頁：${list.length} 檔 × ${Object.keys(LANGS).length} 個語言，頭像 ${seen.size} 個`);
  if (bad.length) console.log('::warning::股票網頁檢查不合格（照發布，待跟進）：' + bad.join('、'));
})().catch(e => { console.log('::warning::股票網頁生成失敗，保留舊頁先發布：' + String((e && e.stack) || e).split('\n').slice(0, 3).join(' | ')); process.exit(0); });
}

module.exports = { avatars, dedupeSitemap, esc, slug, toTop, shell, stockFooterCta, settledHistory, historyMarkup, ledgerMarkup, conclusionMarkup, stripDuplicateConclusion, tickerSearchMarkup, relatedTickers, relatedBlock, tvWidgetSrc, tvMappedSymbol, tvChartLink, tvChartBlock, ensureTvFrameSrc, TV_LOCALE, TV_SYMBOL_404, T };
