"""Hubstudio Local API for checking and starting an existing environment."""
import httpx


class POCError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def parse_cdp(data: dict) -> str:
    port = data.get("debuggingPort")
    if isinstance(port, bool) or not str(port).isdecimal() or not 1 <= int(port) <= 65535:
        raise POCError("CDP_ADDRESS_MISSING", "启动响应缺少有效 debuggingPort")
    return f"http://127.0.0.1:{int(port)}"


class HubstudioClient:
    def __init__(self, config, transport=None):
        self.http = httpx.AsyncClient(base_url=config.api_base_url,
            timeout=config.api_timeout_seconds, trust_env=False, transport=transport)

    async def close(self):
        await self.http.aclose()

    async def request(self, path, body, *, expected_types=(dict,)):
        try:
            response = await self.http.post(path, json=body)
            response.raise_for_status()
        except httpx.TimeoutException:
            raise POCError("API_TIMEOUT", "Hubstudio API 超时；启动操作可能仍在客户端执行，请手动检查，勿重复启动") from None
        except httpx.HTTPError:
            raise POCError("API_UNAVAILABLE", "Hubstudio Local API 连接失败或 HTTP 错误；检查客户端、端口及认证设置") from None
        try:
            payload = response.json()
        except ValueError:
            raise POCError("API_INVALID_RESPONSE", "Local API 未返回 JSON") from None
        if not isinstance(payload, dict) or "code" not in payload:
            raise POCError("API_INVALID_RESPONSE", "Local API 响应结构与官方文档不一致")
        if str(payload["code"]) != "0":
            # 不输出服务端 msg：可能包含代理、账户或认证信息。
            code = payload["code"]
            code = str(code) if str(code).lstrip('-').isdigit() else 'UNKNOWN'
            raise POCError(f"HUBSTUDIO_{code}", "Hubstudio API 返回失败，请检查客户端错误提示")
        data = payload.get("data")
        if not isinstance(data, expected_types):
            raise POCError("API_INVALID_RESPONSE", "Local API data 类型不符合预期")
        if isinstance(data, dict) and "statusCode" in data and str(data["statusCode"]) != "0":
            status = str(data['statusCode'])
            status = status if status.lstrip('-').isdigit() else 'UNKNOWN'
            raise POCError(f"BROWSER_{status}", "Hubstudio 浏览器操作失败，请检查客户端")
        return data

    async def check_api(self):
        await self.request("/api/v1/env/list", {"current": 1, "size": 1})

    async def check_environment(self, environment_id):
        data = await self.request("/api/v1/env/list", {
            "containerCodes": [environment_id], "current": 1, "size": 200})
        rows = data.get("list")
        if not isinstance(rows, list):
            raise POCError("API_INVALID_RESPONSE", "环境查询缺少 list")
        if not any(isinstance(row, dict) and str(row.get("containerCode")) == environment_id for row in rows):
            raise POCError("ENVIRONMENT_NOT_FOUND", "指定环境不存在或当前用户没有权限")

    async def start(self, environment_id, headless=False):
        body = {"containerCode": environment_id, "isHeadless": headless,
                "isWebDriverReadOnlyMode": False}
        return await self.request("/api/v1/browser/start", body)
