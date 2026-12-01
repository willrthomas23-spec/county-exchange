"""Open the live site in a real (headless) browser so Streamlit Community Cloud sees a visitor and does not put the app to sleep.

If the app is already asleep, it clicks Streamlit's "get this app back up" button and waits for the page to load.
Exits with an error (so GitHub emails the repo owner) if the app does not load within three minutes.

Run by .github/workflows/keep-awake.yml every 6 hours. To run it by hand:  python scripts/keep_awake.py
"""
import re
import sys
import time

from playwright.sync_api import sync_playwright

URL = "https://willrthomas23-spec-county-exchange-app-hqvttt.streamlit.app/"
HEADING = "Where should a finance graduate live?"


def app_ready(page):
    """True once the app's heading is on screen (the app sits in an iframe, so look in every frame)."""
    for frame in page.frames:
        try:
            if frame.get_by_role("heading", name=HEADING).count():
                return True
        except Exception:
            pass
    return False


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
    start, woke = time.time(), False
    while time.time() - start < 180:
        wake = page.get_by_role("button", name=re.compile("get this app back up", re.I))
        if wake.count() and wake.first.is_visible():
            wake.first.click()
            woke = True
            print("The app was asleep; clicked the wake-up button.")
        if app_ready(page):
            page.wait_for_timeout(15_000)          # stay on the page a moment so the visit registers as a session
            print(f"App is up after {time.time() - start:.0f}s (it had been asleep: {woke}).")
            browser.close()
            sys.exit(0)
        time.sleep(3)
    print("The app did not load within three minutes.")
    browser.close()
    sys.exit(1)
