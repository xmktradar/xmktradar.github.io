// Regression: stance values stored in post data are 睇好/睇淡/中性 (tools/analyse_posts.py VALID).
// Display labels may say 看好/看淡, but S_OF lookup keys must keep the data values,
// otherwise every stance reads as 未表態 and consensus sections show 今日沒有.
const test = require('node:test'), assert = require('node:assert');
const fs = require('fs'), path = require('path');
for (const f of ['index.html', 'zh/index.html', 'en/index.html']) {
  test(f + ' S_OF maps stored stance values', () => {
    const src = fs.readFileSync(path.join(__dirname, '..', f), 'utf8');
    const m = src.match(/const S_OF=(\{[^}]*\});/);
    assert.ok(m, 'S_OF missing in ' + f);
    const S_OF = new Function('return ' + m[1])();
    assert.equal(S_OF['睇好'], 'bull');
    assert.equal(S_OF['睇淡'], 'bear');
    assert.equal(S_OF['中性'], 'neu');
  });
}
