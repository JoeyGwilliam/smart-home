import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from morrisons_mcp.core.delivery_slot import DeliverySlot
from morrisons_mcp.core.morrisons_error import MorrisonsError
from morrisons_mcp.core.trolley import QuantityInTrolley, Trolley
from morrisons_mcp.server.create_server import create_server

EMPTY_TROLLEY = Trolley(
    lines=(),
    item_count=0,
    subtotal=Decimal(0),
    savings=Decimal(0),
    total=Decimal(0),
    minimum_spend=Decimal("25.00"),
    shortfall_to_minimum_spend=Decimal("25.00"),
)


class FakeShop:
    def __init__(self, failure: Exception | None = None) -> None:
        self.failure = failure
        self.added: list[tuple[str, int]] = []
        self.booked: list[datetime] = []
        self.slot_limits: tuple[datetime | None, datetime | None] | None = None

    async def list_delivery_slots(self, not_before: datetime | None, not_after: datetime | None) -> tuple[DeliverySlot, ...]:
        self.slot_limits = (not_before, not_after)
        return (DeliverySlot(datetime(2026, 11, 20, 10, 0), datetime(2026, 11, 20, 11, 0), Decimal("3.50"), True, False),)

    async def book_delivery_slot(self, starts_at: datetime) -> DeliverySlot:
        self.booked.append(starts_at)
        return DeliverySlot(starts_at, starts_at + timedelta(hours=1), Decimal("3.50"), True, True)

    async def add_to_trolley(self, product_id: str, quantity: int) -> QuantityInTrolley:
        if self.failure:
            raise self.failure
        self.added.append((product_id, quantity))
        return QuantityInTrolley(product_id, "Milk", quantity, "Buy 2 for £4", "1/2")


@asynccontextmanager
async def no_lifespan(_server: MCPServer):
    yield


async def test_offers_only_tools_that_cannot_order_when_listing_tools() -> None:
    server = create_server(FakeShop(), no_lifespan)

    tools = await server.list_tools()

    assert {tool.name for tool in tools} == {
        "search_products",
        "list_products_in_offer",
        "list_featured_offers",
        "add_to_trolley",
        "remove_from_trolley",
        "view_trolley",
        "list_delivery_slots",
        "book_delivery_slot",
        "empty_trolley",
    }


async def test_marks_searching_as_read_only_when_listing_tools() -> None:
    server = create_server(FakeShop(), no_lifespan)

    tools = {tool.name: tool for tool in await server.list_tools()}

    assert tools["search_products"].annotations.read_only_hint is True


async def test_passes_arguments_to_the_shop_when_a_tool_is_called() -> None:
    shop = FakeShop()
    server = create_server(shop, no_lifespan)

    await server.call_tool("add_to_trolley", {"product_id": "abc", "quantity": 3})

    assert shop.added == [("abc", 3)]


async def test_marks_listing_slots_as_read_only_when_listing_tools() -> None:
    server = create_server(FakeShop(), no_lifespan)

    tools = {tool.name: tool for tool in await server.list_tools()}

    assert tools["list_delivery_slots"].annotations.read_only_hint is True
    assert not tools["book_delivery_slot"].annotations or not tools["book_delivery_slot"].annotations.read_only_hint


async def test_passes_the_limits_to_the_shop_when_slots_are_listed() -> None:
    shop = FakeShop()
    server = create_server(shop, no_lifespan)

    await server.call_tool("list_delivery_slots", {"not_before": "2026-11-20T10:00:00", "not_after": "2026-11-20T14:00:00"})

    assert shop.slot_limits == (datetime(2026, 11, 20, 10, 0), datetime(2026, 11, 20, 14, 0))


async def test_gives_slot_times_as_local_times_when_slots_are_listed() -> None:
    server = create_server(FakeShop(), no_lifespan)

    result = await server.call_tool("list_delivery_slots", {})

    assert result.structured_content["result"] == [
        {"starts_at": "2026-11-20T10:00:00", "ends_at": "2026-11-20T11:00:00", "price": "3.50", "is_available": True, "is_booked": False},
    ]


async def test_passes_the_start_to_the_shop_when_a_slot_is_booked() -> None:
    shop = FakeShop()
    server = create_server(shop, no_lifespan)

    await server.call_tool("book_delivery_slot", {"starts_at": "2026-11-20T10:00:00"})

    assert shop.booked == [datetime(2026, 11, 20, 10, 0)]


async def test_tells_the_agent_the_message_when_the_shop_reports_a_problem() -> None:
    shop = FakeShop(failure=MorrisonsError("Search for it first."))
    server = create_server(shop, no_lifespan)

    with pytest.raises(ToolError, match="Search for it first."):
        await server.call_tool("add_to_trolley", {"product_id": "abc"})


async def test_declares_no_date_time_format_when_listing_tools() -> None:
    server = create_server(FakeShop(), no_lifespan)

    tools = await server.list_tools()

    # A client that checks "date-time" strictly refuses times with no time zone, which are what the shop's slots have.
    assert not any('"format"' in json.dumps([tool.input_schema, tool.output_schema]) for tool in tools if "slot" in tool.name)
