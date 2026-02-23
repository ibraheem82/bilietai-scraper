
import os

# ── TARGET ────────────────────────────────────────────────────────────────────
BASE_URL = "https://www.bilietai.lt/eng/tickets/koncertai"
CATEGORY = "Music"

# ── BROWSER ───────────────────────────────────────────────────────────────────
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
PAGE_TIMEOUT = 30000         
NAVIGATION_TIMEOUT = 60000    
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/121.0.0.0 Safari/537.36"
)

# ── RATE LIMITING ─────────────────────────────────────────────────────────────
MIN_DELAY = 1.5              
MAX_DELAY = 3.5               
MAX_RETRIES = 3               

# ── OUTPUT ────────────────────────────────────────────────────────────────────
OUTPUT_DIR = "output"
LOG_DIR = "logs"
CSV_FILENAME = "results.csv"

# ── SELECTORS (confirmed via live DOM recon 2026-02-23) ───────────────────────
# Listing page
SEL_EVENT_CARD = "a.event_short.event"
SEL_JSON_LD = 'script[type="application/ld+json"]'

# Detail page
SEL_EVENT_TITLE = "h1.event_title"
SEL_BUY_BUTTON = "button.button_buy"
SEL_EVENT_DATE = ".event_date"
SEL_EVENT_VENUE = ".event_venue_name a"
SEL_EVENT_ADDRESS = ".event_venue_address"
SEL_EVENT_PRICE = ".event_price"
SEL_EVENT_DESCRIPTION = ".event_description"
SEL_PERFORMANCE_ITEM = ".event_date_item"
