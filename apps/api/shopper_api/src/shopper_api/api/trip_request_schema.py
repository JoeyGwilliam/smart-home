from datetime import datetime
from typing import Self

from morrisons_mcp.core.purchase_history import MAXIMUM_ORDER_COUNT
from pydantic import BaseModel, ConfigDict, Field, model_validator

from shopper_api.core.claude_settings import DEFAULT_PAST_ORDER_COUNT, ClaudeEffort, ClaudeModel, ClaudeSettings
from shopper_api.core.delivery_window import DeliveryWindow

# Long enough for any list of likes and dislikes, and short enough that it can't crowd out the shopping list. The
# page allows the same.
_MAXIMUM_PREFERENCES_LENGTH = 2000


class TripRequestSchema(BaseModel):
    """ The JSON representation of a request to fill the Morrisons trolley from the shopping list.

    Attributes:
        model:
            The model that should do the shopping.
        effort:
            How hard the model should think.
        preferences:
            How the household likes to shop, in its own words, for Claude to follow when choosing products. Empty if
            it has none.
        past_order_count:
            How many of the household's latest Morrisons orders Claude should learn from. Zero for none.
        starts_from_current_trolley:
            Whether Claude should keep what the trolley already holds and only add what is missing, rather than the
            trolley being emptied first.
        deliver_from:
            The earliest that the household will accept a delivery to begin, as a local time with no time zone, such as
            "2026-11-20T10:00". Null to book no delivery slot. If given, so must `deliver_until` be.
        deliver_until:
            The latest that the household will accept a delivery to end, in the same form. Later than `deliver_from`.
    """
    model_config = ConfigDict(extra="forbid")

    model: ClaudeModel = ClaudeModel.SONNET
    effort: ClaudeEffort = ClaudeEffort.MEDIUM
    preferences: str = Field(default="", max_length=_MAXIMUM_PREFERENCES_LENGTH)
    past_order_count: int = Field(default=DEFAULT_PAST_ORDER_COUNT, ge=0, le=MAXIMUM_ORDER_COUNT)
    starts_from_current_trolley: bool = False
    deliver_from: datetime | None = None
    deliver_until: datetime | None = None

    @model_validator(mode="after")
    def _require_a_whole_delivery_window(self) -> Self:
        if (self.deliver_from is None) != (self.deliver_until is None):
            raise ValueError("deliver_from and deliver_until must be given together.")
        if self.deliver_from and self.deliver_until and self.deliver_until <= self.deliver_from:
            raise ValueError("deliver_until must be later than deliver_from.")
        if self.deliver_from and (self.deliver_from.tzinfo or self.deliver_until.tzinfo):
            raise ValueError("Delivery times are local times, so they must not have a time zone.")
        return self

    def to_claude_settings(self) -> ClaudeSettings:
        """ Gathers how Claude should shop.

        Returns:
            The settings.
        """
        delivery_window = DeliveryWindow(self.deliver_from, self.deliver_until) if self.deliver_from else None
        return ClaudeSettings(
            model=self.model,
            effort=self.effort,
            preferences=self.preferences.strip(),
            past_order_count=self.past_order_count,
            starts_from_current_trolley=self.starts_from_current_trolley,
            delivery_window=delivery_window,
        )
