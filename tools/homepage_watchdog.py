#!/usr/bin/env python3
"""External homepage watchdog for https://thecrowdtape.com/.

Run by a scheduler outside GitHub Actions (hourly at minute 17 on another
machine). This script does not use GitHub's cron. It reads the live homepage,
and when the page is stale, empty, or unhealthy it asks GitHub to run
update-site.yml (workflow_dispatch on main) and writes an alert for the
routine that relays it to Tim. The script itself sends nothing.

Stale means Hong Kong time minus meta.generated_hkt is strictly greater than
--max-age-h (default 9). An age equal to the limit is still fresh:
9h 0m 0s is fresh, 9h 0m 1s is stale.

The homepage <main id="view"> is filled in the browser from #dash-data.
Emptiness is judged from that JSON, not from the empty <main>. Content keys
are days, highlights, briefings, summaries, tracked, macro, and _ext.posts.
The page is empty only when every one of those is missing, null, or an empty
list or dict. A dict whose values are containers is empty when every value
is empty. A non-empty list counts even if its items are blank. Top-level
posts is not a content key; the served page keeps post bodies in _ext.posts.

Exit codes:
  0  fresh and non-empty
  2  problem detected and rebuild triggered, already running, or dry-run recorded
  3  problem detected but the trigger failed (alert recorded)
  1  unexpected internal error (an alert is attempted)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HK = timezone(timedelta(hours=8))
DEFAULT_URL = 'https://thecrowdtape.com/'
DEFAULT_REPO = 'xmktradar/xmktradar.github.io'
WORKFLOW = 'update-site.yml'
USER_AGENT = 'CrowdTape-Watchdog/1.0'
TIMEOUT = 45
FETCH_ATTEMPTS = 3  # first try plus a couple of retries
DEFAULT_MAX_AGE_H = 9.0
ACTIVE = {'queued', 'in_progress', 'waiting', 'pending', 'requested'}
CONTENT_KEYS = (
    'days',
    'highlights',
    'briefings',
    'summaries',
    'tracked',
    'macro',
    '_ext.posts',
)
HKT_FORMATS = ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M')
DASH_RE = re.compile(
    r'<script\b(?=[^>]*\btype\s*=\s*["\']application/json["\'])'
    r'(?=[^>]*\bid\s*=\s*["\']dash-data["\'])[^>]*>'
    r'(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
MISSING = object()
REPO_RE = re.compile(r'^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$')


class FetchError(Exception):
    """The live homepage could not be read after retries."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's own exit status is 2, which this tool uses for "rebuild triggered".
        print(f'ALERT: {message}', flush=True)
        raise SystemExit(1)


def default_state_dir():
    env = os.environ.get('WATCHDOG_STATE_DIR', '').strip()
    if env:
        return env
    return os.path.join(os.path.expanduser('~'), '.crowdtape-watchdog')


def parse_hkt(value):
    """Parse 'YYYY-MM-DD HH:MM' or 'YYYY-MM-DD HH:MM:SS' as Hong Kong time."""
    text = str(value).strip()
    if len(text) >= 11 and text[10] == 'T':
        text = text[:10] + ' ' + text[11:]
    for fmt in HKT_FORMATS:
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=HK)
        except ValueError:
            continue
    raise ValueError(f'bad HKT timestamp: {value!r}')


def is_stale(now, generated, max_age_h):
    """True only when the age is strictly greater than max_age_h hours.

    Equal to the limit is fresh. Comparison is in seconds so a timestamp
    exactly N hours old is not stale and one second past N hours is stale.
    """
    return (now - generated).total_seconds() > float(max_age_h) * 3600.0


def age_hours(now, generated):
    return (now - generated).total_seconds() / 3600.0


def round_age(hours):
    if hours is None:
        return None
    return round(hours, 6)


def format_age(hours):
    if hours is None:
        return 'unknown'
    sign = '-' if hours < 0 else ''
    total = int(round(abs(hours) * 3600))
    hours_n, rem = divmod(total, 3600)
    minutes, seconds = divmod(rem, 60)
    if seconds:
        return f'{sign}{hours_n}h{minutes}m{seconds}s'
    return f'{sign}{hours_n}h{minutes}m'


def one_line(text):
    return ' '.join(str(text).split())


def cache_bust(url, epoch=None):
    if epoch is None:
        epoch = int(time.time())
    parts = urllib.parse.urlsplit(url)
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k != 'watchdog']
    query.append(('watchdog', str(int(epoch))))
    return urllib.parse.urlunsplit((
        parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), parts.fragment,
    ))


def dig(data, path):
    cur = data
    for part in path.split('.'):
        if not isinstance(cur, dict) or part not in cur:
            return MISSING
        cur = cur[part]
    return cur


def is_empty(value):
    """Missing, null, [], or a dict whose values are all empty.

    A dict is empty when it has no keys or every value is empty. That is the
    rule for dicts whose values are containers. A non-empty list is content
    even when the items themselves are blank. Scalars other than null count
    as content, including 0 and false.
    """
    if value is MISSING or value is None:
        return True
    if isinstance(value, dict):
        return all(is_empty(item) for item in value.values())
    if isinstance(value, list):
        return len(value) == 0
    return False


def size_of(value):
    if value is MISSING or value is None:
        return 0
    if isinstance(value, (list, dict, str)):
        return len(value)
    return 1


def section_report(data):
    rows = []
    for key in CONTENT_KEYS:
        value = dig(data, key) if isinstance(data, dict) else MISSING
        rows.append({
            'key': key,
            'size': size_of(value),
            'empty': is_empty(value),
            'missing': value is MISSING,
        })
    return rows


def all_sections_empty(rows):
    return all(row['empty'] for row in rows)


def print_sections(rows):
    for row in rows:
        print(
            f"section {row['key']}: size={row['size']} "
            f"empty={str(row['empty']).lower()} missing={str(row['missing']).lower()}",
            flush=True,
        )


def parse_dash(html):
    """Return (object, error_code). error_code is None when the blob parsed."""
    match = DASH_RE.search(html or '')
    if not match:
        return None, 'missing_dash_data'
    raw = match.group(1).replace('<\\/', '</').lstrip('\ufeff').strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None, 'unparsable_dash_data'
    if not isinstance(data, dict):
        return None, 'unparsable_dash_data'
    return data, None


def _decode_body(raw):
    if isinstance(raw, str):
        return raw
    return raw.decode('utf-8', 'replace')


def _response_status(resp):
    status = getattr(resp, 'status', None)
    if status is None:
        status = resp.getcode()
    return int(status)


def fetch_homepage(url, timeout=TIMEOUT, attempts=FETCH_ATTEMPTS, epoch=None):
    """GET the homepage with a cache-busting query and a couple of retries.

    5xx and transport errors are retried. Other HTTP errors fail immediately.
    """
    target = cache_bust(url, epoch)
    headers = {
        'Cache-Control': 'no-cache',
        'User-Agent': USER_AGENT,
    }
    last = FetchError('fetch failed')
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(target, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = _response_status(resp)
                raw = resp.read()
            if status != 200:
                last = FetchError(f'HTTP {status} for {url}')
                if 500 <= status <= 599 and attempt < attempts:
                    time.sleep(attempt)
                    continue
                raise last
            return _decode_body(raw)
        except urllib.error.HTTPError as exc:
            # HTTPError is a subclass of URLError and OSError; keep it in this branch
            # so a 4xx is not retried as a transport failure.
            last = FetchError(f'HTTP {exc.code} for {url}')
            if 500 <= exc.code <= 599 and attempt < attempts:
                time.sleep(attempt)
                continue
            raise last from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = FetchError(one_line(exc) or exc.__class__.__name__)
            if attempt < attempts:
                time.sleep(attempt)
                continue
            raise last from exc
    raise last


def valid_repo(repo):
    if not REPO_RE.fullmatch(repo or ''):
        return False
    owner, name = repo.split('/')
    return owner not in ('.', '..') and name not in ('.', '..')


def dispatch_url(repo):
    return f'https://api.github.com/repos/{repo}/actions/workflows/{WORKFLOW}/dispatches'


def runs_url(repo):
    return f'https://api.github.com/repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=10'


def github_token():
    for name in ('GH_TOKEN', 'GITHUB_TOKEN'):
        value = os.environ.get(name, '').strip()
        if value:
            return value
    return ''


def github_call(method, url, token, body=None, timeout=TIMEOUT):
    data = None if body is None else json.dumps(body).encode('utf-8')
    headers = {
        'Accept': 'application/vnd.github+json',
        'Authorization': f'Bearer {token}',
        'User-Agent': USER_AGENT,
        'X-GitHub-Api-Version': '2022-11-28',
    }
    if body is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status = getattr(resp, 'status', None)
            if status is None:
                status = resp.getcode()
            return status, raw if isinstance(raw, bytes) else b''
    except urllib.error.HTTPError as exc:
        raw = b''
        try:
            raw = exc.read() or b''
        except Exception:
            raw = b''
        if isinstance(raw, str):
            raw = raw.encode('utf-8', 'replace')
        return exc.code, raw


def gh_dispatch_cmd(repo):
    return [
        'gh', 'api', '-X', 'POST',
        f'repos/{repo}/actions/workflows/{WORKFLOW}/dispatches',
        '-f', 'ref=main',
    ]


def gh_runs_cmd(repo):
    return [
        'gh', 'api',
        f'repos/{repo}/actions/workflows/{WORKFLOW}/runs?per_page=10',
    ]


def run_gh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)


def run_is_active(run):
    if not isinstance(run, dict):
        return False
    return str(run.get('status') or '').lower() in ACTIVE


def active_from_payload(raw):
    if isinstance(raw, bytes):
        text = raw.decode('utf-8', 'replace')
    else:
        text = raw or ''
    payload = json.loads(text or '{}')
    runs = payload.get('workflow_runs')
    if not isinstance(runs, list):
        raise ValueError('no workflow_runs list')
    return any(run_is_active(run) for run in runs)


def active_update_running(repo, token):
    """True/False, or None when the check itself failed.

    A failed check must not block the dispatch.
    """
    try:
        if token:
            status, raw = github_call('GET', runs_url(repo), token)
            if status != 200:
                print(f'active-run check failed: HTTP {status}; will still try dispatch', flush=True)
                return None
            return active_from_payload(raw)
        proc = run_gh(gh_runs_cmd(repo))
        if proc.returncode != 0:
            detail = one_line(proc.stderr or proc.stdout or f'gh exit {proc.returncode}')
            print(f'active-run check failed: {detail}; will still try dispatch', flush=True)
            return None
        return active_from_payload(proc.stdout)
    except (urllib.error.URLError, TimeoutError, OSError, subprocess.SubprocessError,
            json.JSONDecodeError, ValueError) as exc:
        print(f'active-run check failed: {one_line(exc)}; will still try dispatch', flush=True)
        return None


def dispatch_result(attempted, ok, status, detail, already_running=False):
    return {
        'attempted': attempted,
        'ok': ok,
        'status': status,
        'detail': one_line(detail)[:500],
        'already_running': already_running,
    }


def dispatch_update(repo, token):
    if token:
        try:
            status, raw = github_call('POST', dispatch_url(repo), token, {'ref': 'main'})
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return dispatch_result(True, False, None, f'GitHub API error: {exc}')
        detail = raw.decode('utf-8', 'replace')[:300] if raw else f'HTTP {status}'
        if status == 204:
            return dispatch_result(True, True, 204, detail or 'HTTP 204')
        return dispatch_result(True, False, status, detail or f'HTTP {status}')
    try:
        proc = run_gh(gh_dispatch_cmd(repo))
    except (OSError, subprocess.SubprocessError) as exc:
        return dispatch_result(True, False, None, f'no GH_TOKEN or GITHUB_TOKEN and gh failed: {exc}')
    detail = one_line(proc.stderr or proc.stdout or '')
    if proc.returncode == 0:
        return dispatch_result(True, True, 0, detail or 'gh exit 0')
    if not detail:
        detail = f'gh exit {proc.returncode}'
    return dispatch_result(
        True, False, proc.returncode,
        f'no GH_TOKEN or GITHUB_TOKEN and gh failed: {detail}',
    )


def stamp(now):
    return now.strftime('%Y-%m-%d %H:%M:%S')


def generated_text(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def assess(data, now, max_age_h, simulate, parse_error=None, fetch_error=None):
    """Decide fresh / stale / empty / unhealthy.

    Status priority when more than one applies: unhealthy, then empty, then
    stale. reasons lists every tag that applies. Empty is only set when the
    dash-data object was parsed; a missing blob is unhealthy, not empty.
    """
    sections = section_report(data if isinstance(data, dict) else None)
    reasons = []
    detail_bits = []
    used_generated = None
    age = None

    if fetch_error:
        reasons.extend(['unhealthy', 'fetch_failed'])
        detail_bits.append(fetch_error)
    elif not isinstance(data, dict):
        reasons.append('unhealthy')
        reasons.append(parse_error or 'missing_dash_data')
        detail_bits.append((parse_error or 'missing_dash_data').replace('_', ' '))
    else:
        if simulate:
            used_generated = generated_text(simulate)
            page_value = None
            meta = data.get('meta')
            if isinstance(meta, dict):
                page_value = generated_text(meta.get('generated_hkt'))
            if page_value and page_value != used_generated:
                detail_bits.append(f'using simulated generated_hkt {used_generated} (page had {page_value})')
        else:
            meta = data.get('meta')
            if isinstance(meta, dict):
                used_generated = generated_text(meta.get('generated_hkt'))
        if not used_generated:
            reasons.extend(['unhealthy', 'missing_generated_hkt'])
            detail_bits.append('missing meta.generated_hkt')
        else:
            try:
                generated_dt = parse_hkt(used_generated)
            except ValueError:
                reasons.extend(['unhealthy', 'bad_generated_hkt'])
                detail_bits.append(f'bad meta.generated_hkt {used_generated}')
                generated_dt = None
            if generated_dt is not None:
                age = age_hours(now, generated_dt)
                if is_stale(now, generated_dt, max_age_h):
                    reasons.append('stale')
        if all_sections_empty(sections):
            reasons.append('empty')

    if 'unhealthy' in reasons:
        status = 'unhealthy'
    elif 'empty' in reasons:
        status = 'empty'
    elif 'stale' in reasons:
        status = 'stale'
    else:
        status = 'fresh'
    return {
        'status': status,
        'generated_hkt': used_generated,
        'age_h': round_age(age),
        'age_exact': age,
        'reasons': dedupe(reasons),
        'sections': sections,
        'detail': '; '.join(detail_bits),
    }


def dedupe(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def build_message(assessment, action, dispatch, max_age_h):
    status = assessment['status']
    generated = assessment['generated_hkt'] or 'unknown'
    age = assessment['age_exact']
    bits = []
    if status == 'stale':
        bits.append(
            f'Homepage stale: generated_hkt {generated} is {format_age(age)} old '
            f'(limit {format_age(max_age_h)}, stale only when older). 首頁過期。'
        )
    elif status == 'empty':
        bits.append('Homepage sections are all empty. 首頁欄目全空。')
        if 'stale' in assessment['reasons']:
            bits.append(f'Also stale: generated_hkt {generated} is {format_age(age)} old.')
    elif status == 'unhealthy':
        why = assessment['detail'] or 'unreadable homepage'
        bits.append(f'Homepage unhealthy: {why}. 首頁無法判讀。')
    else:
        bits.append(f'Homepage status {status}.')
    if action == 'dispatched':
        bits.append('Rebuild dispatched.')
    elif action == 'rebuild_already_running':
        bits.append('Update site already running; no duplicate dispatch. 已有重建在跑。')
    elif action == 'dry_run':
        bits.append('Dry run: dispatch recorded, not sent. 演練未發送。')
    elif action == 'trigger_failed':
        bits.append(f"Trigger failed: {dispatch.get('detail') or 'unknown'}. 觸發重建失敗。")
    return one_line(' '.join(bits))


def result_line(payload):
    print('WATCHDOG_RESULT=' + json.dumps(payload, ensure_ascii=False, separators=(',', ':')), flush=True)


def public_result(assessment, action, alert):
    return {
        'status': assessment['status'],
        'generated_hkt': assessment['generated_hkt'],
        'age_h': assessment['age_h'],
        'action': action,
        'alert': alert,
        'reasons': assessment['reasons'],
    }


def write_json(path, obj):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    os.replace(tmp, path)


def append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    line = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'a', encoding='utf-8') as handle:
        handle.write(line + '\n')


def record_alert(alert, alert_log, alert_file):
    append_jsonl(alert_log, alert)
    write_json(alert_file, alert)


def make_alert(now, kind, assessment, dispatch, homepage_url, message, dry_run, max_age_h):
    reasons = list(assessment['reasons'])
    if kind == 'trigger_failed' and 'trigger_failed' not in reasons:
        reasons.append('trigger_failed')
    return {
        'ts_hkt': stamp(now),
        'kind': kind,
        'generated_hkt': assessment['generated_hkt'],
        'age_h': assessment['age_h'],
        'reasons': reasons,
        'dispatch': dispatch,
        'homepage_url': homepage_url,
        'message': message,
        'dry_run': dry_run,
        'max_age_h': max_age_h,
        'sections': [
            {'key': row['key'], 'size': row['size'], 'empty': row['empty']}
            for row in assessment['sections']
        ],
    }


def emit_problem(ctx, assessment, action, dispatch, dry_run):
    kind = 'trigger_failed' if action == 'trigger_failed' else assessment['status']
    message = build_message(assessment, action, dispatch, ctx['max_age_h'])
    alert = make_alert(
        ctx['now'], kind, assessment, dispatch, ctx['homepage_url'], message, dry_run, ctx['max_age_h'],
    )
    print('ALERT: ' + message, flush=True)
    try:
        record_alert(alert, ctx['alert_log'], ctx['alert_file'])
    except Exception as exc:
        print(f'ALERT: could not record alert: {one_line(exc)}', flush=True)
        result_line(public_result(assessment, 'internal_error', False))
        return 1
    print(f"alert recorded: {ctx['alert_file']}", flush=True)
    result_line(public_result(assessment, action, True))
    if action == 'trigger_failed':
        return 3
    return 2


def fail_closed(ctx, message):
    """Operator or internal failure. Alert, do not dispatch."""
    message = one_line(message)
    print('ALERT: ' + message, flush=True)
    now = ctx.get('now') or datetime.now(HK)
    assessment = {
        'status': 'unhealthy',
        'generated_hkt': None,
        'age_h': None,
        'reasons': ['internal_error'],
        'sections': section_report(None),
        'detail': message,
        'age_exact': None,
    }
    dispatch = dispatch_result(False, False, None, message)
    alert = make_alert(
        now, 'unhealthy', assessment, dispatch,
        ctx.get('homepage_url') or DEFAULT_URL, message, False, ctx.get('max_age_h') or DEFAULT_MAX_AGE_H,
    )
    alert['reasons'] = ['internal_error']
    log = ctx.get('alert_log') or os.path.join(default_state_dir(), 'watchdog-alerts.jsonl')
    latest = ctx.get('alert_file') or os.path.join(default_state_dir(), 'watchdog-alert-latest.json')
    try:
        record_alert(alert, log, latest)
    except Exception as exc:
        print(f'ALERT: could not record alert: {one_line(exc)}', flush=True)
    result_line({
        'status': 'unhealthy',
        'generated_hkt': None,
        'age_h': None,
        'action': 'internal_error',
        'alert': True,
        'reasons': ['internal_error'],
    })
    return 1


def decide_trigger(args, repo, token, record_file):
    """Return (action, dispatch). Does not alert."""
    check = (not args.dry_run) or args.check_active
    running = None
    if check:
        running = active_update_running(repo, token)
    else:
        print('dry-run: skip active-run check (pass --check-active to query GitHub read-only)', flush=True)
    if running:
        print('Update site run already queued or in progress; not dispatching a duplicate', flush=True)
        return 'rebuild_already_running', dispatch_result(
            False, True, 'rebuild_already_running',
            'Update site run already queued or in progress', True,
        )
    intended = {
        'method': 'POST',
        'url': dispatch_url(repo),
        'body': {'ref': 'main'},
    }
    if args.dry_run:
        write_json(record_file, intended)
        print(
            f"dry-run: would {intended['method']} {intended['url']} "
            f"body={json.dumps(intended['body'], separators=(',', ':'))}",
            flush=True,
        )
        print(f'recorded intended dispatch: {record_file}', flush=True)
        return 'dry_run', dispatch_result(
            True, True, 'dry_run', f'recorded intended workflow_dispatch to {record_file}',
        )
    print(f"dispatch POST {intended['url']}", flush=True)
    dispatch = dispatch_update(repo, token)
    if dispatch['ok']:
        print(f"dispatch ok status={dispatch['status']} {dispatch['detail']}", flush=True)
        return 'dispatched', dispatch
    print(f"dispatch failed status={dispatch['status']} {dispatch['detail']}", flush=True)
    return 'trigger_failed', dispatch


def build_parser():
    parser = Parser(description='Watch the Crowd Tape homepage and dispatch Update site when it is stale or empty')
    parser.add_argument('--url', default=DEFAULT_URL, help=f'homepage URL (default {DEFAULT_URL})')
    parser.add_argument('--html-file', default=None, help='read this HTML file instead of fetching --url')
    parser.add_argument('--max-age-h', type=float, default=DEFAULT_MAX_AGE_H,
                        help='stale when age is greater than this many hours (default 9; equal is fresh)')
    parser.add_argument('--repo', default=DEFAULT_REPO, help=f'GitHub repo (default {DEFAULT_REPO})')
    parser.add_argument('--state-dir', default=None,
                        help='state directory (default $WATCHDOG_STATE_DIR or ~/.crowdtape-watchdog)')
    parser.add_argument('--alert-log', default=None, help='JSONL alert log (default <state-dir>/watchdog-alerts.jsonl)')
    parser.add_argument('--alert-file', default=None, help='latest alert JSON (default <state-dir>/watchdog-alert-latest.json)')
    parser.add_argument('--record-file', default=None, help='dry-run dispatch record (default <state-dir>/dry-run-dispatch.json)')
    parser.add_argument('--dry-run', action='store_true', help='record the intended dispatch and do not call GitHub to dispatch')
    parser.add_argument('--check-active', action='store_true',
                        help='in dry-run, still GET workflow runs (read-only). Default dry-run skips GitHub')
    parser.add_argument('--now', default=None, help='override current time as HKT "YYYY-MM-DD HH:MM" (seconds optional)')
    parser.add_argument('--simulate-generated-hkt', default=None,
                        help='override parsed generated_hkt to simulate an expired homepage')
    return parser


def _run(argv, ctx):
    args = build_parser().parse_args(argv)
    state_dir = args.state_dir or default_state_dir()
    ctx['homepage_url'] = args.url
    ctx['max_age_h'] = args.max_age_h
    ctx['alert_log'] = args.alert_log or os.path.join(state_dir, 'watchdog-alerts.jsonl')
    ctx['alert_file'] = args.alert_file or os.path.join(state_dir, 'watchdog-alert-latest.json')
    ctx['record_file'] = args.record_file or os.path.join(state_dir, 'dry-run-dispatch.json')
    if not valid_repo(args.repo):
        return fail_closed(ctx, f'bad --repo {args.repo!r}')
    try:
        now = parse_hkt(args.now) if args.now else datetime.now(HK)
    except ValueError as exc:
        return fail_closed(ctx, f'bad --now: {exc}')
    ctx['now'] = now
    if args.simulate_generated_hkt:
        try:
            parse_hkt(args.simulate_generated_hkt)
        except ValueError as exc:
            return fail_closed(ctx, f'bad --simulate-generated-hkt: {exc}')

    source = args.html_file or args.url
    print(f'Homepage watchdog: source={source} url={args.url} now={stamp(now)} HKT repo={args.repo}', flush=True)
    fetch_error = None
    parse_error = None
    data = None
    try:
        if args.html_file:
            with open(args.html_file, encoding='utf-8') as handle:
                html = handle.read()
        else:
            html = fetch_homepage(args.url)
    except FetchError as exc:
        fetch_error = one_line(exc)
        html = None
        print(f'fetch failed: {fetch_error}', flush=True)
    except OSError as exc:
        # A bad --html-file is an operator error. Do not dispatch a rebuild for a typo.
        return fail_closed(ctx, f'cannot read --html-file {args.html_file}: {exc}')

    if html is not None:
        data, parse_error = parse_dash(html)
        if parse_error:
            print(f'dash-data: {parse_error}', flush=True)

    assessment = assess(
        data, now, args.max_age_h, args.simulate_generated_hkt,
        parse_error=parse_error, fetch_error=fetch_error,
    )
    print_sections(assessment['sections'])
    print(
        f"generated_hkt={assessment['generated_hkt']} age_h={assessment['age_h']} "
        f"max_age_h={args.max_age_h} status={assessment['status']} "
        f"reasons={','.join(assessment['reasons']) or 'none'}",
        flush=True,
    )
    if assessment['status'] == 'fresh':
        print(
            f"Homepage fresh: generated_hkt={assessment['generated_hkt']} "
            f"age_h={assessment['age_h']} max_age_h={args.max_age_h}",
            flush=True,
        )
        result_line(public_result(assessment, 'none', False))
        return 0

    try:
        action, dispatch = decide_trigger(args, args.repo, github_token(), ctx['record_file'])
    except Exception as exc:
        action = 'trigger_failed'
        dispatch = dispatch_result(True, False, None, f'trigger error: {exc}')
        print(f'dispatch failed: {one_line(exc)}', flush=True)
    return emit_problem(ctx, assessment, action, dispatch, args.dry_run)


def main(argv=None) -> int:
    ctx = {
        'homepage_url': DEFAULT_URL,
        'max_age_h': DEFAULT_MAX_AGE_H,
        'alert_log': None,
        'alert_file': None,
        'record_file': None,
        'now': None,
    }
    try:
        return _run(argv, ctx)
    except Exception as exc:
        traceback.print_exc()
        return fail_closed(ctx, f'watchdog internal error: {exc}')


if __name__ == '__main__':
    sys.exit(main())
