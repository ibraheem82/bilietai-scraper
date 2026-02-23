

import pytest
import sys
import os
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.models import EventRecord


class TestEventRecord:
    """Tests for EventRecord dataclass."""

    def test_default_creation(self):
        """All fields should default to None or empty collections."""
        record = EventRecord()
        assert record.title is None
        assert record.venue_url is None
        assert record.category is None
        assert record.venue is None
        assert record.address is None
        assert record.city is None
        assert record.country is None
        assert record.open_date is None
        assert record.close_date is None
        assert record.booking_start_date is None
        assert record.booking_end_date is None
        assert record.upcoming_performances == []
        assert record.capacity is None
        assert record.currency is None
        assert record.seat_pricing == {}
        assert record.scrape_datetime is not None

    def test_creation_with_values(self):
        """Fields should accept provided values."""
        now = datetime.now()
        record = EventRecord(
            title="Test Concert",
            venue_url="https://bilietai.lt/eng/tickets/test-123/",
            category="Music",
            venue="Test Arena",
            address="Street 1, Vilnius",
            city="Vilnius",
            country="Lithuania",
            currency="EUR",
            scrape_datetime=now,
        )
        assert record.title == "Test Concert"
        assert record.venue == "Test Arena"
        assert record.city == "Vilnius"
        assert record.currency == "EUR"

    def test_to_csv_row_returns_dict(self):
        """to_csv_row() should return a flat dictionary."""
        record = EventRecord(title="Test", venue_url="http://test.com")
        row = record.to_csv_row()
        assert isinstance(row, dict)
        assert row["title"] == "Test"
        assert row["venue_url"] == "http://test.com"

    def test_to_csv_row_has_all_fields(self):
        """to_csv_row() should include all expected CSV columns."""
        record = EventRecord()
        row = record.to_csv_row()
        expected_keys = {
            "title", "venue_url", "category", "venue", "address",
            "city", "country", "open_date", "close_date",
            "booking_start_date", "booking_end_date",
            "upcoming_performances", "capacity", "currency",
            "seat_pricing", "scrape_datetime"
        }
        assert set(row.keys()) == expected_keys

    def test_to_csv_row_serializes_dates(self):
        """Datetime fields should be serialized to ISO format."""
        dt = datetime(2026, 3, 13, 19, 30, 0)
        record = EventRecord(open_date=dt, close_date=dt)
        row = record.to_csv_row()
        assert row["open_date"] == "2026-03-13T19:30:00"
        assert row["close_date"] == "2026-03-13T19:30:00"

    def test_to_csv_row_none_dates(self):
        """None dates should remain None in CSV output."""
        record = EventRecord()
        row = record.to_csv_row()
        assert row["open_date"] is None
        assert row["close_date"] is None

    def test_to_csv_row_serializes_lists(self):
        """List fields should be serialized to string."""
        record = EventRecord(
            upcoming_performances=[
                {"date": "2026-03-13", "time": "19:30"}
            ]
        )
        row = record.to_csv_row()
        assert isinstance(row["upcoming_performances"], str)
        assert "2026-03-13" in row["upcoming_performances"]

    def test_to_csv_row_serializes_dicts(self):
        """Dict fields should be serialized to string."""
        record = EventRecord(
            seat_pricing={"general": [{"seat": "A1", "ticket_price": "10.00"}]}
        )
        row = record.to_csv_row()
        assert isinstance(row["seat_pricing"], str)
        assert "A1" in row["seat_pricing"]

    def test_independent_default_lists(self):
        """Each record should have independent list/dict defaults."""
        r1 = EventRecord()
        r2 = EventRecord()
        r1.upcoming_performances.append({"date": "2026-01-01"})
        assert len(r2.upcoming_performances) == 0  # not shared
