# scraper/models.py
"""
Data models for the Bilietai scraper.

RECON FINDINGS (2026-02-23):
─────────────────────────────────────────────────────────────────────────────
Listing page: https://www.bilietai.lt/eng/tickets/koncertai
  - 488 music events, all loaded on a single page (no pagination)
  - Each event card is wrapped in: <a class="event_short event" href="...">
  - JSON-LD <script type="application/ld+json"> embedded in each card with:
    * name, startDate, endDate
    * offers.lowPrice, offers.priceCurrency (EUR), offers.validFrom
    * location.name, location.address (streetAddress, addressLocality, addressCountry.name)
    * image URL

Detail page (e.g., /eng/tickets/koncertai/eurovizijalt-finalas-gyvai-479832/):
  - Title: h1.event_title
  - Venue link: .event_venue_name a
  - Address: .event_venue_address
  - Buy button: button.button_buy → redirects to store.bilietai.lt
  - Dates shown as "Fr 27/02/2026  19:00"
  - Price: .event_price (e.g., "from 10.00 €")
  - No capacity field visible
  - Currency: EUR (€)
  - Seat pricing: behind store.bilietai.lt external ticketing system
─────────────────────────────────────────────────────────────────────────────
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Performance:
    """A single performance date/time for an event."""
    date: str  
    time: str   


@dataclass
class EventRecord:
    """
    Complete record for a single event scraped from bilietai.lt.
    All fields are Optional — if a field cannot be extracted, it remains None.
    """
    title: Optional[str] = None
    venue_url: Optional[str] = None
    category: Optional[str] = None
    venue: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    open_date: Optional[datetime] = None
    close_date: Optional[datetime] = None
    booking_start_date: Optional[datetime] = None
    booking_end_date: Optional[datetime] = None
    upcoming_performances: Optional[list] = field(default_factory=list)
    capacity: Optional[int] = None
    currency: Optional[str] = None
    seat_pricing: Optional[dict] = field(default_factory=dict)
    scrape_datetime: Optional[datetime] = field(default_factory=datetime.now)

    def to_csv_row(self) -> dict:
        """Flatten nested fields for CSV output."""
        return {
            "title": self.title,
            "venue_url": self.venue_url,
            "category": self.category,
            "venue": self.venue,
            "address": self.address,
            "city": self.city,
            "country": self.country,
            "open_date": self.open_date.isoformat() if self.open_date else None,
            "close_date": self.close_date.isoformat() if self.close_date else None,
            "booking_start_date": (
                self.booking_start_date.isoformat() if self.booking_start_date else None
            ),
            "booking_end_date": (
                self.booking_end_date.isoformat() if self.booking_end_date else None
            ),
            "upcoming_performances": str(self.upcoming_performances),
            "capacity": self.capacity,
            "currency": self.currency,
            "seat_pricing": str(self.seat_pricing),
            "scrape_datetime": (
                self.scrape_datetime.isoformat() if self.scrape_datetime else None
            ),
        }
