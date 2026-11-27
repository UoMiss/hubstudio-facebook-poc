from pathlib import Path
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator
from local_env import local_environment


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HubstudioConfig(StrictModel):
    api_base_url: str
    environment_id: str
    api_timeout_seconds: float = Field(default=60, gt=0, le=300)

    @field_validator("api_base_url")
    @classmethod
    def local_url(cls, value):
        u = urlsplit(value)
        if (u.scheme != "http" or u.hostname not in {"127.0.0.1", "localhost", "::1"}
                or not u.port or u.username or u.password or u.query or u.fragment
                or u.path not in {"", "/"}):
            raise ValueError("必须提供实际本机 Local API HTTP 地址及端口")
        return value.rstrip("/")

    @field_validator("environment_id", mode="before")
    @classmethod
    def environment(cls, value):
        value = str(value).strip() if value is not None else ""
        if not value or not value.isdecimal():
            raise ValueError("必须提供指定环境的数字 containerCode，不能使用占位符")
        return value


class BrowserConfig(StrictModel):
    headless: bool = False
    navigation_timeout_ms: int = Field(default=30000, gt=0)
    cdp_timeout_ms: int = Field(default=15000, gt=0)
    close_after_run: bool = False
    cdp_hide: bool = False


class FacebookConfig(StrictModel):
    home_url: str = "https://www.facebook.com/"
    manual_login_allowed: bool = True

    @field_validator("home_url")
    @classmethod
    def facebook_url(cls, value):
        u = urlsplit(value)
        if u.scheme != "https" or u.hostname not in {"facebook.com", "www.facebook.com"} or u.username or u.password:
            raise ValueError("home_url 必须为真实 Facebook HTTPS 地址")
        return value


class FoxyCrownConfig(StrictModel):
    manual_timeout_seconds: int = Field(default=900, gt=0, le=7200)


class AccountFlowConfig(StrictModel):
    expected_meta_id: str | None = None
    expected_facebook_name: str | None = None

    @field_validator("expected_meta_id")
    @classmethod
    def numeric_meta(cls, value):
        if value is not None and (not value.isdecimal() or len(value)>30):
            raise ValueError("目标 Meta ID 必须为数字")
        return value

    @field_validator("expected_facebook_name")
    @classmethod
    def facebook_name(cls, value):
        if value is not None and (not value.strip() or len(value)>100):
            raise ValueError("必须提供准确的 Facebook 显示名称")
        return value.strip() if value is not None else None


class OutputConfig(StrictModel):
    directory: Path = Path("output")
    save_screenshots: bool = True
    save_json: bool = True


class Config(StrictModel):
    hubstudio: HubstudioConfig
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    facebook: FacebookConfig = Field(default_factory=FacebookConfig)
    foxycrown: FoxyCrownConfig = Field(default_factory=FoxyCrownConfig)
    account_workflow: AccountFlowConfig = Field(default_factory=AccountFlowConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)


def load_config(path: str) -> Config:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("配置必须为 YAML 对象")
    hub = raw.setdefault("hubstudio", {})
    values = local_environment()
    for env, key in [("HUBSTUDIO_API_BASE_URL", "api_base_url"), ("HUBSTUDIO_ENVIRONMENT_ID", "environment_id")]:
        if env in values:
            hub[key] = values[env]
    return Config.model_validate(raw)
