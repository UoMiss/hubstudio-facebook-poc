import pytest
from automation.facebook import classify


@pytest.mark.parametrize('url,signals,expected', [
    ('https://www.facebook.com/', {}, 'UNKNOWN'),
    ('https://www.facebook.com/', {'account_menu': True}, 'UNKNOWN'),
    ('https://www.facebook.com/', {'account_menu': True, 'navigation': True}, 'LOGGED_IN'),
    ('https://www.facebook.com/login/', {'login_form': True}, 'LOGIN_REQUIRED'),
    ('https://www.facebook.com/checkpoint/', {'login_form': True}, 'CHECKPOINT_REQUIRED'),
    ('https://www.facebook.com/', {'checkpoint': True}, 'CHECKPOINT_REQUIRED'),
    ('chrome-error://chromewebdata/', {'page_error': True}, 'PAGE_ERROR'),
    ('https://facebook.com.evil.test/', {'account_menu': True, 'navigation': True}, 'UNKNOWN'),
])
def test_classify(url, signals, expected):
    state, evidence = classify(url, **signals)
    assert state == expected
    assert evidence


def test_verified_hong_kong_labels_are_supported_without_relaxing_identity():
    from automation.ui_labels import FACEBOOK_ACCOUNT_BUTTON, FACEBOOK_HOME_LINK
    assert FACEBOOK_ACCOUNT_BUTTON.fullmatch('帳戶，你的個人檔案')
    assert FACEBOOK_HOME_LINK.fullmatch('主頁')
    assert not FACEBOOK_ACCOUNT_BUTTON.fullmatch('某人的個人檔案')
    state, _ = classify('https://www.facebook.com/', account_menu=True, navigation=False)
    assert state == 'UNKNOWN'
