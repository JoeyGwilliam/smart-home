from datetime import date, datetime
from decimal import Decimal

from morrisons_mcp.core.delivery_slot import DeliverySlot
from morrisons_mcp.core.slot_button import RawSlot, parse_delivery_slot

THURSDAY = "Thursday, 19th November 2026"


def test_reads_every_field_when_parsing_a_slot_that_can_be_chosen() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="05:30 - 06:30", kind="selectable-slot", label="£2.50", text="£2.50")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert slot == DeliverySlot(
        starts_at=datetime(2026, 11, 19, 5, 30),
        ends_at=datetime(2026, 11, 19, 6, 30),
        price=Decimal("2.50"),
        is_available=True,
        is_booked=False,
    )


def test_reads_the_price_from_the_label_when_the_slot_is_a_green_one() -> None:
    label = "A green slot for a more environmentally friendly delivery. £3.00"
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="06:00 - 07:00", kind="selectable-slot", label=label, text="£3.00")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert slot.price == Decimal("3.00")


def test_prices_the_slot_at_nothing_when_it_says_free() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="06:00 - 07:00", kind="selectable-slot", label="Free", text="Free")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert slot.price == Decimal(0)


def test_marks_slot_unavailable_when_the_website_calls_it_unavailable() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="05:30 - 06:30", kind="unavailable-slot", label="unavailable", text="-")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert not slot.is_available
    assert slot.price is None


def test_marks_slot_unavailable_when_an_order_has_been_placed_in_it() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="05:30 - 06:30", kind="ordered-slot", label="order placed")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert not slot.is_available


def test_marks_slot_booked_when_its_cell_is_selected() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="05:30 - 06:30", kind="selected-slot", is_selected=True)

    slot = parse_delivery_slot(raw_slot, today=date(2026, 11, 18))

    assert slot.is_booked


def test_takes_the_next_year_when_the_day_has_no_year_and_has_already_passed() -> None:
    raw_slot = RawSlot(index=0, day_label="Friday 2 January", time_label="10:00 - 11:00", kind="selectable-slot")

    slot = parse_delivery_slot(raw_slot, today=date(2026, 12, 30))

    assert slot.starts_at == datetime(2027, 1, 2, 10, 0)


def test_finds_no_slot_when_the_row_has_no_time_range() -> None:
    raw_slot = RawSlot(index=0, day_label=THURSDAY, time_label="Morning", kind="selectable-slot")

    assert parse_delivery_slot(raw_slot, today=date(2026, 11, 18)) is None


def test_finds_no_slot_when_the_column_has_no_day() -> None:
    raw_slot = RawSlot(index=0, time_label="05:30 - 06:30", kind="selectable-slot")

    assert parse_delivery_slot(raw_slot, today=date(2026, 11, 18)) is None
