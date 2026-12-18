"""Validate a candidate analysis model against already-analysed posts.

Re-runs N posts that Grok already analysed (from data/dash/zh-posts-*.json shards)
through sitedata.grok_json with the configured provider, then compares
stance_by_ticker against the stored Grok result.

Gate (2026-12-15): per-ticker stance agreement below ~90% = do not switch fully;
use the candidate for tier2 macro posts only, or pick another model.

Usage (key from env / GitHub secrets, never hardcode or pass via chat):
  OPENROUTER_API_KEY=... python3 tools/validate_analysis_model.py --n 200
  OPENROUTER_API_KEY=... OPENROUTER_MODEL=z-ai/glm-5.3:free python3 tools/validate_analysis_model.py
  python3 tools/validate_analysis_model.py --dry-run   # sample only, no API calls

200 posts at batch 40 = 5 requests, well inside the OpenRouter free daily cap.
Writes work/validate-analysis-model.json with per-post diffs for eyeballing.
Exit code 0 = gate passed, 2 = below gate, 1 = could not run.
"""
import argparse
import ast
import glob
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sitedata
from analyse_posts import POST_KEYS, clean, system_prompt
from sitedata import grok_json, notice, work, write_json

GATE = 0.90
BATCH = 40


def load_analysed():
    """Posts with stored stance_by_ticker from the zh dash shards (Grok-analysed)."""
    posts = []
    for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), '..', 'data', 'dash', 'zh-posts-*.json'))):
        for p in json.load(open(f, encoding='utf-8')):
            sbt = p.get('stance_by_ticker')
            if isinstance(sbt, str):
                try:
                    sbt = ast.literal_eval(sbt)
                except (ValueError, SyntaxError):
                    continue
            if not isinstance(sbt, dict) or not sbt or not p.get('text'):
                continue
            m = re.search(r'/status/(\d+)', p.get('url') or '')
            if not m:
                continue
            posts.append({'id': m.group(1), 'handle': p.get('handle'), 'text': p['text'],
                          'time_utc': p.get('time_utc'), 'cashtags': p.get('cashtags'),
                          '_stored': {str(k).upper(): v for k, v in sbt.items()}})
    return posts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=200)
    ap.add_argument('--seed', type=int, default=20261215)
    ap.add_argument('--dry-run', action='store_true', help='print the sample, no API calls')
    args = ap.parse_args()

    pool = load_analysed()
    if len(pool) < args.n:
        notice(f'驗證：已分析帖只有 {len(pool)} 則，唔夠 {args.n} 則', 'warning')
        return 1
    sample = random.Random(args.seed).sample(pool, args.n)
    if args.dry_run:
        print(f'pool={len(pool)} sample={len(sample)} provider={sitedata.provider()}')
        for p in sample[:5]:
            print(p['id'], p['_stored'], p['text'][:80].replace('\n', ' '))
        return 0
    if not sitedata.api_key():
        notice(f'驗證：未設定 {sitedata.provider()} API key', 'warning')
        return 1

    system = system_prompt()
    results, json_ok, batches = {}, 0, 0
    for i in range(0, len(sample), BATCH):
        chunk = sample[i:i + BATCH]
        inp = [{k: p.get(k) for k in POST_KEYS} for p in chunk]
        batches += 1
        try:
            out = grok_json(system, json.dumps(inp, ensure_ascii=False))
        except RuntimeError as e:
            notice(f'驗證：第 {batches} batch 失敗：{e}', 'warning')
            continue
        if not isinstance(out, dict):
            continue
        json_ok += 1
        for p in chunk:
            a = clean(out.get(p['id']))
            results[p['id']] = a

    agree = total = exact = scored = 0
    diffs = []
    for p in sample:
        a = results.get(p['id'])
        if not a:
            diffs.append({'id': p['id'], 'stored': p['_stored'], 'new': None, 'text': p['text'][:200]})
            continue
        new = a.get('stance_by_ticker') or {}
        scored += 1
        if new == p['_stored']:
            exact += 1
        for t, v in p['_stored'].items():
            total += 1
            if new.get(t) == v:
                agree += 1
            else:
                diffs.append({'id': p['id'], 'ticker': t, 'stored': v, 'new': new.get(t),
                              'text': p['text'][:200]})
    rate = agree / total if total else 0
    report = {'provider': sitedata.provider(), 'model': sitedata._model, 'n': len(sample),
              'response_models': list(sitedata._response_models),
              'batches': batches, 'json_batches_ok': json_ok, 'posts_scored': scored,
              'posts_exact': exact, 'ticker_pairs': total, 'ticker_agree': agree,
              'agreement': round(rate, 4), 'gate': GATE, 'passed': rate >= GATE,
              'diffs': diffs[:100]}
    write_json(work('validate-analysis-model.json'), report, indent=1)
    notice(f"驗證：{report['provider']}（{report['model']}）{len(sample)} 則，"
           f"stance 一致率 {rate:.1%}（{agree}/{total}），整帖全對 {exact}/{scored}，"
           f"JSON batch 成功 {json_ok}/{batches}，{'過閘' if rate >= GATE else '未過 90% 閘，唔好全量切'}")
    return 0 if rate >= GATE else 2


if __name__ == '__main__':
    sys.exit(main())
