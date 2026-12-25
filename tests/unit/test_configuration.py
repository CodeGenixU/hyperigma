"""Unit tests for Configuration loading and validation."""

from pathlib import Path

import pytest

from hyperigma import Configuration
from hyperigma.components.exceptions import (
    ConfigurationLoadError,
    ConfigurationValidationError,
    PlugRegistryValidationError,
    ShaftValidationError,
)

pytestmark = pytest.mark.unit


def test_loads_from_dict_path_and_str(valid_config_data: dict, tmp_config_path: Path) -> None:
    cfg_dict = Configuration(valid_config_data)
    cfg_path = Configuration(tmp_config_path)
    cfg_str = Configuration(str(tmp_config_path))

    assert cfg_dict.validate() is True
    assert cfg_path.validate() is True
    assert cfg_str.validate() is True


def test_rejects_unsupported_config_type() -> None:
    with pytest.raises(TypeError):
        Configuration(123)  # type: ignore[arg-type]


def test_missing_and_invalid_json_files_raise_load_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationLoadError):
        Configuration(tmp_path / "does_not_exist.json")

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{", encoding="utf-8")
    with pytest.raises(ConfigurationLoadError):
        Configuration(bad_json)


def test_missing_setting_key_reports_structured_error(valid_config_data: dict) -> None:
    del valid_config_data["setting"]["factor"]

    with pytest.raises(ConfigurationValidationError) as exc_info:
        Configuration(valid_config_data)

    assert ("setting.factor", "missing_key") in [
        (err.field, err.code) for err in exc_info.value.errors
    ]


@pytest.mark.parametrize(
    ("mutator", "expected_field", "expected_code"),
    [
        (lambda d: d["setting"].update({"iteration": True}), "setting.iteration", "invalid_type"),
        (lambda d: d["setting"].update({"iteration": -1}), "setting.iteration", "out_of_range"),
        (lambda d: d["setting"].update({"factor": False}), "setting.factor", "invalid_type"),
        (lambda d: d["setting"].update({"factor": 0}), "setting.factor", "out_of_range"),
        (lambda d: d["setting"].update({"factor": -2}), "setting.factor", "out_of_range"),
        (lambda d: d["setting"].update({"sequence": []}), "setting.sequence", "empty_sequence"),
        (lambda d: d["setting"].update({"sequence": "fast"}), "setting.sequence", "invalid_type"),
        (lambda d: d["setting"].update({"sequence": ["unknown"]}), "setting.sequence[unknown]", "unknown_rotor"),
        (lambda d: d["rotors"].update({"fast": [True, 0, 3, 2]}), "rotors.fast", "invalid_type"),
    ],
)
def test_schema_validation_rejects_invalid_types_and_ranges(
    valid_config_data: dict, mutator, expected_field: str, expected_code: str
) -> None:
    mutator(valid_config_data)

    with pytest.raises(ConfigurationValidationError) as exc_info:
        Configuration(valid_config_data)

    pairs = [(err.field, err.code) for err in exc_info.value.errors]
    assert (expected_field, expected_code) in pairs


def test_plug_character_outside_character_set_raises(valid_config_data: dict) -> None:
    valid_config_data["plugs"] = ["AZ"]

    with pytest.raises(PlugRegistryValidationError) as exc_info:
        Configuration(valid_config_data)

    assert ("plugs", "unknown_character") in [
        (err.field, err.code) for err in exc_info.value.errors
    ]


def test_failed_load_does_not_leave_partially_valid_configuration(valid_config_data: dict) -> None:
    valid_config_data["rotors"]["fast"] = [0, 1, 2]  # size mismatch with 4-char alphabet
    cfg = Configuration()

    with pytest.raises(ShaftValidationError):
        cfg._load_from_dict(valid_config_data)

    assert cfg.characters is None
    assert cfg.registry is None
    assert cfg.shaft is None
    assert cfg.validate() is False


def test_validate_rejects_bool_iteration_or_factor(config: Configuration) -> None:
    config.iteration = True  # type: ignore[assignment]
    assert config.validate() is False
