const { test } = require('node:test');
const assert = require('node:assert');
const EMBED = require('./embed.js');

test('today card shows consensus lists, brand, update time and UTM link', () => {
  const html = EMBED.today('zh', { day: '2026-12-11', generated: '2026-12-12 09:14', bull: ['MU', 'PLTR'], bear: ['ADBE'] });
  assert.match(html, /今日共同看好／看淡/);
  assert.match(html, /\$MU/); assert.match(html, /\$ADBE/);
  assert.match(html, /The Crowd Tape/);
  assert.match(html, /2026-12-12 09:14 HKT/);
  assert.match(html, /utm_campaign=today/);
  assert.match(html, /noindex/);
});

test('today card caps chips at 10 and handles empty lists', () => {
  const bull = Array.from({ length: 18 }, (_, i) => 'T' + i);
  const html = EMBED.today('en', { day: '2026-12-11', generated: '', bull, bear: [] });
  assert.match(html, /Collectively bullish 18 \+8/);
  assert.match(html, /None yet/);
  assert.doesNotMatch(html, /\$T10</);
});

test('howto page includes today widget iframe code', () => {
  assert.match(EMBED.howto('zh', '', 'NVDA'), /embed\/today\.html" width="360" height="300"/);
  assert.match(EMBED.howto('en', '', 'NVDA'), /embed\/today-en\.html" width="360" height="300"/);
});
