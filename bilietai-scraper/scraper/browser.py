
"""
Browser lifecycle management using Playwright.
Isolated so the browser engine could be swapped (e.g., to Selenium) without
touching scraping logic.
"""

import logging
import time
from playwright.sync_api import Browser, BrowserContext, Page

logger = logging.getLogger(__name__)


def create_browser_context(playwright, headless: bool, user_agent: str,
                           page_timeout: int, nav_timeout: int
                           ) -> tuple[Browser, BrowserContext]:
    """
    Launch Chromium browser with anti-detection settings.
    Returns (browser, context) tuple.
    """
    browser = playwright.chromium.launch(
        headless=headless,
        args=[
            "--no-sandbox",
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
        ]
    )
    context = browser.new_context(
        user_agent=user_agent,
        viewport={"width": 1280, "height": 800},
        locale="en-US",
        timezone_id="Europe/Vilnius",
    )
    context.set_default_timeout(page_timeout)
    context.set_default_navigation_timeout(nav_timeout)

    logger.info(f"🌐 Browser launched (headless={headless})")
    return browser, context


def safe_goto(page: Page, url: str, max_retries: int = 3) -> bool:
    """
    Navigate to URL with retry logic.
    Returns True if page loaded successfully, False otherwise.
    """
    for attempt in range(1, max_retries + 1):
        try:
            page.goto(url, wait_until="networkidle")
            logger.info(f"✅ Loaded: {url}")
            return True
        except Exception as e:
            logger.warning(
                f"⚠️  Attempt {attempt}/{max_retries} failed for {url}: {e}"
            )
            if attempt < max_retries:
                time.sleep(2 * attempt)  # Exponential backoff
            else:
                logger.error(f"❌ Giving up on: {url}")
                return False
    return False


def dismiss_cookie_banner(page: Page) -> None:
    """
    Attempt to dismiss any cookie consent banner (Cookiebot).
    Silently does nothing if no banner is present.
    """
    try:
        # Common Cookiebot accept button selectors
        selectors = [
            "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",
            "#CybotCookiebotDialogBodyButtonAccept",
            "button#onetrust-accept-btn-handler",
            ".cookie-accept",
            "button:has-text('Accept')",
        ]
        for sel in selectors:
            btn = page.query_selector(sel)
            if btn and btn.is_visible():
                btn.click()
                logger.info(f"🍪 Dismissed cookie banner via: {sel}")
                page.wait_for_timeout(1000)
                return
        logger.debug("No cookie banner found — proceeding")
    except Exception as e:
        logger.debug(f"Cookie banner dismissal attempt: {e}")
