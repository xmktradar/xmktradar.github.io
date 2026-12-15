"""Homepage watchdog. No network and no real workflow_dispatch.

Stale means age is strictly greater than --max-age-h (default 9). An age
equal to the limit is fresh: 9h 0m 0s stays fresh, 9h 0m 1s is stale.

Run from the repo root: python3 tools/test_homepage_watchdog.py
"""
import ast
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import homepage_watchdog as wd  # noqa: E402

NOW = '2026-12-15 21:00'
GEN_FRESH = '2026-12-15 18:00'   # 3h before NOW
GEN_EXACT = '2026-12-15 12:00'   # exactly 9h before NOW
GEN_OVER = '2026-12-15 11:59'    # 9h 1m before NOW
GEN_OLD = '2026-12-15 01:00'     # 20h before NOW
REPO = 'xmktradar/xmktradar.github.io'
DISPATCH_URL = wd.dispatch_url(REPO)
RUNS_URL = wd.runs_url(REPO)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def page(data):
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return (
        '<!doctype html><html><body><main class="wrap" id="view"></main>'
        f'<script type="application/json" id="dash-data">{blob}</script>'
        '</body></html>'
    )


def fresh_data(gen):
    return {
        'meta': {'generated_hkt': gen},
        'days': [{'day': '2026-12-15', 'n_posts': 10}],
        'highlights': {'2026-12-15': {'cards': [{'t': 'NVDA'}], 'note': 'see </b>'}},
        'briefings': [{'date': '2026-12-15', 'html': 'hi'}],
        'summaries': {'daily': [{'text': 'tape'}], 'weekly': [], 'monthly': []},
        'tracked': {'accounts': [{'h': 'someone'}], 'categories': []},
        'macro': {'date': '2026-12-15', 'rows': [{'t': 'CPI'}]},
        'posts': [],
        '_ext': {'posts': ['/data/dash/master-posts-0.json']},
    }


def empty_data(gen=GEN_FRESH):
    """Every content key missing, null, or an empty list/dict of empty values."""
    return {
        'meta': {'generated_hkt': gen},
        'days': [],
        'highlights': {},
        'briefings': None,
        'summaries': {'daily': [], 'weekly': [], 'monthly': []},
        'tracked': {'accounts': [], 'categories': []},
        'macro': {'rows': [], 'events': [], 'flags': {}},
        'posts': [{'id': 'ignored', 'text': 'inline posts are not a content key'}],
        '_ext': {'posts': [], 'core': '/data/dash/master-core.json'},
    }


class FakeResp:
    def __init__(self, status, body):
        self.status = status
        self._body = body if isinstance(body, bytes) else body.encode('utf-8')

    def read(self):
        return self._body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class GithubRouter:
    """urlopen stand-in. Never touches the network."""

    def __init__(self, runs=None, post_status=204, post_exc=None, get_exc=None):
        self.runs = {'workflow_runs': []} if runs is None else runs
        self.post_status = post_status
        self.post_exc = post_exc
        self.get_exc = get_exc
        self.calls = []

    def __call__(self, req, timeout=None):
        self.calls.append(req)
        self.last_timeout = timeout
        if req.get_method() == 'GET':
            if self.get_exc:
                raise self.get_exc
            return FakeResp(200, json.dumps(self.runs).encode('utf-8'))
        if req.get_method() == 'POST':
            if self.post_exc:
                raise self.post_exc
            if self.post_status >= 400:
                raise urllib.error.HTTPError(
                    req.full_url, self.post_status, 'error', None, io.BytesIO(b'nope'),
                )
            return FakeResp(self.post_status, b'')
        raise AssertionError(req.get_method())


class HomepageWatchdogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, 'state')

    def write_page(self, html, name='page.html'):
        path = os.path.join(self.tmp.name, name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(html)
        return path

    def invoke(self, extra, html=None, html_path=None, router=None, token='test-token', gh=None, extra_env=None):
        args = ['--state-dir', self.state, '--now', NOW]
        if html is not None:
            args.extend(['--html-file', self.write_page(html)])
        elif html_path is not None:
            args.extend(['--html-file', html_path])
        args.extend(extra)
        env = {'GH_TOKEN': token, 'GITHUB_TOKEN': ''}
        if extra_env:
            env.update(extra_env)
        buf = StringIO()
        urlopen_side = router if router is not None else AssertionError('unexpected network')
        gh_side = gh if gh is not None else AssertionError('unexpected gh')
        with patch.dict(os.environ, env, clear=False):
            with patch('urllib.request.urlopen', side_effect=urlopen_side):
                with patch('subprocess.run', side_effect=gh_side):
                    with redirect_stdout(buf):
                        code = wd.main(args)
        return code, buf.getvalue()

    def result(self, out):
        lines = [line for line in out.splitlines() if line.strip()]
        self.assertTrue(lines, out)
        self.assertTrue(lines[-1].startswith('WATCHDOG_RESULT='), out)
        return json.loads(lines[-1].split('=', 1)[1])

    def alerts(self):
        log_path = os.path.join(self.state, 'watchdog-alerts.jsonl')
        latest_path = os.path.join(self.state, 'watchdog-alert-latest.json')
        self.assertTrue(os.path.isfile(log_path), 'alert log missing')
        self.assertTrue(os.path.isfile(latest_path), 'latest alert missing')
        with open(log_path, encoding='utf-8') as handle:
            lines = [line for line in handle.read().splitlines() if line.strip()]
        parsed = [json.loads(line) for line in lines]
        with open(latest_path, encoding='utf-8') as handle:
            latest = json.loads(handle.read())
        self.assertEqual(latest, parsed[-1])
        return parsed

    def assert_no_alert(self, out):
        self.assertFalse(any(line.startswith('ALERT:') for line in out.splitlines()), out)
        self.assertFalse(os.path.exists(os.path.join(self.state, 'watchdog-alerts.jsonl')))
        self.assertFalse(os.path.exists(os.path.join(self.state, 'watchdog-alert-latest.json')))
        self.assertFalse(os.path.exists(os.path.join(self.state, 'dry-run-dispatch.json')))

    def assert_sections_printed(self, out):
        for key in wd.CONTENT_KEYS:
            self.assertIn(f'section {key}:', out)

    def assert_alert_shape(self, alert):
        for key in ('ts_hkt', 'kind', 'generated_hkt', 'age_h', 'reasons', 'dispatch',
                    'homepage_url', 'message', 'dry_run'):
            self.assertIn(key, alert)
        dispatch = alert['dispatch']
        for key in ('attempted', 'ok', 'status', 'detail', 'already_running'):
            self.assertIn(key, dispatch)
        self.assertTrue(alert['message'])
        self.assertNotIn('\n', alert['message'])

    def assert_dispatched(self, router):
        posts = [req for req in router.calls if req.get_method() == 'POST']
        self.assertEqual(len(posts), 1, [req.get_method() + ' ' + req.full_url for req in router.calls])
        req = posts[0]
        self.assertEqual(req.full_url, DISPATCH_URL)
        self.assertEqual(json.loads(req.data.decode('utf-8')), {'ref': 'main'})
        self.assertEqual(req.get_header('Authorization'), 'Bearer test-token')
        gets = [req for req in router.calls if req.get_method() == 'GET']
        self.assertEqual(len(gets), 1)
        self.assertEqual(gets[0].full_url, RUNS_URL)
        self.assertTrue(all(getattr(router, 'last_timeout', None) == wd.TIMEOUT for _ in router.calls))
        self.assertEqual(router.last_timeout, wd.TIMEOUT)

    def test_boundary_rule_is_strictly_greater_than_max_age(self):
        """Documented boundary: age == max is fresh; one second past max is stale."""
        now = wd.parse_hkt(NOW)
        self.assertFalse(wd.is_stale(now, wd.parse_hkt(GEN_EXACT), 9))
        self.assertTrue(wd.is_stale(now, wd.parse_hkt(GEN_OVER), 9))
        exact_s = wd.parse_hkt('2026-12-15 12:00:00')
        self.assertFalse(wd.is_stale(wd.parse_hkt('2026-12-15 21:00:00'), exact_s, 9))
        self.assertTrue(wd.is_stale(wd.parse_hkt('2026-12-15 21:00:01'), exact_s, 9))
        self.assertEqual((now - wd.parse_hkt(GEN_EXACT)).total_seconds(), 9 * 3600)

    def test_fresh_generated_hkt_does_not_dispatch_or_alert(self):
        router = GithubRouter()
        code, out = self.invoke([], html=page(fresh_data(GEN_FRESH)), router=router)
        self.assertEqual(code, 0, out)
        self.assertEqual(router.calls, [])
        self.assert_no_alert(out)
        self.assert_sections_printed(out)
        result = self.result(out)
        self.assertEqual(result['status'], 'fresh')
        self.assertEqual(result['generated_hkt'], GEN_FRESH)
        self.assertEqual(result['action'], 'none')
        self.assertFalse(result['alert'])
        self.assertEqual(result['age_h'], 3.0)
        self.assertNotIn('empty', result['reasons'])
        self.assertNotIn('stale', result['reasons'])

    def test_exactly_max_age_is_fresh(self):
        router = GithubRouter()
        code, out = self.invoke([], html=page(fresh_data(GEN_EXACT)), router=router)
        self.assertEqual(code, 0, out)
        self.assertEqual(router.calls, [])
        self.assert_no_alert(out)
        result = self.result(out)
        self.assertEqual(result['status'], 'fresh')
        self.assertEqual(result['age_h'], 9.0)

    def test_one_second_past_max_age_is_stale(self):
        router = GithubRouter()
        code, out = self.invoke(
            ['--now', '2026-12-15 21:00:01'],
            html=page(fresh_data('2026-12-15 12:00:00')),
            router=router,
        )
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        result = self.result(out)
        self.assertEqual(result['status'], 'stale')
        self.assertGreater(result['age_h'], 9.0)
        alerts = self.alerts()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['kind'], 'stale')
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))

    def test_expired_generated_hkt_dispatches_and_alerts(self):
        router = GithubRouter()
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        self.assert_sections_printed(out)
        result = self.result(out)
        self.assertEqual(result['status'], 'stale')
        self.assertEqual(result['generated_hkt'], GEN_OLD)
        self.assertEqual(result['age_h'], 20.0)
        self.assertEqual(result['action'], 'dispatched')
        self.assertTrue(result['alert'])
        self.assertIn('stale', result['reasons'])
        self.assertNotIn('empty', result['reasons'])
        alerts = self.alerts()
        self.assertEqual(len(alerts), 1)
        alert = alerts[0]
        self.assert_alert_shape(alert)
        self.assertEqual(alert['kind'], 'stale')
        self.assertEqual(alert['generated_hkt'], GEN_OLD)
        self.assertEqual(alert['homepage_url'], wd.DEFAULT_URL)
        self.assertFalse(alert['dry_run'])
        self.assertTrue(alert['dispatch']['attempted'])
        self.assertTrue(alert['dispatch']['ok'])
        self.assertEqual(alert['dispatch']['status'], 204)
        self.assertFalse(alert['dispatch']['already_running'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertFalse(os.path.exists(os.path.join(self.state, 'dry-run-dispatch.json')))
        # A second problem appends another JSON line and replaces the latest file.
        code2, out2 = self.invoke([], html=page(fresh_data(GEN_OVER)), router=GithubRouter())
        self.assertEqual(code2, 2, out2)
        alerts = self.alerts()
        self.assertEqual(len(alerts), 2)
        self.assertEqual(alerts[-1]['generated_hkt'], GEN_OVER)

    def test_max_age_override_uses_the_same_strict_boundary(self):
        fresh_router = GithubRouter()
        code, out = self.invoke(['--max-age-h', '3'], html=page(fresh_data(GEN_FRESH)), router=fresh_router)
        self.assertEqual(code, 0, out)
        self.assertEqual(fresh_router.calls, [])
        stale_router = GithubRouter()
        code, out = self.invoke(['--max-age-h', '2'], html=page(fresh_data(GEN_FRESH)), router=stale_router)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.result(out)['status'], 'stale')
        self.assert_dispatched(stale_router)

    def test_accepts_seconds_in_generated_hkt(self):
        code, out = self.invoke([], html=page(fresh_data('2026-12-15 20:00:30')))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.result(out)['status'], 'fresh')
        self.assertEqual(self.result(out)['generated_hkt'], '2026-12-15 20:00:30')
        self.assert_no_alert(out)

    def test_all_content_sections_empty_dispatches_and_alerts(self):
        router = GithubRouter()
        code, out = self.invoke([], html=page(empty_data()), router=router)
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        self.assert_sections_printed(out)
        result = self.result(out)
        self.assertEqual(result['status'], 'empty')
        self.assertIn('empty', result['reasons'])
        self.assertNotIn('stale', result['reasons'])
        self.assertEqual(result['action'], 'dispatched')
        alert = self.alerts()[0]
        self.assert_alert_shape(alert)
        self.assertEqual(alert['kind'], 'empty')
        self.assertTrue(all(row['empty'] for row in alert['sections']))
        self.assertEqual([row['key'] for row in alert['sections']], list(wd.CONTENT_KEYS))
        for line in out.splitlines():
            if line.startswith('section '):
                self.assertIn('empty=true', line)
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))

    def test_one_populated_section_is_not_empty(self):
        data = empty_data()
        data['days'] = [{'day': '2026-12-15'}]
        code, out = self.invoke([], html=page(data))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.result(out)['status'], 'fresh')
        self.assert_no_alert(out)

    def test_ext_posts_alone_counts_as_content(self):
        data = empty_data()
        data['posts'] = []
        data['_ext']['posts'] = ['/data/dash/master-posts-0.json']
        code, out = self.invoke([], html=page(data))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.result(out)['status'], 'fresh')

    def test_inline_posts_do_not_count_as_a_content_section(self):
        data = empty_data()
        data['posts'] = [{'id': '1', 'text': 'only inline'}]
        router = GithubRouter()
        code, out = self.invoke([], html=page(data), router=router)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.result(out)['status'], 'empty')
        self.assert_dispatched(router)

    def test_empty_and_stale_reports_both_reasons(self):
        router = GithubRouter()
        code, out = self.invoke([], html=page(empty_data(GEN_OLD)), router=router)
        self.assertEqual(code, 2, out)
        result = self.result(out)
        self.assertEqual(result['status'], 'empty')
        self.assertEqual(result['reasons'], ['stale', 'empty'])
        self.assertIn('stale', self.alerts()[0]['message'].lower() + ' ' + ' '.join(result['reasons']))
        self.assert_dispatched(router)

    def test_missing_dash_data_is_unhealthy_and_dispatches(self):
        html = '<!doctype html><html><body><main id="view"></main><p>no blob</p></body></html>'
        router = GithubRouter()
        code, out = self.invoke([], html=html, router=router)
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        result = self.result(out)
        self.assertEqual(result['status'], 'unhealthy')
        self.assertIn('missing_dash_data', result['reasons'])
        self.assertIsNone(result['generated_hkt'])
        self.assertIsNone(result['age_h'])
        alert = self.alerts()[0]
        self.assert_alert_shape(alert)
        self.assertEqual(alert['kind'], 'unhealthy')
        self.assertTrue(alert['dispatch']['ok'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))

    def test_unparsable_dash_data_is_unhealthy(self):
        html = '<script type="application/json" id="dash-data">{not json}</script>'
        router = GithubRouter()
        code, out = self.invoke([], html=html, router=router)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.result(out)['status'], 'unhealthy')
        self.assertIn('unparsable_dash_data', self.result(out)['reasons'])
        self.assert_dispatched(router)

    def test_missing_generated_hkt_is_unhealthy(self):
        data = fresh_data(GEN_FRESH)
        data['meta'] = {}
        router = GithubRouter()
        code, out = self.invoke([], html=page(data), router=router)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.result(out)['status'], 'unhealthy')
        self.assertIn('missing_generated_hkt', self.result(out)['reasons'])
        self.assert_dispatched(router)

    def test_dispatch_http_error_records_trigger_failed(self):
        router = GithubRouter(post_status=500)
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 3, out)
        result = self.result(out)
        self.assertEqual(result['status'], 'stale')
        self.assertEqual(result['action'], 'trigger_failed')
        self.assertTrue(result['alert'])
        alert = self.alerts()[0]
        self.assert_alert_shape(alert)
        self.assertEqual(alert['kind'], 'trigger_failed')
        self.assertIn('trigger_failed', alert['reasons'])
        self.assertIn('stale', alert['reasons'])
        self.assertTrue(alert['dispatch']['attempted'])
        self.assertFalse(alert['dispatch']['ok'])
        self.assertEqual(alert['dispatch']['status'], 500)
        self.assertFalse(alert['dispatch']['already_running'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assert_dispatched(router)

    def test_dispatch_exception_records_trigger_failed(self):
        router = GithubRouter(post_exc=urllib.error.URLError('network down'))
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 3, out)
        alert = self.alerts()[0]
        self.assertEqual(alert['kind'], 'trigger_failed')
        self.assertTrue(alert['dispatch']['attempted'])
        self.assertFalse(alert['dispatch']['ok'])
        self.assertIn('network down', alert['dispatch']['detail'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertEqual(self.result(out)['action'], 'trigger_failed')

    def test_dispatch_http_200_is_not_success(self):
        router = GithubRouter(post_status=200)
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.alerts()[0]['kind'], 'trigger_failed')
        self.assertEqual(self.alerts()[0]['dispatch']['status'], 200)

    def test_dry_run_expired_records_dispatch_without_network(self):
        code, out = self.invoke(
            ['--dry-run', '--url', 'https://example.test/home'],
            html=page(fresh_data(GEN_OLD)),
        )
        self.assertEqual(code, 2, out)
        record_path = os.path.join(self.state, 'dry-run-dispatch.json')
        self.assertTrue(os.path.isfile(record_path))
        with open(record_path, encoding='utf-8') as handle:
            record = json.loads(handle.read())
        self.assertEqual(record['method'], 'POST')
        self.assertEqual(record['url'], DISPATCH_URL)
        self.assertEqual(record['body'], {'ref': 'main'})
        result = self.result(out)
        self.assertEqual(result['status'], 'stale')
        self.assertEqual(result['action'], 'dry_run')
        self.assertTrue(result['alert'])
        alert = self.alerts()[0]
        self.assert_alert_shape(alert)
        self.assertTrue(alert['dry_run'])
        self.assertEqual(alert['kind'], 'stale')
        self.assertEqual(alert['homepage_url'], 'https://example.test/home')
        self.assertTrue(alert['dispatch']['attempted'])
        self.assertTrue(alert['dispatch']['ok'])
        self.assertEqual(alert['dispatch']['status'], 'dry_run')
        self.assertFalse(alert['dispatch']['already_running'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertIn('dry-run: skip active-run check', out)

    def test_simulate_generated_hkt_overrides_a_fresh_page(self):
        code, out = self.invoke(
            ['--dry-run', '--simulate-generated-hkt', GEN_OLD],
            html=page(fresh_data(GEN_FRESH)),
        )
        self.assertEqual(code, 2, out)
        result = self.result(out)
        self.assertEqual(result['status'], 'stale')
        self.assertEqual(result['generated_hkt'], GEN_OLD)
        self.assertEqual(result['age_h'], 20.0)
        self.assertTrue(self.alerts()[0]['dry_run'])
        self.assertTrue(os.path.isfile(os.path.join(self.state, 'dry-run-dispatch.json')))

    def test_active_update_run_does_not_dispatch_again(self):
        router = GithubRouter(runs={'workflow_runs': [
            {'id': 1, 'status': 'completed', 'conclusion': 'success'},
            {'id': 2, 'status': 'in_progress', 'conclusion': None},
        ]})
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 2, out)
        self.assertEqual([req.get_method() for req in router.calls], ['GET'])
        self.assertEqual(router.calls[0].full_url, RUNS_URL)
        result = self.result(out)
        self.assertEqual(result['action'], 'rebuild_already_running')
        self.assertEqual(result['status'], 'stale')
        self.assertTrue(result['alert'])
        alert = self.alerts()[0]
        self.assert_alert_shape(alert)
        self.assertEqual(alert['kind'], 'stale')
        self.assertFalse(alert['dispatch']['attempted'])
        self.assertTrue(alert['dispatch']['ok'])
        self.assertTrue(alert['dispatch']['already_running'])
        self.assertEqual(alert['dispatch']['status'], 'rebuild_already_running')
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertIn('rebuild_already_running', out)

    def test_completed_run_does_not_block_dispatch(self):
        router = GithubRouter(runs={'workflow_runs': [
            {'id': 9, 'status': 'completed', 'conclusion': 'failure'},
        ]})
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        self.assertEqual(self.result(out)['action'], 'dispatched')

    def test_queued_run_counts_as_active(self):
        for status in ('queued', 'in_progress', 'waiting', 'pending', 'requested'):
            self.assertTrue(wd.run_is_active({'status': status}))
        self.assertFalse(wd.run_is_active({'status': 'completed'}))
        self.assertFalse(wd.run_is_active({'status': 'Completed'}))

    def test_active_check_failure_still_dispatches(self):
        router = GithubRouter(get_exc=urllib.error.URLError('runs endpoint down'))
        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), router=router)
        self.assertEqual(code, 2, out)
        self.assert_dispatched(router)
        self.assertEqual(self.result(out)['action'], 'dispatched')
        self.assertIn('active-run check failed', out)

    def test_gh_fallback_when_no_token(self):
        calls = []

        def gh(cmd, **kwargs):
            calls.append(cmd)
            self.assertEqual(kwargs.get('timeout'), wd.TIMEOUT)
            if cmd == wd.gh_dispatch_cmd(REPO):
                return subprocess.CompletedProcess(cmd, 0, '', '')
            if cmd == wd.gh_runs_cmd(REPO):
                return subprocess.CompletedProcess(cmd, 0, json.dumps({'workflow_runs': []}), '')
            raise AssertionError(cmd)

        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), token='', gh=gh)
        self.assertEqual(code, 2, out)
        self.assertEqual(calls[0], wd.gh_runs_cmd(REPO))
        self.assertEqual(calls[1], wd.gh_dispatch_cmd(REPO))
        self.assertEqual(
            calls[1],
            ['gh', 'api', '-X', 'POST',
             f'repos/{REPO}/actions/workflows/update-site.yml/dispatches',
             '-f', 'ref=main'],
        )
        alert = self.alerts()[0]
        self.assertEqual(alert['kind'], 'stale')
        self.assertTrue(alert['dispatch']['ok'])
        self.assertEqual(alert['dispatch']['status'], 0)
        self.assertEqual(self.result(out)['action'], 'dispatched')

    def test_gh_dispatch_failure_records_trigger_failed(self):
        def gh(cmd, **kwargs):
            if cmd == wd.gh_dispatch_cmd(REPO):
                return subprocess.CompletedProcess(cmd, 1, '', 'bad credentials')
            return subprocess.CompletedProcess(cmd, 0, json.dumps({'workflow_runs': []}), '')

        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), token='', gh=gh)
        self.assertEqual(code, 3, out)
        alert = self.alerts()[0]
        self.assertEqual(alert['kind'], 'trigger_failed')
        self.assertFalse(alert['dispatch']['ok'])
        self.assertIn('gh', alert['dispatch']['detail'])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))

    def test_github_token_env_is_used_when_gh_token_is_absent(self):
        router = GithubRouter()
        code, out = self.invoke(
            [],
            html=page(fresh_data(GEN_OLD)),
            router=router,
            token='',
            extra_env={'GH_TOKEN': '', 'GITHUB_TOKEN': 'from-github-token'},
        )
        self.assertEqual(code, 2, out)
        posts = [req for req in router.calls if req.get_method() == 'POST']
        self.assertEqual(posts[0].get_header('Authorization'), 'Bearer from-github-token')

    def test_gh_missing_is_trigger_failed(self):
        def gh(cmd, **kwargs):
            raise FileNotFoundError('gh')

        code, out = self.invoke([], html=page(fresh_data(GEN_OLD)), token='', gh=gh)
        self.assertEqual(code, 3, out)
        alert = self.alerts()[0]
        self.assertEqual(alert['kind'], 'trigger_failed')
        self.assertFalse(alert['dispatch']['ok'])
        self.assertTrue(alert['dispatch']['attempted'])
        self.assertIn('gh', alert['dispatch']['detail'])

    def test_fetch_retries_then_succeeds(self):
        html = page(fresh_data(GEN_FRESH))
        calls = []

        def urlopen(req, timeout=None):
            calls.append(req)
            self.assertEqual(timeout, wd.TIMEOUT)
            self.assertEqual(req.get_header('User-agent'), wd.USER_AGENT)
            self.assertEqual(req.get_header('Cache-control'), 'no-cache')
            self.assertIn('watchdog=', req.full_url)
            self.assertTrue(req.full_url.startswith('https://thecrowdtape.com/?watchdog='))
            if len(calls) < 3:
                raise urllib.error.URLError('blip')
            return FakeResp(200, html)

        with patch('urllib.request.urlopen', side_effect=urlopen):
            with patch('homepage_watchdog.time.sleep') as sleep:
                got = wd.fetch_homepage('https://thecrowdtape.com/')
        self.assertEqual(got, html)
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleep.call_count, 2)

    def test_fetch_does_not_retry_404(self):
        calls = []

        def urlopen(req, timeout=None):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url, 404, 'missing', None, io.BytesIO(b'no'))

        with patch('urllib.request.urlopen', side_effect=urlopen):
            with patch('homepage_watchdog.time.sleep') as sleep:
                with self.assertRaises(wd.FetchError):
                    wd.fetch_homepage('https://thecrowdtape.com/')
        self.assertEqual(len(calls), 1)
        self.assertEqual(sleep.call_count, 0)

    def test_fetch_retries_http_500(self):
        calls = []

        def urlopen(req, timeout=None):
            calls.append(req)
            if len(calls) == 1:
                raise urllib.error.HTTPError(req.full_url, 502, 'bad gateway', None, io.BytesIO(b'x'))
            return FakeResp(200, '<html></html>')

        with patch('urllib.request.urlopen', side_effect=urlopen):
            with patch('homepage_watchdog.time.sleep') as sleep:
                got = wd.fetch_homepage('https://thecrowdtape.com/')
        self.assertEqual(got, '<html></html>')
        self.assertEqual(len(calls), 2)
        self.assertEqual(sleep.call_count, 1)

    def test_live_fetch_failure_is_unhealthy_and_dispatches(self):
        def urlopen(req, timeout=None):
            if 'api.github.com' not in getattr(req, 'full_url', ''):
                raise urllib.error.URLError('homepage down')
            if req.get_method() == 'GET':
                return FakeResp(200, b'{"workflow_runs":[]}')
            return FakeResp(204, b'')

        buf = StringIO()
        env = {'GH_TOKEN': 'test-token', 'GITHUB_TOKEN': ''}
        with patch.dict(os.environ, env, clear=False):
            with patch('urllib.request.urlopen', side_effect=urlopen):
                with patch('homepage_watchdog.time.sleep'):
                    with patch('subprocess.run', side_effect=AssertionError('unexpected gh')):
                        with redirect_stdout(buf):
                            code = wd.main([
                                '--state-dir', self.state,
                                '--now', NOW,
                                '--url', 'https://thecrowdtape.com/',
                            ])
        out = buf.getvalue()
        self.assertEqual(code, 2, out)
        result = self.result(out)
        self.assertEqual(result['status'], 'unhealthy')
        self.assertIn('fetch_failed', result['reasons'])
        self.assertEqual(result['action'], 'dispatched')
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertEqual(self.alerts()[0]['kind'], 'unhealthy')

    def test_cache_bust_replaces_previous_watchdog_query(self):
        busted = wd.cache_bust('https://thecrowdtape.com/path?x=1&watchdog=old#top', epoch=123)
        self.assertEqual(busted, 'https://thecrowdtape.com/path?x=1&watchdog=123#top')

    def test_bad_html_file_does_not_dispatch(self):
        missing = os.path.join(self.tmp.name, 'missing.html')
        router = GithubRouter()
        code, out = self.invoke(['--html-file', missing], router=router)
        self.assertEqual(code, 1, out)
        self.assertEqual(router.calls, [])
        self.assertTrue(any(line.startswith('ALERT:') for line in out.splitlines()))
        self.assertEqual(self.result(out)['action'], 'internal_error')
        self.assertTrue(os.path.isfile(os.path.join(self.state, 'watchdog-alerts.jsonl')))

    def test_repo_homepage_parses_and_is_not_empty(self):
        index = os.path.join(ROOT, 'index.html')
        with open(index, encoding='utf-8') as handle:
            html = handle.read()
        data, err = wd.parse_dash(html)
        self.assertIsNone(err)
        self.assertIsInstance(data, dict)
        sections = wd.section_report(data)
        self.assertFalse(wd.all_sections_empty(sections))
        generated = data['meta']['generated_hkt']
        code, out = self.invoke(['--now', generated, '--dry-run'], html_path=index)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.result(out)['status'], 'fresh')
        self.assert_no_alert(out)
        self.assert_sections_printed(out)
        code, out = self.invoke(
            ['--dry-run', '--simulate-generated-hkt', '2020-01-01 00:00'],
            html_path=index,
        )
        self.assertEqual(code, 2, out)
        self.assertEqual(self.result(out)['status'], 'stale')
        self.assertEqual(self.result(out)['action'], 'dry_run')
        with open(os.path.join(self.state, 'dry-run-dispatch.json'), encoding='utf-8') as handle:
            record = json.loads(handle.read())
        self.assertEqual(record['body'], {'ref': 'main'})
        self.assertTrue(self.alerts()[0]['dry_run'])

    def test_default_state_dir(self):
        with patch.dict(os.environ, {'WATCHDOG_STATE_DIR': '/tmp/wd-custom'}):
            self.assertEqual(wd.default_state_dir(), '/tmp/wd-custom')
        with patch.dict(os.environ, {'WATCHDOG_STATE_DIR': ''}):
            self.assertEqual(
                wd.default_state_dir(),
                os.path.join(os.path.expanduser('~'), '.crowdtape-watchdog'),
            )

    def test_module_imports_are_stdlib_only(self):
        with open(wd.__file__, encoding='utf-8') as handle:
            source = handle.read()
        tree = ast.parse(source)
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split('.')[0])
        allowed = {
            '__future__', 'argparse', 'json', 'os', 're', 'subprocess', 'sys',
            'time', 'traceback', 'urllib', 'datetime',
        }
        self.assertLessEqual(modules, allowed)


if __name__ == '__main__':
    unittest.main()
