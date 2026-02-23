
import logging
import os
import sys
import time
import random
import pandas as pd
from datetime import datetime
from playwright.sync_api import sync_playwright

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    BASE_URL, CATEGORY, HEADLESS, PAGE_TIMEOUT, NAVIGATION_TIMEOUT,
    USER_AGENT, MIN_DELAY, MAX_DELAY, MAX_RETRIES, OUTPUT_DIR,
    LOG_DIR, CSV_FILENAME
)
from scraper.browser import create_browser_context, dismiss_cookie_banner
from scraper.listing import scrape_listing_page
from scraper.detail import scrape_event_detail


# ── LOGGING SETUP ─────────────────────────────────────────────────────────────
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(
            os.path.join(LOG_DIR, "scraper.log"),
            encoding="utf-8"
        ),
        logging.StreamHandler(),
    ]
)
logger = logging.getLogger(__name__)


def save_to_csv(records: list, filepath: str) -> None:
    """Save list of EventRecord objects to CSV."""
    if not records:
        logger.warning("⚠️ No records to save")
        return

    rows = [r.to_csv_row() for r in records]
    df = pd.DataFrame(rows)
    df.to_csv(filepath, index=False, encoding="utf-8-sig")
    logger.info(f"💾 Saved {len(rows)} records → {filepath}")


def main():
    """Main scraper orchestrator."""
    logger.info("=" * 70)
    logger.info("🚀 Starting Bilietai.lt Concert Scraper")
    logger.info(f"   Target: {BASE_URL}")
    logger.info(f"   Headless: {HEADLESS}")
    logger.info(f"   Delay: {MIN_DELAY}-{MAX_DELAY}s between requests")
    logger.info("=" * 70)

    start_time = datetime.now()

    with sync_playwright() as p:
        browser, context = create_browser_context(
            p,
            headless=HEADLESS,
            user_agent=USER_AGENT,
            page_timeout=PAGE_TIMEOUT,
            nav_timeout=NAVIGATION_TIMEOUT,
        )
        page = context.new_page()

        try:
            # ══════════════════════════════════════════════════════════════
            # PHASE A: Scrape listing page → JSON-LD + event URLs
            # ══════════════════════════════════════════════════════════════
            logger.info("")
            logger.info("📋 ═══ PHASE A: Collecting events from listing page ═══")
            logger.info("")

            records, event_urls = scrape_listing_page(
                page, BASE_URL, category=CATEGORY,
                min_delay=MIN_DELAY, max_delay=MAX_DELAY
            )

            if not records:
                logger.error("❌ No events found on listing page. Aborting.")
                return

            logger.info(f"📊 Phase A complete: {len(records)} events extracted")

            # Save Phase A results as initial checkpoint
            phase_a_path = os.path.join(OUTPUT_DIR, "phase_a_listing.csv")
            save_to_csv(records, phase_a_path)

            # ══════════════════════════════════════════════════════════════
            # PHASE B: Enrich records with detail page data
            # ══════════════════════════════════════════════════════════════
            logger.info("")
            logger.info(
                f"🔍 ═══ PHASE B: Scraping {len(records)} event detail pages ═══"
            )
            logger.info("")

            for i, record in enumerate(records, 1):
                url = record.venue_url
                if not url:
                    logger.warning(f"  [{i}/{len(records)}] No URL — skipping")
                    continue

                logger.info(f"  [{i}/{len(records)}] {record.title or url}")

                try:
                    scrape_event_detail(
                        page, url,
                        existing_record=record,
                        min_delay=MIN_DELAY,
                        max_delay=MAX_DELAY
                    )
                except Exception as e:
                    logger.error(
                        f"  ❌ Detail scrape failed for [{i}]: {e}"
                    )

                # Checkpoint save every 10 records
                if i % 10 == 0:
                    checkpoint_path = os.path.join(
                        OUTPUT_DIR, f"checkpoint_{i}.csv"
                    )
                    save_to_csv(records, checkpoint_path)

                # Rate limiting delay
                time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

            # ══════════════════════════════════════════════════════════════
            # PHASE C: Export final CSV
            # ══════════════════════════════════════════════════════════════
            logger.info("")
            logger.info("💾 ═══ PHASE C: Exporting final results ═══")
            logger.info("")

            output_path = os.path.join(OUTPUT_DIR, CSV_FILENAME)
            save_to_csv(records, output_path)

            # ── Summary ──────────────────────────────────────────────────
            titles_present = sum(1 for r in records if r.title)
            urls_present = sum(1 for r in records if r.venue_url)
            venues_present = sum(1 for r in records if r.venue)
            pricing_present = sum(1 for r in records if r.seat_pricing)

            logger.info("")
            logger.info("📈 ═══ SCRAPE SUMMARY ═══")
            logger.info(f"   Total records:    {len(records)}")
            logger.info(f"   Titles present:   {titles_present}/{len(records)}")
            logger.info(f"   URLs present:     {urls_present}/{len(records)}")
            logger.info(f"   Venues present:   {venues_present}/{len(records)}")
            logger.info(f"   Pricing present:  {pricing_present}/{len(records)}")
            logger.info(f"   Output file:      {output_path}")

        except Exception as e:
            logger.critical(f"💥 Fatal error in main: {e}", exc_info=True)
        finally:
            browser.close()
            logger.info("🌐 Browser closed")

    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info(f"✅ Done. Total time: {elapsed:.0f}s")


if __name__ == "__main__":
    main()
