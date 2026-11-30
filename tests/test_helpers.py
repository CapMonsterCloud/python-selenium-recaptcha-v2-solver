import pytest

from recaptcha_helpers import INJECT_TOKEN_JS, pick_sitekey, require_api_key, sitekey_from_iframe_src, token_preview

ANCHOR = "https://www.google.com/recaptcha/api2/anchor?ar=1&k=6Lcg7CMUAAAAANphynKgn9YAgA4tQ2KI_iqRyTwd&hl=en"


def test_sitekey_from_iframe():
    assert sitekey_from_iframe_src(ANCHOR) == "6Lcg7CMUAAAAANphynKgn9YAgA4tQ2KI_iqRyTwd"
    assert sitekey_from_iframe_src("https://example.com/?k=1") is None
    assert sitekey_from_iframe_src(None) is None


def test_pick_sitekey_prefers_attribute():
    assert pick_sitekey(" attr ", [ANCHOR]) == "attr"
    assert pick_sitekey(None, [None, ANCHOR]).startswith("6Lcg7")
    assert pick_sitekey("", []) is None


def test_api_key_and_preview():
    with pytest.raises(SystemExit, match="CAPMONSTER_API_KEY"):
        require_api_key({})
    assert require_api_key({"CAPMONSTER_API_KEY": "k "}) == "k"
    assert token_preview("x" * 99).endswith("(99 chars)")


def test_injection_in_headless_chrome():
    webdriver = pytest.importorskip("selenium.webdriver")
    from selenium.common.exceptions import WebDriverException

    opts = webdriver.ChromeOptions()
    opts.add_argument("--headless=new")
    try:
        driver = webdriver.Chrome(options=opts)
    except WebDriverException as exc:
        pytest.skip(f"Chrome not available: {exc.msg}")
    try:
        driver.get("data:text/html,<div class='g-recaptcha' data-callback='ok'></div>"
                   "<textarea name='g-recaptcha-response' style='display:none'></textarea>"
                   "<script>window.got=null;function ok(t){window.got=t}</script>")
        assert driver.execute_script(INJECT_TOKEN_JS, "T1") == {"textareas": 1, "callbackFired": True}
        assert driver.execute_script("return window.got") == "T1"
    finally:
        driver.quit()
