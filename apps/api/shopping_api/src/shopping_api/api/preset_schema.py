from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from shopping_api.api.basket_schema import BasketRecipeSchema
from shopping_api.core.basket_line import BasketLine
from shopping_api.core.basket_preset import BasketPreset

# Long enough for any name that a person would give, and short enough to fit on a button.
_MAXIMUM_NAME_LENGTH = 60

# Long enough for any list of likes and dislikes, and short enough that it can't crowd out the shopping list when Claude
# is given it. The page allows the same.
_MAXIMUM_PREFERENCES_LENGTH = 2000


class PresetLineSchema(BaseModel):
    """ The JSON representation of one line of a preset.

    Attributes:
        name:
            The recipe's name, or the item to buy.
        quantity:
            How many of the dish to buy for, or how many of the item to buy. At least 1.
        recipe:
            The recipe that the line is for, as it was when the preset was saved, or null if it is an item to buy as it is.
    """

    name: str
    quantity: int
    recipe: BasketRecipeSchema | None

    @classmethod
    def from_line(cls, line: BasketLine) -> Self:
        recipe = BasketRecipeSchema(id=line.recipe.id, ingredients=list(line.recipe.ingredients)) if line.recipe else None
        return cls(name=line.name, quantity=line.quantity, recipe=recipe)


class PresetSchema(BaseModel):
    """ The JSON representation of a saved basket.

    Attributes:
        id:
            Unique identifier of the preset.
        name:
            What the preset is called.
        lines:
            Everything that was in the basket when it was saved, in order.
    """

    id: UUID
    name: str
    lines: list[PresetLineSchema]

    @classmethod
    def from_preset(cls, preset: BasketPreset) -> Self:
        return cls(id=preset.id, name=preset.name, lines=[PresetLineSchema.from_line(line) for line in preset.lines])


class PresetSaveSchema(BaseModel):
    """ A request to save the basket as it is now as a preset. A preset that already has the same name, ignoring
    capitals, is replaced.

    Attributes:
        name:
            What to call the preset. Must contain non-whitespace text.
    """
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=_MAXIMUM_NAME_LENGTH)


class PreferencesSchema(BaseModel):
    """ How the household likes to shop, as it is sent and received.

    Attributes:
        preferences:
            The household's own words, such as "Free-range eggs only", for Claude to follow when choosing products. May
            be empty.
    """
    model_config = ConfigDict(extra="forbid")

    preferences: str = Field(max_length=_MAXIMUM_PREFERENCES_LENGTH)
