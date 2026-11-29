from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field

from ..core.delivery_slot import DeliverySlot
from ..core.morrisons_error import MorrisonsError


class DeliverySlotSchema(BaseModel):
    """ The JSON representation of a delivery slot.

    Times are text rather than date-times, because a date-time in JSON must name a time zone, and the shop's slots are
    in its own local time, which has none. A client that checks them against that rule would refuse every slot.

    Attributes:
        starts_at:
            When the delivery window begins, as local time with no time zone, such as "2026-11-20T10:00:00". This is how
            a slot is named to `book_delivery_slot`.
        ends_at:
            When the delivery window ends, in the same form.
        price:
            What delivery in this slot costs, in pounds. Zero if it is free, and null if the page doesn't say.
        is_available:
            Whether the slot can be booked.
        is_booked:
            Whether the trolley is booked into this slot.
    """

    starts_at: str = Field(description="Local time with no time zone, such as 2026-11-20T10:00:00.")
    ends_at: str = Field(description="Local time with no time zone, such as 2026-11-20T11:00:00.")
    price: Decimal | None
    is_available: bool
    is_booked: bool

    @classmethod
    def from_slot(cls, slot: DeliverySlot) -> Self:
        """ Creates the JSON representation of a slot. """
        return cls(
            starts_at=slot.starts_at.isoformat(),
            ends_at=slot.ends_at.isoformat(),
            price=slot.price,
            is_available=slot.is_available,
            is_booked=slot.is_booked,
        )


def parse_local_time(text: str) -> datetime:
    """ Reads a time that an agent gave, such as "2026-11-20T10:00:00".

    Args:
        text:
            A date and time in ISO 8601 form. Any time zone is ignored, as slots are in the shop's local time.

    Returns:
        The time, with no time zone.

    Raises:
        MorrisonsError: If the text isn't a date and time.
    """
    try:
        return datetime.fromisoformat(text.strip()).replace(tzinfo=None)
    except ValueError as error:
        raise MorrisonsError(f"'{text}' is not a date and time. Write it like 2026-11-20T10:00:00.") from error
