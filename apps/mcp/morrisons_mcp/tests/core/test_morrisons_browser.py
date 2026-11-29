import pytest

from morrisons_mcp.core.morrisons_browser import is_delivering_to


@pytest.mark.parametrize("shown_text", ["BS6 5SJ", "bs65sj", "Deliver to\nBS6 5SJ\nFri 20 Nov, 10:00 - 11:00"])
def test_says_delivering_when_the_postcode_is_shown(shown_text: str) -> None:
    assert is_delivering_to(shown_text, "BS6 5SJ")


def test_says_delivering_when_the_postcode_is_given_without_its_space() -> None:
    assert is_delivering_to("BS6 5SJ", "bs65sj")


@pytest.mark.parametrize("shown_text", ["AL1 3AB", "Choose a delivery address", ""])
def test_says_not_delivering_when_another_address_is_shown(shown_text: str) -> None:
    assert not is_delivering_to(shown_text, "BS6 5SJ")
