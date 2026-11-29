from dataclasses import dataclass, field
from uuid import UUID, uuid7

from .basket_line import BasketLine


@dataclass(frozen=True)
class BasketPreset:
    """ A basket that was saved under a name, to be added to the basket again later, such as "Usual weekly shop".

    A preset keeps its own copy of each line as it was when it was saved, ingredients included, so it still says exactly
    what to buy if a recipe is later edited or deleted.

    Attributes:
        name:
            What the preset is called. Must contain non-whitespace text.
        lines:
            Everything that was in the basket when it was saved, in order. There must be at least one.
        id:
            Unique identifier that stays the same if the preset is saved again under the same name.

    Raises:
        ValueError: If the name is blank, or there are no lines.
    """

    name: str
    lines: tuple[BasketLine, ...]
    id: UUID = field(default_factory=uuid7)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("A preset must have a name.")

        if not self.lines:
            raise ValueError("There is nothing in the basket to save as a preset.")
