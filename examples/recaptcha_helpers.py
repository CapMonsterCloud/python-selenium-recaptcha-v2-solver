"""Browser-independent helpers for the Selenium reCAPTCHA v2 example (unit-tested)."""
from __future__ import annotations

import os
from urllib.parse import parse_qs, urlparse

DEMO_URL = "https://lessons.zennolab.com/captchas/recaptcha/v2_simple.php?level=high"

# Selenium passes arguments as arguments[0..n]; returns a dict to Python.
INJECT_TOKEN_JS = """
const token = arguments[0];
const areas = document.querySelectorAll('textarea[name="g-recaptcha-response"]');
areas.forEach((el) => { el.style.display = 'block'; el.value = token; });
const widget = document.querySelector('.g-recaptcha[data-callback]');
const fn = widget ? window[widget.getAttribute('data-callback')] : null;
if (typeof fn === 'function') fn(token);
return { textareas: areas.length, callbackFired: typeof fn === 'function' };
"""


def sitekey_from_iframe_src(src: str | None) -> str | None:
    """reCAPTCHA anchor iframes carry the sitekey in the `k` query parameter."""
    if not src or "/recaptcha/" not in src:
        return None
    return (parse_qs(urlparse(src).query).get("k") or [None])[0]


def pick_sitekey(data_sitekey: str | None, iframe_srcs: list[str | None]) -> str | None:
    if data_sitekey and data_sitekey.strip():
        return data_sitekey.strip()
    return next((k for k in map(sitekey_from_iframe_src, iframe_srcs) if k), None)


def require_api_key(env: dict | None = None) -> str:
    key = ((os.environ if env is None else env).get("CAPMONSTER_API_KEY") or "").strip()
    if not key:
        raise SystemExit("CAPMONSTER_API_KEY is not set. Export it first, e.g. export CAPMONSTER_API_KEY=your_key")
    return key


def token_preview(token: str, size: int = 32) -> str:
    return token if len(token) <= size else f"{token[:size]}... ({len(token)} chars)"
