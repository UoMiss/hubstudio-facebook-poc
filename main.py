"""命令行入口。观察已有 Hubstudio 环境中的 Facebook 页面状态。"""
import argparse
import asyncio
import json

from playwright.async_api import async_playwright
from pydantic import ValidationError

from automation.browser import connect, open_facebook
from automation.facebook import detect
from config import load_config
from hubstudio.client import HubstudioClient, POCError, parse_cdp


async def inspect(config):
    client = HubstudioClient(config.hubstudio)
    try:
        environment_id = config.hubstudio.environment_id
        await client.check_environment(environment_id)
        endpoint = parse_cdp(await client.start(environment_id, config.browser.headless))
        async with async_playwright() as playwright:
            _, page = await connect(playwright, endpoint, config.browser)
            try:
                await open_facebook(page, config.facebook.home_url)
                return await detect(page)
            finally:
                await page.close()
    finally:
        await client.close()


def main():
    parser = argparse.ArgumentParser(description="检查 Facebook 页面登录状态")
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        result = asyncio.run(inspect(config))
    except (OSError, ValueError, ValidationError, POCError) as error:
        print(json.dumps({"error": getattr(error, "code", type(error).__name__)}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["state"] == "LOGGED_IN" else 2


if __name__ == "__main__":
    raise SystemExit(main())
