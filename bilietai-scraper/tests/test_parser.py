

import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.parser import (
    clean_text, parse_date, parse_address_components,
    parse_performances_from_text, parse_price
)


class TestCleanText:
    """Tests for clean_text()."""

    def test_strips_whitespace(self):
        assert clean_text("  hello  ") == "hello"

    def test_normalizes_spaces(self):
        assert clean_text("hello   world") == "hello world"

    def test_returns_none_for_empty(self):
        assert clean_text("") is None

    def test_returns_none_for_none(self):
        assert clean_text(None) is None

    def test_handles_newlines_and_tabs(self):
        assert clean_text("hello\n\t  world") == "hello world"

    def test_preserves_content(self):
        assert clean_text("Rokas Yan | Alkis") == "Rokas Yan | Alkis"


class TestParseDate:
    """Tests for parse_date()."""

    def test_iso_format(self):
        result = parse_date("2026-03-13")
        assert result is not None
        assert result.year == 2026
        assert result.month == 3
        assert result.day == 13

    def test_european_format_slash(self):
        result = parse_date("13/03/2026")
        assert result is not None
        assert result.day == 13
        assert result.month == 3

    def test_european_format_dot(self):
        result = parse_date("13.03.2026")
        assert result is not None
        assert result.day == 13
        assert result.month == 3

    def test_datetime_with_time(self):
        result = parse_date("2026-02-17 10:00")
        assert result is not None
        assert result.year == 2026
        assert result.month == 2
        assert result.day == 17

    def test_lithuanian_month_genitive(self):
        result = parse_date("2026 kovo 13")
        assert result is not None
        assert result.month == 3
        assert result.day == 13

    def test_lithuanian_month_with_markers(self):
        result = parse_date("2026 m. vasario 27 d.")
        assert result is not None
        assert result.month == 2
        assert result.day == 27

    def test_returns_none_for_none(self):
        assert parse_date(None) is None

    def test_returns_none_for_garbage(self):
        assert parse_date("not a date") is None

    def test_returns_none_for_empty(self):
        assert parse_date("") is None


class TestParseAddressComponents:
    """Tests for parse_address_components()."""

    def test_full_address_with_country(self):
        addr, city, country = parse_address_components(
            "Ozo g. 14, Vilnius, Lithuania"
        )
        assert city == "Vilnius"
        assert country == "Lithuania"

    def test_address_without_country(self):
        addr, city, country = parse_address_components(
            "Nemuno sala, Kaunas"
        )
        assert city == "Kaunas"
        assert country is None

    def test_single_part_address(self):
        addr, city, country = parse_address_components("Vilnius")
        assert city is None
        assert country is None

    def test_lithuanian_country_name(self):
        addr, city, country = parse_address_components(
            "Gedimino pr. 32, Vilnius, Lietuva"
        )
        assert country == "Lietuva"
        assert city == "Vilnius"

    def test_preserves_full_address(self):
        raw = "Ozo g. 14, Vilnius, Lithuania"
        addr, _, _ = parse_address_components(raw)
        assert addr == raw


class TestParsePerformancesFromText:
    """Tests for parse_performances_from_text()."""

    def test_iso_date_with_time(self):
        result = parse_performances_from_text(["2026-03-13 19:30"])
        assert len(result) == 1
        assert result[0]["date"] == "2026-03-13"
        assert result[0]["time"] == "19:30"

    def test_iso_date_without_time(self):
        result = parse_performances_from_text(["2026-03-13"])
        assert len(result) == 1
        assert result[0]["date"] == "2026-03-13"
        assert result[0]["time"] is None

    def test_multiple_dates(self):
        result = parse_performances_from_text([
            "2026-03-13 19:30", "2026-03-14 20:00"
        ])
        assert len(result) == 2

    def test_empty_list(self):
        result = parse_performances_from_text([])
        assert result == []


class TestParsePrice:
    """Tests for parse_price()."""

    def test_simple_price(self):
        assert parse_price("39.00") == "39.00"

    def test_price_with_euro_symbol(self):
        assert parse_price("€15.00") == "15.00"

    def test_price_with_eur_suffix(self):
        assert parse_price("15.00 EUR") == "15.00"

    def test_price_with_comma(self):
        assert parse_price("15,00") == "15.00"

    def test_returns_none_for_none(self):
        assert parse_price(None) is None

    def test_returns_none_for_text(self):
        assert parse_price("free") is None

    def test_numeric_input(self):
        assert parse_price("29.9") == "29.9"
