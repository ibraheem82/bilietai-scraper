

import json
import logging
import time
import random
from datetime import datetime
from playwright.sync_api import Page

from scraper.models import EventRecord
from scraper.parser import clean_text, parse_date, parse_address_components

logger = logging.getLogger(__name__)


def extract_json_ld_events(page: Page) -> list[dict]:
   
    json_ld_data = []
    try:
        # Get all JSON-LD script contents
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
                    json_ld_data.append(data)
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("@type") == "Event":
                            json_ld_data.append(item)
            except json.JSONDecodeError as e:
                logger.debug(f"Failed to parse JSON-LD: {e}")
                continue

        logger.info(f"📊 Extracted {len(json_ld_data)} JSON-LD Event objects")
    except Exception as e:
        logger.error(f"❌ JSON-LD extraction failed: {e}", exc_info=True)

    return json_ld_data


def get_all_event_urls(page: Page) -> list[str]:
   
    all_urls = []
    try:
        event_links = page.eval_on_selector_all(
            "a.event_short.event",
            "els => els.map(el => el.href)"
        )
        # Deduplicate while preserving order
        seen = set()
        for url in event_links:
            if url and url not in seen:
                all_urls.append(url)
                seen.add(url)

        logger.info(f"🔗 Found {len(all_urls)} unique event URLs from listing page")
    except Exception as e:
        logger.error(f"❌ Failed to extract event URLs: {e}", exc_info=True)

    return all_urls


def json_ld_to_event_record(data: dict, event_url: str = None,
                             category: str = "Music") -> EventRecord:
  
    record = EventRecord(scrape_datetime=datetime.now())

    try:
        # ── TITLE ──────────────────────────────────────────────────────
        record.title = clean_text(data.get("name"))

        # ── URL ────────────────────────────────────────────────────────
        record.venue_url = event_url

        # ── CATEGORY ───────────────────────────────────────────────────
        record.category = category

        # ── DATES ──────────────────────────────────────────────────────
        record.open_date = parse_date(data.get("startDate"))
        record.close_date = parse_date(data.get("endDate"))

        # ── PERFORMANCES (from start/end dates) ───────────────────────
        start_date = data.get("startDate")
        if start_date:
            record.upcoming_performances = [{"date": start_date, "time": None}]

        # ── OFFERS / PRICING ───────────────────────────────────────────
        offers = data.get("offers", {})
        if offers:
            record.currency = offers.get("priceCurrency", "EUR")

            # booking_start_date from validFrom
            valid_from = offers.get("validFrom")
            if valid_from:
                record.booking_start_date = parse_date(valid_from)

            # Use lowPrice as base seat pricing
            low_price = offers.get("lowPrice")
            price = offers.get("price")
            if low_price is not None:
                price_str = str(low_price)
                record.seat_pricing = {
                    "listing_price": [
                        {"seat": "General", "ticket_price": price_str}
                    ]
                }

        # ── LOCATION / VENUE ──────────────────────────────────────────
        location = data.get("location", {})
        if location:
            record.venue = clean_text(location.get("name"))

            address_data = location.get("address", {})
            if address_data:
                street = address_data.get("streetAddress", "")
                locality = address_data.get("addressLocality", "")
                region = address_data.get("addressRegion", "")

                # Build full address string
                addr_parts = [p for p in [street, locality, region] if p]
                record.address = ", ".join(addr_parts) if addr_parts else None

                record.city = clean_text(locality) if locality else None

                # Country extraction
                country_data = address_data.get("addressCountry", {})
                if isinstance(country_data, dict):
                    record.country = clean_text(country_data.get("name"))
                elif isinstance(country_data, str):
                    record.country = clean_text(country_data)

    except Exception as e:
        logger.error(f"❌ Failed to parse JSON-LD for '{data.get('name', 'unknown')}': {e}")

    return record


def scrape_listing_page(page: Page, base_url: str, category: str = "Music",
                         min_delay: float = 1.5, max_delay: float = 3.5
                         ) -> tuple[list[EventRecord], list[str]]:
   
    from scraper.browser import safe_goto, dismiss_cookie_banner

    logger.info(f"📋 Scraping listing page: {base_url}")

    if not safe_goto(page, base_url):
        logger.error("❌ Could not load listing page")
        return [], []

    # Dismiss any cookie banner
    dismiss_cookie_banner(page)

    # Wait a bit for all content to settle
    time.sleep(random.uniform(min_delay, max_delay))

    # ── STEP 1: Extract JSON-LD structured data ─────────────────────
    json_ld_events = extract_json_ld_events(page)

    # ── STEP 2: Extract event URLs ──────────────────────────────────
    event_urls = get_all_event_urls(page)

    # ── STEP 3: Build records from JSON-LD, matching to URLs ────────
    records = []

    url_map = {}
    for url in event_urls:
        url_map[url] = url

    for i, ld_data in enumerate(json_ld_events):
        # Try to match JSON-LD event to a URL
        event_url = event_urls[i] if i < len(event_urls) else None

        # Also check if the offers contain a store URL
        offers = ld_data.get("offers", {})
        store_url = offers.get("url", "")

        record = json_ld_to_event_record(ld_data, event_url=event_url,
                                          category=category)
        records.append(record)

    logger.info(
        f"✅ Listing complete: {len(records)} records from JSON-LD, "
        f"{len(event_urls)} URLs available for detail scraping"
    )
    return records, event_urls
