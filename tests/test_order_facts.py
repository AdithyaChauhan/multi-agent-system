"""The one clock and the order facts every order reply carries (Phase 6, causes 4 and 5)."""

from datetime import date, datetime, timezone

import pytest

from app.core import clock
from app.core.order_facts import date_line, is_late, return_window, status_key

TODAY = date(2026, 11, 26)  # tests/conftest.py freezes the clock here


def test_the_clock_is_frozen_by_app_today(monkeypatch):
    assert clock.today() == TODAY
    monkeypatch.setenv("APP_TODAY", "2027-01-05")
    assert clock.today() == date(2027, 1, 5)


def test_the_clock_runs_without_app_today(monkeypatch):
    monkeypatch.delenv("APP_TODAY")
    assert clock.now().tzinfo == clock.IST


def test_stored_timestamps_become_dates_in_india():
    # 20:00 UTC is 01:30 the next day in India; naive timestamps are UTC.
    assert clock.local_date(datetime(2026, 11, 25, 20, 0)) == date(2026, 11, 26)
    assert clock.local_date(datetime(2026, 11, 25, 20, 0, tzinfo=timezone.utc)) == date(2026, 11, 26)
    assert clock.local_date("2026-11-25T10:00:00") == date(2026, 11, 25)
    assert clock.local_date(None) is None


def test_day_text_doesnt_follow_the_locale():
    assert clock.day_text(date(2026, 12, 4)) == "4 Dec 2026"


@pytest.mark.parametrize(
    "raw,key",
    [
        ("In Transit", "in_transit"),
        ("in transit", "in_transit"),
        ("in-transit", "in_transit"),
        ("canceled", "cancelled"),
        ("Delivered", "delivered"),
        ("lost", "lost"),
        (None, ""),
    ],
)
def test_one_status_list(raw, key):
    assert status_key(raw) == key


@pytest.mark.parametrize(
    "delivered,expected",
    [
        (date(2026, 11, 18), "It was delivered on 18 Nov 2026. It can be returned until 18 Dec 2026 (22 days left)."),
        (date(2026, 10, 28), "It was delivered on 28 Oct 2026. It can be returned until 27 Nov 2026 (1 day left)."),
        (
            date(2026, 10, 27),
            "It was delivered on 27 Oct 2026. It can be returned until 26 Nov 2026 (today is the last day).",
        ),
        (date(2026, 10, 1), "It was delivered on 1 Oct 2026. The 30-day return window closed on 31 Oct 2026."),
    ],
)
def test_return_window(delivered, expected):
    assert date_line({"status": "delivered", "delivered_at": delivered}) == expected


def test_no_dates_no_claims():
    assert return_window({"status": "delivered"}) is None
    assert date_line({"status": "shipped"}) == ""
    assert date_line({"status": "cancelled", "ordered_at": TODAY}) == ""
    assert date_line({"status": "processing"}) == "It hasn't shipped yet, so it can still be cancelled."


def test_late_only_while_on_its_way():
    assert is_late({"status": "shipped", "expected_at": date(2026, 11, 25)})
    assert not is_late({"status": "shipped", "expected_at": TODAY})
    assert not is_late({"status": "delivered", "expected_at": date(2026, 11, 1)})
    assert date_line({"status": "In Transit", "expected_at": date(2026, 11, 27)}) == "It's expected by 27 Nov 2026."
