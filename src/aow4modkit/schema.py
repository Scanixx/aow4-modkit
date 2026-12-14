"""Small documented function registry used by authoring, validation and docs.

Only these signatures are exposed. Unsupported engine functions must not be
guessed from a similar name. IDs were checked against the local trigger metadata
and existing data graphs; see compatibility documentation for runtime limits.
"""
from dataclasses import dataclass
from importlib.resources import files
import json
from .constants import (
    DataType as T, EventFunction as E, ConditionFunction as C,
    IntegerFunction as I, BooleanFunction as B, PlayerFunction as P,
    RaceFunction as R, ActionFunction as A,
    VariablePoolFunction, VariableNameFunction, VariableValueFunction, VariableListFunction,
)


@dataclass(frozen=True)
class Parameter:
    name: str
    data_type: T


@dataclass(frozen=True)
class FunctionSpec:
    name: str
    data_type: T
    function_id: int
    parameters: tuple[Parameter, ...]
    description: str


def _spec(function_name, kind, ident, description, **parameters):
    return FunctionSpec(function_name, kind, int(ident),
                        tuple(Parameter(k, v) for k, v in parameters.items()), description)


FUNCTIONS = {s.name: s for s in [
    _spec("events.new_round", T.EVENT, E.NEW_ROUND, "Run when a new round starts.", conditions=T.DATA_LIST),
    _spec("events.new_turn", T.EVENT, E.NEW_TURN, "Run when a new turn starts.", conditions=T.DATA_LIST),
    _spec("events.victorious", T.EVENT, E.VICTORIOUS, "Run when a player becomes victorious.", conditions=T.DATA_LIST),
    _spec("conditions.all", T.CONDITION, C.ALL, "Require all nested conditions.", conditions=T.DATA_LIST),
    _spec("conditions.any", T.CONDITION, C.ANY, "Require at least one nested condition.", conditions=T.DATA_LIST),
    _spec("conditions.integer_equals", T.CONDITION, C.INTEGER, "Compare two integers for equality.", left=T.INTEGER, operator=T.COMPARISON, right=T.INTEGER),
    _spec("conditions.boolean_equals", T.CONDITION, C.BOOLEAN, "Compare two booleans for equality.", left=T.BOOLEAN, operator=T.COMPARISON, right=T.BOOLEAN),
    _spec("core.current_round", T.INTEGER, I.CURRENT_ROUND, "Read the current round number."),
    _spec("players.token_count", T.INTEGER, I.TOKEN_COUNT, "Count a token definition held by a player.", player=T.PLAYER, token=T.TOKEN_DEFINITION),
    _spec("tokens.definition", T.TOKEN_DEFINITION, 1, "Resolve a token definition from a resource link.", token=T.RESOURCE_LINK),
    _spec("players.triggering", T.PLAYER, P.TRIGGERING, "Read the player from the current event context."),
    _spec("players.iterator", T.PLAYER, P.ITERATOR, "Read a player from an absolute iterator slot (0 = outermost active iterator). The historical parameter name is depth.", depth=T.INTEGER),
    _spec("players.all", T.VARIABLE_LIST, VariableListFunction.ALL_PLAYERS, "Read all players for a list loop."),
    _spec("players.victorious", T.PLAYER, P.VICTORIOUS, "Read the winner; use with the victorious event."),
    _spec("players.is_valid", T.BOOLEAN, B.PLAYER_IS_VALID, "Check a player reference before dereferencing it.", player=T.PLAYER),
    _spec("players.is_defeated", T.BOOLEAN, 7, "Check whether a player has been defeated.", player=T.PLAYER),
    _spec("players.is_ai", T.BOOLEAN, B.PLAYER_IS_AI, "Check whether the player is AI-controlled.", player=T.PLAYER),
    _spec("players.has_property", T.BOOLEAN, B.PLAYER_HAS_PROPERTY, "Check a side-property resource on the player.", player=T.PLAYER, property=T.RESOURCE_LINK),
    _spec("races.of_player", T.RACE, R.OF_PLAYER, "Get the player's founding race.", player=T.PLAYER),
    _spec("races.is_valid", T.BOOLEAN, B.RACE_IS_VALID, "Check a race reference before dereferencing it.", race=T.RACE),
    _spec("races.has_transformation", T.BOOLEAN, B.RACE_HAS_TRANSFORMATION, "Read the applied transformation list; not spell knowledge or artifact ownership. Suppression is not checked separately.", race=T.RACE, transformation=T.RESOURCE_LINK),
    _spec("actions.when", T.ACTION, A.IF_THEN, "Branch explicitly; use nesting to guard potentially invalid references.", conditions=T.DATA_LIST, then=T.DATA_LIST, otherwise=T.DATA_LIST),
    _spec("actions.add_property", T.ACTION, A.ADD_PROPERTY, "Add a side-property resource to a player.", player=T.PLAYER, property=T.RESOURCE_LINK),
    _spec("actions.add_transformation", T.ACTION, A.ADD_TRANSFORMATION, "Apply directly to a race, without casting or charging spell costs. Use a racial transformation resource.", race=T.RACE, transformation=T.RESOURCE_LINK),
    _spec("actions.give_token", T.ACTION, A.GIVE_TOKEN, "Give a token; native acquisition notifications may be generated.", player=T.PLAYER, token=T.RESOURCE_LINK, amount=T.INTEGER),
    _spec("actions.hide_token", T.ACTION, A.HIDE_TOKEN_DEFINITION, "Remove explicit token visibility; this alone does not suppress all acquisition UI.", player=T.PLAYER, token=T.TOKEN_DEFINITION),
    _spec("actions.log", T.ACTION, A.LOG, "Write a native diagnostic log message, not an on-screen notification.", message=T.STRING),
    _spec("actions.for_each", T.ACTION, A.FOR_EACH, "Execute a body for each list element. Nested items append to the iterator array; select them by absolute index from the outermost iterator.", items=T.VARIABLE_LIST, body=T.DATA_LIST),
    _spec("variables.player_pool", T.VARIABLE_POOL, VariablePoolFunction.PLAYER, "Get persistent scenario variables belonging to a player.", player=T.PLAYER),
    _spec("variables.name", T.VARIABLE_NAME, VariableNameFunction.PRESET, "Create a named variable reference.", name=T.VARIABLE_NAME_PRESET),
    _spec("variables.integer", T.VARIABLE_VALUE, VariableValueFunction.INTEGER, "Wrap an integer as a variable value.", value=T.INTEGER),
    _spec("variables.exists", T.BOOLEAN, B.VARIABLE_EXISTS, "Check whether a named variable exists in a pool.", pool=T.VARIABLE_POOL, name=T.VARIABLE_NAME),
    _spec("variables.set", T.ACTION, A.SET_VARIABLE, "Create or replace a variable in its pool.", pool=T.VARIABLE_POOL, name=T.VARIABLE_NAME, value=T.VARIABLE_VALUE),
    # House traversal and removable cosmetic carriers verified in the vassal prototype.
    _spec("integers.add", T.INTEGER, 5, "Add two integers.", left=T.INTEGER, right=T.INTEGER),
    _spec("comparisons.house", T.CONDITION, 37, "Compare two house references.", left=T.HOUSE, operator=T.COMPARISON, right=T.HOUSE),
    _spec("comparisons.race", T.CONDITION, 38, "Compare exact race identity.", left=T.RACE, operator=T.COMPARISON, right=T.RACE),
    _spec("units.iterator", T.UNIT, 2, "Read a unit from an absolute iterator index, starting at zero.", index=T.INTEGER),
    _spec("races.of_unit", T.RACE, 6, "Read the exact race of a unit.", unit=T.UNIT),
    _spec("sides.is_valid", T.BOOLEAN, 42, "Check whether a side reference is valid.", side=T.SIDE),
    _spec("sides.sector", T.SIDE, 7, "Read the current owner side of a sector.", sector=T.SECTOR),
    _spec("structures.sector", T.STRUCTURE, 6, "Read the home structure of a sector.", sector=T.SECTOR),
    _spec("structures.is_landmark", T.BOOLEAN, 97, "Check whether a structure is a landmark.", structure=T.STRUCTURE),
    _spec("structures.is_explored", T.BOOLEAN, 161, "Check whether a structure has been explored.", structure=T.STRUCTURE),
    _spec("sides.units", T.VARIABLE_LIST, 60, "Read units belonging to a side and matching the condition list.", side=T.SIDE, conditions=T.DATA_LIST),
    _spec("houses.all", T.VARIABLE_LIST, 10, "Read all houses for a list loop."),
    _spec("houses.iterator", T.HOUSE, 2, "Read a house from an absolute iterator index, starting at zero.", index=T.INTEGER),
    _spec("houses.of_player", T.HOUSE, 5, "Read the house of a player.", player=T.PLAYER),
    _spec("houses.side", T.SIDE, 15, "Read the side of a house.", house=T.HOUSE),
    _spec("houses.is_valid", T.BOOLEAN, 43, "Check whether a house reference is valid.", house=T.HOUSE),
    _spec("houses.is_lord", T.BOOLEAN, 44, "Check whether the house belongs to a Lord player.", house=T.HOUSE),
    _spec("houses.overlord", T.HOUSE, 20, "Read the overlord house. Validate the returned reference before using it.", house=T.HOUSE),
    _spec("variables.trigger_pool", T.VARIABLE_POOL, 1, "Read the variable pool of a trigger instance.", trigger=T.TRIGGER),
    _spec("core.this_trigger", T.TRIGGER, 1, "Read the current trigger instance."),
    _spec("units.has_property", T.BOOLEAN, 32, "Query a unit property. The result does not report rendered appearance.", unit=T.UNIT, property=T.RESOURCE_LINK),
    _spec("units.add_upgrade", T.ACTION, 40, "Add a unit upgrade. Confirm assignment independently, especially for heroes.", unit=T.UNIT, upgrade=T.RESOURCE_LINK),
    _spec("units.remove_upgrade", T.ACTION, 41, "Remove a unit upgrade.", unit=T.UNIT, upgrade=T.RESOURCE_LINK),
    _spec("units.add_trait", T.ACTION, 49, "Add a trait. A removable cosmetic trait can carry hero visual markers.", unit=T.UNIT, trait=T.RESOURCE_LINK),
    _spec("units.remove_trait", T.ACTION, 50, "Remove the supplied trait.", unit=T.UNIT, trait=T.RESOURCE_LINK),
    _spec("units.has_trait", T.BOOLEAN, 149, "Check whether the unit has the supplied trait.", unit=T.UNIT, trait=T.RESOURCE_LINK),
    _spec("actions.show_notice", T.ACTION, 437, "Show a custom to-do event with localized title, body and icons.", player=T.PLAYER, title=T.LOCALIZED_STRING_LINK, body=T.LOCALIZED_STRING_LINK, icon=T.RESOURCE_LINK, hover_icon=T.RESOURCE_LINK),
    _spec("actions.show_notice_with_data", T.ACTION, 520, "Show a custom to-do event with a variable pool for text substitutions.", player=T.PLAYER, title=T.LOCALIZED_STRING_LINK, body=T.LOCALIZED_STRING_LINK, icon=T.RESOURCE_LINK, hover_icon=T.RESOURCE_LINK, variables=T.VARIABLE_POOL),
]}

# Larger observed signature subsets are data, still validated by the same
# typed registry and documented by the same reference generator.
for _row in json.loads(files("aow4modkit").joinpath(
        "function_schemas", "strategic_2_3.json").read_text(encoding="utf-8"))["functions"]:
    if _row["name"] in FUNCTIONS:
        raise ValueError("Duplicate registered function name: " + _row["name"])
    FUNCTIONS[_row["name"]] = FunctionSpec(
        _row["name"], T(_row["data_type"]), _row["function_id"],
        tuple(Parameter(p["name"], T(p["data_type"])) for p in _row["parameters"]),
        _row["description"],
    )
