# Bilietai Theatre Box Office Scraper

A robust, production-ready Python web scraper for [bilietai.lt](https://www.bilietai.lt/eng/tickets/koncertai), Lithuania's leading concert and theatre ticketing platform. This scraper is built to extract structured event data (titles, venues, dates, pricing, categories) and output the data comprehensively into a CSV file.

## Features

- **Blazing Fast Primary Extraction**: Leverages hidden JSON-LD structured data on listing pages to extract 80% of data without needing to traverse hundreds of detail pages.
- **Detailed Enrichment**: Visits specific detail pages to grab any missing information such as additional performances or specific pricing.
- **Anti-Bot Defenses**: Uses configured Playwright instances with specific launch arguments (`--disable-blink-features=AutomationControlled`) and a custom User Agent to prevent getting blocked by basic anti-bot measures.
- **Fail-Safe Processing**: Checkpoints progress every 10 pages in the event of an abrupt stop or internet connection issue.
- **Robust Data Cleaning**: Cleans edge-case strings ranging from Lithuanian month names to weirdly formatted prices into standard ISO Date objects and uniform floats.

---

## Prerequisites

- **Python 3.11+**: Ensure you have a relatively recent Python environment installed.
- **pip**: Python package manager.

## Installation & Setup

Follow these exact steps to get the codebase running from scratch.

**1. Clone or Download the repository to your local machine.**
```bash
git clone <repository_url>
cd bilietai-scraper
```

**2. Install Python Dependencies**
Install all required libraries (Playwright, Pandas, python-dateutil, pytest).
```bash
pip install -r requirements.txt
```

**3. Install Playwright Browsers**
Playwright needs its own browser binaries to run. We use Chromium.
```bash
playwright install chromium
```

---

## Configuration

The scraper is fully configurable without needing to edit the core logic. Open `config.py` to adjust settings:

| Setting | Default | Description |
|---|---|---|
| `HEADLESS` | `True` | Set to `False` to watch the browser work (great for debugging!). |
| `MIN_DELAY` | `1.5` | Minimum seconds it waits between requests to appear human. |
| `MAX_DELAY` | `3.5` | Maximum seconds it waits. Randomized between Min/Max. |
| `MAX_RETRIES` | `3` | How many times to retry loading a page before giving up. |
| `BASE_URL` | `...koncertai` | Target starting listing page URL. |

> **Pro-tip:** You can temporarily override `HEADLESS` mode from your command-line environment:
> - **Windows (Command Prompt):** `set HEADLESS=false && python main.py`
> - **Mac/Linux:** `HEADLESS=false python main.py`

---

## Usage (How to Run)

To start the scraper, run the `main.py` orchestrator script file from the terminal:

```bash
python main.py
```

### Execution Flow
When you run the script, it goes through 3 distinct phases:
1. **Phase A (Listing Extraction)**: Navigates to the `BASE_URL`, extracts JSON-LD structured data for all events listed.
2. **Phase B (Detail Enrichment)**: Sequentially navigates to each event's unique URL to scrape additional performance times and check for seat pricing, saving checkpoint CSVs periodically.
3. **Phase C (Final Export)**: Flattens the collected data into a clean, unified `results.csv`.

---

## Output

Once the scraper finishes, your data will be safely stored in the `output/` directory.

| File | Description |
|---|---|
| `output/results.csv` | Final scraped data containing all processed events. |
| `output/phase_a_listing.csv` | Initial data from Phase A (in case Phase B crashes). |
| `output/checkpoint_N.csv` | Intermediate saves roughly every 10 detail pages. |
| `logs/scraper.log` | Detailed runtime logging in case you need to debug errors. |

### CSV Data Schema

| Column | Type | Explanation |
|---|---|---|
| `title` | string | Full name of the event. |
| `venue_url` | string | Direct link to the ticket purchase page. |
| `category` | string | Assigned category (e.g. "Music"). |
| `venue` | string | Name of the venue hosting the event. |
| `address` | string | Combined street, city, and region info. |
| `city` | string | Normalized city extracted from the address. |
| `country` | string | Translated and normalized country string. |
| `open_date` | string | ISO-formatted start date/time. |
| `close_date` | string | ISO-formatted end date/time. |
| `upcoming_performances` | list | List of `{date, time}` dicts saved as strings. |
| `capacity` | integer | Total venue capacity (if parsed). |
| `currency` | string | Detected price currency (usually EUR). |
| `seat_pricing` | string | Complex dict mappings of prices. |

---

## Testing

The project is fully covered by unit tests focusing on robust date handling and string cleaning, which guarantees bad data won't crash your execution.

To run the tests:
```bash
python -m pytest tests/ -v
```

---

## Troubleshooting Guide

Here is what to do if things go wrong:

1. **"Executable doesn't exist..." Error**
   - *Cause:* Playwright browser binaries are missing.
   - *Fix:* Run `playwright install chromium` in your console.

2. **Scraper runs but no events are saved (0 events extracted)**
   - *Cause:* Site selectors or layout changed.
   - *Fix:* Run with `HEADLESS=false` to see if a Cloudflare anti-bot page is blocking access. Adjust `USER_AGENT` in `config.py` if necessary.

3. **Timeouts on `.goto()`**
   - *Cause:* Internet connection is slow or the site is under load.
   - *Fix:* Increase `NAVIGATION_TIMEOUT` to `120000` (120 seconds) in `config.py`.

4. **Missing or Garbled Pricing Data**
   - *Note:* Bilietai redirects seat purchases to complex multi-step SPA forms via `store.bilietai.lt`. Our scraper aims to gracefully capture whatever is shown immediately in the DOM without falling into infinite iframe traps, so some missing complex seating structure is expected.

---

*For a detailed look at **why** and **how** the exact code architecture was designed, please refer to the `CODEBASE_EXPLANATION.md` file.*
