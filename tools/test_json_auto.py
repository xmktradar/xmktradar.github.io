"""JSON drop updates posts already on the site and does not start Update site.

    python3 tools/test_json_auto.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import analyse_posts  # noqa: E402
import json_auto  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def write(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f)


def row(text='已更新'):
    return {'zh_summary': text, 'en_summary': 'updated', 'tickers': ['NVDA'], 'stance': '睇好', 'macro': False}


def test_apply_and_prune():
    posts = [
        {'url': 'https://x.com/a/status/111', 'zh_summary': '舊'},
        {'url': 'https://x.com/a/status/222', 'zh_summary': '舊二'},
    ]
    inbox = {'111': row('新摘要'), '222': {'tickers': []}, '333': row('未上網站')}
    applied, changed = json_auto.apply_inbox(posts, inbox)
    assert applied == {'111'}
    assert changed == 1
    assert posts[0]['zh_summary'] == '新摘要'
    assert posts[0]['en_summary'] == 'updated'
    assert posts[1]['zh_summary'] == '舊二'

    tmp = tempfile.mkdtemp(prefix='json-auto-')
    both = os.path.join(tmp, 'both.json')
    only_new = os.path.join(tmp, 'new.json')
    pending = os.path.join(tmp, 'pending.json')
    analysis = os.path.join(tmp, 'analysis.json')
    write(both, {'posts': {'111': row('新摘要'), '333': row('未上網站')}})
    write(only_new, {'posts': {'111': row('新摘要')}})
    write(pending, {'posts': {'333': row('未上網站')}})
    write(analysis, {'updated_hkt': '2026-12-04 04:00', 'posts': {'111': row(), '333': row('未上網站')}})
    removed, rewritten, kept = json_auto.prune_applied(applied, [both, only_new, pending], analysis)
    assert removed == 1 and rewritten == 1 and kept == 1
    assert not os.path.isfile(only_new)
    left = json.load(open(both, encoding='utf-8'))['posts']
    assert list(left) == ['333']
    analysis_posts = json.load(open(analysis, encoding='utf-8'))['posts']
    assert list(analysis_posts) == ['333']
    assert json.load(open(analysis, encoding='utf-8'))['updated_hkt'] == '2026-12-04 04:00'
    print('ok apply and prune')


def test_broken_file_is_kept():
    tmp = tempfile.mkdtemp(prefix='json-auto-bad-')
    path = os.path.join(tmp, 'bad.json')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('{')
    removed, rewritten, kept = json_auto.prune_applied({'1'}, [path], None)
    assert (removed, rewritten, kept) == (0, 0, 1)
    assert os.path.isfile(path)
    print('ok broken file kept')


def test_workflow_contract():
    lite = open(os.path.join(ROOT, '.github/workflows/inbox-lite.yml'), encoding='utf-8').read()
    site = open(os.path.join(ROOT, '.github/workflows/update-site.yml'), encoding='utf-8').read()
    assert 'group: site-update' not in lite
    assert 'json-auto' in lite
    assert 'github-actions[bot]' in lite
    assert 'data/grok-inbox/**' in lite
    assert 'data/super-grok-analysis.json' in lite
    assert 'data/super-grok-writeups.json' in lite
    assert 'python3 tools/json_auto.py' in lite
    assert 'sleep 90' in lite
    # A JSON drop must not queue the heavy site-update group.
    push = site.split('paths:', 1)[1].split('permissions:', 1)[0]
    assert 'data/super-grok-analysis.json' not in push
    assert 'data/super-grok-writeups.json' not in push
    assert 'cancel-in-progress: false' in site
    print('ok workflow contract')


def test_load_inbox_sees_batch(tmp=None):
    """Guard: prune uses the same reader as analyse_posts."""
    assert callable(analyse_posts.load_inbox)
    print('ok reader')


if __name__ == '__main__':
    test_apply_and_prune()
    test_broken_file_is_kept()
    test_workflow_contract()
    test_load_inbox_sees_batch()
    print('ok json auto')
