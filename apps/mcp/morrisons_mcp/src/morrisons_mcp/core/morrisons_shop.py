import asyncio
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from urllib.parse import quote_plus, urlsplit

from playwright.async_api import Locator, Page, Request, Response
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from .morrisons_browser import DELIVERY_BUTTON, SHOP_URL, MorrisonsBrowser
from .delivery_slot import DeliverySlot
from .morrisons_error import MorrisonsError
from .product import Product
from .product_card import (
    CARD_SELECTOR,
    READ_CARDS_SCRIPT,
    RawCard,
    parse_price,
    parse_product,
    parse_trolley_line,
)
from .purchase_history import (
    COMPLETED_ORDERS_QUERY,
    MAXIMUM_ORDER_COUNT,
    ORDER_LINES_QUERY,
    PurchaseHistory,
    combine_orders,
    read_order_ids,
)
from .slot_button import READ_SLOTS_SCRIPT, SLOT_GRID_SELECTOR, RawSlot, parse_delivery_slot
from .trolley import QuantityInTrolley, Trolley

_PRODUCT_ID_PATTERN = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_OFFER_PATH_PATTERN = re.compile(r"/offers/[\w-]+/[\w-]+")
_LOG_IN_PATTERN = re.compile(r"^\s*log in\s*$", re.IGNORECASE)

# Results appear as the page is scrolled, so reading them all takes a few scrolls. This stops it for pages that never
# run out.
_MAXIMUM_SCROLLS = 12
_SCROLL_PIXELS = 1600

_RESULTS_TIMEOUT_MILLISECONDS = 12_000

_SLOTS_TIMEOUT_MILLISECONDS = 15_000
_SLOT_CONFIRMATION_TIMEOUT_MILLISECONDS = 3_000
_SLOT_RESERVATION_TIMEOUT_MILLISECONDS = 10_000

# What the slots page says, instead of its grid, to a logged-in account whose delivery place is only a postcode.
_ADDRESS_NOT_SAVED_TEXT = "Your address is not saved"

# Booking a slot is a POST to this path, which Morrisons answers with this status, and a redirect of the page to its
# login, when the login is only a "soft" one that was remembered, rather than a "hard" one from entering the password.
_SLOT_RESERVATION_PATH = "/api/ecomslots/v1/slots/reservation"
_UNAUTHORIZED_STATUS = 401

# The slots page shows a week at a time, so this is how many weeks ahead slots are read from.
_MAXIMUM_SLOT_PAGES = 3
_CONFIRM_SLOT_PATTERN = re.compile(r"^\s*(book|reserve|confirm)( this| your)?( delivery)?( slot)?\s*$", re.IGNORECASE)

# How long to wait for a product's card to show the quantity that was set: this many looks, this far apart.
_QUANTITY_POLLS = 15
_QUANTITY_POLL_MILLISECONDS = 200

_LAYOUT_SWITCH_ATTEMPTS = 4
_LAYOUT_SWITCH_TIMEOUT_MILLISECONDS = 3_000

# More lines than any trolley will have, so that emptying one can't go on forever if a removal doesn't take.
_MAXIMUM_TROLLEY_LINES = 200

# Headers of the website's own requests that the browser works out for itself, and won't let a script set.
_HEADERS_THE_BROWSER_SETS = frozenset({
    "accept-encoding", "accept-language", "connection", "content-length", "cookie", "host", "origin", "referer",
    "user-agent",
})

# Runs in the page, so that the request carries the page's login like the website's own requests do. Gives the HTTP
# status and the answer, which is null if it wasn't JSON.
_ASK_GRAPHQL_SCRIPT = """
async ([query, variables, headers]) => {
    const response = await fetch('/graphql', {
        method: 'POST',
        headers,
        credentials: 'same-origin',
        body: JSON.stringify({ query, variables }),
    });
    const text = await response.text();
    try {
        return [response.status, JSON.parse(text)];
    } catch {
        return [response.status, null];
    }
}
"""


class MorrisonsShop:
    """ Everything that can be done at the Morrisons online grocery shop short of ordering: finding products and offers,
    filling or emptying a trolley, booking a delivery slot for it, and reading what a logged-in account has bought
    before. There is deliberately no way to check out or pay, from here or from the browser underneath it.

    Each method drives a real browser page, so each takes a few seconds, and only one runs at a time.
    """

    def __init__(self, browser: MorrisonsBrowser) -> None:
        """ Prepares the shop. The browser is only started when something is first done.

        Args:
            browser:
                The browser to shop with. It keeps the trolley between calls.
        """
        self._browser = browser
        # Only one thing at a time may drive the page, as every action depends on what page it is on.
        self._page_in_use = asyncio.Lock()
        # Where each product was last seen, so that a product found by one search can be added by a later call.
        self._pages_where_products_were_seen: dict[str, str] = {}

    async def search_products(self, query: str, only_on_offer: bool = False, limit: int = 12) -> tuple[Product, ...]:
        """ Searches the shop for products, most relevant first.

        Args:
            query:
                What to search for, as a shopper would type it, such as "semi skimmed milk".
            only_on_offer:
                Whether to leave out everything that has no offer on it.
            limit:
                The most products to return. The shop may have fewer matches than that.

        Returns:
            The matching products, or none if nothing matches.
        """
        url = f"{SHOP_URL}/search?q={quote_plus(query)}" + ("&boolean=onOffer" if only_on_offer else "")
        return await self._list_products_on(url, limit)

    async def list_products_in_offer(self, offer_path: str, limit: int = 24) -> tuple[Product, ...]:
        """ Lists everything that an offer applies to, such as every milk in "Buy 2 for £4".

        Args:
            offer_path:
                Where the offer is, as given by `Product.offer_path`, such as "/offers/buy-2-for-4/1010745997".
            limit:
                The most products to return.

        Returns:
            The products in the offer.

        Raises:
            MorrisonsError: If the path isn't an offer's.
        """
        if not _OFFER_PATH_PATTERN.fullmatch(offer_path):
            raise MorrisonsError(f"'{offer_path}' is not an offer's path. Use the offer_path of a product.")
        return await self._list_products_on(f"{SHOP_URL}{offer_path}", limit)

    async def list_featured_offers(self, limit: int = 24) -> tuple[Product, ...]:
        """ Lists products from the shop's offers page, which is what Morrisons is promoting at the moment.

        Args:
            limit:
                The most products to return.

        Returns:
            Products that have an offer on them.
        """
        return await self._list_products_on(f"{SHOP_URL}/promotions", limit)

    async def add_to_trolley(self, product_id: str, quantity: int = 1) -> QuantityInTrolley:
        """ Puts more of a product in the trolley. Nothing is ordered. Only the product is looked at, which is quick;
        the whole trolley is read with `view_trolley`.

        Args:
            product_id:
                The `Product.id` of a product from a recent search or offer list.
            quantity:
                How many more to add. At least 1.

        Returns:
            How many of the product are in the trolley afterwards, with its offer and progress towards it.

        Raises:
            MorrisonsError: If the product can't be found again, or the shop won't hold as many as were asked for.
        """
        if quantity < 1:
            raise MorrisonsError("The quantity to add must be at least 1.")
        return await self._change_quantity(product_id, quantity)

    async def remove_from_trolley(self, product_id: str, quantity: int | None = None) -> QuantityInTrolley:
        """ Takes some or all of a product out of the trolley. Does nothing if the product isn't in it.

        Args:
            product_id:
                The product's id, from `Product.id` or from a line of the trolley.
            quantity:
                How many to take out, or None to take out every one. Taking out more than there are leaves none.

        Returns:
            How many of the product are in the trolley afterwards, which is none unless it was only partly taken out.
        """
        return await self._change_quantity(product_id, None if quantity is None else -quantity)

    async def empty_trolley(self) -> Trolley:
        """ Takes everything out of the trolley.

        Returns:
            The empty trolley.
        """
        async with self._page_in_use:
            page = await self._browser.open_page()
            await self._open_trolley_page(page)
            # Each removal redraws the page, so the first card is taken again until none are left.
            for _ in range(_MAXIMUM_TROLLEY_LINES):
                first_card = page.locator(CARD_SELECTOR).first
                if await first_card.count() == 0:
                    break
                await self._set_quantity(page, first_card, await _read_quantity(first_card), 0)
            await self._browser.save_state()
            return await self._read_trolley(page)

    async def view_trolley(self) -> Trolley:
        """ Reads what is in the trolley, with the savings from offers and what it would cost.

        Returns:
            The trolley.
        """
        async with self._page_in_use:
            return await self._read_trolley(await self._browser.open_page())

    async def list_delivery_slots(
            self, not_before: datetime | None = None, not_after: datetime | None = None,
    ) -> tuple[DeliverySlot, ...]:
        """ Lists the delivery slots that can be booked at Morrisons for the delivery address, soonest first, for the next
        few weeks. What is available depends on the address and the time, so it is worth reading again after either
        changes.

        Args:
            not_before:
                Leave out slots that start earlier than this, in the shop's local time. None for no limit.
            not_after:
                Leave out slots that end later than this, in the shop's local time. None for no limit.

        Returns:
            The slots that can be booked and fit those limits. None if there are none.

        Raises:
            MorrisonsError: If the page shows no slots at all, because the website has changed.
        """
        async with self._page_in_use:
            page = await self._browser.open_page()
            await self._open_slots_page(page)
            slots: dict[datetime, DeliverySlot] = {}
            for _ in range(_MAXIMUM_SLOT_PAGES):
                for _raw_slot, slot in await self._read_visible_slots(page):
                    slots.setdefault(slot.starts_at, slot)
                if not await self._show_next_days(page):
                    break

            wanted_slots = (
                slot for slot in slots.values()
                if slot.is_available
                and (not_before is None or slot.starts_at >= not_before)
                and (not_after is None or slot.ends_at <= not_after)
            )
            return tuple(sorted(wanted_slots, key=lambda slot: slot.starts_at))

    async def book_delivery_slot(self, starts_at: datetime) -> DeliverySlot:
        """ Books the trolley into the delivery slot that begins at a time, replacing any slot it was booked into. This
        holds the time for the trolley, and nothing is ordered or paid for.

        Args:
            starts_at:
                When the slot begins, as given by `DeliverySlot.starts_at`.

        Returns:
            The slot, as it is once booked.

        Raises:
            MorrisonsError: If no slot begins then, or it is no longer available, or the shop doesn't confirm the booking.
        """
        async with self._page_in_use:
            page = await self._browser.open_page()
            wanted_slot = await self._find_slot(page, starts_at)
            if wanted_slot is None:
                raise MorrisonsError(
                    f"There is no delivery slot starting at {starts_at:%A %d %B %H:%M}. "
                    "Use a starts_at from list_delivery_slots."
                )
            raw_slot, slot = wanted_slot
            if not slot.is_available:
                raise MorrisonsError("That delivery slot is no longer available. Choose another from list_delivery_slots.")

            await self._choose_slot(page, raw_slot)
            await self._browser.save_state()

            # Read from the website again, rather than trusting the click, to know that the booking was kept.
            booked_slot = await self._find_slot(page, starts_at)
            if booked_slot is None or not booked_slot[1].is_booked:
                raise MorrisonsError(
                    "The shop didn't confirm that the slot was booked. Check with list_delivery_slots, and try again."
                )
            return booked_slot[1]

    async def is_logged_in(self) -> bool:
        """ Finds out whether the shop is being used with a Morrisons account, rather than as a guest. A person logs in
        with `MorrisonsBrowser.let_person_log_in`.

        Returns:
            True if a person has logged in and the shop still accepts that login.
        """
        async with self._page_in_use:
            page = await self._browser.open_page()
            await page.goto(SHOP_URL, wait_until="domcontentloaded")
            # A guest is offered a button that says just "Log in". The header is drawn after the page loads, so it is
            # waited for by the delivery button that it always has.
            await page.locator(DELIVERY_BUTTON).wait_for()
            log_in_button = page.locator('[data-test="login-dropdown-button"]', has_text=_LOG_IN_PATTERN)
            return await log_in_button.count() == 0

    async def read_purchase_history(self, order_count: int) -> PurchaseHistory:
        """ Reads what the account bought in its latest completed orders. Only reads: nothing about any order changes.

        Args:
            order_count:
                How many of the latest orders to read. Anything above `MAXIMUM_ORDER_COUNT` reads that many, and zero or
                less reads none.

        Returns:
            What was bought in them. It covers fewer orders if the account has fewer, and none for a guest.

        Raises:
            MorrisonsError: If the website doesn't give the orders as expected, because it has changed.
        """
        order_count = min(order_count, MAXIMUM_ORDER_COUNT)
        if order_count <= 0 or not await self.is_logged_in():
            return PurchaseHistory(0, ())

        async with self._page_in_use:
            page = await self._browser.open_page()
            # The website only answers GraphQL that is sent with the headers that its own pages send, which include a
            # token for the session, so they are copied from the first request that the shop's home page makes.
            async with page.expect_request(_is_graphql_request) as website_request:
                await page.goto(SHOP_URL, wait_until="domcontentloaded")
            headers = {
                name: value for name, value in (await website_request.value).headers.items()
                if name not in _HEADERS_THE_BROWSER_SETS and not name.startswith("sec-")
            }

            completed_orders = await _ask_graphql(page, headers, COMPLETED_ORDERS_QUERY, {"first": order_count})
            order_details = [
                await _ask_graphql(page, headers, ORDER_LINES_QUERY, {"orderId": order_id})
                for order_id in read_order_ids(completed_orders)
            ]
            return combine_orders(order_details)

    async def _list_products_on(self, url: str, limit: int) -> tuple[Product, ...]:
        async with self._page_in_use:
            page = await self._browser.open_page()
            await page.goto(url, wait_until="domcontentloaded")
            if not await self._wait_for_products(page):
                return ()

            products: dict[str, Product] = {}
            for _ in range(_MAXIMUM_SCROLLS):
                for raw_card in await self._read_cards(page):
                    products.setdefault(raw_card.id, parse_product(raw_card))
                if len(products) >= limit:
                    break
                scrolled_from = await page.evaluate("window.scrollY")
                await page.mouse.wheel(0, _SCROLL_PIXELS)
                await page.wait_for_timeout(500)
                if await page.evaluate("window.scrollY") == scrolled_from:
                    break

            # The URL after loading is where these products can be found again, as the website may have redirected.
            for product_id in products:
                self._pages_where_products_were_seen[product_id] = page.url
            return tuple(products.values())[:limit]

    @staticmethod
    async def _open_slots_page(page: Page) -> None:
        """ Opens the delivery slots page, showing the first days, once its grid of slots has been drawn. """
        await page.goto(f"{SHOP_URL}/delivery/home/slots", wait_until="domcontentloaded")
        try:
            await page.locator(SLOT_GRID_SELECTOR).wait_for(timeout=_SLOTS_TIMEOUT_MILLISECONDS)
        except PlaywrightTimeoutError as error:
            if await page.get_by_text(_ADDRESS_NOT_SAVED_TEXT).count():
                raise MorrisonsError(
                    "Morrisons offers no delivery slots because the logged-in account has no saved delivery address, "
                    "only a postcode. A person must add the delivery address to the account on the Morrisons website "
                    "(Book a slot, then Add address). Nothing here changes an account's addresses. Don't try again "
                    "until that is done."
                ) from error
            raise MorrisonsError(
                "The delivery slots page shows no slots. Morrisons may have none to offer for the delivery address, or "
                "the website may have changed."
            ) from error

    @staticmethod
    async def _read_visible_slots(page: Page) -> list[tuple[RawSlot, DeliverySlot]]:
        """ Reads the slots in the days that the page shows, each as the cell it is in and what it means. """
        raw_slots = [RawSlot(**fields) for fields in await page.locator(SLOT_GRID_SELECTOR).evaluate(READ_SLOTS_SCRIPT)]
        today = date.today()
        slots = [(raw_slot, parse_delivery_slot(raw_slot, today)) for raw_slot in raw_slots]
        return [(raw_slot, slot) for raw_slot, slot in slots if slot is not None]

    @staticmethod
    async def _show_next_days(page: Page) -> bool:
        """ Moves the slots page on to the next days, and says whether there were any. """
        next_days_button = page.get_by_role("button", name="Show next days")
        if await next_days_button.count() == 0 or not await next_days_button.first.is_enabled():
            return False

        first_day_selector = '[data-test="slot-booking-header-row"] th:nth-child(2)'
        first_day = await page.locator(first_day_selector).get_attribute("aria-label")
        await next_days_button.first.click()
        try:
            await page.wait_for_function(
                "([selector, firstDay]) => document.querySelector(selector)?.getAttribute('aria-label') !== firstDay",
                arg=[first_day_selector, first_day],
                timeout=_SLOTS_TIMEOUT_MILLISECONDS,
            )
        except PlaywrightTimeoutError:
            # The days didn't change, so there are no more to see.
            return False
        return True

    async def _find_slot(self, page: Page, starts_at: datetime) -> tuple[RawSlot, DeliverySlot] | None:
        """ Opens the slots page and looks through the next few weeks for the slot that begins at a time. The page is
        left showing the days that the slot is in, so that its cell can be clicked.
        """
        await self._open_slots_page(page)
        for _ in range(_MAXIMUM_SLOT_PAGES):
            for raw_slot, slot in await self._read_visible_slots(page):
                if slot.starts_at == starts_at:
                    return raw_slot, slot
            if not await self._show_next_days(page):
                break
        return None

    async def _choose_slot(self, page: Page, raw_slot: RawSlot) -> None:
        """ Presses a slot's cell, and confirms it if the website asks to.

        Raises:
            MorrisonsError: If Morrisons refuses the booking because the login is too old to book with.
        """
        try:
            async with page.expect_response(_is_slot_reservation, timeout=_SLOT_RESERVATION_TIMEOUT_MILLISECONDS) as reservation:
                await page.locator(f'[data-slot-index="{raw_slot.index}"]').click()
                await self._confirm_slot_if_asked(page)
        except PlaywrightTimeoutError:
            # No booking was seen being sent, so the caller finds out whether it was kept by reading the slots again.
            return

        if (await reservation.value).status == _UNAUTHORIZED_STATUS:
            raise MorrisonsError(
                "Morrisons refused to book the slot because the shop is only 'softly' logged in: it lets a remembered "
                "login browse and fill a trolley, but wants the password entered again to book a delivery slot. "
                "Booking will fail for every slot until a person logs in again with the Log in button on the shopping "
                "list page. Don't try other slots."
            )

    @staticmethod
    async def _confirm_slot_if_asked(page: Page) -> None:
        """ Presses the button that confirms a slot, for a website that asks to once a slot is chosen. """
        confirm_button = page.get_by_role("button", name=_CONFIRM_SLOT_PATTERN).first
        try:
            await confirm_button.click(timeout=_SLOT_CONFIRMATION_TIMEOUT_MILLISECONDS)
        except PlaywrightTimeoutError:
            # Not asked, which is normal: the website may book the slot as soon as it is chosen.
            pass

    async def _change_quantity(self, product_id: str, change: int | None) -> QuantityInTrolley:
        """ Changes how many of a product are in the trolley by `change`, or takes them all out if it is None. The result
        is read from the product's own card, rather than from the whole trolley, which takes longer to read the more it
        holds.
        """
        if not _PRODUCT_ID_PATTERN.fullmatch(product_id):
            raise MorrisonsError(f"'{product_id}' is not a product id. Use the id of a product from a search.")

        async with self._page_in_use:
            page = await self._browser.open_page()
            is_removing = change is None or change < 0
            card = page.locator(f'[data-test="fop-wrapper:{product_id}"]').first
            # A product being removed is always in the trolley, whereas one being added is only known from where it
            # was found.
            if is_removing:
                await self._open_trolley_page(page)
            else:
                url = self._pages_where_products_were_seen.get(product_id)
                if url is None:
                    raise MorrisonsError("That product hasn't been seen yet. Search for it first, then add it.")
                # The page is often still the one that the previous product was added on, with this product on it too.
                if page.url != url or await card.count() == 0:
                    await page.goto(url, wait_until="domcontentloaded")
                    await self._wait_for_products(page)

            if await card.count() == 0:
                if is_removing:
                    return QuantityInTrolley(product_id, "", 0, None, None)
                raise MorrisonsError("The product is no longer on the page where it was found. Search for it again.")

            quantity_before = await _read_quantity(card)
            wanted_quantity = 0 if change is None else max(0, quantity_before + change)
            await self._set_quantity(page, card, quantity_before, wanted_quantity)
            await self._browser.save_state()

            quantity_after = await _wait_for_quantity(card, wanted_quantity)
            if quantity_after != wanted_quantity:
                raise MorrisonsError(
                    f"The shop only allowed {quantity_after} of that product in the trolley, not {wanted_quantity}. "
                    "It limits how many of some products can be bought."
                )
            return await _read_quantity_in_trolley(card, product_id, quantity_after)

    async def _set_quantity(self, page: Page, card: Locator, quantity_before: int, wanted_quantity: int) -> None:
        if wanted_quantity == quantity_before:
            return

        if quantity_before == 0:
            await self._click_and_wait_for_trolley_update(page, card.locator('[data-test="counter-button"]'))
            quantity_before = 1
        if wanted_quantity != quantity_before:
            quantity_box = card.locator('[data-test="quantity-in-basket"]')
            async with page.expect_response(_is_trolley_update):
                await quantity_box.fill(str(wanted_quantity))
                await quantity_box.press("Enter")

    @staticmethod
    async def _click_and_wait_for_trolley_update(page: Page, button: Locator) -> None:
        async with page.expect_response(_is_trolley_update):
            await button.click()

    async def _open_trolley_page(self, page: Page) -> None:
        """ Goes to the trolley page, in the list layout that shows what each product is. """
        await page.goto(f"{SHOP_URL}/basket", wait_until="domcontentloaded")
        await page.locator('[data-test="basket-page-header"]').wait_for()

        is_empty = await page.get_by_text("Your trolley is empty").count() > 0
        if is_empty:
            return

        visible_title = page.locator('[data-test="fop-title"]:visible')
        visible_tile = page.locator('[data-test^="tile-fop-wrapper:"]:visible')
        await visible_title.or_(visible_tile).first.wait_for()
        # The website remembers the layout from last time, and only the tile layout has a button to change it. A click
        # before the page has finished loading is ignored, so the click is repeated until the layout changes.
        for _ in range(_LAYOUT_SWITCH_ATTEMPTS):
            if await visible_title.count() > 0:
                return
            await page.locator('[data-test="toggle-list-button"]').click()
            try:
                await visible_title.first.wait_for(timeout=_LAYOUT_SWITCH_TIMEOUT_MILLISECONDS)
            except PlaywrightTimeoutError:
                # The click was ignored, so go round again and click again.
                continue
        raise MorrisonsError("The trolley page won't show what is in the trolley. The website may have changed.")

    async def _read_trolley(self, page: Page) -> Trolley:
        await self._open_trolley_page(page)

        # The minimum spend notice is only shown while the trolley is under the minimum, so its absence means none is due.
        minimum_spend = await _read_optional_amount(page, "checkout-threshold")
        lines = tuple(parse_trolley_line(card) for card in await self._read_cards(page))
        if not lines:
            return Trolley((), 0, Decimal(0), Decimal(0), Decimal(0), minimum_spend, minimum_spend)

        subtotal_text = await page.locator('[data-test="summary-items"]').inner_text()
        item_count = int(re.search(r"\d+", subtotal_text).group())
        subtotal = parse_price(subtotal_text)
        savings = await _read_optional_amount(page, "summary-savings-amount")
        total = parse_price(await page.locator('[data-test="summary-total-amount"]').inner_text())
        return Trolley(
            lines=lines,
            item_count=item_count,
            subtotal=subtotal,
            savings=savings,
            total=total,
            minimum_spend=minimum_spend,
            shortfall_to_minimum_spend=max(Decimal(0), minimum_spend - total),
        )

    @staticmethod
    async def _wait_for_products(page: Page) -> bool:
        """ Waits for a page of products to show something, and says whether it showed any products. """
        first_card = page.locator(CARD_SELECTOR).first
        no_products_message = page.get_by_text("there are no products")
        try:
            await first_card.or_(no_products_message).first.wait_for(timeout=_RESULTS_TIMEOUT_MILLISECONDS)
        except PlaywrightTimeoutError:
            # Neither appeared, so the page has changed in a way that isn't understood; nothing was found on it.
            return False
        return await first_card.count() > 0

    @staticmethod
    async def _read_cards(page: Page) -> list[RawCard]:
        return [RawCard(**fields) for fields in await page.locator(CARD_SELECTOR).evaluate_all(READ_CARDS_SCRIPT)]


def _is_trolley_update(response) -> bool:
    return response.request.method == "POST" and "/api/cart/v1/carts/active/apply-quantity" in response.url


def _is_slot_reservation(response: Response) -> bool:
    return response.request.method == "POST" and urlsplit(response.url).path == _SLOT_RESERVATION_PATH


def _is_graphql_request(request: Request) -> bool:
    return request.method == "POST" and urlsplit(request.url).path == "/graphql"


async def _ask_graphql(page: Page, headers: dict[str, str], query: str, variables: dict[str, Any]) -> dict[str, Any]:
    """ Sends a GraphQL query from the page, as its own scripts would, and gives the website's answer. It goes through
    the browser's guard like everything else, which only lets queries through, never changes.

    Raises:
        MorrisonsError: If the website refuses it.
    """
    status, answer = await page.evaluate(_ASK_GRAPHQL_SCRIPT, [query, variables, headers])
    if status != 200 or answer is None:
        raise MorrisonsError(f"Morrisons refused to give the past orders (HTTP {status}). The website may have changed.")
    return answer


async def _read_quantity(card: Locator) -> int:
    quantity_box = card.locator('[data-test="quantity-in-basket"]')
    return int(await quantity_box.input_value()) if await quantity_box.count() else 0


async def _wait_for_quantity(card: Locator, wanted_quantity: int) -> int:
    """ Waits for a card's quantity to show the wanted number, which the website draws a moment after it confirms the
    change, and gives the quantity it shows, which is not the wanted one if the shop wouldn't hold that many.
    """
    for _ in range(_QUANTITY_POLLS):
        quantity = await _read_quantity(card)
        if quantity == wanted_quantity:
            return quantity
        await card.page.wait_for_timeout(_QUANTITY_POLL_MILLISECONDS)
    return await _read_quantity(card)


async def _read_quantity_in_trolley(card: Locator, product_id: str, quantity: int) -> QuantityInTrolley:
    """ Describes a product that was just changed, from its card, which is gone if all of it was taken out. """
    raw_cards = await card.evaluate_all(READ_CARDS_SCRIPT)
    if not raw_cards:
        return QuantityInTrolley(product_id, "", quantity, None, None)
    line = parse_trolley_line(RawCard(**raw_cards[0]))
    return QuantityInTrolley(product_id, line.name, quantity, line.offer, line.offer_progress)


async def _read_optional_amount(page: Page, data_test: str) -> Decimal:
    element = page.locator(f'[data-test="{data_test}"]')
    if await element.count() == 0:
        return Decimal(0)
    return parse_price(await element.inner_text()) or Decimal(0)
