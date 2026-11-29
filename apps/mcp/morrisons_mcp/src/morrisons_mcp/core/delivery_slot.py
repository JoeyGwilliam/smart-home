from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class DeliverySlot:
    """ A time at which Morrisons offers to deliver the trolley, as shown on its delivery slots page.

    Attributes:
        starts_at:
            When the delivery window begins, in the shop's own local time, so it has no time zone. This is how a slot
            is named when it is booked.
        ends_at:
            When the delivery window ends, in the shop's own local time.
        price:
            What delivery in this slot costs, in pounds. Zero if it is free, and None if the page doesn't say.
        is_available:
            Whether the slot can be booked. A slot that is full, or too soon to be arranged, is not available.
        is_booked:
            Whether this is the slot that the trolley is currently booked into.
    """

    starts_at: datetime
    ends_at: datetime
    price: Decimal | None
    is_available: bool
    is_booked: bool
