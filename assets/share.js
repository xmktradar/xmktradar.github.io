/* Visitor share for the homepage.
   A consensus card shares that one stock. A 今日重點 card shares that one highlight
   in the same single-card composition. The picture is drawn from live current-view
   data and from the highlight's own text. Nothing on the card is a sample figure.
   A Chinese card prints Chinese text from that same post when any exists. An
   English card prints English. Painters ellipsize at a word or character boundary.

   CT_SHARE_THEME is the 9:16 story card. CT_SHARE_OG_THEME is the 1200×630 card.
   Colors, type, and spacing come from the theme the painter was given. */
window.CT_SHARE_THEME = {
  width: 1080,
  height: 1920,
  layout: 'story',
  bg: '#0e1116',
  fg: '#e6e9ee',
  muted: '#9aa2b0',
  bull: '#3cc58b',
  bullSoft: '#143326',
  bear: '#f2686d',
  bearSoft: '#3a1a1c',
  split: '#93a5ff',
  splitSoft: '#222a4a',
  line: '#2a303a',
  surface: '#161a21',
  sunk: '#1c212a',
  accent: '#93a5ff',
  accentSoft: '#222a4a',
  pill: '#1c212a',
  fontDisplay: '"Noto Serif TC","Source Han Serif TC","Songti TC","PMingLiU",Georgia,serif',
  fontBody: '"Noto Sans TC","PingFang TC","Noto Sans CJK TC","Microsoft JhengHei",system-ui,sans-serif',
  fontData: '"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace',
  weightDisplay: 700,
  weightBody: 400,
  weightLabel: 700,
  weightData: 600,
  weightUrl: 500,
  weightBadge: 700,
  marginX: 72,
  safeTop: 180,
  safeBottom: 250,
  brandNudge: 24,
  logo: 56,
  logoGap: 16,
  brandSize: 30,
  brandGap: 40,
  heroSize: 120,
  tickerSize: 120,
  tickerGap: 10,
  nameSize: 26,
  companyLines: 3,
  companyGap: 10,
  returnSize: 52,
  returnLabelSize: 24,
  returnGap: 16,
  returnBlockGap: 28,
  countSize: 96,
  countLabelSize: 28,
  countGap: 16,
  countBlockGap: 8,
  bearGap: 36,
  metaSize: 20,
  metaGap: 14,
  badgeSize: 22,
  badgePadX: 14,
  badgePadY: 8,
  badgeH: 40,
  badgeRadius: 20,
  urlSize: 26,
  avatar: 80,
  avatarRing: 2,
  avatarPad: 20,
  avatarGap: 16,
  nameRowSize: 24,
  stanceSize: 18,
  chipPadX: 10,
  chipPadY: 4,
  chipRadius: 10,
  chipGap: 12,
  excerptSize: 24,
  excerptLine: 32,
  excerptLines: 2,
  excerptGap: 10,
  maxExcerpts: 4,
  rowGap: 14,
  rowMin: 148,
  rowMax: 200,
  rowRadius: 22,
  rowPadTop: 18,
  footerH: 110,
  footerNudge: 8,
  headerGap: 16,
  sectionGap: 28,
  headlineSize: 40,
  headlineLines: 4,
  bigSize: 48,
  letterSize: 32,
  divider: 0,
  footerReserve: 0,
  cashtag: false,
  badgeSide: 'right',
  viewSize: 30,
  handleSize: 20,
  rail: 0,
  rule: 0,
  radius: 22,
  colW: 0,
};

window.CT_SHARE_OG_THEME = {
  width: 1200,
  height: 630,
  layout: 'wide',
  bg: '#0e1116',
  fg: '#e6e9ee',
  muted: '#9aa2b0',
  bull: '#3cc58b',
  bullSoft: '#143326',
  bear: '#f2686d',
  bearSoft: '#3a1a1c',
  split: '#93a5ff',
  splitSoft: '#222a4a',
  line: '#2a303a',
  surface: '#161a21',
  sunk: '#1c212a',
  accent: '#93a5ff',
  accentSoft: '#222a4a',
  pill: '#1c212a',
  fontDisplay: '"Noto Serif TC","Source Han Serif TC","Songti TC","PMingLiU",Georgia,serif',
  fontBody: '"Noto Sans TC","PingFang TC","Noto Sans CJK TC","Microsoft JhengHei",system-ui,sans-serif',
  fontData: '"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace',
  weightDisplay: 700,
  weightBody: 400,
  weightLabel: 700,
  weightData: 600,
  weightUrl: 500,
  weightBadge: 700,
  marginX: 48,
  safeTop: 48,
  safeBottom: 48,
  brandNudge: 0,
  logo: 44,
  logoGap: 12,
  brandSize: 24,
  brandGap: 14,
  heroSize: 72,
  tickerSize: 72,
  tickerGap: 6,
  nameSize: 18,
  companyLines: 2,
  companyGap: 6,
  returnSize: 36,
  returnLabelSize: 18,
  returnGap: 12,
  returnBlockGap: 12,
  countSize: 56,
  countLabelSize: 20,
  countGap: 12,
  countBlockGap: 8,
  bearGap: 6,
  metaSize: 15,
  metaGap: 8,
  badgeSize: 16,
  badgePadX: 10,
  badgePadY: 5,
  badgeH: 26,
  badgeRadius: 13,
  urlSize: 18,
  avatar: 42,
  avatarRing: 1,
  avatarPad: 10,
  avatarGap: 8,
  nameRowSize: 17,
  stanceSize: 13,
  chipPadX: 7,
  chipPadY: 3,
  chipRadius: 7,
  chipGap: 8,
  excerptSize: 16,
  excerptLine: 20,
  excerptLines: 2,
  excerptGap: 5,
  maxExcerpts: 4,
  rowGap: 6,
  rowMin: 0,
  rowMax: 0,
  rowRadius: 12,
  rowPadTop: 8,
  footerH: 0,
  footerNudge: 0,
  footerReserve: 36,
  headerGap: 12,
  sectionGap: 12,
  headlineSize: 26,
  headlineLines: 3,
  bigSize: 32,
  letterSize: 16,
  divider: 428,
  cashtag: true,
  badgeSide: 'below',
  viewSize: 22,
  handleSize: 15,
  rail: 0,
  rule: 0,
  radius: 12,
  colW: 428,
};

(function () {
  /* English lines for the share card. The on-page badge keeps its own ui translation. */
  var BADGE_EN = { bull: 'Consensus bullish', bear: 'Consensus bearish', split: 'Mixed' };
  var MONTHS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var cache = { key: '', canvas: null, pending: null };
  var iconP = null;
  var focus = null;

  function isZh() {
    return /^zh/i.test((document.documentElement.lang || ''));
  }

  function dict(key, fallback) {
    var el = document.querySelector('#ct-share-dict [data-k="' + key + '"]');
    var t = el && (el.textContent || '').trim();
    return t || fallback || '';
  }

  function viewLabel(view) {
    var fb = isZh()
      ? { daily: '每日', weekly: '每週', monthly: '每月', macro: '宏觀', tracked: '追蹤名單' }
      : { daily: 'Daily', weekly: 'Weekly', monthly: 'Monthly', macro: 'Macro', tracked: 'Tracked list' };
    return dict('view-' + view, fb[view] || view);
  }

  function lead(view) {
    var fb = isZh()
      ? { daily: '今日共識', weekly: '本週共識', monthly: '本月共識', macro: '宏觀', tracked: '追蹤名單' }
      : { daily: 'consensus today', weekly: 'consensus this week', monthly: 'consensus this month', macro: 'Macro', tracked: 'Tracked list' };
    return dict('lead-' + view, fb[view] || viewLabel(view));
  }

  function badgeText(kind) {
    if (!isZh()) return BADGE_EN[kind] || '';
    var fb = { bull: '共同看多', bear: '共同看空', split: '好淡分歧' };
    return dict('badge-' + kind, fb[kind] || '');
  }

  function metaText(kind, nb, nr) {
    nb = Number(nb) || 0;
    nr = Number(nr) || 0;
    var zh = isZh();
    if (kind === 'split') {
      var b = dict('side-bull', zh ? '看多' : 'Bullish');
      var r = dict('side-bear', zh ? '看空' : 'Bearish');
      if (!zh) { b = b.toLowerCase(); r = r.toLowerCase(); }
      return nb + ' ' + b + ' · ' + nr + ' ' + r;
    }
    if (!zh) {
      if (kind === 'bear') return nr + ' ' + (nr === 1 ? 'account bearish' : 'accounts bearish');
      return nb + ' ' + (nb === 1 ? 'account bullish' : 'accounts bullish');
    }
    if (kind === 'bear') return nr + ' ' + dict('count-bear', '個帳號看空');
    return nb + ' ' + dict('count-bull', '個帳號看多');
  }

  function stanceWord(s) {
    try {
      if (typeof STW !== 'undefined' && STW && STW[s]) return STW[s];
    } catch (e) {}
    try {
      if (typeof SLABEL !== 'undefined' && SLABEL && SLABEL[s]) return SLABEL[s];
    } catch (e2) {}
    if (s === 'bull') return dict('side-bull', isZh() ? '看多' : 'Bullish');
    if (s === 'bear') return dict('side-bear', isZh() ? '看空' : 'Bearish');
    return '';
  }

  function viewKey() {
    var h = 'daily';
    try { h = decodeURIComponent((location.hash || '#daily').slice(1)) || 'daily'; } catch (e) { h = 'daily'; }
    var m = String(h).match(/^(daily|weekly|monthly|macro|tracked)(?:\/\d+)?$/);
    if (m) return m[1];
    try {
      if (typeof current === 'string' && /^(daily|weekly|monthly|macro|tracked)$/.test(current)) return current;
    } catch (e2) {}
    return 'daily';
  }

  /* Same from/to the homepage already passes into consHtml. */
  function rangeFor(view) {
    try {
      if (view === 'daily' && typeof dailyWindow === 'function') {
        var w = dailyWindow();
        if (w && w.from && w.to) return { from: w.from, to: w.to };
      }
      if (view === 'weekly' && typeof weeklyCtx === 'function') {
        var c = weeklyCtx();
        if (c && c.from && c.to) return { from: c.from, to: c.to };
      }
      if (view === 'monthly' && typeof monthlyCtx === 'function') {
        var mo = monthlyCtx();
        if (mo && mo.from && mo.to) return { from: mo.from, to: mo.to };
      }
    } catch (e) {}
    return null;
  }

  function groupsFor(view) {
    if (view !== 'daily' && view !== 'weekly' && view !== 'monthly') return null;
    var range = rangeFor(view);
    if (!range || typeof consGroups !== 'function') return null;
    try { return consGroups(range.from, range.to); }
    catch (e) { return null; }
  }

  function langRoot() {
    return 'https://thecrowdtape.com/' + (isZh() ? 'zh' : 'en') + '/';
  }

  function searchOf() {
    try { return location.search || ''; } catch (e) { return ''; }
  }

  function hashOf() {
    try { return location.hash || ''; } catch (e) { return ''; }
  }

  function pageShareUrl() {
    return langRoot() + searchOf() + hashOf();
  }

  function stockShareUrl(ticker) {
    return langRoot() + searchOf() + '#stock/' + encodeURIComponent(ticker);
  }

  /* #daily, or #daily/N when the visitor is already on a book page. */
  function dailyHomeHash() {
    var h = hashOf();
    if (/^#daily(?:\/\d+)?$/.test(h)) return h;
    return '#daily';
  }

  function highlightShareUrl(tickers) {
    var list = tickers || [];
    var hash = list.length === 1
      ? ('#stock/' + encodeURIComponent(list[0]))
      : dailyHomeHash();
    return langRoot() + searchOf() + hash;
  }

  function hlLabel() {
    return dict('hl-label', isZh() ? '今日重點' : "Today's highlights");
  }

  /* Same visible badge the highlight card already prints. */
  var TONE_ZH = { '看好': '看多', '看淡': '看空', '分歧': '好淡分歧', '中性': '中性', 'Bullish': '看多', 'Bearish': '看空', 'Mixed': 'Mixed', 'Neutral': 'Neutral' };
  var TONE_EN = { '看好': 'Bullish', '看淡': 'Bearish', '分歧': 'Mixed', '中性': 'Neutral', 'Bullish': 'Bullish', 'Bearish': 'Bearish', 'Mixed': 'Mixed', 'Neutral': 'Neutral' };

  function toneBadge(tone) {
    var map = isZh() ? TONE_ZH : TONE_EN;
    return (tone && map[tone]) || tone || '';
  }

  function toneKindOf(tone, badge) {
    var t = String(tone || '') + '\n' + String(badge || '');
    if (/看好|睇好|看多|偏多|bullish/i.test(t)) return 'bull';
    if (/看淡|睇淡|看空|偏空|bearish/i.test(t)) return 'bear';
    if (/分歧|mixed|split/i.test(t)) return 'split';
    return '';
  }

  function flatText(el) {
    return el ? String(el.textContent || '').replace(/\s+/g, ' ').trim() : '';
  }

  function parseHlKey(key) {
    var s = String(key || '');
    var i = s.lastIndexOf(':');
    if (i <= 0) return null;
    var idx = Number(s.slice(i + 1));
    if (!isFinite(idx) || idx < 0) return null;
    return { date: s.slice(0, i), index: Math.floor(idx) };
  }

  function hlArticle(key) {
    var nodes = document.querySelectorAll('[data-ct-share-hl]');
    for (var i = 0; i < nodes.length; i++) {
      if ((nodes[i].getAttribute('data-ct-share-hl') || '') === String(key || '')) {
        return nodes[i].closest('article.hl');
      }
    }
    return null;
  }

  function cardFromDom(article) {
    if (!article) return null;
    var badge = flatText(article.querySelector('.hl-tone'));
    var points = [];
    var lis = article.querySelectorAll('.hl-body ol li');
    for (var i = 0; i < lis.length && points.length < 4; i++) {
      var t = flatText(lis[i]);
      if (t) points.push(t);
    }
    var tickers = [];
    var tbs = article.querySelectorAll('.hl-tk b');
    for (var j = 0; j < tbs.length; j++) {
      var tk = flatText(tbs[j]).replace(/^\$/, '').trim();
      if (tk) tickers.push(tk);
    }
    var handles = [];
    var hs = article.querySelectorAll('.hl-who a');
    for (var k = 0; k < hs.length; k++) {
      var h = flatText(hs[k]).replace(/^@/, '').trim();
      if (/^[A-Za-z0-9_]{1,15}$/.test(h) && handles.indexOf(h) < 0) handles.push(h);
    }
    var source = flatText(article.querySelector('.hl-src-tx'));
    return {
      headline: flatText(article.querySelector('h3')),
      badge: badge,
      kind: toneKindOf('', badge),
      tickers: tickers,
      handles: handles,
      points: points,
      bigValue: flatText(article.querySelector('.hl-big .v')),
      bigLabel: flatText(article.querySelector('.hl-big .l')),
      source: source,
    };
  }

  function cardFromData(parsed) {
    var bag = null;
    try { bag = (typeof D !== 'undefined' && D && D.highlights) ? D.highlights[parsed.date] : null; } catch (e) { bag = null; }
    var cards = bag && bag.cards;
    if (!cards || !cards[parsed.index]) return null;
    var c = cards[parsed.index];
    var tone = c.tone || '';
    var badge = toneBadge(tone);
    var points = [];
    var raw = c.points || [];
    for (var i = 0; i < raw.length && points.length < 4; i++) {
      var t = String(raw[i] == null ? '' : raw[i]).replace(/\s+/g, ' ').trim();
      if (t) points.push(t);
    }
    var tickers = [];
    var ts = c.tickers || [];
    for (var j = 0; j < ts.length; j++) {
      var tk = String(ts[j] || '').trim();
      if (tk) tickers.push(tk);
    }
    var handles = [];
    var hs = c.handles || [];
    for (var k = 0; k < hs.length; k++) {
      var h = String(hs[k] || '').replace(/^@/, '').trim();
      if (/^[A-Za-z0-9_]{1,15}$/.test(h) && handles.indexOf(h) < 0) handles.push(h);
    }
    var big = c.big || {};
    return {
      headline: String(c.headline || '').replace(/\s+/g, ' ').trim(),
      badge: badge,
      kind: toneKindOf(tone, badge),
      tickers: tickers,
      handles: handles,
      points: points,
      bigValue: String(big.value || '').replace(/\s+/g, ' ').trim(),
      bigLabel: String(big.label || '').replace(/\s+/g, ' ').trim(),
      source: String(c.source_note || '').replace(/\s+/g, ' ').trim(),
    };
  }

  function highlightCard(key) {
    var dom = cardFromDom(hlArticle(key));
    if (dom && (dom.headline || dom.points.length || dom.tickers.length || dom.source)) return dom;
    var parsed = parseHlKey(key);
    if (!parsed) return dom;
    return cardFromData(parsed) || dom;
  }

  /* Both stance words in a highlight label, in the order the card states them.
     Neu/none is not a side. One word alone is not a pair. */
  function sidesInLabel(label) {
    var bullAt = String(label || '').search(/看好|看多|睇好|偏多|bull/i);
    var bearAt = String(label || '').search(/看淡|看空|睇淡|偏空|bear/i);
    if (bullAt < 0 || bearAt < 0) return null;
    return { first: bullAt < bearAt ? 'bull' : 'bear' };
  }

  /* Hero figures come from this card's big value and label, not consGroups.
     A stated pair ("7 對 11" / "看好 vs 看淡") becomes nb/nr. A single stated
     count ("14 個帳號") stays a solo numeral. Anything else is left as the
     card's own bigValue + bigLabel so we do not invent a side. */
  function cardFigures(card) {
    var value = String(card && card.bigValue || '').replace(/\s+/g, ' ').trim();
    var label = String(card && card.bigLabel || '').replace(/\s+/g, ' ').trim();
    var pair = value.match(/^(\d+)\s*(?:對|vs\.?|versus)\s*(\d+)$/i);
    if (pair) {
      var sides = sidesInLabel(label);
      var a = Number(pair[1]);
      var b = Number(pair[2]);
      if (!sides || !(a > 0) || !(b > 0)) return { mode: 'raw' };
      return sides.first === 'bull'
        ? { mode: 'pair', nb: a, nr: b }
        : { mode: 'pair', nb: b, nr: a };
    }
    if (!card || card.kind === 'split') return { mode: 'raw' };
    var one = value.match(/^(\d+)\s+(\S.*)$/);
    if (!one || sidesInLabel(value + ' ' + label)) return { mode: 'raw' };
    return { mode: 'solo', n: Number(one[1]), unit: one[2] };
  }

  function packHighlight(key) {
    var card = highlightCard(key) || { headline: '', badge: '', kind: '', tickers: [], handles: [], points: [], source: '', bigValue: '', bigLabel: '' };
    var one = card.tickers.length === 1 ? card.tickers[0] : '';
    var url = highlightShareUrl(card.tickers);
    var label = hlLabel();
    var head = card.headline || label;
    var view = viewKey();
    var hit = one ? findGroup(groupsFor(view), one, '') : null;
    var g = hit && hit.g;
    var fig = cardFigures(card);
    var bits = liveBits(one, g ? g.nPosts : null, view);
    var excerpts = mapPoints(card.points, card.handles, g);
    var nb = null;
    var nr = null;
    var soloN = null;
    var soloUnit = '';
    var bigValue = card.bigValue || '';
    var bigLabel = card.bigLabel || '';
    if (fig.mode === 'pair') {
      nb = fig.nb;
      nr = fig.nr;
      bigValue = '';
      bigLabel = '';
    } else if (fig.mode === 'solo') {
      soloN = fig.n;
      soloUnit = fig.unit;
    }
    return {
      mode: 'hl',
      view: view,
      viewLabel: label,
      ticker: one,
      tickers: card.tickers.slice(),
      name: one ? companyName(one) : '',
      kind: card.kind || '',
      badge: card.badge || '',
      headline: card.headline || '',
      bigValue: bigValue,
      bigLabel: bigLabel,
      soloN: soloN,
      soloUnit: soloUnit,
      points: (card.points || []).slice(0, 4),
      source: card.source || '',
      nb: nb,
      nr: nr,
      meta: '',
      ret: bits.ret,
      retText: bits.retText,
      nPosts: bits.nPosts,
      postsLabel: bits.postsLabel,
      windowLabel: bits.windowLabel,
      excerpts: excerpts,
      url: url,
      displayUrl: displayOf(url),
      text: head,
    };
  }

  function displayOf(url) {
    return String(url || '').replace(/^https?:\/\//, '');
  }

  function stockText(ticker, badge) {
    var s = 'The Crowd Tape' + (isZh() ? '：' : ': ') + ticker;
    if (badge) s += ' ' + badge;
    return s;
  }

  function emptyPayload(view) {
    var url = pageShareUrl();
    return {
      view: view,
      viewLabel: viewLabel(view),
      ticker: '',
      name: '',
      kind: '',
      badge: '',
      nb: null,
      nr: null,
      meta: '',
      ret: null,
      retText: '',
      nPosts: null,
      postsLabel: '',
      windowLabel: windowText(rangeFor(view)),
      excerpts: [],
      url: url,
      displayUrl: displayOf(url),
      text: 'The Crowd Tape ' + lead(view),
    };
  }

  function findGroup(G, ticker, kind) {
    if (!G || !ticker) return null;
    var order = [];
    if (kind && G[kind]) order.push(kind);
    ['bull', 'bear', 'split'].forEach(function (k) { if (order.indexOf(k) < 0) order.push(k); });
    var loose = null;
    for (var i = 0; i < order.length; i++) {
      var list = G[order[i]] || [];
      for (var j = 0; j < list.length; j++) {
        if (list[j] && list[j].t === ticker) {
          if (order[i] === kind) return { g: list[j], kind: order[i] };
          if (!loose) loose = { g: list[j], kind: order[i] };
        }
      }
    }
    return loose;
  }

  /* Highest (nb+nr), then nPosts, then ticker ascending. Across bull, bear, and split. */
  function rankHero(G) {
    var all = [];
    if (!G) return null;
    ['bull', 'bear', 'split'].forEach(function (kind) {
      (G[kind] || []).forEach(function (g) {
        if (!g || !g.t) return;
        try { if (typeof UNC === 'function' && UNC(g.t)) return; } catch (e) {}
        all.push({ g: g, kind: kind });
      });
    });
    all.sort(function (a, b) {
      var sa = (Number(a.g.nb) || 0) + (Number(a.g.nr) || 0);
      var sb = (Number(b.g.nb) || 0) + (Number(b.g.nr) || 0);
      if (sb !== sa) return sb - sa;
      var pa = Number(a.g.nPosts) || 0;
      var pb = Number(b.g.nPosts) || 0;
      if (pb !== pa) return pb - pa;
      return String(a.g.t).localeCompare(String(b.g.t));
    });
    return all[0] || null;
  }

  /* Real CJK check. Do not reuse HAS_ZH: on the English page it is only /\S/. */
  function hasCjk(s) {
    return /[\u3400-\u9fff]/.test(String(s || ''));
  }

  function normSpace(s) {
    return String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  }

  function escRe(s) {
    return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function lastLatinToken(s) {
    var m = String(s || '').match(/[A-Za-z]+$/);
    return m ? m[0] : '';
  }

  /* The token occurs only as the start of a longer Latin word, not as its own word. */
  function tokenExtended(token, longer) {
    if (!token || token.length < 4 || !longer) return false;
    var src = String(longer);
    var whole = new RegExp('(?:^|[^A-Za-z])' + escRe(token) + '(?=[^A-Za-z]|$)', 'i');
    if (whole.test(src)) return false;
    var cont = new RegExp('(?:^|[^A-Za-z])' + escRe(token) + '[A-Za-z]', 'i');
    return cont.test(src);
  }

  function prefixCut(stub, longer) {
    stub = normSpace(stub);
    longer = normSpace(longer);
    if (!stub || !longer || longer.length <= stub.length) return false;
    if (longer.slice(0, stub.length).toLowerCase() !== stub.toLowerCase()) return false;
    var next = longer.charAt(stub.length);
    return !!next && isLatinLetter(next);
  }

  /* A short sentence with no final period is not a cut. "power" stays.
     "suppli" is a cut when a longer field on the same post continues it. */
  function isMidWordStub(stub, pool) {
    stub = normSpace(stub);
    if (!stub || hasCjk(stub) || !/[A-Za-z]$/.test(stub)) return false;
    if (/[.!?…。！？]$/.test(stub)) return false;
    var token = lastLatinToken(stub);
    var list = pool || [];
    for (var i = 0; i < list.length; i++) {
      var other = normSpace(list[i]);
      if (!other || other === stub) continue;
      if (prefixCut(stub, other)) return true;
      if (other.length > stub.length && tokenExtended(token, other)) return true;
    }
    return false;
  }

  function trimToWholeWord(s) {
    var cut = normSpace(s).replace(/[A-Za-z]+$/, '').replace(/[\s\u00a0\-/]+$/g, '');
    cut = normSpace(cut);
    if (!cut) return '';
    return cut + '…';
  }

  function repairCut(s, pool) {
    s = normSpace(s);
    if (!s || !isMidWordStub(s, pool)) return s;
    return trimToWholeWord(s);
  }

  function stripLead(text, handle) {
    var s = String(text || '');
    var h = String(handle || '').replace(/[^A-Za-z0-9_]/g, '');
    if (h) {
      s = s.replace(new RegExp('^\\s*@?' + h + '\\s*(?:[:\\uFF1A]|表示|指出|認為|稱)\\s*', 'i'), '');
    }
    return normSpace(s);
  }

  var postByUrl = null;
  var postByUrlN = -1;

  function sourceByUrl(url) {
    if (!url || typeof D === 'undefined' || !D || !D.posts) return null;
    if (!postByUrl || postByUrlN !== D.posts.length) {
      postByUrl = {};
      postByUrlN = D.posts.length;
      for (var i = 0; i < D.posts.length; i++) {
        var p = D.posts[i];
        if (p && p.url && !postByUrl[p.url]) postByUrl[p.url] = p;
      }
    }
    return postByUrl[url] || null;
  }

  function fieldsOf(x) {
    var view = (x && x.p) || {};
    var src = sourceByUrl((view && view.url) || (x && x.url) || '');
    function take(key) {
      var a = view[key];
      if (typeof a === 'string' && normSpace(a)) return normSpace(a);
      var b = src && src[key];
      if (typeof b === 'string' && normSpace(b)) return normSpace(b);
      return '';
    }
    var handle = (x && (x.acc || x.handle)) || view.acc || view.handle || (src && (src.reposted_by || src.handle)) || '';
    var notes = (view.ticker_notes && typeof view.ticker_notes === 'object') ? view.ticker_notes
      : (src && src.ticker_notes && typeof src.ticker_notes === 'object') ? src.ticker_notes : null;
    var note = (notes && x && x.t != null && notes[x.t] != null) ? normSpace(notes[x.t]) : '';
    function shown(raw) {
      var s = stripLead(raw, handle);
      return s || normSpace(raw);
    }
    var zh = shown(take('zh_summary'));
    var summaryZh = shown(take('summary_zh'));
    var summary = shown(take('summary'));
    var en = normSpace(take('en_summary'));
    var text = normSpace(take('text'));
    var orig = normSpace(take('orig'));
    function cjkOf(s) { return hasCjk(s) ? s : ''; }
    var zhCjk = cjkOf(zh);
    var summaryZhCjk = cjkOf(summaryZh);
    if (summaryZhCjk === zhCjk) summaryZhCjk = '';
    var summaryCjk = cjkOf(summary);
    if (summaryCjk === zhCjk || summaryCjk === summaryZhCjk) summaryCjk = '';
    var textCjk = cjkOf(text);
    var origCjk = cjkOf(orig);
    var english = [];
    function addEn(s) {
      s = normSpace(s);
      if (!s || hasCjk(s) || english.indexOf(s) >= 0) return;
      english.push(s);
    }
    addEn(en); addEn(zh); addEn(summaryZh); addEn(summary); addEn(text); addEn(orig);
    var pool = [];
    function addP(s) {
      s = normSpace(s);
      if (s && pool.indexOf(s) < 0) pool.push(s);
    }
    addP(note); addP(zh); addP(summaryZh); addP(summary); addP(en); addP(text); addP(orig);
    return {
      note: note,
      zhCjk: zhCjk,
      summaryZhCjk: summaryZhCjk,
      summaryCjk: summaryCjk,
      textCjk: textCjk,
      origCjk: origCjk,
      english: english,
      pool: pool,
    };
  }

  function firstComplete(list, pool) {
    for (var i = 0; i < list.length; i++) {
      if (list[i] && !isMidWordStub(list[i], pool)) return list[i];
    }
    return '';
  }

  /* Longest sentence that is not a mid-word stub. A lone stub is trimmed. */
  function fullestOriginal(f) {
    var cands = f.english.slice();
    if (f.note && !hasCjk(f.note) && cands.indexOf(f.note) < 0) cands.push(f.note);
    var best = '';
    for (var i = 0; i < cands.length; i++) {
      if (!cands[i] || isMidWordStub(cands[i], f.pool)) continue;
      if (cands[i].length > best.length) best = cands[i];
    }
    if (best) return best;
    var longest = '';
    for (var j = 0; j < cands.length; j++) {
      if (cands[j] && cands[j].length > longest.length) longest = cands[j];
    }
    return repairCut(longest, f.pool);
  }

  function chooseExcerpt(x) {
    var f = fieldsOf(x);
    if (isZh()) {
      if (f.note && hasCjk(f.note)) return f.note;
      if (f.zhCjk) return f.zhCjk;
      if (f.summaryZhCjk) return f.summaryZhCjk;
      if (f.summaryCjk) return f.summaryCjk;
      if (f.textCjk) return f.textCjk;
      if (f.origCjk) return f.origCjk;
      return fullestOriginal(f) || '';
    }
    if (f.note && !hasCjk(f.note) && !isMidWordStub(f.note, f.pool)) return f.note;
    var en = firstComplete(f.english, f.pool);
    if (en) return en;
    if (f.note && !hasCjk(f.note)) {
      var trimmed = repairCut(f.note, f.pool);
      if (trimmed) return trimmed;
    }
    var full = fullestOriginal(f);
    if (full && !hasCjk(full)) return full;
    if (f.zhCjk) return f.zhCjk;
    if (f.summaryZhCjk) return f.summaryZhCjk;
    if (f.summaryCjk) return f.summaryCjk;
    return full || '';
  }

  function excerptText(x) {
    if (!x) return '';
    return chooseExcerpt(x) || '';
  }

  function personName(h) {
    try {
      if (typeof nameOf === 'function') {
        var n = nameOf(h);
        if (n) return String(n);
      }
    } catch (e) {}
    return String(h || '');
  }

  function avatarSrc(h) {
    try {
      var info = (typeof accInfo === 'function') ? (accInfo(h) || {}) : {};
      if (info.avatar && /^data:image\//.test(info.avatar)) return info.avatar;
      var bag = (typeof AVMINI !== 'undefined' && AVMINI) ? AVMINI : null;
      if (!bag) return '';
      var mini = bag[h] || bag[String(h).toLowerCase()] || '';
      if (mini && /^data:image\//.test(mini)) return mini;
    } catch (e) {}
    return '';
  }

  function companyName(t) {
    try {
      if (typeof UNC === 'function' && UNC(t)) return '';
      var pr = (typeof D !== 'undefined' && D && D.prices) ? D.prices[t] : null;
      if (pr && pr.name) return String(pr.name);
      if (typeof OV !== 'undefined' && OV && OV[t] && OV[t].name) return String(OV[t].name);
    } catch (e) {}
    return '';
  }

  function liveReturn(t) {
    if (!t) return null;
    try {
      if (typeof pchg !== 'function') return null;
      var v = pchg(t, 1);
      if (v == null || !isFinite(Number(v))) return null;
      return Number(v);
    } catch (e) { return null; }
  }

  function retTextOf(v) {
    if (v == null || !isFinite(Number(v))) return '';
    var n = Number(v);
    var body = n.toFixed(1) + '%';
    return n > 0 ? ('+' + body) : body;
  }

  function retLabel() {
    return dict('ret-label', isZh() ? '1 日回報' : '1 d return');
  }

  function countBullLabel(n) {
    if (!isZh() && n != null && isFinite(Number(n))) return Number(n) === 1 ? 'account bullish' : 'accounts bullish';
    return dict('count-bull', isZh() ? '個帳號看多' : 'accounts bullish');
  }

  function countBearLabel(n) {
    if (!isZh() && n != null && isFinite(Number(n))) return Number(n) === 1 ? 'account bearish' : 'accounts bearish';
    return dict('count-bear', isZh() ? '個帳號看空' : 'accounts bearish');
  }

  function postsLabel(n) {
    if (n == null || !isFinite(Number(n))) return '';
    var v = Math.round(Number(n));
    return isZh() ? (v + ' 篇原帖') : (v + ' posts');
  }

  function parseStamp(v) {
    var m = String(v || '').match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/);
    if (!m) return null;
    return { y: +m[1], mo: +m[2], d: +m[3], hm: m[4] ? (m[4] + ':' + m[5]) : '' };
  }

  function windowText(range) {
    if (!range || !range.from || !range.to) return '';
    var a = parseStamp(range.from);
    var b = parseStamp(range.to);
    if (!a || !b) return '';
    var same = a.y === b.y && a.mo === b.mo && a.d === b.d && a.hm === b.hm;
    if (isZh()) {
      var left = a.y + '年' + a.mo + '月' + a.d + '日' + (a.hm ? (' ' + a.hm) : '');
      if (same) return left + '（香港時間）';
      var right = (b.y !== a.y ? (b.y + '年') : '') + b.mo + '月' + b.d + '日' + (b.hm ? (' ' + b.hm) : '');
      return left + ' 至 ' + right + '（香港時間）';
    }
    var lEn = a.d + ' ' + MONTHS_EN[a.mo - 1] + (a.hm ? (' ' + a.hm) : '');
    if (same) return lEn + ' (HKT), ' + a.y;
    var rEn = b.d + ' ' + MONTHS_EN[b.mo - 1] + (b.hm ? (' ' + b.hm) : '');
    var years = a.y === b.y ? String(a.y) : (a.y + '–' + b.y);
    return lEn + ' – ' + rEn + ' (HKT), ' + years;
  }

  function liveBits(ticker, nPosts, view) {
    var ret = liveReturn(ticker);
    var n = (nPosts != null && isFinite(Number(nPosts))) ? Number(nPosts) : null;
    return {
      ret: ret,
      retText: retTextOf(ret),
      nPosts: n,
      postsLabel: n == null ? '' : postsLabel(n),
      windowLabel: windowText(rangeFor(view)),
    };
  }

  function hasCounts(data) {
    return !!(data && data.nb != null && data.nr != null
      && isFinite(Number(data.nb)) && isFinite(Number(data.nr)));
  }

  function stanceFromText(text) {
    var t = String(text || '');
    var bull = /看多|看好|睇好|偏多|bullish/i.test(t);
    var bear = /看空|看淡|睇淡|偏空|bearish/i.test(t);
    if (bull && !bear) return 'bull';
    if (bear && !bull) return 'bear';
    return '';
  }

  function stanceInGroup(g, handle) {
    var rows = (g && g.rows) || [];
    var want = String(handle || '').toLowerCase();
    if (!want) return '';
    for (var i = 0; i < rows.length; i++) {
      if (!rows[i] || String(rows[i].acc || '').toLowerCase() !== want) continue;
      if (rows[i].s === 'bull' || rows[i].s === 'bear') return rows[i].s;
    }
    return '';
  }

  /* A point maps to an account only when it opens with @handle and that handle is on the card. */
  function pointAccount(text, handles) {
    var m = String(text || '').match(/^@([A-Za-z0-9_]{1,15})\s*[:\uFF1A]\s*(\S[\s\S]*)$/);
    if (!m) return null;
    var raw = m[1];
    var canon = '';
    var list = handles || [];
    for (var i = 0; i < list.length; i++) {
      if (String(list[i] || '').toLowerCase() === raw.toLowerCase()) { canon = String(list[i]); break; }
    }
    if (!canon) return null;
    var excerpt = String(m[2] || '').replace(/\s+/g, ' ').trim();
    if (!excerpt) return null;
    return { handle: canon, text: excerpt };
  }

  function textInPageLang(text) {
    var cjk = hasCjk(text);
    return isZh() ? cjk : !cjk;
  }

  function rowForHandle(group, handle) {
    var rows = (group && group.rows) || [];
    var want = String(handle || '').toLowerCase();
    if (!want) return null;
    for (var i = 0; i < rows.length; i++) {
      if (rows[i] && String(rows[i].acc || '').toLowerCase() === want) return rows[i];
    }
    return null;
  }

  /* Keep a 今日重點 sentence when it is already in the page language.
     Do not invent a translation. A mapped post's live Chinese (or English)
     is used only when the point itself is in the other language. */
  function highlightExcerpt(parsed, group) {
    var text = normSpace(parsed && parsed.text);
    var row = rowForHandle(group, parsed && parsed.handle);
    var pool = row ? fieldsOf(row).pool.slice() : [];
    if (text && pool.indexOf(text) < 0) pool.push(text);
    if (text && textInPageLang(text)) return repairCut(text, pool);
    if (row) {
      var alt = excerptText(row);
      if (alt && textInPageLang(alt)) return alt;
    }
    var fixed = repairCut(text, pool);
    return fixed || text;
  }

  function mapPoints(points, handles, group) {
    var out = [];
    var list = points || [];
    for (var i = 0; i < list.length && out.length < 4; i++) {
      var parsed = pointAccount(list[i], handles);
      if (!parsed) continue;
      var text = highlightExcerpt(parsed, group);
      if (!text) continue;
      var stance = stanceFromText(list[i]) || stanceInGroup(group, parsed.handle);
      out.push({
        handle: parsed.handle,
        name: personName(parsed.handle),
        stance: stance,
        stanceLabel: stance ? stanceWord(stance) : '',
        text: text,
        avatar: avatarSrc(parsed.handle),
      });
    }
    return out;
  }

  function themeCap(th, fallback) {
    var n = th && th.maxExcerpts;
    return n != null ? n : fallback;
  }

  /* Cap is the caller's limit: the 9:16 card passes CT_SHARE_THEME.maxExcerpts,
     the OG card passes CT_SHARE_OG_THEME.maxExcerpts. A split card with real
     text on both sides keeps at least one row from each side inside that cap,
     then fills the rest in existing card row order. Packing once at the larger
     cap and slicing the front would drop the later side. Jointly bullish or
     bearish cards stay in existing row order. Neu/none is not a side. An empty
     side does not take a reserved slot. */
  function packExcerpts(g, cap) {
    if (cap == null) cap = themeCap(window.CT_SHARE_THEME, 4);
    cap = Number(cap);
    if (!isFinite(cap) || cap <= 0) return [];
    cap = Math.floor(cap);
    var rows = (g && g.rows) || [];
    var usable = [];
    for (var i = 0; i < rows.length; i++) {
      var x = rows[i];
      if (!x || !x.acc) continue;
      var text = excerptText(x);
      if (!text) continue;
      usable.push({ row: x, text: text });
    }
    var picked = pickWithinCap(usable, cap, g && g.kind);
    var out = [];
    for (var j = 0; j < picked.length; j++) out.push(excerptOf(picked[j]));
    return out;
  }

  function excerptOf(item) {
    var x = item.row;
    return {
      handle: x.acc,
      name: personName(x.acc),
      stance: x.s || '',
      stanceLabel: stanceWord(x.s),
      text: item.text,
      avatar: avatarSrc(x.acc),
    };
  }

  function sideOfItem(item) {
    var s = item && item.row && item.row.s;
    return s === 'bull' || s === 'bear' ? s : '';
  }

  function pickWithinCap(usable, cap, kind) {
    var first = { bull: null, bear: null };
    for (var i = 0; i < usable.length; i++) {
      var side = sideOfItem(usable[i]);
      if (side && !first[side]) first[side] = usable[i];
    }
    var both = !!(first.bull && first.bear);
    var reserve = both && kind !== 'bull' && kind !== 'bear' && cap >= 2;
    if (!reserve) return usable.slice(0, cap);
    var out = [];
    var seen = { bull: false, bear: false };
    function missing() {
      var n = 0;
      if (first.bull && !seen.bull) n++;
      if (first.bear && !seen.bear) n++;
      return n;
    }
    for (var k = 0; k < usable.length && out.length < cap; k++) {
      var item = usable[k];
      var s = sideOfItem(item);
      var room = cap - out.length;
      var need = missing();
      var fillsNeed = !!(s && first[s] === item && !seen[s]);
      if (room <= need && !fillsNeed) continue;
      out.push(item);
      if (s) seen[s] = true;
    }
    if (first.bull && !seen.bull && out.length < cap) out.push(first.bull);
    if (first.bear && !seen.bear && out.length < cap) out.push(first.bear);
    return out;
  }

  function pack(view, hit) {
    var g = hit.g;
    var kind = hit.kind;
    var url = stockShareUrl(g.t);
    var badge = badgeText(kind);
    var rows = (g && g.rows) || [];
    var bits = liveBits(g.t, g.nPosts, view);
    return {
      view: view,
      viewLabel: viewLabel(view),
      ticker: g.t,
      name: companyName(g.t),
      kind: kind,
      badge: badge,
      nb: g.nb,
      nr: g.nr,
      meta: metaText(kind, g.nb, g.nr),
      ret: bits.ret,
      retText: bits.retText,
      nPosts: bits.nPosts,
      postsLabel: bits.postsLabel,
      windowLabel: bits.windowLabel,
      excerpts: packExcerpts({ rows: rows, kind: kind }, themeCap(window.CT_SHARE_THEME, 4)),
      _rows: rows,
      url: url,
      displayUrl: displayOf(url),
      text: stockText(g.t, badge),
    };
  }

  function tickerOnly(view, ticker) {
    var url = stockShareUrl(ticker);
    var base = emptyPayload(view);
    var bits = liveBits(ticker, null, view);
    base.ticker = ticker;
    base.name = companyName(ticker);
    base.ret = bits.ret;
    base.retText = bits.retText;
    base.nPosts = bits.nPosts;
    base.postsLabel = bits.postsLabel;
    base.windowLabel = bits.windowLabel;
    base.nb = null;
    base.nr = null;
    base.url = url;
    base.displayUrl = displayOf(url);
    base.text = stockText(ticker, '');
    return base;
  }

  function collect() {
    if (focus && focus.hl) return packHighlight(focus.hl);
    var view = viewKey();
    var G = groupsFor(view);
    if (focus && focus.ticker) {
      var picked = G ? findGroup(G, focus.ticker, focus.kind) : null;
      if (picked) return pack(view, picked);
      return tickerOnly(view, focus.ticker);
    }
    var hero = rankHero(G);
    if (!hero) return emptyPayload(view);
    return pack(view, hero);
  }

  function roundRect(g, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }

  function loadIcon() {
    if (iconP) return iconP;
    iconP = new Promise(function (resolve) {
      var img = new Image();
      var done = false;
      function finish(v) { if (!done) { done = true; resolve(v); } }
      img.onload = function () { finish(img.naturalWidth ? img : null); };
      img.onerror = function () { finish(null); };
      setTimeout(function () { finish(null); }, 2500);
      img.src = '/apple-touch-icon.png';
    });
    return iconP;
  }

  function loadFace(src) {
    return new Promise(function (resolve) {
      if (!src || !/^data:image\//.test(src)) { resolve(null); return; }
      var img = new Image();
      var done = false;
      function finish(v) { if (!done) { done = true; resolve(v); } }
      img.onload = function () { finish(img.naturalWidth ? img : null); };
      img.onerror = function () { finish(null); };
      setTimeout(function () { finish(null); }, 2500);
      img.src = src;
    });
  }

  function loadFaces(rows) {
    return Promise.all((rows || []).map(function (r) { return loadFace(r && r.avatar); }));
  }

  function readyFonts(th) {
    if (!document.fonts || !document.fonts.load) return Promise.resolve();
    function load(weight, size, family) {
      return document.fonts.load(weight + ' ' + size + 'px ' + family);
    }
    var jobs = [
      document.fonts.ready,
      load(th.weightDisplay, th.brandSize, th.fontDisplay),
      load(th.weightData, th.heroSize || th.tickerSize, th.fontData),
      load(th.weightData, th.returnSize, th.fontData),
      load(th.weightData, th.countSize, th.fontData),
      load(th.weightUrl, th.urlSize, th.fontData),
      load(th.weightUrl, th.excerptSize, th.fontData),
      load(th.weightBody, th.nameSize, th.fontBody),
      load(th.weightBody, th.metaSize, th.fontBody),
      load(th.weightBody, th.excerptSize, th.fontBody),
      load(th.weightBody, th.returnLabelSize, th.fontBody),
      load(th.weightLabel, th.countLabelSize, th.fontBody),
      load(th.weightLabel, th.nameRowSize, th.fontBody),
      load(th.weightLabel, th.headlineSize, th.fontBody),
      load(th.weightLabel, th.bigSize, th.fontBody),
      load(th.weightBadge, th.badgeSize, th.fontBody),
      load(th.weightBadge, th.stanceSize, th.fontBody),
      load(th.weightBadge, th.letterSize, th.fontBody),
    ];
    return Promise.race([
      Promise.all(jobs).then(function () {}, function () {}),
      new Promise(function (resolve) { setTimeout(resolve, 2500); }),
    ]);
  }

  function fontOf(weight, size, family) {
    return weight + ' ' + size + 'px ' + family;
  }

  function isLatinLetter(ch) {
    var c = ch.charCodeAt(0);
    return (c >= 65 && c <= 90) || (c >= 97 && c <= 122);
  }

  /* Noto Sans CJK/TC gives U+2018/U+2019 a wide punctuation advance, so a
     contraction paints as "That’ s". Measure and draw those marks like ASCII
     apostrophe. Stored excerpts are not rewritten. */
  function isCurlyApos(ch) {
    return ch === '\u2018' || ch === '\u2019' || ch === '\u201A' || ch === '\u201B'
      || ch === '\u02BC' || ch === '\u02B9' || ch === '\u2032' || ch === '\uFF07';
  }

  function tightQuotes(text) {
    var s = String(text == null ? '' : text);
    var out = '';
    var changed = false;
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if (isCurlyApos(ch) && i > 0 && i + 1 < s.length
          && isLatinLetter(s.charAt(i - 1)) && isLatinLetter(s.charAt(i + 1))) {
        out += "'";
        changed = true;
      } else out += ch;
    }
    return changed ? out : s;
  }

  function fit(g, text, maxW) {
    var chars = Array.from(tightQuotes(text));
    var s = chars.join('');
    if (g.measureText(s).width <= maxW) return s;
    while (chars.length > 1 && g.measureText(chars.join('') + '…').width > maxW) chars.pop();
    return chars.join('') + '…';
  }

  function inkBox(g, text) {
    var m = g.measureText(text || '8');
    var a = m.actualBoundingBoxAscent || 0;
    var d = m.actualBoundingBoxDescent || 0;
    if (a + d > 0) return { a: a, d: d, h: a + d, w: m.width };
    var fa = m.fontBoundingBoxAscent || 0;
    var fd = m.fontBoundingBoxDescent || 0;
    return { a: fa, d: fd, h: fa + fd || 16, w: m.width };
  }

  function fillTop(g, text, x, y) {
    text = tightQuotes(text);
    g.textAlign = 'left';
    g.textBaseline = 'alphabetic';
    var box = inkBox(g, text);
    g.fillText(text, x, y + box.a);
    return box.h;
  }

  /* Mono figures: advance "." and "+" by ink width so "+4.8%" does not open a gap. */
  function drawTight(g, text, x, y, fill) {
    g.textAlign = 'left';
    g.textBaseline = 'alphabetic';
    g.fillStyle = fill;
    var digit = inkBox(g, '8');
    var baseline = y + digit.a;
    var em = g.measureText('0').width || digit.h;
    var s = String(text || '');
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if ('.+-%'.indexOf(ch) >= 0) {
        var m = g.measureText(ch);
        var left = m.actualBoundingBoxLeft || 0;
        var right = m.actualBoundingBoxRight || 0;
        var iw = left + right;
        if (!(iw > 0)) iw = m.width * 0.4;
        g.fillText(ch, x + left, baseline);
        x += iw + em * (ch === '.' ? 0.10 : 0.14);
      } else {
        g.fillText(ch, x, baseline);
        x += g.measureText(ch).width;
      }
    }
    return { x: x, h: digit.h };
  }

  function isCashtag(part) {
    return /^\$[A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z][A-Za-z0-9]*)*$/.test(part);
  }

  function atomList(text, rich) {
    var re = /\$[A-Za-z0-9.]+|\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+(?:\.\d+)?%|\d+(?:\.\d+)?|[A-Za-z]+(?:['’-][A-Za-z]+)*|./gu;
    var src = String(text || '').replace(/\s+/g, ' ').trim();
    var parts = src.match(re) || [];
    if (!rich) return parts;
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      var part = parts[i];
      var m = part.match(/^(\$[A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z][A-Za-z0-9]*)*)(.*)$/);
      if (m && m[1]) {
        out.push(m[1]);
        if (m[2]) out.push(m[2]);
      } else out.push(part);
    }
    return out;
  }

  function partWidth(g, part, bodyFont, tagFont, rich) {
    part = tightQuotes(part);
    if (rich && isCashtag(part)) {
      g.font = tagFont;
      if (part.length > 1 && part.charAt(1) === 'I') {
        return g.measureText('$').width + 1 + g.measureText(part.slice(1)).width;
      }
      return g.measureText(part).width;
    }
    g.font = bodyFont;
    return g.measureText(part).width;
  }

  function textWidth(g, text, bodyFont, tagFont, rich) {
    var parts = atomList(text, rich);
    var w = 0;
    for (var i = 0; i < parts.length; i++) w += partWidth(g, parts[i], bodyFont, tagFont, rich);
    return w;
  }

  function clampLines(g, text, maxW, maxLines, bodyFont, tagFont, rich) {
    maxLines = maxLines || 1;
    text = tightQuotes(text);
    var parts = atomList(text, rich);
    if (!parts.length) return [];
    function widthOf(s) { return textWidth(g, s, bodyFont, tagFont, rich); }
    if (widthOf(parts.join('')) <= maxW) return [parts.join('')];
    var lines = [];
    var cur = '';
    for (var i = 0; i < parts.length; i++) {
      var part = parts[i];
      var trial = cur + part;
      if (cur && widthOf(trial) > maxW) {
        lines.push(cur);
        cur = part.charAt(0) === ' ' ? part.replace(/^\s+/, '') : part;
        if (widthOf(cur) > maxW) {
          var buf = '';
          var chars = Array.from(cur);
          for (var c = 0; c < chars.length; c++) {
            var t2 = buf + chars[c];
            if (buf && widthOf(t2) > maxW) {
              lines.push(buf);
              buf = chars[c];
            } else buf = t2;
          }
          cur = buf;
        }
      } else cur = trial;
    }
    if (cur) lines.push(cur);
    if (lines.length <= maxLines) return lines;
    lines = lines.slice(0, maxLines);
    lines[maxLines - 1] = ellipsizeLine(lines[maxLines - 1], text, widthOf, maxW);
    return lines;
  }

  /* Two-line (or maxLines) clamp. Latin backs up to a space, hyphen, or other
     word boundary. CJK may end on any whole character. Never leave a cut token. */
  function ellipsizeLine(line, full, widthOf, maxW) {
    var ell = '…';
    var chars = Array.from(String(line || ''));
    function isSpace(ch) { return ch === ' ' || ch === '\t' || ch === '\n' || ch === '\u00a0'; }
    function isDigit(ch) { return ch >= '0' && ch <= '9'; }
    function stemAt(k) {
      while (k > 0 && isSpace(chars[k - 1])) k--;
      return chars.slice(0, k).join('').replace(/[\s]+$/g, '');
    }
    function inside(k) {
      if (k <= 0 || k >= chars.length) return false;
      var ch = chars[k - 1];
      var next = chars[k];
      if (isSpace(ch)) return true;
      if (isLatinLetter(ch) && isLatinLetter(next)) return true;
      if (isLatinLetter(ch) && (next === "'" || isCurlyApos(next))) return true;
      if ((ch === "'" || isCurlyApos(ch)) && isLatinLetter(next)) return true;
      if (ch === '$' && isLatinLetter(next)) return true;
      if (isDigit(ch) && (isDigit(next) || next === '.' || next === ',')) return true;
      if ((ch === '.' || ch === ',') && isDigit(next)) return true;
      return false;
    }
    function cutAgainstSource(k) {
      var s = stemAt(k);
      if (!s || !full || !/[A-Za-z]$/.test(s)) return false;
      if (prefixCut(s, full)) return true;
      return tokenExtended(lastLatinToken(s), full);
    }
    var keep = chars.length;
    while (keep > 1 && widthOf(stemAt(keep) + ell) > maxW) keep--;
    while (keep > 1 && (inside(keep) || cutAgainstSource(keep))) keep--;
    var s = stemAt(keep);
    while (s && widthOf(s + ell) > maxW) s = Array.from(s).slice(0, -1).join('');
    var guard = 0;
    while (s && guard < 8 && /[A-Za-z]$/.test(s) && (prefixCut(s, full) || tokenExtended(lastLatinToken(s), full))) {
      var shorter = trimToWholeWord(s).replace(/…$/, '');
      if (!shorter || shorter.length >= s.length) break;
      s = shorter;
      guard++;
    }
    s = normSpace(s);
    return s ? (s + ell) : ell;
  }

  function drawRich(g, text, x, y, bodyFont, tagFont, fill) {
    g.textAlign = 'left';
    g.textBaseline = 'alphabetic';
    g.font = bodyFont;
    var box = inkBox(g, '漢Ag');
    var baseline = y + box.a;
    var parts = atomList(tightQuotes(text), true);
    for (var i = 0; i < parts.length; i++) {
      var part = tightQuotes(parts[i]);
      if (isCashtag(part)) {
        g.font = tagFont;
        g.fillStyle = fill;
        if (part.length > 1 && part.charAt(1) === 'I') {
          g.fillText('$', x, baseline);
          x += g.measureText('$').width + 1;
          g.fillText(part.slice(1), x, baseline);
          x += g.measureText(part.slice(1)).width;
        } else {
          g.fillText(part, x, baseline);
          x += g.measureText(part).width;
        }
      } else {
        g.font = bodyFont;
        g.fillStyle = fill;
        g.fillText(part, x, baseline);
        x += g.measureText(part).width;
      }
    }
    return box.h;
  }

  function kindColors(th, kind) {
    if (kind === 'bear') return { fg: th.bear, bg: th.bearSoft };
    if (kind === 'split') return { fg: th.split, bg: th.splitSoft };
    if (kind === 'bull') return { fg: th.bull, bg: th.bullSoft };
    return { fg: th.fg, bg: th.sunk };
  }

  function drawChip(g, x, y, text, font, fg, bg, padX, padY, radius) {
    text = tightQuotes(text);
    g.font = font;
    var w = g.measureText(text).width;
    var h = inkBox(g, text).h;
    var bw = w + padX * 2;
    var bh = h + padY * 2;
    g.fillStyle = bg;
    roundRect(g, x, y, bw, bh, radius);
    g.fill();
    g.fillStyle = fg;
    fillTop(g, text, x + padX, y + padY);
    return { w: bw, h: bh };
  }

  function drawCover(g, img, x, y, size) {
    var iw = img.naturalWidth || img.width;
    var ih = img.naturalHeight || img.height;
    if (!iw || !ih) return false;
    var s = Math.max(size / iw, size / ih);
    var dw = iw * s;
    var dh = ih * s;
    g.save();
    g.beginPath();
    g.arc(x + size / 2, y + size / 2, size / 2 - 1, 0, Math.PI * 2);
    g.clip();
    g.drawImage(img, x + (size - dw) / 2, y + (size - dh) / 2, dw, dh);
    g.restore();
    return true;
  }

  function letterOf(row) {
    var src = (row && (row.name || row.handle)) || '?';
    var ch = Array.from(String(src).replace(/^@/, ''))[0] || '?';
    return ch.toUpperCase();
  }

  function drawAvatar(g, th, img, x, y, row) {
    var size = th.avatar;
    var cx = x + size / 2;
    var cy = y + size / 2;
    var r = size / 2 - 1;
    g.beginPath();
    g.arc(cx, cy, r, 0, Math.PI * 2);
    g.fillStyle = th.sunk;
    g.fill();
    var ok = false;
    if (img) {
      try { ok = drawCover(g, img, x, y, size); } catch (e) { ok = false; }
    }
    if (!ok) {
      g.fillStyle = th.fg;
      g.font = fontOf(th.weightBadge, th.letterSize, th.fontBody);
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText(letterOf(row), cx, cy);
      g.textAlign = 'left';
      g.textBaseline = 'alphabetic';
    }
    g.beginPath();
    g.arc(cx, cy, r, 0, Math.PI * 2);
    g.strokeStyle = th.line;
    g.lineWidth = th.avatarRing || 2;
    g.stroke();
  }

  function drawBrand(g, th, icon, x, y, inner) {
    var logo = th.logo;
    if (icon) {
      g.save();
      roundRect(g, x, y, logo, logo, Math.max(8, Math.round(logo / 6)));
      g.clip();
      g.drawImage(icon, x, y, logo, logo);
      g.restore();
    }
    g.fillStyle = th.fg;
    g.font = fontOf(th.weightDisplay, th.brandSize, th.fontDisplay);
    var brandX = icon ? x + logo + th.logoGap : x;
    var label = 'The Crowd Tape';
    var bh = inkBox(g, label).h;
    fillTop(g, fit(g, label, Math.max(40, x + inner - brandX)), brandX, y + (logo - bh) / 2);
    return y + logo;
  }

  /* Big numeral + label on one row. Returns the row height and the label's left edge. */
  function drawNumeralRow(g, th, x, y, maxW, num, label, ink) {
    var numStr = String(num);
    g.font = fontOf(th.weightData, th.countSize, th.fontData);
    g.fillStyle = ink;
    var nh = inkBox(g, numStr).h;
    var nw = g.measureText(numStr).width;
    fillTop(g, numStr, x, y);
    var labX = x + nw;
    if (label) {
      g.font = fontOf(th.weightLabel, th.countLabelSize, th.fontBody);
      g.fillStyle = ink;
      var labH = inkBox(g, label).h;
      labX = x + nw + th.countGap;
      fillTop(g, fit(g, label, Math.max(20, maxW - (labX - x))), labX, y + nh - labH - 8);
    }
    return { h: nh, labX: labX };
  }

  /* Story keeps the badge on the hero row when it fits; OG puts it underneath. */
  function drawCountBadge(g, th, data, x, y, maxW, labX, rowTop) {
    var badge = data.badge || '';
    if (!badge) return { y: y, drawn: false };
    var colors = kindColors(th, data.kind);
    g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
    if (th.badgeSide === 'right') {
      var bw = g.measureText(badge).width + th.badgePadX * 2;
      var bx = x + maxW - bw;
      if (bx > labX + 12) {
        drawChip(g, bx, rowTop + 8, badge, g.font, colors.fg, colors.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
        return { y: y, drawn: true };
      }
    }
    var chip = drawChip(g, x, y, badge, g.font, colors.fg, colors.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
    return { y: y + chip.h + Math.max(6, Math.round(th.bearGap * 0.4)), drawn: true };
  }

  /* Both sides the same count: same numeral size, same label size. Neither row is the footnote. */
  function drawTiedCounts(g, th, data, x, y, maxW, n) {
    var rows = [
      { label: countBullLabel(n), ink: th.bull },
      { label: countBearLabel(n), ink: th.bear },
    ];
    var start = y;
    var edge = x;
    for (var i = 0; i < rows.length; i++) {
      var row = drawNumeralRow(g, th, x, y, maxW, n, rows[i].label, rows[i].ink);
      g.font = fontOf(th.weightLabel, th.countLabelSize, th.fontBody);
      edge = Math.max(edge, row.labX + g.measureText(rows[i].label).width);
      y += row.h;
      if (i === 0) y += Math.max(th.countBlockGap, 8);
    }
    var badge = data.badge || '';
    var colors = kindColors(th, data.kind);
    var placed = false;
    if (badge && th.badgeSide === 'right') {
      g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
      var bw = g.measureText(badge).width + th.badgePadX * 2;
      var bx = x + maxW - bw;
      if (bx > edge + 12) {
        var chipH = inkBox(g, badge).h + th.badgePadY * 2;
        var by = start + Math.max(0, (y - start - chipH) / 2);
        drawChip(g, bx, by, badge, g.font, colors.fg, colors.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
        placed = true;
      }
    }
    if (badge && !placed) {
      y += th.countBlockGap;
      g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
      var chip = drawChip(g, x, y, badge, g.font, colors.fg, colors.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
      y += chip.h;
    }
    if (th.layout === 'story') y += th.bearGap;
    return y;
  }

  function drawTickerHero(g, th, data, x, y, maxW) {
    g.textAlign = 'left';
    if (data.ticker) {
      g.font = fontOf(th.weightData, th.tickerSize, th.fontData);
      g.fillStyle = th.fg;
      var tk = fit(g, data.ticker, maxW);
      y += fillTop(g, tk, x, y) + th.tickerGap;
    }
    if (data.name) {
      g.font = fontOf(th.weightBody, th.nameSize, th.fontBody);
      g.fillStyle = th.muted;
      var co = clampLines(g, data.name, maxW, th.companyLines || 2, g.font, g.font, false);
      for (var i = 0; i < co.length; i++) {
        y += fillTop(g, co[i], x, y) + 4;
      }
      y += th.companyGap;
    }
    if (data.retText) {
      var up = data.ret > 0 ? th.bull : data.ret < 0 ? th.bear : th.muted;
      g.font = fontOf(th.weightData, th.returnSize, th.fontData);
      var ret = drawTight(g, data.retText, x, y, up);
      g.font = fontOf(th.weightBody, th.returnLabelSize, th.fontBody);
      g.fillStyle = th.muted;
      var lab = retLabel();
      var lh = inkBox(g, lab).h;
      fillTop(g, fit(g, lab, Math.max(20, maxW - (ret.x - x) - th.returnGap)), ret.x + th.returnGap, y + ret.h - lh - 4);
      y += ret.h + th.returnBlockGap;
    }
    if (hasCounts(data)) {
      var nb = Number(data.nb) || 0;
      var nr = Number(data.nr) || 0;
      if (nb > 0 && nr > 0 && nb === nr) {
        y = drawTiedCounts(g, th, data, x, y, maxW, nb);
      } else {
        /* Both sides present: the large numeral is the majority. A pure side
           keeps the bull numeral as the headline, with a stated 0 muted. */
        var heroBear = nb > 0 && nr > nb;
        var heroN = heroBear ? nr : nb;
        var heroInk = heroBear ? th.bear : (nb ? th.bull : th.muted);
        var heroLab = heroBear ? countBearLabel(heroN) : countBullLabel(heroN);
        var minorN = heroBear ? nb : nr;
        var minorInk = heroBear ? (nb ? th.bull : th.muted) : (nr ? th.bear : th.muted);
        var minorLab = minorN + ' ' + (heroBear ? countBullLabel(minorN) : countBearLabel(minorN));
        var rowTop = y;
        var row = drawNumeralRow(g, th, x, y, maxW, heroN, heroLab, heroInk);
        y += row.h + th.countBlockGap;
        var badgeAt = drawCountBadge(g, th, data, x, y, maxW, row.labX, rowTop);
        y = badgeAt.y;
        g.font = fontOf(th.weightLabel, th.countLabelSize, th.fontBody);
        g.fillStyle = minorInk;
        y += fillTop(g, fit(g, minorLab, maxW), x, y) + (th.layout === 'story' ? th.bearGap : 0);
      }
    } else if (data.soloN != null && isFinite(Number(data.soloN))) {
      var toneInk = data.kind === 'bear' ? th.bear : data.kind === 'bull' ? th.bull : th.fg;
      var soloTop = y;
      var solo = drawNumeralRow(g, th, x, y, maxW, Number(data.soloN), data.soloUnit || '', toneInk);
      y += solo.h + th.countBlockGap;
      var soloBadge = drawCountBadge(g, th, data, x, y, maxW, solo.labX, soloTop);
      y = soloBadge.y;
      if (data.bigLabel) {
        var soloTone = kindColors(th, data.kind);
        g.font = fontOf(th.weightLabel, th.countLabelSize, th.fontBody);
        g.fillStyle = data.kind ? soloTone.fg : th.muted;
        y += fillTop(g, fit(g, data.bigLabel, maxW), x, y) + 8;
      }
      if (th.layout === 'story') y += th.bearGap;
    } else if (data.bigValue || data.bigLabel) {
      var tone = kindColors(th, data.kind);
      if (data.bigValue) {
        g.font = fontOf(th.weightLabel, th.bigSize, th.fontBody);
        g.fillStyle = th.fg;
        y += fillTop(g, fit(g, data.bigValue, maxW), x, y) + 6;
      }
      if (data.bigLabel) {
        g.font = fontOf(th.weightLabel, th.countLabelSize, th.fontBody);
        g.fillStyle = data.kind ? tone.fg : th.muted;
        y += fillTop(g, fit(g, data.bigLabel, maxW), x, y) + 8;
      }
      if (data.badge) {
        g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
        var bchip = drawChip(g, x, y, data.badge, g.font, tone.fg, tone.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
        y += bchip.h;
      }
      if (th.layout === 'story') y += th.bearGap;
    } else if (data.badge) {
      var tone2 = kindColors(th, data.kind);
      g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
      var only = drawChip(g, x, y, data.badge, g.font, tone2.fg, tone2.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
      y += only.h;
    }
    return y;
  }

  function drawHeadlineHero(g, th, data, x, y, maxW) {
    var tone = kindColors(th, data.kind);
    if (data.badge) {
      g.font = fontOf(th.weightBadge, th.badgeSize, th.fontBody);
      var chip = drawChip(g, x, y, data.badge, g.font, tone.fg, tone.bg, th.badgePadX, th.badgePadY, th.badgeRadius);
      y += chip.h + th.headerGap;
    }
    if (data.headline) {
      g.font = fontOf(th.weightLabel, th.headlineSize, th.fontBody);
      g.fillStyle = th.fg;
      var lines = clampLines(g, data.headline, maxW, th.headlineLines || 3, g.font, g.font, false);
      for (var i = 0; i < lines.length; i++) y += fillTop(g, lines[i], x, y) + 6;
    }
    if (data.bigValue) {
      y += 6;
      g.font = fontOf(th.weightLabel, th.bigSize, th.fontBody);
      g.fillStyle = th.fg;
      y += fillTop(g, fit(g, data.bigValue, maxW), x, y) + 4;
    }
    if (data.bigLabel) {
      g.font = fontOf(th.weightBody, th.countLabelSize, th.fontBody);
      g.fillStyle = th.muted;
      y += fillTop(g, fit(g, data.bigLabel, maxW), x, y) + 4;
    }
    if (data.tickers && data.tickers.length > 1) {
      g.font = fontOf(th.weightData, th.metaSize, th.fontData);
      g.fillStyle = th.muted;
      var line = data.tickers.map(function (t) { return '$' + t; }).join(' · ');
      y += fillTop(g, fit(g, line, maxW), x, y);
    }
    return y;
  }

  function excerptFonts(th) {
    return {
      body: fontOf(th.weightBody, th.excerptSize, th.fontBody),
      tag: fontOf(th.weightUrl, th.excerptSize, th.fontData),
    };
  }

  function drawCommentRows(g, th, rows, faces, x, y, width, bottom) {
    var n = rows.length;
    if (!n || y >= bottom) return y;
    var gap = th.rowGap || 0;
    var avail = bottom - y;
    var raw = (avail - gap * (n - 1)) / n;
    var rowH = raw;
    var full = th.maxExcerpts || 4;
    if (th.rowMax && n >= full) rowH = Math.min(rowH, th.rowMax);
    if (th.rowMin) rowH = Math.max(rowH, th.rowMin);
    if (n * rowH + gap * (n - 1) > avail + 1) rowH = Math.max(1, (avail - gap * (n - 1)) / n);
    var fonts = excerptFonts(th);
    var rich = !!th.cashtag;
    for (var i = 0; i < n; i++) {
      var ry = y + i * (rowH + gap);
      g.save();
      roundRect(g, x, ry, width, rowH, th.rowRadius);
      g.fillStyle = th.sunk;
      g.fill();
      g.clip();
      var row = rows[i];
      var av = th.avatar;
      var ax = x + th.avatarPad;
      var ay = ry + (rowH - av) / 2;
      drawAvatar(g, th, faces[i], ax, ay, row);
      var tx = ax + av + th.avatarGap;
      var textW = Math.max(40, x + width - th.avatarPad - tx);
      var st = row.stanceLabel || '';
      var stFont = fontOf(th.weightBadge, th.stanceSize, th.fontBody);
      var nameFont = fontOf(th.weightLabel, th.nameRowSize, th.fontBody);
      var chipW = 0;
      var chipH = 0;
      if (st) {
        g.font = stFont;
        chipW = g.measureText(st).width + th.chipPadX * 2;
        chipH = inkBox(g, st).h + th.chipPadY * 2;
      }
      g.font = nameFont;
      var nameMax = Math.max(24, textW - (chipW ? chipW + th.chipGap : 0));
      var name = fit(g, row.name || row.handle || '', nameMax);
      var nameH = inkBox(g, name).h;
      var nameW = g.measureText(name).width;
      var chipBelow = !!(st && nameW + th.chipGap + chipW > textW);
      var lines = clampLines(g, row.text || '', textW, th.excerptLines || 2, fonts.body, fonts.tag, rich);
      var blockH = nameH
        + (chipBelow ? chipH + 3 : 0)
        + (lines.length ? th.excerptGap + lines.length * th.excerptLine : 0);
      var ny = ry + Math.max(th.rowPadTop, (rowH - blockH) / 2);
      g.font = nameFont;
      g.fillStyle = th.fg;
      fillTop(g, name, tx, ny);
      if (st) {
        var stance = kindColors(th, row.stance);
        var px = chipBelow ? tx : (tx + nameW + th.chipGap);
        var py = chipBelow ? (ny + nameH + 3) : (ny + (nameH - chipH) / 2);
        drawChip(g, px, py, st, stFont, stance.fg, stance.bg, th.chipPadX, th.chipPadY, th.chipRadius);
      }
      var ey = ny + nameH + th.excerptGap + (chipBelow ? chipH + 3 : 0);
      for (var li = 0; li < lines.length; li++) {
        if (rich) drawRich(g, lines[li], tx, ey, fonts.body, fonts.tag, th.muted);
        else {
          g.font = fonts.body;
          g.fillStyle = th.muted;
          fillTop(g, lines[li], tx, ey);
        }
        ey += th.excerptLine;
      }
      g.restore();
    }
    return y + n * rowH + gap * (n - 1);
  }

  function footerMeta(data) {
    return [data.postsLabel || '', data.windowLabel || ''].filter(Boolean).join('  ·  ');
  }

  function drawStoryFooter(g, th, data, x, inner) {
    var url = data.displayUrl || '';
    var meta = footerMeta(data);
    var fy = th.height - th.safeBottom - (th.footerNudge || 0);
    g.font = fontOf(th.weightUrl, th.urlSize, th.fontData);
    var urlH = inkBox(g, url || 'thecrowdtape.com').h;
    g.font = fontOf(th.weightBody, th.metaSize, th.fontBody);
    var metaH = inkBox(g, meta || '原帖').h;
    var posts = data.postsLabel || '';
    var win = data.windowLabel || '';
    if (meta && g.measureText(meta).width <= inner) {
      g.fillStyle = th.muted;
      fillTop(g, meta, x, fy - urlH - th.metaGap - metaH);
    } else if (posts || win) {
      var lines = [posts, win].filter(Boolean);
      var y = fy - urlH - 8 - lines.length * (metaH + 6);
      g.fillStyle = th.muted;
      for (var i = 0; i < lines.length; i++) {
        g.font = fontOf(th.weightBody, th.metaSize, th.fontBody);
        fillTop(g, fit(g, lines[i], inner), x, y);
        y += metaH + 6;
      }
    }
    g.font = fontOf(th.weightUrl, th.urlSize, th.fontData);
    g.fillStyle = th.accent;
    fillTop(g, fit(g, url, inner), x, fy - urlH);
  }

  function drawOgFooter(g, th, data) {
    var url = data.displayUrl || '';
    var meta = footerMeta(data);
    var fy = th.height - th.safeBottom;
    g.font = fontOf(th.weightUrl, th.urlSize, th.fontData);
    var urlH = inkBox(g, url || 'thecrowdtape.com').h;
    var urlW = g.measureText(url).width;
    g.font = fontOf(th.weightBody, th.metaSize, th.fontBody);
    var metaH = inkBox(g, meta || 'posts').h;
    var maxMeta = th.width - th.marginX - urlW - th.marginX - 24;
    if (meta && g.measureText(meta).width > maxMeta) meta = data.postsLabel || '';
    if (meta && g.measureText(meta).width > maxMeta) meta = fit(g, meta, Math.max(40, maxMeta));
    var metaW = meta ? g.measureText(meta).width : 0;
    var urlMax = meta ? (th.width - th.marginX * 2 - metaW - 24) : (th.width - th.marginX * 2);
    g.font = fontOf(th.weightUrl, th.urlSize, th.fontData);
    g.fillStyle = th.accent;
    fillTop(g, fit(g, url, Math.max(40, urlMax)), th.marginX, fy - urlH);
    if (meta) {
      g.font = fontOf(th.weightBody, th.metaSize, th.fontBody);
      g.fillStyle = th.muted;
      fillTop(g, meta, th.width - th.marginX - metaW, fy - metaH);
    }
  }

  function paintStory(g, th, data, icon, faces) {
    var x = th.marginX;
    var inner = th.width - th.marginX * 2;
    g.fillStyle = th.bg;
    g.fillRect(0, 0, th.width, th.height);
    var y = th.safeTop + (th.brandNudge || 0);
    y = drawBrand(g, th, icon, x, y, inner);
    y += th.brandGap;
    if (data.ticker) y = drawTickerHero(g, th, data, x, y, inner);
    else if (data.headline || data.badge || data.bigValue) y = drawHeadlineHero(g, th, data, x, y, inner);
    var rows = (data.excerpts || []).slice(0, th.maxExcerpts != null ? th.maxExcerpts : 4);
    var listBot = th.height - th.safeBottom - (th.footerH || 0);
    if (rows.length && y + 40 < listBot) {
      /* Ticker heroes already close with bearGap. Headline heroes need a small lead-in. */
      if (!data.ticker) y += Math.round(th.headerGap * 0.5);
      drawCommentRows(g, th, rows, faces || [], x, y, inner, listBot);
    }
    drawStoryFooter(g, th, data, x, inner);
  }

  function paintWide(g, th, data, icon, faces) {
    var x = th.marginX;
    var full = th.width - th.marginX * 2;
    g.fillStyle = th.bg;
    g.fillRect(0, 0, th.width, th.height);
    var rows = (data.excerpts || []).slice(0, th.maxExcerpts != null ? th.maxExcerpts : 4);
    var split = !!(rows.length && th.divider);
    var leftW = split ? Math.max(120, th.divider - th.marginX - 16) : full;
    var y = th.safeTop + (th.brandNudge || 0);
    y = drawBrand(g, th, icon, x, y, split ? leftW : full);
    y += th.brandGap;
    if (data.ticker) drawTickerHero(g, th, data, x, y, leftW);
    else if (data.headline || data.badge || data.bigValue) drawHeadlineHero(g, th, data, x, y, leftW);
    if (split) {
      var rightX = th.divider + 10;
      var rightW = th.width - th.marginX - rightX;
      var listTop = th.safeTop + th.logo + 12;
      var listBot = th.height - th.safeBottom - (th.footerReserve || 0);
      drawCommentRows(g, th, rows, faces || [], rightX, listTop, rightW, listBot);
    }
    drawOgFooter(g, th, data);
  }

  function paint(g, th, data, icon, faces) {
    if (th.layout === 'wide') paintWide(g, th, data, icon, faces || []);
    else paintStory(g, th, data, icon, faces || []);
  }

  function keyOf(data, th) {
    var rows = (data.excerpts || []).map(function (r) {
      return [r.handle, r.name, r.stance, r.stanceLabel, r.text].join('\u0001');
    }).join('\u0002');
    var points = (data.points || []).join('\u0002');
    var tickers = (data.tickers || []).join(',');
    return [
      th.width, th.height, th.layout || '', data.mode || '', data.url, data.view, data.ticker, data.name,
      data.kind, data.badge, data.meta, data.text, data.headline || '', data.retText || '',
      data.postsLabel || '', data.windowLabel || '', data.bigValue || '', data.bigLabel || '',
      data.nb == null ? '' : data.nb, data.nr == null ? '' : data.nr,
      data.soloN == null ? '' : data.soloN, data.soloUnit || '',
      tickers, points, data.source || '', rows,
    ].join('~');
  }

  function withThemeExcerpts(data, th) {
    if (!data || !data._rows) return data;
    var cap = th && th.maxExcerpts != null ? th.maxExcerpts : 4;
    return Object.assign({}, data, {
      excerpts: packExcerpts({ rows: data._rows, kind: data.kind }, cap),
    });
  }

  function renderThemed(snapshot, th) {
    var data = withThemeExcerpts(snapshot || collect(), th);
    var key = keyOf(data, th);
    if (cache.canvas && cache.key === key) return Promise.resolve(cache.canvas);
    if (cache.pending && cache.key === key) return cache.pending;
    cache.key = key;
    cache.canvas = null;
    var shown = (data.excerpts || []).slice(0, th.maxExcerpts != null ? th.maxExcerpts : 4);
    cache.pending = Promise.all([readyFonts(th), loadIcon(), loadFaces(shown)]).then(function (xs) {
      var canvas = document.createElement('canvas');
      canvas.width = th.width;
      canvas.height = th.height;
      var g = canvas.getContext('2d');
      paint(g, th, data, xs[1], xs[2]);
      if (cache.key === key) { cache.canvas = canvas; cache.pending = null; }
      return canvas;
    }).catch(function (e) {
      if (cache.key === key) cache.pending = null;
      throw e;
    });
    return cache.pending;
  }

  function renderCard(snapshot) {
    return renderThemed(snapshot, window.CT_SHARE_THEME);
  }

  function renderOg(snapshot) {
    return renderThemed(snapshot, window.CT_SHARE_OG_THEME || window.CT_SHARE_THEME);
  }

  function blobOf(canvas) {
    return new Promise(function (resolve) {
      canvas.toBlob(function (b) { resolve(b); }, 'image/png');
    });
  }

  async function fileOf(data) {
    var canvas = await renderCard(data);
    var blob = await blobOf(canvas);
    if (!blob) return null;
    try { return new File([blob], 'the-crowd-tape.png', { type: 'image/png' }); }
    catch (e) { return blob; }
  }

  function downloadBlob(blob) {
    var a = document.createElement('a');
    var url = URL.createObjectURL(blob);
    a.href = url;
    a.download = 'the-crowd-tape.png';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 2500);
  }

  async function copyText(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (e) {}
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;left:-9999px;top:0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      ta.remove();
      return !!ok;
    } catch (e2) { return false; }
  }

  function say(msg) {
    var n = document.querySelector('#ct-share-panel .ct-share-msg');
    if (!n) return;
    n.textContent = msg || '';
    n.hidden = !msg;
  }

  function copiedMsg() {
    return dict('copied', isZh() ? '已複製連結' : 'Link copied');
  }
  function copyFailMsg() {
    return dict('copy-fail', isZh() ? '無法複製連結' : 'Could not copy the link');
  }
  function igMsg() {
    return dict('ig-fallback', isZh()
      ? '已下載圖片並複製連結，可以加到限時動態'
      : 'Image downloaded and link copied. You can add the image to your Story.');
  }

  function popup(url) {
    window.open(url, '_blank', 'noopener,noreferrer');
  }

  async function sharePayload(data, file) {
    var title = 'The Crowd Tape';
    var attempts = [];
    var filesOk = file && typeof File !== 'undefined' && file instanceof File
      && navigator.canShare && navigator.canShare({ files: [file] });
    if (filesOk) {
      attempts.push({ files: [file], title: title, text: data.text, url: data.url });
      attempts.push({ files: [file], title: title, text: data.text + '\n' + data.url });
    }
    attempts.push({ title: title, text: data.text, url: data.url });
    attempts.push({ title: title, text: data.text + '\n' + data.url });
    var last = null;
    for (var i = 0; i < attempts.length; i++) {
      var item = attempts[i];
      if (navigator.canShare) {
        try { if (!navigator.canShare(item)) continue; } catch (e) { continue; }
      }
      try {
        await navigator.share(item);
        return item.files ? 'files' : 'url';
      } catch (e) {
        if (e && e.name === 'AbortError') return 'abort';
        last = e;
      }
    }
    if (last) return 'fail';
    return 'unsupported';
  }

  async function shareSystem() {
    var data = collect();
    if (!navigator.share) return 'unsupported';
    var file = null;
    try { file = await fileOf(data); } catch (e) { file = null; }
    return sharePayload(data, file);
  }

  async function shareIG() {
    var data = collect();
    var file = null;
    try { file = await fileOf(data); } catch (e) { file = null; }
    if (file && navigator.share && navigator.canShare && file instanceof File && navigator.canShare({ files: [file] })) {
      var r = await sharePayload(data, file);
      if (r === 'files' || r === 'url' || r === 'abort') return r;
    }
    if (file) downloadBlob(file);
    var ok = await copyText(data.url);
    say(ok ? igMsg() : (igMsg() + ' ' + copyFailMsg()));
    return 'download';
  }

  function openLink(kind, data) {
    var text = data.text + '\n' + data.url;
    if (kind === 'wa') popup('https://wa.me/?text=' + encodeURIComponent(text));
    else if (kind === 'x') popup('https://twitter.com/intent/tweet?text=' + encodeURIComponent(text));
    else if (kind === 'fb') popup('https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(data.url));
    else if (kind === 'threads') popup('https://www.threads.com/intent/post?text=' + encodeURIComponent(text));
  }

  var busy = false;
  async function run(act) {
    if (busy) return;
    busy = true;
    try {
      var data = collect();
      applyHeading(data);
      if (act === 'ig') await shareIG();
      else if (act === 'system') await shareSystem();
      else if (act === 'wa' || act === 'x' || act === 'fb' || act === 'threads') openLink(act, data);
      else if (act === 'copy') {
        say((await copyText(data.url)) ? copiedMsg() : copyFailMsg());
      } else if (act === 'dl') {
        var file = await fileOf(data);
        if (file) downloadBlob(file);
      }
    } finally { busy = false; }
  }

  function panelEls() {
    return {
      btn: document.getElementById('ct-share-btn'),
      panel: document.getElementById('ct-share-panel'),
    };
  }

  function closeSearch() {
    var box = document.getElementById('srch');
    var b = document.getElementById('srch-btn');
    if (box) box.hidden = true;
    if (b) b.setAttribute('aria-expanded', 'false');
  }

  function syncSystem(panel) {
    var b = panel.querySelector('[data-act="system"]');
    if (b) b.hidden = !navigator.share;
  }

  function applyHeading(data) {
    var h = document.getElementById('ct-share-h');
    if (!h) return;
    if (data && data.mode === 'hl') {
      h.textContent = dict('share-hl', isZh() ? '分享此重點' : 'Share this highlight');
    } else if (data && data.ticker) {
      h.textContent = dict('share-one', isZh() ? '分享此股票' : 'Share this stock') + ' · ' + data.ticker;
    } else {
      h.textContent = dict('share-page', isZh() ? '分享此頁' : 'Share this page');
    }
  }

  function markExpanded(src, open) {
    var nodes = document.querySelectorAll('#ct-share-btn,[data-ct-share-ticker],[data-ct-share-hl]');
    for (var i = 0; i < nodes.length; i++) {
      if (!nodes[i].hasAttribute('aria-expanded') && nodes[i].id !== 'ct-share-btn') continue;
      nodes[i].setAttribute('aria-expanded', open && nodes[i] === src ? 'true' : 'false');
    }
  }

  function openPanel(src) {
    var els = panelEls();
    if (!els.panel || !els.btn) return;
    closeSearch();
    say('');
    syncSystem(els.panel);
    applyHeading(collect());
    els.panel.hidden = false;
    markExpanded(src || els.btn, true);
    var card = els.panel.querySelector('.ct-share-card');
    if (card) {
      if (!card.hasAttribute('tabindex')) card.setAttribute('tabindex', '-1');
      card.focus();
    }
  }

  function closePanel() {
    var els = panelEls();
    if (!els.panel || els.panel.hidden) return;
    els.panel.hidden = true;
    markExpanded(null, false);
    if (els.btn) {
      els.btn.setAttribute('aria-expanded', 'false');
      if (els.panel.contains(document.activeElement)) els.btn.focus();
    }
  }

  function isPhone() {
    return !!(window.matchMedia && matchMedia('(max-width:734px)').matches);
  }

  function dropCache() {
    cache.key = '';
    cache.canvas = null;
    cache.pending = null;
  }

  function bind() {
    var els = panelEls();
    if (!els.btn || !els.panel || els.btn.dataset.ctShare) return;
    els.btn.dataset.ctShare = '1';
    if (els.panel.parentNode !== document.body) document.body.appendChild(els.panel);
    var fbBtn = els.panel.querySelector('[data-act="fb"]');
    if (fbBtn && !els.panel.querySelector('[data-act="threads"]')) {
      var thBtn = fbBtn.cloneNode(false);
      thBtn.setAttribute('data-act', 'threads');
      thBtn.textContent = 'Threads';
      fbBtn.parentNode.insertBefore(thBtn, fbBtn.nextSibling);
    }
    els.btn.addEventListener('pointerdown', function () {
      if (!els.panel.hidden) return;
      focus = null;
      renderCard().catch(function () {});
    }, { passive: true });
    els.btn.addEventListener('click', function () {
      if (!els.panel.hidden) { closePanel(); return; }
      focus = null;
      openPanel(els.btn);
      if (isPhone() && navigator.share) shareSystem().catch(function () {});
    });
    function focusSame(a, b) {
      if (!a || !b) return false;
      return (a.hl || '') === (b.hl || '') && (a.ticker || '') === (b.ticker || '') && (a.kind || '') === (b.kind || '');
    }
    function focusFrom(hit) {
      if (hit.hasAttribute('data-ct-share-hl')) return { hl: hit.getAttribute('data-ct-share-hl') || '' };
      return {
        ticker: hit.getAttribute('data-ct-share-ticker') || '',
        kind: hit.getAttribute('data-ct-share-kind') || '',
      };
    }
    document.addEventListener('pointerdown', function (e) {
      var hit = e.target.closest && (e.target.closest('[data-ct-share-hl]') || e.target.closest('[data-ct-share-ticker]'));
      if (!hit) return;
      var next = focusFrom(hit);
      var same = focusSame(focus, next);
      focus = next;
      if (!same) dropCache();
      renderCard().catch(function () {});
    }, true);
    document.addEventListener('click', function (e) {
      var hit = e.target.closest && (e.target.closest('[data-ct-share-hl]') || e.target.closest('[data-ct-share-ticker]'));
      if (hit) {
        e.preventDefault();
        e.stopPropagation();
        focus = focusFrom(hit);
        if (els.panel.hidden) {
          openPanel(hit);
          if (isPhone() && navigator.share) shareSystem().catch(function () {});
        } else {
          say('');
          applyHeading(collect());
          markExpanded(hit, true);
        }
        return;
      }
      if (els.panel.hidden) return;
      if (e.target.closest && (e.target.closest('#ct-share-panel') || e.target.closest('#ct-share-btn'))) return;
      closePanel();
    });
    els.panel.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-act]');
      if (b) {
        if (b.getAttribute('data-act') === 'close') closePanel();
        else run(b.getAttribute('data-act'));
        return;
      }
      if (e.target === els.panel) closePanel();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape' || els.panel.hidden) return;
      closePanel();
    });
    window.addEventListener('hashchange', function () {
      focus = null;
      dropCache();
      if (!els.panel.hidden) applyHeading(collect());
    });
  }

  window.CTShare = {
    get theme() { return window.CT_SHARE_THEME; },
    get ogTheme() { return window.CT_SHARE_OG_THEME; },
    collect: collect,
    packExcerpts: packExcerpts,
    renderCard: renderCard,
    renderOg: renderOg,
    shareSystem: shareSystem,
    shareUrl: function () { return collect().url; },
    open: openPanel,
    close: closePanel,
    download: async function () {
      var file = await fileOf(collect());
      if (file) downloadBlob(file);
      return file;
    },
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind);
  else bind();
})();
