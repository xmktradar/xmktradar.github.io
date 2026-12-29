"""Regression test: 2026-12-29 fetch_failed=353/499 must trip the guard."""
import importlib.util, sys, types
# stub sitedata so importing fetch_posts needs no site data
stub = types.ModuleType('sitedata')
for n in ('load','notice','parse_iso','read_json','work','write_json'):
    setattr(stub, n, lambda *a, **k: None)
sys.modules['sitedata'] = stub
spec = importlib.util.spec_from_file_location('fetch_posts', __file__.replace('fetch_guard_test.py','fetch_posts.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
assert m.fetch_guard_failed(353, 499), '353/499 must be caught'
assert m.fetch_guard_failed(51, 499)
assert m.fetch_guard_failed(50, 400)   # 12.5% > 10%
assert m.fetch_guard_failed(50, 499)  # 10.02% > 10%
assert not m.fetch_guard_failed(49, 499)
assert not m.fetch_guard_failed(2, 499)
print('fetch guard test ok: 353/499 caught, normal 2/499 passes')
