"""Solve reCAPTCHA v2 in Selenium (Python) with the CapMonster Cloud SDK.

Usage:
    export CAPMONSTER_API_KEY=your_key
    python examples/solve_recaptcha_v2.py
    python examples/solve_recaptcha_v2.py --url https://your-site/form --submit "button[type=submit]"
"""
from __future__ import annotations

import argparse
import asyncio
import time

from capmonstercloudclient import CapMonsterClient, ClientOptions
from capmonstercloudclient.requests import RecaptchaV2Request
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from recaptcha_helpers import DEMO_URL, INJECT_TOKEN_JS, pick_sitekey, require_api_key, token_preview


def solve(api_key: str, url: str, sitekey: str, user_agent: str) -> str:
    client = CapMonsterClient(options=ClientOptions(api_key=api_key))
    request = RecaptchaV2Request(websiteUrl=url, websiteKey=sitekey, userAgent=user_agent)
    # Selenium is synchronous, the SDK is async: asyncio.run bridges the two.
    return asyncio.run(client.solve_captcha(request))["gRecaptchaResponse"]


def run(url: str, submit: str | None, headless: bool) -> str:
    api_key = require_api_key()
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(url)
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "iframe[src*='/recaptcha/']")))
        widget = driver.find_elements(By.CSS_SELECTOR, "[data-sitekey]")
        frames = driver.find_elements(By.CSS_SELECTOR, "iframe[src*='/recaptcha/']")
        sitekey = pick_sitekey(widget[0].get_attribute("data-sitekey") if widget else None,
                               [f.get_attribute("src") for f in frames])
        if not sitekey:
            raise SystemExit("reCAPTCHA sitekey not found on the page.")
        print(f"sitekey: {sitekey}")

        started = time.monotonic()
        token = solve(api_key, driver.current_url, sitekey, driver.execute_script("return navigator.userAgent"))
        print(f"solved in {time.monotonic() - started:.1f}s: {token_preview(token)}")

        result = driver.execute_script(INJECT_TOKEN_JS, token)
        print(f"injected into {result['textareas']} textarea(s), callback fired: {result['callbackFired']}")
        if submit:
            WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.CSS_SELECTOR, submit))).click()
            print(f"submitted, now at {driver.current_url}")
        return token
    finally:
        driver.quit()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", default=DEMO_URL)
    p.add_argument("--submit", default=None, help="CSS selector of the submit button")
    p.add_argument("--headed", action="store_true")
    a = p.parse_args()
    run(a.url, a.submit, headless=not a.headed)


if __name__ == "__main__":
    main()
