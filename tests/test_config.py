import pytest
from pydantic import ValidationError
from config import Config, load_config


def test_load(tmp_path):
    p = tmp_path / 'config.yaml'
    p.write_text('hubstudio:\n  api_base_url: http://127.0.0.1:6873\n  environment_id: "123"\n')
    c = load_config(str(p))
    assert c.hubstudio.environment_id == '123'
    assert c.browser.close_after_run is False


@pytest.mark.parametrize('hub', [
    {'api_base_url': 'http://127.0.0.1:6873'},
    {'api_base_url': 'http://127.0.0.1:6873', 'environment_id': ''},
    {'api_base_url': 'http://127.0.0.1:YOUR_PORT', 'environment_id': '123'},
    {'api_base_url': 'http://example.com:6873', 'environment_id': '123'},
])
def test_invalid(hub):
    with pytest.raises((ValidationError, ValueError)):
        Config(hubstudio=hub)


def test_env_override(tmp_path, monkeypatch):
    p = tmp_path / 'c.yaml'
    p.write_text('hubstudio: {}')
    monkeypatch.setenv('HUBSTUDIO_API_BASE_URL', 'http://127.0.0.1:6873')
    monkeypatch.setenv('HUBSTUDIO_ENVIRONMENT_ID', '456')
    assert load_config(str(p)).hubstudio.environment_id == '456'


def test_foxy_timeout_config():
    from config import FoxyCrownConfig
    assert FoxyCrownConfig().manual_timeout_seconds==900
    with pytest.raises(ValidationError):
        FoxyCrownConfig(manual_timeout_seconds=0)


def test_browser_cdp_hide_default():
    from config import BrowserConfig
    assert BrowserConfig().cdp_hide is False
