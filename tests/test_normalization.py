from app.services.normalization import parse_date, parse_number, slugify


def test_slugify():
    assert slugify("Deal Value ($)") == "deal_value"


def test_parse_number():
    assert parse_number("$12,500.75") == 12500.75
    assert parse_number("18%") == 18.0
    assert parse_number("") is None


def test_parse_date():
    assert parse_date("2026-08-30") == "2026-08-30"
    assert parse_date("08/30/2026") == "2026-08-30"
