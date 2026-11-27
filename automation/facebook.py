"""Conservative visible-page classification. No cookies or credentials inspected."""
import re
from enum import StrEnum
from time import monotonic
from urllib.parse import urlsplit
from safety import safe_url
from automation.ui_labels import FACEBOOK_ACCOUNT_BUTTON, FACEBOOK_HOME_LINK


class LoginState(StrEnum):
    LOGGED_IN = 'LOGGED_IN'
    LOGIN_REQUIRED = 'LOGIN_REQUIRED'
    CHECKPOINT_REQUIRED = 'CHECKPOINT_REQUIRED'
    UNKNOWN = 'UNKNOWN'
    PAGE_ERROR = 'PAGE_ERROR'


def classify(url, *, login_form=False, account_menu=False, navigation=False,
             checkpoint=False, page_error=False):
    u = urlsplit(url)
    if page_error:
        return LoginState.PAGE_ERROR, ['可见页面错误或浏览器错误页']
    if not (u.hostname == 'facebook.com' or (u.hostname or '').endswith('.facebook.com')):
        return LoginState.UNKNOWN, ['当前页面不是 Facebook 域名']
    if checkpoint or re.search(r'/(checkpoint|two_step_verification|challenge|recover)(/|\?|$)', u.path):
        return LoginState.CHECKPOINT_REQUIRED, ['观察到安全检查路径或可见安全验证提示']
    if login_form:
        return LoginState.LOGIN_REQUIRED, ['可见用户名输入框和密码输入框']
    if account_menu and navigation:
        return LoginState.LOGGED_IN, ['可见账户菜单与已登录导航入口']
    return LoginState.UNKNOWN, ['可观察证据不足，不将 URL 或 Cookies 视为登录成功']


async def visible(locator):
    for item in await locator.all():
        if await item.is_visible():
            return True
    return False


TWO_FACTOR_TEXT = re.compile(
    r'前往你的身份验证应用|Go to your authentication app|Authentication app|'
    r'身份验证应用|驗證器|验证器|Enter (the )?(security|authentication) code|'
    r'输入验证码|輸入驗證碼', re.I)


def is_two_factor_path(page):
    try:
        u = urlsplit(page.url)
        return bool(u.hostname == 'facebook.com' or (u.hostname or '').endswith('.facebook.com')) and bool(
            re.search(r'/(two_step_verification|two_factor)(/|$)', u.path, re.I))
    except Exception:
        return False


async def is_two_factor_page(page):
    """Recognize the 2FA code page, including the generic text-input variant."""
    try:
        u = urlsplit(page.url)
        if not (u.hostname == 'facebook.com' or (u.hostname or '').endswith('.facebook.com')):
            return False
        if not re.search(r'/(two_step_verification|two_factor|checkpoint)(/|$)', u.path, re.I):
            return False
        if not await visible(page.get_by_text(TWO_FACTOR_TEXT)):
            return False
        return await visible(page.locator(
            'input[type="text"], input[autocomplete="one-time-code"], input[name="approvals_code"]'))
    except Exception:
        return False


async def detect(page):
    started = monotonic()
    # 等待真正的状态元素出现；未知状态在超时后保守返回 UNKNOWN。
    try:
        await page.wait_for_function('''patterns => {
          const visible = e => !!(e && e.getClientRects().length);
          const account = [...document.querySelectorAll('[role="button"][aria-label]')].some(e => visible(e) && new RegExp(patterns.account, 'i').test(e.getAttribute('aria-label')));
          return [...document.querySelectorAll('input[type="password"], [role="alert"]')].some(visible)
            || (account && [...document.querySelectorAll('[role="navigation"]')].some(visible))
            || /checkpoint|challenge|two_step_verification/.test(location.pathname);
        }''', arg={'account': FACEBOOK_ACCOUNT_BUTTON.pattern}, timeout=8000)
    except Exception:
        pass
    try:
        login_form = await visible(page.locator('input[name="email"], input[autocomplete="username"]')) and await visible(page.locator('input[type="password"]'))
        account = await visible(page.get_by_role('button', name=FACEBOOK_ACCOUNT_BUTTON))
        nav = await visible(page.get_by_role('navigation')) and await visible(page.get_by_role('link', name=FACEBOOK_HOME_LINK))
        checkpoint = await visible(page.get_by_text(re.compile(r'^(Confirm your identity|Help us confirm it.s you|Enter (the )?(security|authentication) code|确认你的身份|確認你的身分|输入验证码|輸入驗證碼)$', re.I)))
        error = page.url.startswith('chrome-error:') or await visible(page.get_by_text(re.compile(r'^(This site can.t be reached|This page isn.t available right now|Sorry, something went wrong|无法访问此网站|暂时无法显示此页面|目前無法顯示此頁面)$', re.I)))
        state, evidence = classify(page.url, login_form=login_form, account_menu=account,
            navigation=nav, checkpoint=checkpoint, page_error=error)
        return {'state': state.value, 'url': safe_url(page.url), 'evidence': evidence,
                'duration_ms': round((monotonic() - started)*1000), 'error': None}
    except Exception:
        return {'state': 'PAGE_ERROR', 'url': safe_url(page.url), 'evidence': [],
                'duration_ms': round((monotonic()-started)*1000), 'error': '页面观察失败，页面可能已关闭'}
