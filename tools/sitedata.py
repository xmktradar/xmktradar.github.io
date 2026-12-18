"""Shared helpers for the site update pipeline: read/write the data block in index.html,
call the analysis LLM API (xAI Grok, or OpenRouter free models), and HKT time helpers."""
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

HK = timezone(timedelta(hours=8))
ET = timezone(timedelta(hours=-4))
BLOCK = re.compile(r'(<script type="application/json" id="dash-data">)(.*?)(</script>)', re.S)
WORK = os.environ.get('WORK_DIR', 'work')


def load(html='index.html'):
    s = open(html, encoding='utf-8').read()
    return json.loads(BLOCK.search(s).group(2).replace('<\\/', '</'))


def save(d, html='index.html'):
    s = open(html, encoding='utf-8').read()
    blob = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    s = BLOCK.sub(lambda m: m.group(1) + blob + m.group(3), s, count=1)
    open(html, 'w', encoding='utf-8').write(s)


def work(name):
    os.makedirs(WORK, exist_ok=True)
    return os.path.join(WORK, name)


def read_json(path, default=None):
    try:
        return json.load(open(path, encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, obj, indent=None):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        if indent:
            f.write('\n')


def now_hk():
    return datetime.now(HK)


def parse_iso(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def notice(msg, level='notice'):
    """Print a GitHub Actions annotation so the run page shows what happened."""
    print(f'::{level}::{msg}' if os.environ.get('GITHUB_ACTIONS') else f'[{level}] {msg}', flush=True)


# ---------- analysis LLM (xAI Grok / OpenRouter free) ----------
# Provider selection (2026-12-15, Tim: no more xAI credits):
#   ANALYSIS_PROVIDER=openrouter  -> OpenRouter, key from OPENROUTER_API_KEY,
#                                    model from OPENROUTER_MODEL (default a :free model)
#   ANALYSIS_PROVIDER=xai         -> xAI, key from XAI_API_KEY, model from XAI_MODEL
#   unset                         -> openrouter if OPENROUTER_API_KEY is set, else xai
# Rollback to xAI: set ANALYSIS_PROVIDER=xai (and keep XAI_API_KEY secret). No code change.
XAI = 'https://api.x.ai/v1'
OPENROUTER = 'https://openrouter.ai/api/v1'
# Named :free model (repeatable for validation) rather than the openrouter/free router,
# which silently swaps models. Override with OPENROUTER_MODEL when the free list rotates;
# check https://openrouter.ai/api/v1/models for current :free ids.
OPENROUTER_DEFAULT_MODEL = 'z-ai/glm-5.3:free'
_model = None
# Model ids actually returned on chat completions (order kept, no duplicates).
# openrouter/free may route to a different id than the one we requested.
_response_models = []


def _note_response_model(r):
    """Record a routed model id. Prints only that id, never headers or keys."""
    if not isinstance(r, dict):
        return
    mid = r.get('model')
    if not isinstance(mid, str):
        return
    mid = mid.strip()
    if not mid:
        return
    if mid not in _response_models:
        _response_models.append(mid)
    print(f'LLM 回覆 model: {mid}', flush=True)


def _reasoning_json_object(value):
    """JSON object from a reasoning field, or None.

    A non-blank string, or a list of string parts joined together, qualifies
    only when it parses as a JSON object after the same ```json fence strip
    used for message content. Anything else is ignored.
    """
    if isinstance(value, list):
        parts = [p for p in value if isinstance(p, str)]
        value = ''.join(parts) if parts else None
    if not isinstance(value, str) or not value.strip():
        return None
    txt = re.sub(r'^```(?:json)?\s*|\s*```$', '', value.strip())
    try:
        obj = json.loads(txt)
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def provider():
    p = (os.environ.get('ANALYSIS_PROVIDER') or '').strip().lower()
    if p in ('openrouter', 'xai'):
        return p
    return 'openrouter' if os.environ.get('OPENROUTER_API_KEY') else 'xai'


def api_key():
    return os.environ.get('OPENROUTER_API_KEY' if provider() == 'openrouter' else 'XAI_API_KEY')


def _llm(path, body=None, timeout=300):
    key = api_key()
    if not key:
        raise RuntimeError(('OPENROUTER_API_KEY' if provider() == 'openrouter' else 'XAI_API_KEY') + ' 未設定')
    base = OPENROUTER if provider() == 'openrouter' else XAI
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method='POST' if body is not None else 'GET',
                                 headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _xai(path, body=None, timeout=300):
    return _llm(path, body, timeout)


def model():
    """Provider model: OPENROUTER_MODEL / XAI_MODEL if set; OpenRouter defaults to a :free
    model, xAI to the best text model the key can use (a fast Grok 4 first)."""
    global _model
    if _model:
        return _model
    if provider() == 'openrouter':
        _model = os.environ.get('OPENROUTER_MODEL') or OPENROUTER_DEFAULT_MODEL
        return _model
    if os.environ.get('XAI_MODEL'):
        _model = os.environ['XAI_MODEL']
        return _model
    ids = [m['id'] for m in _llm('/models').get('data', [])]
    text = [i for i in ids if i.startswith('grok') and not re.search(r'image|vision|imagine|video|voice|code', i)]
    if not text:
        raise RuntimeError('xAI 帳戶冇可用嘅 Grok 文字模型：' + ', '.join(ids))

    def rank(i):
        v = re.search(r'grok-(\d+(?:\.\d+)?)', i)
        return (float(v.group(1)) if v else 0, 'fast' in i, 'non-reasoning' in i, -len(i))
    _model = sorted(text, key=rank, reverse=True)[0]
    return _model


def grok_json(system, user, tries=3, max_tokens=16000):
    """Ask the analysis LLM for a JSON object. Retries on bad JSON, blank content, or transient HTTP errors.

    Name kept for callers; provider is provider() above (OpenRouter free or xAI).
    Note OpenRouter free tier is capped per day (50 requests/day without purchased
    credits); batch 40 at ~25 requests/day fits, but a 429 here means the daily
    free cap is hit and remaining posts stay pending for the next run.
    """
    last = None
    for i in range(tries):
        try:
            r = _llm('/chat/completions', {
                'model': model(), 'temperature': 0.2, 'max_tokens': max_tokens,
                'response_format': {'type': 'json_object'},
                'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
            _note_response_model(r)
            # :free models sometimes omit content or send null / a non-string.
            # Only then: use reasoning / reasoning_content if it is a JSON object.
            msg = r['choices'][0]['message']
            raw = msg.get('content') if isinstance(msg, dict) else None
            if not isinstance(raw, str) or not raw.strip():
                if isinstance(msg, dict):
                    for key in ('reasoning', 'reasoning_content'):
                        obj = _reasoning_json_object(msg.get(key))
                        if obj is not None:
                            return obj
                last = '回覆內容空白'
                continue
            txt = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw.strip())
            return json.loads(txt)
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            last = f'HTTP {e.code} {body}'
            if e.code in (401, 403):
                raise RuntimeError('LLM 拒絕：' + last)
            if e.code == 402 or 'credit' in body.lower() or 'quota' in body.lower():
                raise RuntimeError('LLM 用量不足：' + last)
            if e.code == 429 and provider() == 'openrouter':
                # Free-tier daily cap: retrying only burns the remaining quota.
                raise RuntimeError('LLM 用量不足：' + last)
            time.sleep(5 * (i + 1))
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            last = f'回覆唔係合法 JSON：{e}'
        except (urllib.error.URLError, TimeoutError) as e:
            last = str(e)
            time.sleep(5 * (i + 1))
    raise RuntimeError(last or 'LLM 失敗')
