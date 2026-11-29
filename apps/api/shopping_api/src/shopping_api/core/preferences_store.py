from pathlib import Path
from threading import Lock

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import NullPool

_ONLY_ROW_ID = 1


class PreferencesStore:
    """ How the household likes to shop, in its own words, such as "Free-range eggs only", kept in a SQLite database so
    that every screen shows the same text.
    """

    def __init__(self, database_path: Path) -> None:
        """ Connects to a database, creating the file and its table if they don't exist. A new database holds no
        preferences.

        Args:
            database_path:
                Location of the SQLite database file. Its directory must exist. It may be the basket's database.

        Raises:
            sqlalchemy.exc.OperationalError: If the database file cannot be opened.
        """
        engine = create_engine(URL.create("sqlite", database=str(database_path)), poolclass=NullPool)
        _PreferencesDBBase.metadata.create_all(engine)

        self._begin_session = sessionmaker(engine).begin
        # Setting reads the row and then writes it, and SQLite would refuse one of two such changes made at the same
        # time rather than make it wait, so changes wait for each other here instead.
        self._change_lock = Lock()

    def get_preferences(self) -> str:
        """ Gives the preferences as they are now.

        Returns:
            The text, or an empty string if none has been saved.
        """
        with self._begin_session() as session:
            row = session.get(_PreferencesRow, _ONLY_ROW_ID)
            return row.text if row else ""

    def set_preferences(self, text: str) -> None:
        """ Replaces the preferences.

        Args:
            text:
                The new preferences, which may be empty.
        """
        with self._change_lock, self._begin_session() as session:
            row = session.get(_PreferencesRow, _ONLY_ROW_ID)
            if row is None:
                session.add(_PreferencesRow(id=_ONLY_ROW_ID, text=text))
            else:
                row.text = text


class _PreferencesDBBase(DeclarativeBase):
    pass


class _PreferencesRow(_PreferencesDBBase):
    """ The database representation of the preferences, of which there is only ever one row. """
    __tablename__ = "shopping_preferences"

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str]
