import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from .delivery_slot import DeliverySlot
from .product_card import parse_price

# Where the delivery slots page shows its slots: a table with a row for each time of day and a column for each day, whose
# cells are slots that can be chosen, or are unavailable, or already have an order placed in them.
SLOT_GRID_SELECTOR = '[data-test="slot-grid"]'

# The cell that the website marks as one that can be chosen.
SELECTABLE_SLOT_KIND = "selectable-slot"

# Runs in the browser, and gathers the text of every cell of the slot grid it is given, with no interpretation, as
# `READ_CARDS_SCRIPT` does for products. It numbers the cells that can be clicked, in a `data-slot-index` attribute, so
# that one can be found again to be clicked.
READ_SLOTS_SCRIPT = """
grid => {
    const dayLabels = [...grid.querySelectorAll('[data-test="slot-booking-header-row"] th')]
        .slice(1)
        .map(header => header.getAttribute('aria-label'));
    const slots = [];
    grid.querySelectorAll('tbody tr').forEach(row => {
        // The rows that only say "Morning" or "Afternoon" have a header that spans the whole row.
        const timeHeader = row.querySelector('th:not([colspan])');
        if (!timeHeader) return;
        row.querySelectorAll('td').forEach((cell, column) => {
            const slot = cell.querySelector('[data-test]');
            if (!slot) return;
            const index = slots.length;
            slot.setAttribute('data-slot-index', index);
            const markers = `${slot.className} ${slot.getAttribute('data-test')}`;
            slots.push({
                index,
                day_label: dayLabels[column] || null,
                time_label: timeHeader.innerText.trim(),
                kind: slot.getAttribute('data-test'),
                label: slot.getAttribute('aria-label'),
                text: slot.innerText.trim(),
                is_selected: ['aria-pressed', 'aria-selected', 'aria-checked', 'aria-current']
                    .some(name => slot.getAttribute(name) === 'true' || slot.getAttribute(name) === 'page')
                    || /selected|booked|reserved|chosen|current/i.test(markers),
            });
        });
    });
    return slots;
}
"""

_TIME_RANGE_PATTERN = re.compile(r"(\d{1,2})[:.](\d{2})\s*(?:-|–|to)\s*(\d{1,2})[:.](\d{2})")
_DAY_PATTERN = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?\b")
_MONTH_NAMES = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_FREE_PATTERN = re.compile(r"\bfree\b", re.IGNORECASE)


@dataclass(frozen=True)
class RawSlot:
    """ The text of one cell of the slot grid, exactly as `READ_SLOTS_SCRIPT` found it.

    Attributes:
        index:
            Which of the grid's cells this is, which is how it is found again to be clicked.
        day_label:
            The heading of the cell's column, such as "Thursday, 19th November 2026", or None if it has none.
        time_label:
            The heading of the cell's row, such as "05:30 - 06:30".
        kind:
            What the website calls the sort of cell it is, such as "selectable-slot" for one that can be chosen,
            "unavailable-slot" for a full one, or "ordered-slot" for one that already has an order placed in it.
        label:
            The cell's label for screen readers, or None if it has none. It may hold the price.
        text:
            What the cell shows, such as "£2.50", "Free", or "-" for an unavailable one.
        is_selected:
            Whether the cell shows itself as the slot that the trolley is booked into.
    """

    index: int
    time_label: str
    kind: str
    day_label: str | None = None
    label: str | None = None
    text: str = ""
    is_selected: bool = False


def parse_delivery_slot(raw_slot: RawSlot, today: date) -> DeliverySlot | None:
    """ Understands a cell of the slot grid.

    Args:
        raw_slot:
            The cell, as read from the page.
        today:
            The date today in the shop's local time. A day that is given without a year is taken to be in this year, or
            in the next one if that has already passed.

    Returns:
        The slot it shows, or None if its headings don't give both a day and a time range, so it isn't a slot.
    """
    time_range = _TIME_RANGE_PATTERN.search(raw_slot.time_label)
    day = _find_day(raw_slot.day_label or "", today)
    if time_range is None or day is None:
        return None

    start_hour, start_minute, end_hour, end_minute = (int(group) for group in time_range.groups())
    starts_at = datetime.combine(day, time(start_hour, start_minute))
    ends_at = datetime.combine(day, time(end_hour, end_minute))
    if ends_at <= starts_at:
        # A window that runs past midnight ends on the next day.
        ends_at += timedelta(days=1)

    price_text = f"{raw_slot.label or ''} {raw_slot.text}"
    is_available = raw_slot.kind == SELECTABLE_SLOT_KIND
    return DeliverySlot(
        starts_at=starts_at,
        ends_at=ends_at,
        price=Decimal(0) if _FREE_PATTERN.search(price_text) else parse_price(price_text),
        is_available=is_available,
        is_booked=raw_slot.is_selected,
    )


def _find_day(description: str, today: date) -> date | None:
    """ Finds a day such as "19th November 2026", "20 November" or "Thu 20 Nov" in text. """
    for day_number, month_name, year in _DAY_PATTERN.findall(description):
        month_prefix = month_name[:3].lower()
        if month_prefix not in _MONTH_NAMES:
            continue
        month = _MONTH_NAMES.index(month_prefix) + 1
        try:
            if year:
                return date(int(year), month, int(day_number))
            day = date(today.year, month, int(day_number))
        except ValueError:
            continue
        return day if day >= today else day.replace(year=today.year + 1)
    return None
