"""Unit tests for Shaft and Axle."""

import pytest

from hyperigma.components.exceptions import AxleValidationError, ShaftValidationError
from hyperigma.components.mechanism import Axle, Shaft

pytestmark = pytest.mark.unit


def test_shaft_orders_rotors_by_sequence() -> None:
    shaft = Shaft(
        4,
        ["fast", "slow"],
        {"fast": [1, 0, 3, 2], "slow": [2, 3, 0, 1]},
    )

    names = [r.name for r in shaft.get()]
    assert names == ["fast", "slow"]


@pytest.mark.parametrize(
    ("n", "sequence", "rotors", "expected_code"),
    [
        (0, ["a"], {"a": [0]}, "invalid_size"),
        (True, ["a"], {"a": [0]}, "invalid_size"),
        (4, ["missing"], {"a": [0, 1, 2, 3]}, "unknown_rotor"),
        (4, ["a"], {"a": [0, 1, 2]}, "size_mismatch"),
        (4, "a", {"a": [0, 1, 2, 3]}, "invalid_type"),
    ],
)
def test_shaft_validation_errors(n, sequence, rotors, expected_code: str) -> None:
    with pytest.raises(ShaftValidationError) as exc_info:
        Shaft(n, sequence, rotors)

    assert expected_code in [err.code for err in exc_info.value.errors]


def test_axle_steps_rotors_at_thresholds_and_uses_resolved_rotation_base() -> None:
    shaft = Shaft(
        4,
        ["fast", "slow"],
        {"fast": [0, 1, 2, 3], "slow": [0, 1, 2, 3]},
    )
    # rotation_base=0 falls back to shaft.size (4) and must propagate to RotorState
    axle = Axle(shaft, rotation_base=0)
    fast, slow = list(axle.get_rotors())

    assert axle.rotation_base == 4
    assert fast.rotation_base == 4
    assert slow.rotation_base == 4

    for step in range(1, 4):
        axle.rotate(step)
        assert (fast.pointer, slow.pointer) == (step, 0)

    axle.rotate(4)
    assert (fast.pointer, slow.pointer) == (0, 1)


def test_axle_forward_and_backward_traversal_order() -> None:
    shaft = Shaft(
        4,
        ["r1", "r2"],
        {"r1": [1, 2, 3, 0], "r2": [2, 3, 0, 1]},
    )
    axle = Axle(shaft, rotation_base=2)

    for idx in range(4):
        assert axle.backward(axle.forward(idx)) == idx


def test_axle_rejects_non_shaft() -> None:
    with pytest.raises(AxleValidationError):
        Axle("not-a-shaft")  # type: ignore[arg-type]
