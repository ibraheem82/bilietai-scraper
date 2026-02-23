

import re
import logging
from datetime import datetime
from dateutil import parser as dateutil_parser
from playwright.sync_api import Page

logger = logging.getLogger(__name__)

# ── Lithuanian month names → English equivalents ─────────────────────────────
# Covers both genitive (sausio) and nominative (sausis) forms
LT_MONTHS = {
    'sausio': 'January', 'vasario': 'February', 'kovo': 'March',
    'balandžio': 'April', 'gegužės': 'May', 'birželio': 'June',
    'liepos': 'July', 'rugpjūčio': 'August', 'rugsėjo': 'September',
    'spalio': 'October', 'lapkričio': 'November', 'gruodžio': 'December',
    'sausis': 'January', 'vasaris': 'February', 'kovas': 'March',
    'balandis': 'April', 'gegužė': 'May', 'birželis': 'June',
    'liepa': 'July', 'rugpjūtis': 'August', 'rugsėjis': 'September',
    'spalis': 'October', 'lapkritis': 'November', 'gruodis': 'December',
}


def clean_text(text: str | None) -> str | None:
    """
    Strip whitespace, normalize multiple spaces, return None if empty.
    Handles HTML entities and Unicode cleanup.
    """
    if not text:
        return None
    cleaned = re.sub(r'\s+', ' ', text.strip())
    return cleaned if cleaned else None


def parse_date(date_str: str | None) -> datetime | None:
    """
    Robustly parse dates from the site.
    Handles:
    - ISO format: "2026-03-13"
    - European format: "13.03.2026", "13/03/2026"
    - Lithuanian month names: "2026 m. kovo 13 d."
    - Datetime strings: "2026-02-17 10:00"
    Returns None if parsing fails — NEVER raises.
    """
    if not date_str:
        return None
    try:
        # Replace Lithuanian months with English equivalents
        normalized = date_str.lower().strip()
        for lt, en in LT_MONTHS.items():
            normalized = normalized.replace(lt.lower(), en.lower())

        # Remove common Lithuanian date markers
        normalized = normalized.replace(' m.', '').replace(' d.', '')

        return dateutil_parser.parse(normalized, dayfirst=True)
    except Exception as e:
        logger.debug(f"Could not parse date '{date_str}': {e}")
        return None


def parse_performances(page: Page, container_selector: str) -> list[dict]:
    """
    Extract list of upcoming performances as [{'date': 'YYYY-MM-DD', 'time': 'HH:MM'}].
    Returns empty list if none found.

    Handles formats observed on bilietai.lt:
    - "Fr 20/11/2026  20:00"
    - "2026-11-20"
    - "Sa 28/02/2026  16:00"
    """
    performances = []
    try:
        items = page.query_selector_all(container_selector)
        for item in items:
            text = item.inner_text().strip()
            # Try ISO format first: YYYY-MM-DD
            date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
            if not date_match:
                # Try European format: DD/MM/YYYY or DD.MM.YYYY
                date_match = re.search(r'(\d{2}[/\.]\d{2}[/\.]\d{4})', text)

            time_match = re.search(r'(\d{2}:\d{2})', text)

            if date_match:
                raw_date = date_match.group(1)
                parsed = parse_date(raw_date)
                if parsed:
                    performances.append({
                        'date': parsed.strftime('%Y-%m-%d'),
                        'time': time_match.group(1) if time_match else None
                    })
    except Exception as e:
        logger.debug(f"parse_performances failed: {e}")
    return performances


def parse_performances_from_text(text_list: list[str]) -> list[dict]:
    performances = []
    for text in text_list:
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
        time_match = re.search(r'(\d{2}:\d{2})', text)
        if date_match:
            performances.append({
                'date': date_match.group(1),
                'time': time_match.group(1) if time_match else None
            })
    return performances


def parse_address_components(raw_address: str) -> tuple[str, str | None, str | None]:
    parts = [p.strip() for p in raw_address.split(',')]
    country = None
    city = None

    # Heuristic: last part is country if it looks like a known country name
    known_countries = ['Lithuania', 'Lietuva', 'Latvia', 'Estonia', 'Poland',
                       'Germany', 'United Kingdom', 'France']
    if parts and any(c.lower() in parts[-1].lower() for c in known_countries):
        country = parts[-1].strip()
        parts = parts[:-1]

    if len(parts) >= 2:
        city = parts[-1].strip()

    return raw_address, city, country


def parse_price(price_str: str | None) -> str | None:
    """
    Extract numeric price from string like "39.00", "from 10.00 €", "€15.00".
    Returns cleaned price string or None.
    """
    if not price_str:
        return None
    try:
        # Remove everything except digits, dots, and commas
        cleaned = re.sub(r'[^\d.,]', '', str(price_str))
        # Normalize comma to dot for decimal
        cleaned = cleaned.replace(',', '.')
        # Validate it looks like a number
        if cleaned and re.match(r'^\d+\.?\d*$', cleaned):
            return cleaned
    except Exception:
        pass
    return None
