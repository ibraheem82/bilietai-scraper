# Codebase Explanation: Bilietai Theatre Box Office Scraper

This document serves as a comprehensive guide to the architecture, design decisions, and code structure of the Bilietai.lt web scraper. It is intended to help developers understand not just *what* the code does, but *why* it was designed this way.

## 1. Architectural Overview & Philosophy

The project was built with a few strict guiding principles (Prime Directives):
1. **Modularity over Monoliths**: Every concern (browser management, date parsing, data extraction, orchestration) lives in its own isolated file. If the website changes its date formats, you only update `parser.py`. If you want to swap Playwright for Selenium, you only touch `browser.py`.
2. **Defensive Programming**: I assume the web is unreliable. Elements might be missing, pages might timeout, and text might be malformed. Therefore, all parsing and scraping functions use robust `try/except` blocks and helper functions like `safe_text()` that return `None` rather than crashing the script.
3. **Data Integrity via Models**: I use Python `dataclasses` (`models.py`) to enforce a strict schema. The scraper never guesses data; if a field cannot be found, it is explicitly set to `None`.
4. **Reconnaissance-Driven Strategy**: Before writing CSS selectors, I inspected the DOM. I discovered that Bilietai embeds **JSON-LD (Schema.org) structured data** directly into the listing page. This architectural insight allowed us to extract ~80% of the required data without hammering their servers with hundreds of detail page requests.

---

## 2. Directory Structure & File Breakdown

### `config.py`
**Purpose**: Centralized configuration management.
**Why I did it this way**: Hardcoding CSS selectors, URLs, or timeouts directly in the scraping logic makes code brittle and hard to maintain. By placing all environment settings and CSS selectors in `config.py`, anyone can adjust the scraper's target or timing without needing to understand the Python scraping logic.
- Defines `MIN_DELAY` and `MAX_DELAY` to ensure i respect rate limits and behave like a human web browser.
- Contains the `CATEGORY` variable (default `"Music"`) in case the scraper needs to be generalized.

### `scraper/models.py`
**Purpose**: Enforces the data schema.
**Why I did it this way**: Python dictionaries are loose; it's easy to misspell a key or miss a field. The `EventRecord` dataclass acts as a contract. It guarantees that when i export to CSV, every row has the exact same columns. The `to_csv_row()` method flattens nested dictionaries (like pricing) and lists (like performances) into strings so they fit cleanly into a flat CSV format.

### `scraper/parser.py`
**Purpose**: Pure data manipulation (cleaning, date translation, address splitting).
**Why I did it this way**: The hardest part of scraping isn't finding the data; it's cleaning it. Bilietai uses Lithuanian month names (e.g., "sausio", "kovo") and mixed date formats. By isolating date parsing into `parse_date()`, I can run fast, isolated unit tests (`tests/test_parser.py`) without needing to launch a bulky web browser. I included translation dictionaries and regex fallbacks to handle edge cases gracefully.

### `scraper/browser.py`
**Purpose**: Manages the Playwright browser lifecycle.
**Why I did it this way**: Web scraping gets blocked easily. `browser.py` configures Playwright with specific arguments (`--disable-blink-features=AutomationControlled`, custom user agents) to make the automated browser look like a legitimate user. It also contains `safe_goto()`, a wrapper that automatically implements exponential backoff retries if a page fails to load. Finally, `dismiss_cookie_banner()` actively finds and clicks away Cookiebot popups that might obscure elements on the page.

### `scraper/listing.py`
**Purpose**: Extracts event URLs and baseline data from the index page.
**Why I did it this way**: The key function here is `extract_json_ld_events()`. During our initial reconnaissance, I found that Bilietai puts detailed JSON data into `<script type="application/ld+json">` tags. Parsing JSON is infinitely faster and more stable than parsing HTML CSS classes. This file grabs the JSON, converts it to `EventRecord` objects, and returns a list of URLs to visit for the missing pieces.

### `scraper/detail.py`
**Purpose**: Scrapes specific event pages for missing enrichment data.
**Why I did it this way**: The JSON-LD data on the listing page is great, but it doesn't have everything (like full descriptions, complex seat pricing, or multiple performance times). This module visits the URL, uses CSS selectors to find `.event_date_item` and `.event_venue_address`, and merges that new information into the existing `EventRecord` passed to it.

### `scraper/seat_pricing.py`
**Purpose**: A highly specialized, isolated module just for finding ticket prices.
**Why I did it this way**: Seat pricing on ticketing sites is notoriously complex. Bilietai redirects users to an external web application (`store.bilietai.lt`). To prevent the scraper from getting lost in a complex Single Page Application (SPA) iframe, I built a 3-strategy fallback:
1. Look for visible text (e.g., "from 15.00 €").
2. Look for embedded JSON price ranges.
3. Grab the store URL for reference but *do not* navigate away from the page, preserving our scraping loop.

### `main.py`
**Purpose**: The Orchestrator.
**Why I did it this way**: `main.py` doesn't know *how* to scrape; it only knows *when* to scrape. It dictates the 3-phase flow:
- **Phase A**: Get high-level data from the listing page.
- **Phase B**: Loop through the detail URLs, sleep for a random human-like delay, and scrape deep data.
- **Phase C**: Save output.
Crucially, it executes a checkpoint save (`save_to_csv`) every 10 records. If the script crashes on record #350, you don't lose the first 340.

### `requirements.txt`
**Purpose**: Freezes dependencies natively so any developer can replicate the environment. I rely heavily on `playwright` (for DOM rendering) and `pandas` (for incredibly robust CSV writing).

---

## 3. Notable Edge Cases Handled

1. **Anti-Scraping / Cloudflare**: Bilietai uses bot protection. Our `HEADLESS` flag inside `config.py` allows developers to easily switch to a visible UI to physically solve captchas if ever prompted. I also spoof user agents.
2. **Missing Nodes**: If an event has no price listed (perhaps it is sold out or a free exhibition), the `safe_text()` wrapper intercepts the `NoneType` error and safely assigns `None` to the dataclass instead of throwing a fatal stack trace.
3. **Pagination Non-Existence**: I realized quickly that Bilietai's concert page (`/eng/tickets/koncertai`) doesn't use standard `?page=2` pagination. Instead, they drop all 400+ events onto a single huge page sorted by alphabetical header rows. Thus, the complex pagination logic was stripped out in favor of a single massive DOM read, profoundly increasing performance.

## 4. Future Enhancements / Things to Watch

- **`SEL_PERFORMANCE_ITEM = ".event_date_item"`**: If Bilietai updates their frontend to a React/Vue SPA where dates are loaded asynchronously *only after* a user scrolls, the detail page scraper will miss them. A future enhancement would be utilizing `page.wait_for_selector()` dynamically.
- **Deep Seat Extraction**: Currently, i grab the baseline prices. If exact seat-by-seat coordinate pricing is ever strictly mandated, the `seat_pricing.py` file will need to be upgraded to navigate directly into the `store.bilietai.lt` iframe and traverse its SVG paths.
