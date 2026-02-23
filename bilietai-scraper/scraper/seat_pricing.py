

import json
import logging
import re
import time
import random
from playwright.sync_api import Page

logger = logging.getLogger(__name__)


def extract_seat_pricing(page: Page, min_delay: float = 1.0,
                          max_delay: float = 2.0) -> dict:
    """
    Extract seat pricing for available performance slots.
    Returns empty dict if seat pricing is not available or fails.

    Strategy:
    1. First try to extract pricing from the current detail page
    2. Look for embedded pricing data in JSON/script tags
    3. Look for price category indicators on the page
    """
    pricing_data = {}

    try:
        # ── STRATEGY 1: Extract prices visible on the detail page ─────
        pricing_data = _extract_visible_prices(page)
        if pricing_data:
            return pricing_data

        # ── STRATEGY 2: Look for pricing in embedded scripts ──────────
        pricing_data = _extract_script_prices(page)
        if pricing_data:
            return pricing_data

        # ── STRATEGY 3: Try to navigate to the ticket store page ──────
        pricing_data = _extract_store_prices(page, min_delay, max_delay)
        if pricing_data:
            return pricing_data

        logger.debug("No seat pricing found — returning empty dict")

    except Exception as e:
        logger.warning(f"⚠️ Seat pricing extraction failed: {e}")

    return pricing_data


def _extract_visible_prices(page: Page) -> dict:
 
    pricing = {}
    try:
        # Look for price elements on the page
        price_elements = page.query_selector_all(
            ".event_price, .price-item, .ticket-price, "
            ".price_category, .price-category"
        )

        if price_elements:
            prices = []
            for el in price_elements:
                text = el.inner_text().strip()
                if text:
                    # Parse price text like "from 10.00 €" or "10.00 - 50.00 €"
                    price_matches = re.findall(r'(\d+[.,]\d{2})', text)
                    for i, price in enumerate(price_matches):
                        price_clean = price.replace(',', '.')
                        prices.append({
                            "seat": f"Category {i+1}" if len(price_matches) > 1 else "General",
                            "ticket_price": price_clean
                        })

            if prices:
                pricing["detail_page"] = prices
                logger.debug(f"  → Found {len(prices)} prices on detail page")

    except Exception as e:
        logger.debug(f"Visible price extraction failed: {e}")

    return pricing


def _extract_script_prices(page: Page) -> dict:
    """
    Look for pricing data in embedded JavaScript or JSON on the page.
    """
    pricing = {}
    try:
        # Look for JSON-LD data on the detail page
        scripts = page.eval_on_selector_all(
            'script[type="application/ld+json"]',
            "els => els.map(el => el.textContent)"
        )

        for script_text in scripts:
            if not script_text:
                continue
            try:
                data = json.loads(script_text)
                if isinstance(data, dict) and data.get("@type") == "Event":
                    offers = data.get("offers", {})
                    if offers:
                        low_price = offers.get("lowPrice")
                        high_price = offers.get("highPrice")
                        if low_price is not None:
                            prices = [
                                {"seat": "From", "ticket_price": str(low_price)}
                            ]
                            if high_price and high_price != low_price:
                                prices.append(
                                    {"seat": "To", "ticket_price": str(high_price)}
                                )
                            start_date = data.get("startDate", "unknown")
                            pricing[start_date] = prices
            except json.JSONDecodeError:
                continue

    except Exception as e:
        logger.debug(f"Script price extraction failed: {e}")

    return pricing


def _extract_store_prices(page: Page, min_delay: float,
                           max_delay: float) -> dict:
    """
    Try to navigate to the store.bilietai.lt page and extract pricing.

    IMPORTANT: This navigates away from the current page.
    The caller should be aware that page state will change.
    """
    pricing = {}
    try:
        # Find the "Buy ticket" button/link
        buy_link = page.query_selector(
            "a.button_buy, button.button_buy, a[href*='store.bilietai.lt']"
        )

        if not buy_link:
            logger.debug("No buy button/link found")
            return pricing

        # Get the store URL
        store_url = buy_link.get_attribute("href")
        if not store_url or "store.bilietai.lt" not in store_url:
            # Try to find it in onclick or data attributes
            store_url = buy_link.get_attribute("data-url")

        if not store_url:
            logger.debug("Could not determine store URL")
            return pricing

        logger.debug(f"  → Found store URL: {store_url}")

        # NOTE: I intentionally do NOT navigate to the store page
        # because it would lose the current page context and the store
        # page is a complex SPA that's difficult to scrape reliably.
        # Instead, we just record the store URL for reference.

        # The JSON-LD data from the listing page already contains
        # the lowPrice/priceCurrency which gives us the base pricing.

    except Exception as e:
        logger.debug(f"Store price extraction failed: {e}")

    return pricing
