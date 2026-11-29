import os
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status

from shopping_api.api.basket_schema import BasketAdditionSchema, BasketSchema, QuantityChangeSchema
from shopping_api.api.preset_schema import PreferencesSchema, PresetSaveSchema, PresetSchema
from shopping_api.core.basket import Basket
from shopping_api.core.basket_store import BasketStore
from shopping_api.core.preferences_store import PreferencesStore
from shopping_api.core.preset_store import PresetStore


def create_app(database_path: Path) -> FastAPI:
    """ Creates the shopping API, backed by a single database.

    Args:
        database_path:
            Location of the SQLite database file, which is created if it doesn't exist. Its directory must exist.

    Returns:
        The API, ready to be served.
    """
    app = FastAPI(title="Shopping API")
    app.state.basket_store = BasketStore(database_path)
    app.state.preset_store = PresetStore(database_path)
    app.state.preferences_store = PreferencesStore(database_path)
    app.include_router(_basket_router)
    app.include_router(_preset_router)
    app.include_router(_preferences_router)
    return app


def create_app_from_environment() -> FastAPI:
    """ Creates the shopping API, using the database named by the `SHOPPING_DATABASE_PATH` environment variable.

    Returns:
        The API, ready to be served.

    Raises:
        KeyError: If the environment variable is not set. There is deliberately no default, so that a configuration
            mistake stops the server rather than silently creating a new, empty database.
    """
    return create_app(Path(os.environ["SHOPPING_DATABASE_PATH"]))


def _get_store(request: Request) -> BasketStore:
    return request.app.state.basket_store


_StoreDependency = Annotated[BasketStore, Depends(_get_store)]


def _get_preset_store(request: Request) -> PresetStore:
    return request.app.state.preset_store


_PresetStoreDependency = Annotated[PresetStore, Depends(_get_preset_store)]


def _get_preferences_store(request: Request) -> PreferencesStore:
    return request.app.state.preferences_store


_PreferencesStoreDependency = Annotated[PreferencesStore, Depends(_get_preferences_store)]

# Every request answers with the whole basket as it now is, so that a screen can show the result of its change
# without asking again.
_basket_router = APIRouter(prefix="/basket", tags=["basket"])


@_basket_router.get("")
def get_basket(store: _StoreDependency) -> BasketSchema:
    return BasketSchema.from_basket(store.get_basket())


@_basket_router.post("/lines")
def add_to_basket(addition: BasketAdditionSchema, store: _StoreDependency) -> BasketSchema:
    """ Adds a recipe or an item to the basket, or adds to the quantity of the line already there for it. """
    line = addition.to_line()
    return BasketSchema.from_basket(store.change_basket(lambda basket: basket.add(line)))


@_basket_router.patch("/lines/{line_id}")
def change_quantity(line_id: UUID, change: QuantityChangeSchema, store: _StoreDependency) -> BasketSchema:
    """ Raises or lowers a line's quantity, taking it out if it falls to 0. Does nothing if there is no such line. """
    changed_basket = store.change_basket(lambda basket: basket.change_quantity(line_id, change.quantity_change))
    return BasketSchema.from_basket(changed_basket)


@_basket_router.delete("/lines/{line_id}")
def remove_from_basket(line_id: UUID, store: _StoreDependency) -> BasketSchema:
    """ Takes a line out of the basket. Does nothing if there is no such line. """
    return BasketSchema.from_basket(store.change_basket(lambda basket: basket.remove(line_id)))


@_basket_router.delete("/lines")
def empty_basket(store: _StoreDependency) -> BasketSchema:
    return BasketSchema.from_basket(store.change_basket(lambda _basket: Basket()))


# Every request about presets answers with every preset as it now is, except loading one, which answers with the basket.
_preset_router = APIRouter(prefix="/presets", tags=["presets"])


@_preset_router.get("")
def list_presets(presets: _PresetStoreDependency) -> list[PresetSchema]:
    return [PresetSchema.from_preset(preset) for preset in presets.list_presets()]


@_preset_router.post("")
def save_basket_as_preset(
        save: PresetSaveSchema, store: _StoreDependency, presets: _PresetStoreDependency,
) -> list[PresetSchema]:
    """ Saves the basket as it is now under a name, replacing the preset that has the same name, ignoring capitals. A
    blank name, or an empty basket, is refused.
    """
    try:
        presets.save_preset(save.name, store.get_basket().lines)
    except ValueError as error:
        # BasketPreset owns the rules for a valid preset, and says in words what is wrong, for the person to read.
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return list_presets(presets)


@_preset_router.post("/{preset_id}/load")
def load_preset(preset_id: UUID, store: _StoreDependency, presets: _PresetStoreDependency) -> BasketSchema:
    """ Adds everything in a preset to the basket, so that what is already in the basket stays. """
    preset = presets.get_preset(preset_id)
    if preset is None:
        # Another screen has deleted it, which is a clash of actions rather than a request that could never be right.
        raise HTTPException(status.HTTP_409_CONFLICT, "That preset has been deleted.")
    return BasketSchema.from_basket(store.change_basket(lambda basket: basket.add_preset(preset)))


@_preset_router.delete("/{preset_id}")
def delete_preset(preset_id: UUID, presets: _PresetStoreDependency) -> list[PresetSchema]:
    """ Deletes a preset. Does nothing if there is no such preset. """
    presets.delete_preset(preset_id)
    return list_presets(presets)


_preferences_router = APIRouter(prefix="/preferences", tags=["preferences"])


@_preferences_router.get("")
def get_preferences(preferences: _PreferencesStoreDependency) -> PreferencesSchema:
    return PreferencesSchema(preferences=preferences.get_preferences())


@_preferences_router.put("")
def set_preferences(new_preferences: PreferencesSchema, preferences: _PreferencesStoreDependency) -> PreferencesSchema:
    """ Replaces how the household likes to shop, for every screen. """
    preferences.set_preferences(new_preferences.preferences)
    return new_preferences
