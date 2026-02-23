# scraper/detail.py
"""
Scrape individual event detail pages for supplementary data.
Used after listing page extraction to enrich records with:
- Full description
- Additional performance dates/times
- Venue details
- Seat pricing (delegated to seat_pricing module)
"""

import logging
import time
import random
from datetime import datetime
from playwright.sync_api import Page

from scraper.models import EventRecord
from scraper.parser import (
    clean_text, parse_date, parse_performances, parse_address_components
)
from scraper.browser import safe_goto

logger = logging.getLogger(__name__)


def safe_text(page: Page, selector: str, default=None) -> str | None:
    """Extract text safely — returns default if element not found."""
    try:
        el = page.query_selector(selector)
        return clean_text(el.inner_text()) if el else default
    except Exception as e:
        logger.debug(f"safe_text failed for '{selector}': {e}")
        return default


def safe_attr(page: Page, selector: str, attr: str, default=None) -> str | None:
    """Extract attribute value safely."""
    try:
        el = page.query_selector(selector)
        return el.get_attribute(attr) if el else default
    except Exception as e:
        logger.debug(f"safe_attr failed for '{selector}' attr '{attr}': {e}")
        return default


def scrape_event_detail(page: Page, url: str, existing_record: EventRecord = None,
                         min_delay: float = 1.5, max_delay: float = 3.5
                         ) -> EventRecord:
    record = existing_record or EventRecord(
        venue_url=url, scrape_datetime=datetime.now()
    )

    # Ensure URL is always set
    if not record.venue_url:
        record.venue_url = url

    try:
        if not safe_goto(page, url):
            logger.error(f"❌ Could not load detail page: {url}")
            return record

        time.sleep(random.uniform(min_delay, max_delay))

        # ── TITLE ─────────────────────────────────────────────────────
        detail_title = safe_text(page, "h1.event_title")
        if detail_title and not record.title:
            record.title = detail_title

        # ── VENUE ─────────────────────────────────────────────────────
        detail_venue = safe_text(page, ".event_venue_name a")
        if not detail_venue:
            detail_venue = safe_text(page, ".event_venue_name")
        if detail_venue and not record.venue:
            record.venue = detail_venue

        # ── ADDRESS ───────────────────────────────────────────────────
        detail_address = safe_text(page, ".event_venue_address")
        if detail_address and not record.address:
            record.address, city, country = parse_address_components(detail_address)
            if city and not record.city:
                record.city = city
            if country and not record.country:
                record.country = country

        # ── PRICE (may provide more detail than JSON-LD) ──────────────
        price_text = safe_text(page, ".event_price")
        if price_text:
            # detected format: "from 10.00 €" or "10.00 - 50.00 €"
            if not record.currency:
                if "€" in price_text or "EUR" in price_text.upper():
                    record.currency = "EUR"

        # ── UPCOMING PERFORMANCES ─────────────────────────────────────
        # Try to find performance date items on the detail page
        detail_performances = parse_performances(page, ".event_date_item")
        if detail_performances:
            # Merge with existing performances (avoid duplicates)
            existing_dates = {
                p.get('date') for p in (record.upcoming_performances or [])
            }
            for perf in detail_performances:
                if perf.get('date') not in existing_dates:
                    record.upcoming_performances.append(perf)

        # ── SEAT PRICING ──────────────────────────────────────────────
        try:
            from scraper.seat_pricing import extract_seat_pricing
            detail_pricing = extract_seat_pricing(page)
            if detail_pricing:
                # Merge with existing pricing
                if record.seat_pricing is None:
                    record.seat_pricing = {}
                record.seat_pricing.update(detail_pricing)
        except Exception as e:
            logger.debug(f"Seat pricing extraction skipped: {e}")

        logger.info(f"✅ Detail scraped: {record.title or url}")

    except Exception as e:
        logger.error(f"❌ Failed scraping detail {url}: {e}", exc_info=True)

    return record
