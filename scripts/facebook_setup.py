"""Facebook Session Setup

Run this ONCE to log in and save cookies for the Facebook MCP server.
For Instagram, use: python scripts/instagram_setup.py

Usage:
    uv run python scripts/facebook_setup.py
"""

import json
from pathlib import Path
from playwright.sync_api import sync_playwright

VAULT_PATH = Path(__file__).parent.parent
FB_COOKIES_FILE = VAULT_PATH / ".facebook_cookies.json"


def setup_facebook():
    print("\n=== Facebook Login ===")
    print("A browser will open. Log in to Facebook, then press Enter here.")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://www.facebook.com/login")
        input("\nLog in to Facebook in the browser, then press Enter to save session...")
        cookies = context.cookies()
        FB_COOKIES_FILE.write_text(json.dumps(cookies, indent=2))
        print(f"Facebook session saved to {FB_COOKIES_FILE}")
        browser.close()


if __name__ == "__main__":
    print("Facebook MCP Session Setup")
    print("=" * 40)
    setup_facebook()
    print("\nDone! Facebook MCP is ready.")
    print("For Instagram setup, run: uv run python scripts/instagram_setup.py")
