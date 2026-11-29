from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DeliveryWindow:
    """ The times between which the household is happy to have its shopping delivered.

    Both times are the household's local time, which is also the time that Morrisons shows its slots in, so they have no
    time zone.

    Attributes:
        starts_at:
            The earliest that a delivery may begin.
        ends_at:
            The latest that a delivery may end. Later than `starts_at`.
    """

    starts_at: datetime
    ends_at: datetime

    def __post_init__(self) -> None:
        if self.ends_at <= self.starts_at:
            raise ValueError("A delivery window must end after it starts.")
