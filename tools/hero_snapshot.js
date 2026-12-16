// Freeze the homepage hero from the full post set at rebuild time.
// Run while index.html still has every post inline (after restore, before slim).
// Writes <script id="hero-snapshot"> into the Chinese master and both language pages.
// If posts are still external, it does nothing: the page then waits for postsReady().
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const PAGES = ['index.html', 'zh/index.html', 'en/index.html'];
const MARK = '<!-- hero-snapshot -->';

function inject(file, json) {
  const full = path.join(ROOT, file);
  if (!fs.existsSync(full)) return;
  let html = fs.readFileSync(full, 'utf8');
  const tag = '<script type="application/json" id="hero-snapshot">' + json + '</script>\n' + MARK;
  if (html.includes('id="hero-snapshot"')) {
    html = html.replace(/<script type="application\/json" id="hero-snapshot">[\s\S]*?<\/script>\s*/, tag);
  } else if (html.includes(MARK)) {
    html = html.replace(MARK, tag);
  } else {
    console.log('skip inject, no marker', file);
    return;
  }
  fs.writeFileSync(full, html);
  console.log('hero snapshot', file);
}

(async () => {
  const html = path.join(ROOT, 'index.html');
  const browser = await chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
  const page = await browser.newPage();
  const errs = [];
  page.on('pageerror', (e) => errs.push(e.message));
  await page.route(/^https?:/, (r) => r.abort());
  await page.goto('file://' + html + '#daily');
  await page.waitForFunction(() => typeof consGroups === 'function');
  const snap = await page.evaluate(() => {
    const ext = (D._ext && D._ext.posts) || [];
    const n = (D.posts || []).length;
    if (ext.length) return { skip: 'posts still external', n: n, pages: ext.length };
    if (n < 50) return { skip: 'too few inline posts', n: n };
    let w;
    try { w = dailyWindow(); } catch (e) { return { skip: String(e) }; }
    const g = consGroups(w.from, w.to);
    const rows = [...g.bull, ...g.bear, ...g.split].sort((a, b) =>
      (b.nb + b.nr) - (a.nb + a.nr) || Math.abs(b.nb - b.nr) - Math.abs(a.nb - a.nr) || b.nPosts - a.nPosts || a.t.localeCompare(b.t)
    ).slice(0, 5);
    const seen = new Set();
    const blog = [];
    POSTS.filter(x => x.why && x.why.length >= 12 && (x.s === 'bull' || x.s === 'bear') && inR(x.d, x.ms, w.from, w.to))
      .sort((a, b) => b.ms - a.ms)
      .forEach(x => {
        if (blog.length >= 5 || seen.has(x.acc)) return;
        seen.add(x.acc);
        blog.push({ acc: x.acc, t: x.t, s: x.s, why: x.why });
      });
    const tCut = dataCutoffMs();
    const asof = tCut ? (hkDate(tCut) + ' ' + hm(tCut) + ' HKT') : '';
    return {
      asof: asof,
      from: w.from,
      to: w.to,
      bull: g.bull.length,
      bear: g.bear.length,
      cards: rows.map(row => ({ t: row.t, nb: row.nb, nr: row.nr })),
      blog: blog
    };
  });
  await browser.close();
  if (errs.length) console.log('page errors', errs.slice(0, 3).join(' | '));
  if (!snap || snap.skip) {
    console.log('hero snapshot skipped', snap && snap.skip, snap && snap.n);
    process.exit(0);
  }
  if (!(snap.bull || snap.bear || (snap.cards && snap.cards.length))) {
    console.log('hero snapshot empty, not written');
    process.exit(0);
  }
  const json = JSON.stringify(snap).replace(/</g, '\\u003c');
  for (const file of PAGES) inject(file, json);
  console.log('hero', snap.bull, 'vs', snap.bear, 'cards', snap.cards.map(c => c.t).join(','));
})().catch((e) => {
  console.log(e && e.message ? e.message : e);
  process.exit(1);
});
