"""Maintenance UI vocabulary, inherited or verified on real DOM.

Unknown layouts still stop; adding a label alone is not browser acceptance.
"""
import re

# Verified on the same environment after Help language switched to zh_HK.
FACEBOOK_ACCOUNT_BUTTON = re.compile(r'^(Your profile|Account|账户，你的主页|帳戶，你的個人檔案|你的个人主页|你的個人檔案|账户|帳號|帳戶)$', re.I)
FACEBOOK_HOME_LINK = re.compile(r'^(Home|首页|首頁|主頁|Friends|好友|朋友)$', re.I)
