from pathlib import Path
from uuid import uuid7

import pytest

from shopping_api.core.basket_line import BasketLine, BasketRecipe
from shopping_api.core.preset_store import PresetStore

MILK = BasketLine(name="Milk", quantity=2)
PIE = BasketLine(name="Shepherd's pie", quantity=3, recipe=BasketRecipe(id=uuid7(), ingredients=("Lamb mince", "Potatoes")))


def test_lists_no_presets_when_database_is_new(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")

    assert store.list_presets() == ()


def test_keeps_every_line_when_database_is_reopened(tmp_path: Path) -> None:
    database_path = tmp_path / "shopping.db"
    saved_preset = PresetStore(database_path).save_preset("Weekly shop", (PIE, MILK))

    [reopened_preset] = PresetStore(database_path).list_presets()

    assert reopened_preset == saved_preset
    assert reopened_preset.lines == (PIE, MILK)


def test_lists_presets_alphabetically_when_there_are_several(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")
    store.save_preset("weekly shop", (MILK,))
    store.save_preset("Birthday", (MILK,))

    assert [preset.name for preset in store.list_presets()] == ["Birthday", "weekly shop"]


def test_replaces_the_preset_and_keeps_its_id_when_saving_under_the_same_name_in_other_capitals(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")
    first_preset = store.save_preset("Weekly shop", (MILK,))

    second_preset = store.save_preset("  weekly SHOP ", (PIE,))

    assert second_preset.id == first_preset.id
    assert store.list_presets() == (second_preset,)
    assert second_preset.name == "weekly SHOP"


def test_raises_and_saves_nothing_when_saving_without_lines(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")

    with pytest.raises(ValueError):
        store.save_preset("Weekly shop", ())

    assert store.list_presets() == ()


def test_gives_the_preset_when_getting_it_by_id(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")
    preset = store.save_preset("Weekly shop", (MILK,))

    assert store.get_preset(preset.id) == preset


def test_gives_nothing_when_getting_a_preset_that_does_not_exist(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")

    assert store.get_preset(uuid7()) is None


def test_deletes_only_that_preset_when_deleting_one(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")
    doomed_preset = store.save_preset("Birthday", (MILK,))
    kept_preset = store.save_preset("Weekly shop", (MILK,))

    store.delete_preset(doomed_preset.id)

    assert store.list_presets() == (kept_preset,)


def test_does_nothing_when_deleting_a_preset_that_does_not_exist(tmp_path: Path) -> None:
    store = PresetStore(tmp_path / "shopping.db")
    preset = store.save_preset("Weekly shop", (MILK,))

    store.delete_preset(uuid7())

    assert store.list_presets() == (preset,)
