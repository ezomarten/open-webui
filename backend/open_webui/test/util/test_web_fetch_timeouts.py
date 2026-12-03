import asyncio
import inspect
import json
from types import SimpleNamespace
from unittest.mock import patch

from open_webui.retrieval.utils import get_web_loader_timeout_seconds
from open_webui.tools.builtin import fetch_url


def _config_with_timeout(timeout_value):
    # fork:chat-timeout-msg — the helper reads the persistent config dict key since v0.13.5
    return {'web.loader.timeout': timeout_value}


def test_get_web_loader_timeout_seconds_uses_fallback_when_config_missing():
    assert get_web_loader_timeout_seconds(_config_with_timeout('')) == 30.0
    assert get_web_loader_timeout_seconds({}) == 30.0


def test_get_web_loader_timeout_seconds_uses_positive_config_value():
    assert get_web_loader_timeout_seconds(_config_with_timeout('12.5')) == 12.5


def test_fetch_url_returns_timeout_error_when_fetch_exceeds_budget():
    async def slow_get(*args, **kwargs):
        return '0.01'

    async def slow_fetch(*args, **kwargs):
        await asyncio.sleep(0.05)
        return ('never reached', [])

    fake_config = SimpleNamespace(get=slow_get)

    with (
        patch('open_webui.tools.builtin.Config', fake_config),
        patch('open_webui.tools.builtin.get_content_from_url', side_effect=slow_fetch),
    ):
        result = asyncio.run(fetch_url('https://example.com', __request__=SimpleNamespace()))

    payload = json.loads(result)
    assert payload['error'] == 'URL fetch timed out after 0.01 seconds'


def test_get_web_loader_accepts_timeout_param():
    """Regression guard: the fork passes an explicit per-request timeout into
    get_web_loader (via get_loader). If an upstream sync drops the `timeout`
    parameter from get_web_loader's signature, fetch_url fails at runtime with
    'get_web_loader() got an unexpected keyword argument timeout'."""
    from open_webui.retrieval.web.utils import get_web_loader

    assert 'timeout' in inspect.signature(get_web_loader).parameters


def test_get_loader_forwards_timeout_to_get_web_loader():
    """Regression guard for the full integration path: get_loader must forward
    the resolved timeout to get_web_loader without raising TypeError."""
    from open_webui.retrieval import utils as retrieval_utils

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                config=SimpleNamespace(
                    ENABLE_WEB_LOADER_SSL_VERIFICATION=True,
                    WEB_LOADER_CONCURRENT_REQUESTS=2,
                    WEB_SEARCH_TRUST_ENV=False,
                    YOUTUBE_LOADER_LANGUAGE=['en'],
                    YOUTUBE_LOADER_PROXY_URL='',
                )
            )
        )
    )

    config = {
        'web_loader_ssl_verification': True,
        'web_loader_concurrent_requests': 2,
        'web_search_trust_env': False,
        'youtube_language': ['en'],
        'youtube_proxy_url': '',
    }

    captured = {}

    def fake_get_web_loader(urls, config=None, **kwargs):
        captured.update(kwargs)
        return object()

    with patch('open_webui.retrieval.utils.get_web_loader', fake_get_web_loader):
        retrieval_utils.get_loader(request, 'https://example.com', config=config, timeout=15.0)

    assert captured.get('timeout') == 15.0
