"""sitemap_lastmod: every sitemap row ends up with a real <lastmod>, including rows a
generator wrote without one (privacy/terms shipped without lastmod until 2026-12-15).

Run from the repo root: python3 tools/test_sitemap_lastmod.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sitemap_lastmod as S  # noqa: E402


def run(sm, state):
    """Run main() in a temp dir holding sitemap.xml + state; return (sitemap, changed)."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'data'))
        os.makedirs(os.path.join(d, 'zh', 'privacy'))
        open(os.path.join(d, 'zh', 'privacy', 'index.html'), 'w').write('<main>privacy</main>')
        open(os.path.join(d, 'zh', 'index.html'), 'w').write('<main>home</main>')
        open(os.path.join(d, 'sitemap.xml'), 'w').write(sm)
        json.dump(state, open(os.path.join(d, 'data', 'sitemap-lastmod.json'), 'w'))
        cwd = os.getcwd()
        os.chdir(d)
        try:
            S.main()
            out = open('sitemap.xml', encoding='utf-8').read()
            changed = json.load(open('data/indexnow-changed.json'))
        finally:
            os.chdir(cwd)
    return out, changed


SM = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset>\n'
      '  <url><loc>https://thecrowdtape.com/zh/</loc><lastmod>2026-12-15T09:00:00+08:00</lastmod></url>\n'
      '  <url><loc>https://thecrowdtape.com/zh/privacy/</loc><changefreq>monthly</changefreq></url>\n'
      '</urlset>\n')

# Row without <lastmod> gets one inserted (from state when the hash is unchanged).
h = S.norm_hash(b'<main>privacy</main>')
out, changed = run(SM, {'https://thecrowdtape.com/zh/privacy/': [h, '2026-12-13T02:29:00+08:00']})
assert '<loc>https://thecrowdtape.com/zh/privacy/</loc><lastmod>2026-12-13T02:29:00+08:00</lastmod><changefreq>' in out, out
assert 'https://thecrowdtape.com/zh/privacy/' not in changed, changed

# Unknown page: inserted lastmod is the build time and the URL is reported changed for IndexNow.
out, changed = run(SM, {})
assert '<loc>https://thecrowdtape.com/zh/privacy/</loc><lastmod>2026-12-15T09:00:00+08:00</lastmod>' in out, out
assert 'https://thecrowdtape.com/zh/privacy/' in changed, changed

print('test_sitemap_lastmod ok')
