from hubstudio.client import POCError


async def connect(playwright, endpoint, config):
    try:
        browser = await playwright.chromium.connect_over_cdp(endpoint, timeout=config.cdp_timeout_ms)
    except Exception:
        raise POCError("CDP_CONNECTION_FAILED", "无法连接启动响应对应的 CDP；检查浏览器内核及调试端口") from None
    if len(browser.contexts) != 1:
        raise POCError("CDP_CONTEXT_INVALID", "预期一个现有持久化 Context，无法安全选择环境")
    context = browser.contexts[0]
    # 使用该环境内的新标签页，不覆盖用户已有标签页。
    page = await context.new_page()
    page.set_default_timeout(config.navigation_timeout_ms)
    page.set_default_navigation_timeout(config.navigation_timeout_ms)
    return browser, page


async def open_facebook(page, url):
    try:
        response = await page.goto(url, wait_until="domcontentloaded")
        if response and response.status >= 400:
            raise POCError("FACEBOOK_HTTP_ERROR", f"Facebook HTTP {response.status}")
        await page.locator("body").wait_for(state="visible")
    except POCError:
        raise
    except Exception:
        raise POCError("FACEBOOK_LOAD_FAILED", "Facebook 页面加载失败或超时，请检查环境网络及代理") from None
