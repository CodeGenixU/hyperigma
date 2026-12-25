"""Unit tests for Enigma machine coordinator."""

import logging

import pytest

from hyperigma import Configuration, Enigma
from hyperigma.components.exceptions import InvalidCharacterError, ValidationError

pytestmark = pytest.mark.unit


def test_enigma_init_validation() -> None:
    with pytest.raises(ValueError):
        Enigma(None)

    with pytest.raises(TypeError):
        Enigma("not-a-config")  # type: ignore[arg-type]

    with pytest.raises(ValidationError):
        Enigma(Configuration())


def test_empty_string_does_not_advance_pointer(machine: Enigma) -> None:
    initial_pointer = machine.pointer
    assert machine.encode("") == ""
    assert machine.pointer == initial_pointer


def test_single_and_multi_char_transform_and_pointer_progression(machine: Enigma) -> None:
    out = machine.encode("ABCD")
    assert len(out) == 4
    assert all(ch in machine.character_set for ch in out)
    assert machine.pointer == 4


def test_invalid_character_mid_message_raises(machine: Enigma) -> None:
    with pytest.raises(InvalidCharacterError):
        machine.encode("AB!D")


def test_importing_and_initializing_hyperigma_does_not_configure_root_logger(
    config: Configuration,
) -> None:
    root = logging.getLogger()
    before_handlers = list(root.handlers)
    before_level = root.level

    Enigma(config)

    assert list(root.handlers) == before_handlers
    assert root.level == before_level
