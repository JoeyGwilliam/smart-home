import pytest

from shopping_api.core.basket_line import BasketLine
from shopping_api.core.basket_preset import BasketPreset


def test_raises_when_name_is_blank() -> None:
    with pytest.raises(ValueError, match="name"):
        BasketPreset(name="   ", lines=(BasketLine(name="Milk"),))


def test_raises_when_there_are_no_lines() -> None:
    with pytest.raises(ValueError, match="nothing in the basket"):
        BasketPreset(name="Weekly shop", lines=())
