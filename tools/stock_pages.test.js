// Iframe src for the static stock-page TradingView chart.
// node --test tools/stock_pages.test.js
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');
const { tvWidgetSrc, tvMappedSymbol, tvChartLink, tvChartBlock, ensureTvFrameSrc, T } = require('./stock_pages.js');

const SYMBOLS = {
  NVDA: 'NASDAQ:NVDA',
  'BRK.B': 'NYSE:BRK-B',
  PSKY: 'NASDAQ:PSKY',
  SPY: 'AMEX:SPY',
};

test('symbol mapping: exchange prefix, dot share class, 404 list and unknown ticker', () => {
  assert.deepEqual(tvMappedSymbol('NVDA', SYMBOLS), { symbol: 'NASDAQ:NVDA', fallback: false });
  assert.deepEqual(tvMappedSymbol('BRK.B', SYMBOLS), { symbol: 'NYSE:BRK.B', fallback: false });
  // PSKY is mapped, but the symbol page 404s, so the widget gets the plain ticker.
  assert.deepEqual(tvMappedSymbol('PSKY', SYMBOLS), { symbol: 'PSKY', fallback: true });
  assert.deepEqual(tvMappedSymbol('SPX', SYMBOLS), { symbol: 'SPX', fallback: true });
  assert.deepEqual(tvMappedSymbol('NOPE', { NOPE: 'not a symbol' }), { symbol: 'NOPE', fallback: true });
  assert.deepEqual(tvMappedSymbol('ZZ', { ZZ: 'ONLYONE' }), { symbol: 'ZZ', fallback: true });
});

test('iframe src: locales, widget params, no aff_id', () => {
  const locales = { zh: 'zh_TW', en: 'en' };
  for (const [lang, locale] of Object.entries(locales)) {
    const src = tvWidgetSrc('NVDA', SYMBOLS, lang);
    const u = new URL(src);
    assert.equal(u.origin + u.pathname, 'https://s.tradingview.com/widgetembed/');
    assert.equal(u.searchParams.get('symbol'), 'NASDAQ:NVDA');
    assert.equal(u.searchParams.get('interval'), 'D');
    assert.equal(u.searchParams.get('theme'), 'light');
    assert.equal(u.searchParams.get('style'), '1');
    assert.equal(u.searchParams.get('timezone'), 'Asia/Hong_Kong');
    assert.equal(u.searchParams.get('hide_side_toolbar'), '1');
    assert.equal(u.searchParams.get('allow_symbol_change'), '0');
    assert.equal(u.searchParams.get('locale'), locale);
    assert.equal(u.searchParams.get('aff_id'), null);
    assert.equal(src.includes('aff_id'), false);
  }
  assert.equal(new URL(tvWidgetSrc('BRK.B', SYMBOLS, 'en')).searchParams.get('symbol'), 'NYSE:BRK.B');
  const psky = new URL(tvWidgetSrc('PSKY', SYMBOLS, 'zh'));
  assert.equal(psky.searchParams.get('symbol'), 'PSKY');
  assert.equal(psky.searchParams.get('locale'), 'zh_TW');
  assert.equal(new URL(tvWidgetSrc('SPX', SYMBOLS, 'en')).searchParams.get('symbol'), 'SPX');
});

test('other TradingView links keep aff_id=1172819', () => {
  const mapped = tvChartLink('BRK.B', SYMBOLS);
  assert.equal(mapped.fallback, false);
  assert.equal(mapped.href, 'https://www.tradingview.com/symbols/NYSE-BRK.B/?aff_id=1172819');
  const fb = tvChartLink('PSKY', SYMBOLS);
  assert.equal(fb.fallback, true);
  assert.equal(fb.href, 'https://www.tradingview.com/chart/?symbol=PSKY&aff_id=1172819');
  const unknown = tvChartLink('SPX', SYMBOLS);
  assert.equal(unknown.fallback, true);
  assert.ok(unknown.href.includes('aff_id=1172819'));
  assert.ok(!tvWidgetSrc('NVDA', SYMBOLS, 'en').includes('aff_id'));
});

test('chart block is a plain iframe above the svg', () => {
  const svg = '<section class="c12 panel px-sec"><svg class="px-chart"></svg></section>';
  const html = tvChartBlock('en', 'NVDA', SYMBOLS, svg);
  assert.match(html, /<iframe class="tv-frame"[^>]*loading="eager"/);
  assert.equal(/<script/i.test(html), false);
  assert.ok(html.indexOf('class="tv-frame"') < html.indexOf('class="px-chart"'));
  assert.equal(html.includes('aff_id'), false);
  const src = html.match(/src="([^"]+)"/)[1].replace(/&amp;/g, '&');
  assert.equal(new URL(src).searchParams.get('symbol'), 'NASDAQ:NVDA');
  const bare = tvChartBlock('en', 'PSKY', SYMBOLS, '');
  assert.match(bare, /title="\$PSKY TradingView chart"/);
  assert.match(bare, /locale=en/);
  assert.equal(bare.includes('px-chart'), false);
  assert.match(tvChartBlock('zh', 'NVDA', SYMBOLS, ''), /title="\$NVDA TradingView 走勢圖"/);
});

test('CSP meta gains TradingView frame-src; pages without one are unchanged', () => {
  assert.equal(ensureTvFrameSrc('<meta charset="utf-8">'), '<meta charset="utf-8">');
  const meta = '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'">';
  const once = ensureTvFrameSrc(meta);
  assert.match(once, /frame-src https:\/\/s\.tradingview\.com https:\/\/www\.tradingview\.com/);
  assert.equal(ensureTvFrameSrc(once), once);
  const partial = '<meta http-equiv="Content-Security-Policy" content="frame-src \'self\' https://s.tradingview.com">';
  const filled = ensureTvFrameSrc(partial);
  assert.match(filled, /frame-src 'self' https:\/\/s\.tradingview\.com https:\/\/www\.tradingview\.com/);
  assert.equal(filled.includes('https://s.tradingview.com https://s.tradingview.com'), false);
});

function iframeSrc(html) {
  const visible = html.replace(/<noscript\b[^>]*>[\s\S]*?<\/noscript>/gi, '');
  const m = visible.match(/<iframe\b[^>]*class="tv-frame"[^>]*>/i);
  assert.ok(m, 'missing visible tv-frame iframe');
  const src = m[0].match(/\bsrc="([^"]*)"/);
  assert.ok(src, 'iframe has no src');
  return { tag: m[0], src: src[1].replace(/&amp;/g, '&').replace(/&#38;/g, '&'), visible };
}

test('generated stock pages embed the iframe and keep the svg', () => {
  const root = path.join(__dirname, '..');
  const titles = {
    zh: 'title="$NVDA TradingView 走勢圖"',
    en: 'title="$NVDA TradingView chart"',
  };
  const locales = { zh: 'zh_TW', en: 'en' };
  for (const lang of ['zh', 'en']) {
    const page = path.join(root, lang, 'stock', 'NVDA', 'index.html');
    assert.ok(fs.existsSync(page), 'missing ' + page);
    const html = fs.readFileSync(page, 'utf8');
    const { tag, src, visible } = iframeSrc(html);
    const u = new URL(src);
    assert.equal(u.origin + u.pathname, 'https://s.tradingview.com/widgetembed/');
    assert.equal(u.searchParams.get('symbol'), 'NASDAQ:NVDA');
    assert.equal(u.searchParams.get('locale'), locales[lang]);
    assert.equal(u.searchParams.get('hide_side_toolbar'), '1');
    assert.equal(u.searchParams.get('allow_symbol_change'), '0');
    assert.equal(u.searchParams.get('timezone'), 'Asia/Hong_Kong');
    assert.equal(u.searchParams.get('aff_id'), null);
    assert.equal(tag.includes('aff_id'), false);
    assert.equal(/<script\b[^>]*src=["'][^"']*tradingview\.com/i.test(html), false);
    assert.ok(visible.indexOf('class="tv-frame"') < visible.indexOf('class="px-chart"'));
    assert.ok(tag.includes(titles[lang]));
    assert.match(html, /\.tv-frame\{[^}]*width:100%[^}]*height:420px[^}]*border:0/);
    assert.match(html, /@media\(max-width:480px\)\{\.tv-frame\{height:320px\}\}/);
    assert.ok(html.includes('aff_id=1172819'));
    const line = html.match(/<p class="tv-line">[\s\S]*?<\/p>/);
    assert.ok(line && line[0].includes('aff_id=1172819'));
    assert.equal(line[0].includes('widgetembed'), false);
  }
  const samples = [
    ['BRK.B', 'NYSE:BRK.B'],
    ['PSKY', 'PSKY'],
    ['SPX', 'SPX'],
  ];
  for (const [ticker, symbol] of samples) {
    const page = path.join(root, 'en', 'stock', ticker, 'index.html');
    if (!fs.existsSync(page)) continue;
    const { src } = iframeSrc(fs.readFileSync(page, 'utf8'));
    assert.equal(new URL(src).searchParams.get('symbol'), symbol, ticker);
    assert.equal(new URL(src).searchParams.has('aff_id'), false, ticker);
  }
});

test('EN stock title and meta stay within SERP length', () => {
  const cases = [
    { t: 'AAPL', nm: 'Apple Inc.', n: 52, c: { bull: 9, bear: 5, neu: 29, none: 9 } },
    { t: 'NVDA', nm: 'NVIDIA Corporation', n: 60, c: { bull: 12, bear: 8, neu: 29, none: 11 } },
    { t: 'BRK.B', nm: 'Berkshire Hathaway Inc. Class B', n: 200, c: { bull: 120, bear: 80, neu: 199, none: 99 } },
  ];
  for (const x of cases) {
    const title = T.en.title(x.t, x.nm, x.c);
    const desc = T.en.desc(x.t, x.n, x.c);
    assert.ok(title.startsWith(x.t + ' '), title);
    assert.ok(title.endsWith('| The Crowd Tape'), title);
    assert.ok(title.length <= 70, `${title} (${title.length})`);
    assert.ok(desc.length >= 120 && desc.length <= 160, `${desc} (${desc.length})`);
    assert.match(desc, new RegExp('\\$' + x.t.replace('.', '\\.')));
  }
});

const { settledHistory, historyMarkup, ledgerMarkup } = require('./stock_pages.js');

const FT = {
  from: '2026-10-06', horizon: 10,
  rows: [
    { ticker: 'NVDA', side: 'bull', signal: '2026-10-06', entry: '2026-10-07', exit: '2026-10-21', ret: 0.05, qqq: 0.01, spy: 0.008, xs: 0.04, xs_spy: 0.042 },
    { ticker: 'NVDA', side: 'bear', signal: '2026-11-02', entry: '2026-11-03', exit: '2026-11-17', ret: -0.03, qqq: 0.005, spy: 0.004, xs: 0.035, xs_spy: 0.034 },
    { ticker: 'NVDA', side: 'bull', signal: '2026-11-25', entry: '2026-11-25', exit: '2026-12-10', ret: -0.02, qqq: 0.01, spy: 0.01, xs: -0.03, xs_spy: -0.03 },
    { ticker: 'AMD', side: 'bull', signal: '2026-11-25', entry: '2026-11-25', exit: '2026-12-10', ret: 0.1, qqq: 0.01, spy: 0.01, xs: 0.09, xs_spy: 0.09 },
    { ticker: 'NVDA', side: 'bull', signal: 'bad', xs: null },
  ],
};

test('settledHistory: only this ticker, settled rows, newest first', () => {
  const rows = settledHistory(FT, 'NVDA');
  assert.deepEqual(rows.map(r => r.signal), ['2026-11-25', '2026-11-02', '2026-10-06']);
  assert.deepEqual(settledHistory(FT, 'ZZZZ'), []);
  assert.deepEqual(settledHistory(null, 'NVDA'), []);
});

test('historyMarkup: zh table with summary, direction and QQQ/SPY excess', () => {
  const html = historyMarkup('zh', 'NVDA', FT);
  assert.match(html, /\$NVDA 共同看好／看淡歷史成績/);
  assert.match(html, /共 3 次/);
  assert.match(html, /共同看好 2 次、共同看淡 1 次/);
  assert.match(html, /跑贏 2\/3 次/);
  assert.match(html, /2026-11-25/);
  assert.match(html, /-3\.0%/);
  assert.match(html, /相對 QQQ/);
  assert.match(html, /相對 SPY/);
  assert.match(html, /不構成投資建議/);
  assert.equal(historyMarkup('zh', 'ZZZZ', FT), '');
});

test('historyMarkup: en table; ledger embeds history before the pay CTA', () => {
  const html = historyMarkup('en', 'NVDA', FT);
  assert.match(html, /consensus history and follow-through/);
  assert.match(html, /Consensus bearish/);
  assert.match(html, /vs QQQ/);
  const ledger = ledgerMarkup('zh', 'NVDA', FT);
  assert.ok(ledger.indexOf('class="ct-history"') > -1);
  assert.ok(ledger.indexOf('class="ct-history"') < ledger.indexOf('class="ct-ledger-btn"'));
});


const { conclusionMarkup, stripDuplicateConclusion, tickerSearchMarkup } = require('./stock_pages.js');

test('conclusionMarkup: zh verdict, counts, window, search form', () => {
  const html = conclusionMarkup('zh', 'NVDA', { bull: 5, bear: 1, neu: 2, none: 3, mentions: 11, from: '2026-11-14', to: '2026-12-12' });
  assert.match(html, /一分鐘結論/);
  assert.match(html, /\$NVDA 目前<span class="up">共同看多<\/span>：5 個帳號看多、1 個看空、2 個中性、3 個未表態（共 11 個帳號提及，資料窗 2026-11-14 至 2026-12-12 HKT）/);
  assert.match(html, /唔係買賣建議/);
  assert.match(html, /class="ct-tksearch"/);
  assert.match(html, /搜尋其他股票代號/);
});

test('conclusionMarkup: en bearish / split / thin sample, no invented numbers', () => {
  assert.match(conclusionMarkup('en', 'XYZ', { bull: 0, bear: 3, neu: 0, none: 1, mentions: 4, from: '2026-12-01', to: '2026-12-12' }), /jointly bearish<\/span>: 0 accounts bullish, 3 bearish/);
  assert.match(conclusionMarkup('en', 'XYZ', { bull: 2, bear: 2 }), /split between bullish and bearish/);
  assert.match(conclusionMarkup('zh', 'XYZ', { bull: 1, bear: 0 }), /樣本不足，未形成共識/);
  assert.match(conclusionMarkup('en', 'XYZ', {}), /not enough stances/);
});

test('tickerSearchMarkup: normalises ticker, falls back to homepage view', () => {
  const html = tickerSearchMarkup('en');
  assert.match(html, /data-lang="en"/);
  assert.match(html, /\/stock\//);
  assert.match(html, /#stock\//);
  assert.match(html, /method:'HEAD'/);
});


const { relatedTickers, relatedBlock } = require('./stock_pages.js');

test('relatedTickers: same-sector peers first, capped at 10', () => {
  const list = [['NVDA', 50], ...Array.from({ length: 12 }, (_, i) => ['T' + i, 40 - i]), ['ZZZ', 1]];
  const sectors = { NVDA: { sector: 'Technology' }, ZZZ: { sector: 'Energy' } };
  for (let i = 0; i < 12; i++) sectors['T' + i] = { sector: 'Technology' };
  const peers = relatedTickers('NVDA', list, sectors);
  assert.equal(peers.length, 10);
  assert.ok(!peers.includes('NVDA') && !peers.includes('ZZZ'));
});

test('relatedTickers: no sector still gets related links (most-mentioned fill)', () => {
  const list = [['AAPL', 90], ['NVDA', 80], ['MSFT', 70], ['AMZN', 60], ['META', 50], ['TSLA', 40], ['ZZZ', 1]];
  const peers = relatedTickers('ZZZ', list, {});
  assert.deepEqual(peers, ['AAPL', 'NVDA', 'MSFT', 'AMZN', 'META', 'TSLA']);
  const html = relatedBlock('zh', 'ZZZ', list, {});
  assert.match(html, /class="related-stocks/);
  assert.match(html, /href="\/zh\/stock\/NVDA\//);
  assert.match(html, /相關股票/);
});

test('relatedTickers: few sector peers are topped up, no duplicates, never self', () => {
  const list = [['AAA', 9], ['BBB', 8], ['CCC', 7], ['DDD', 6], ['EEE', 5], ['FFF', 4], ['GGG', 3]];
  const sectors = { AAA: { sector: 'Energy' }, BBB: { sector: 'Energy' } };
  const peers = relatedTickers('AAA', list, sectors);
  assert.equal(peers[0], 'BBB');
  assert.equal(peers.length, 6);
  assert.equal(new Set(peers).size, 6);
  assert.ok(!peers.includes('AAA'));
});

test('stripDuplicateConclusion: removes lower dive panel, keeps other panels', () => {
  const dup = '<div class="grid">\n <section class="c12 panel" style="margin:12px 0"><h2>一分鐘結論</h2><div class="ap-vs" aria-label="看好對看淡帳號數"><div><b class="up">23</b></div></div><p class="note">部分一致。</p></section>\n  <section class="c4 panel"><h2>追蹤帳號的觀點分布</h2></section></div>';
  const out = stripDuplicateConclusion(dup);
  assert.doesNotMatch(out, /一分鐘結論|ap-vs/);
  assert.match(out, /追蹤帳號的觀點分布/);
  const dupEn = '<section class="c12 panel" style="margin:12px 0"><h2>One-minute conclusion</h2><div class="ap-vs"><div><b>30</b></div></div></section><section class="c4 panel"><h2>Stance mix</h2></section>';
  assert.doesNotMatch(stripDuplicateConclusion(dupEn), /One-minute conclusion|ap-vs/);
  assert.match(stripDuplicateConclusion(dupEn), /Stance mix/);
});
