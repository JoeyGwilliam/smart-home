from pathlib import Path

from shopping_api.core.preferences_store import PreferencesStore


def test_gives_no_preferences_when_database_is_new(tmp_path: Path) -> None:
    store = PreferencesStore(tmp_path / "shopping.db")

    assert store.get_preferences() == ""


def test_keeps_preferences_when_database_is_reopened(tmp_path: Path) -> None:
    database_path = tmp_path / "shopping.db"
    PreferencesStore(database_path).set_preferences("Free-range eggs only")

    assert PreferencesStore(database_path).get_preferences() == "Free-range eggs only"


def test_gives_only_the_latest_when_preferences_are_set_twice(tmp_path: Path) -> None:
    store = PreferencesStore(tmp_path / "shopping.db")
    store.set_preferences("Free-range eggs only")

    store.set_preferences("No own-brand cereal")

    assert store.get_preferences() == "No own-brand cereal"
