from pathlib import Path
from threading import Lock
from uuid import UUID

from sqlalchemy import JSON, URL, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import NullPool

from .basket_line import BasketLine, BasketRecipe
from .basket_preset import BasketPreset


class PresetStore:
    """ The baskets that the home has saved under names, kept in a SQLite database, which every screen shares. """

    def __init__(self, database_path: Path) -> None:
        """ Connects to a database, creating the file and its table if they don't exist. A new database holds no presets.

        Args:
            database_path:
                Location of the SQLite database file. Its directory must exist. It may be the basket's database.

        Raises:
            sqlalchemy.exc.OperationalError: If the database file cannot be opened.
        """
        engine = create_engine(URL.create("sqlite", database=str(database_path)), poolclass=NullPool)
        _PresetDBBase.metadata.create_all(engine)

        self._begin_session = sessionmaker(engine).begin
        # Saving reads the presets and then writes them, and SQLite would refuse one of two such saves made at the same
        # time rather than make it wait, so saves wait for each other here instead.
        self._save_lock = Lock()

    def list_presets(self) -> tuple[BasketPreset, ...]:
        """ Gives every preset.

        Returns:
            The presets, in alphabetical order of their names, ignoring capitals.
        """
        with self._begin_session() as session:
            presets = [row.to_preset() for row in session.scalars(select(_PresetRow))]
        return tuple(sorted(presets, key=lambda preset: preset.name.casefold()))

    def get_preset(self, preset_id: UUID) -> BasketPreset | None:
        """ Finds a preset.

        Args:
            preset_id:
                Identifier of the preset.

        Returns:
            The preset, or None if there is no such preset, as another screen may have deleted it.
        """
        with self._begin_session() as session:
            row = session.get(_PresetRow, preset_id)
            return row.to_preset() if row else None

    def save_preset(self, name: str, lines: tuple[BasketLine, ...]) -> BasketPreset:
        """ Saves lines under a name. A preset that already has the same name, ignoring capitals and surrounding
        whitespace, is replaced, and keeps its identifier.

        Args:
            name:
                What to call the preset. Must contain non-whitespace text.
            lines:
                What the preset holds. There must be at least one.

        Returns:
            The preset as saved, whose name has surrounding whitespace removed.

        Raises:
            ValueError: If the name is blank, or there are no lines.
        """
        wanted_name = name.strip().casefold()
        with self._save_lock, self._begin_session() as session:
            same_name_row = next((row for row in session.scalars(select(_PresetRow)) if row.name.strip().casefold() == wanted_name), None)
            preset = BasketPreset(name.strip(), lines) if same_name_row is None else BasketPreset(name.strip(), lines, same_name_row.id)
            if same_name_row:
                session.delete(same_name_row)
                session.flush()
            session.add(_PresetRow.from_preset(preset))
        return preset

    def delete_preset(self, preset_id: UUID) -> None:
        """ Deletes a preset. Does nothing if there is no such preset, as another screen may have deleted it already.

        Args:
            preset_id:
                Identifier of the preset.
        """
        with self._begin_session() as session:
            session.execute(delete(_PresetRow).where(_PresetRow.id == preset_id))


class _PresetDBBase(DeclarativeBase):
    pass


class _PresetRow(_PresetDBBase):
    """ The database representation of a BasketPreset. """
    __tablename__ = "basket_presets"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]
    # Only ever read and written with the preset, so its lines are kept inside its row, each as a dictionary of the
    # fields of `BasketLine`, with the recipe split into `recipe_id` and `recipe_ingredients`.
    lines: Mapped[list[dict]] = mapped_column(JSON)

    @classmethod
    def from_preset(cls, preset: BasketPreset) -> _PresetRow:
        lines = [
            {
                "id": str(line.id),
                "name": line.name,
                "quantity": line.quantity,
                "recipe_id": str(line.recipe.id) if line.recipe else None,
                "recipe_ingredients": list(line.recipe.ingredients) if line.recipe else None,
            }
            for line in preset.lines
        ]
        return cls(id=preset.id, name=preset.name, lines=lines)

    def to_preset(self) -> BasketPreset:
        lines = tuple(
            BasketLine(
                id=UUID(line["id"]),
                name=line["name"],
                quantity=line["quantity"],
                recipe=BasketRecipe(UUID(line["recipe_id"]), tuple(line["recipe_ingredients"])) if line["recipe_id"] else None,
            )
            for line in self.lines
        )
        return BasketPreset(self.name, lines, self.id)
