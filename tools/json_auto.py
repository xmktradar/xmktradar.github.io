"""Apply a JSON drop onto posts already on the site, then delete used inbox files.

inbox-lite calls this after merge_posts. A batch file stays when it still holds
a summary for a post the site does not show, so nothing is thrown away early.
No network. No prices.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from analyse_posts import INBOX, clean, inbox_files, inbox_posts, load_inbox, read_inbox
from sitedata import load, notice, read_json, save, write_json


def url_id(url):
    return str(url or '').rstrip('/').split('/')[-1]


def index_posts(posts):
    by_id = {}
    for p in posts or []:
        if not isinstance(p, dict):
            continue
        pid = url_id(p.get('url'))
        if pid.isdigit():
            by_id[pid] = p
    return by_id


def apply_inbox(posts, inbox):
    """Copy cleaned inbox rows onto matching site posts. Returns ids applied.

    An id counts as applied only when the site has that post and the row is
    well formed. Broken rows and posts not on the site stay in the JSON file.
    """
    by_id = index_posts(posts)
    applied = set()
    changed = 0
    for pid, raw in (inbox or {}).items():
        row = clean(raw)
        if not row:
            continue
        post = by_id.get(str(pid))
        if post is None:
            continue
        touched = False
        for k, v in row.items():
            if v is None:
                if k in post:
                    post.pop(k, None)
                    touched = True
                continue
            if post.get(k) != v:
                post[k] = v
                touched = True
        if touched:
            changed += 1
        applied.add(str(pid))
    return applied, changed


def prune_applied(applied, files, analysis_path=None):
    """Drop inbox rows whose ids are in applied. Returns (removed, rewritten, kept)."""
    removed = rewritten = kept = 0
    for f in files:
        posts = inbox_posts(read_inbox(f))
        if not posts:
            kept += 1
            continue
        keep = {k: v for k, v in posts.items() if str(k) not in applied}
        if not keep:
            os.remove(f)
            removed += 1
        elif len(keep) != len(posts):
            write_json(f, {'posts': keep}, indent=1)
            rewritten += 1
        else:
            kept += 1
    if analysis_path and os.path.isfile(analysis_path):
        raw = read_json(analysis_path, {})
        posts = inbox_posts(raw) if isinstance(raw, dict) else {}
        if posts:
            keep = {k: v for k, v in posts.items() if str(k) not in applied}
            if len(keep) != len(posts):
                updated = raw.get('updated_hkt') if isinstance(raw, dict) else None
                write_json(analysis_path, {'updated_hkt': updated, 'posts': keep}, indent=1)
    return removed, rewritten, kept


def main():
    d = load()
    inbox = load_inbox()
    applied, changed = apply_inbox(d.get('posts'), inbox)
    if changed:
        save(d)
    removed, rewritten, kept = prune_applied(applied, inbox_files(), INBOX)
    notice(f'JSON 自動套用 {changed} 則；刪走 {removed} 個 inbox 檔，改寫 {rewritten} 個，仲留 {kept} 個（網站未有嗰啲帖）')


if __name__ == '__main__':
    main()
