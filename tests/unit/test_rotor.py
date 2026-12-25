"""Unit tests for Rotor and RotorState."""

import pytest

from hyperigma.components.exceptions import RotorStateValidationError, RotorValidationError
from hyperigma.components.rotor import Rotor, RotorState

pytestmark = pytest.mark.unit


def test_rotor_forward_and_backward_are_inverses_at_all_offsets() -> None:
    rotor = Rotor([2, 0, 3, 1], name="r1")

    assert len(rotor) == 4
    for pointer in range(rotor.size):
        for index in range(rotor.size):
            encoded = rotor.forward(index, pointer)
            assert 0 <= encoded < rotor.size
            assert rotor.backward(encoded, pointer) == index


def test_rotor_copies_input_list_on_init() -> None:
    wiring = [1, 0, 3, 2]
    rotor = Rotor(wiring)
    wiring[0] = 3

    assert rotor.forward(0, 0) == 1


@pytest.mark.parametrize(
    ("bad_wiring", "size", "expected_code"),
    [
        ("0123", 4, "invalid_type"),
        ([0, 1, 2], 4, "size_mismatch"),
        ([True, False, 2, 3], 4, "invalid_type"),
        ([0, 0, 2, 3], 4, "duplicate_indices"),
        ([0, 1, 2, 9], 4, "extra_indices"),
    ],
)
def test_rotor_rejects_invalid_wiring(bad_wiring, size: int, expected_code: str) -> None:
    with pytest.raises(RotorValidationError) as exc_info:
        Rotor(bad_wiring, size=size)

    assert expected_code in [err.code for err in exc_info.value.errors]


def test_rotor_state_normalises_initial_pointer_and_wraps() -> None:
    rotor = Rotor([1, 0, 3, 2])
    state = RotorState(rotor, position=0, rotation_base=10, initial_position=25)

    assert state.pointer == 5

    state.rotate(6)
    assert state.pointer == 1


def test_rotor_state_independence_between_instances() -> None:
    rotor = Rotor([1, 0, 3, 2])
    s1 = RotorState(rotor, position=0, rotation_base=4, initial_position=0)
    s2 = RotorState(rotor, position=0, rotation_base=4, initial_position=0)

    s1.rotate()
    assert s1.pointer == 1
    assert s2.pointer == 0


@pytest.mark.parametrize(
    ("kwargs"),
    [
        {"position": -1},
        {"position": True},
        {"rotation_base": -1},
        {"rotation_base": False},
        {"initial_position": -1},
        {"initial_position": True},
    ],
)
def test_rotor_state_rejects_invalid_or_bool_parameters(kwargs: dict) -> None:
    rotor = Rotor([1, 0, 3, 2])
    with pytest.raises(RotorStateValidationError):
        RotorState(rotor, **kwargs)
