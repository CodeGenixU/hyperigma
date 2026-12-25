"""Unit tests for Plug, PlugRegistry, and Plugboard."""

import pytest

from hyperigma.components.exceptions import (
    PlugboardValidationError,
    PlugRegistryValidationError,
    PlugValidationError,
)
from hyperigma.components.plug import Plug, Plugboard, PlugRegistry

pytestmark = pytest.mark.unit


def test_plug_cycle_forward_and_backward_and_identity() -> None:
    plug = Plug("ABC")

    assert plug.forward("A") == "B"
    assert plug.forward("B") == "C"
    assert plug.forward("C") == "A"
    assert plug.backward("A") == "C"
    assert plug.backward("C") == "B"
    assert plug.backward("B") == "A"
    assert plug.forward("D") == "D"
    assert plug.backward("D") == "D"
    assert plug.contains("A") is True
    assert plug.contains("D") is False


@pytest.mark.parametrize(
    ("bad_cycle", "expected_code"),
    [
        (123, "invalid_type"),
        ("", "empty_cycle"),
        ([], "empty_cycle"),
        ("ABA", "duplicate_character"),
        (["A", "BC"], "invalid_character"),
        (["A", 1], "invalid_character"),
    ],
)
def test_plug_rejects_invalid_cycles(bad_cycle, expected_code: str) -> None:
    with pytest.raises(PlugValidationError) as exc_info:
        Plug(bad_cycle)

    assert expected_code in [err.code for err in exc_info.value.errors]


def test_plug_registry_rejects_overlapping_cycles() -> None:
    with pytest.raises(PlugRegistryValidationError) as exc_info:
        PlugRegistry(["ABC", "CD"])

    assert "overlapping_characters" in [err.code for err in exc_info.value.errors]


@pytest.mark.parametrize("bad_registry", ["ABC", {}, 42])
def test_plug_registry_rejects_non_sequence_inputs_including_falsy(bad_registry) -> None:
    with pytest.raises(PlugRegistryValidationError):
        PlugRegistry(bad_registry)


def test_plugboard_maps_cycles_and_is_snapshot_of_registry() -> None:
    registry = PlugRegistry(["ABC"])
    board = Plugboard(registry)

    # Mutating registry after board creation should not affect existing board
    registry.add_plug(Plug("DE"))

    assert board.forward("A") == "B"
    assert board.backward("A") == "C"
    assert board.forward("D") == "D"
    assert board.backward("E") == "E"


def test_plug_registry_and_plugboard_str_do_not_raise() -> None:
    registry = PlugRegistry(["ABC", "DE"])
    board = Plugboard(registry)

    assert "ABC" in str(registry)
    assert "DE" in str(registry)
    assert "ABC" in str(board)
    assert "DE" in str(board)


def test_plugboard_rejects_non_registry() -> None:
    with pytest.raises(PlugboardValidationError):
        Plugboard("not-a-registry")  # type: ignore[arg-type]
