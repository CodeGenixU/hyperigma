"""Unit tests for CharacterSet."""

import pytest

from hyperigma.components.character import CharacterSet
from hyperigma.components.exceptions import CharacterSetValidationError, InvalidCharacterError

pytestmark = pytest.mark.unit


def test_character_indexes_follow_configured_order() -> None:
    cs = CharacterSet(["C", "A", "B"])

    assert cs.to_index("C") == 0
    assert cs.to_index("A") == 1
    assert cs.to_index("B") == 2
    assert cs.to_character(0) == "C"
    assert cs.to_character(1) == "A"
    assert cs.to_character(2) == "B"
    assert len(cs) == 3
    assert "A" in cs
    assert "Z" not in cs


def test_round_trip_fcode_and_bcode_for_all_characters() -> None:
    chars = ("0", "1", "a", "Z", "!", "£")
    cs = CharacterSet(chars)

    for index, char in enumerate(chars):
        assert cs.to_index(char) == index
        assert cs.to_character(index) == char


@pytest.mark.parametrize(
    ("bad_input", "expected_code"),
    [
        ("ABC", "invalid_type"),
        ({"A", "B"}, "invalid_type"),
        ([], "empty_characters"),
        ((), "empty_characters"),
        (["A", "A"], "duplicate_character"),
        (["A", "AB"], "invalid_character"),
        (["A", ""], "invalid_character"),
        (["A", 1], "invalid_character"),
    ],
)
def test_invalid_character_sets_raise_structured_error(bad_input, expected_code: str) -> None:
    with pytest.raises(CharacterSetValidationError) as exc_info:
        CharacterSet(bad_input)

    codes = [err.code for err in exc_info.value.errors]
    assert expected_code in codes


def test_lookup_invalid_character_and_out_of_bounds_index() -> None:
    cs = CharacterSet(["A", "B"])

    with pytest.raises(InvalidCharacterError):
        cs.to_index("Z")

    with pytest.raises(IndexError):
        cs.to_character(-1)

    with pytest.raises(IndexError):
        cs.to_character(2)
