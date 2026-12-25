"""Shared pytest fixtures for Hyperigma tests."""

import json
from pathlib import Path

import pytest

from hyperigma import Configuration, Enigma


@pytest.fixture
def valid_config_data() -> dict:
    """Return a fresh, minimal valid configuration dictionary."""
    return {
        "characters": ["A", "B", "C", "D"],
        "plugs": ["ABC"],
        "rotors": {
            "fast": [1, 0, 3, 2],
            "slow": [2, 3, 0, 1],
        },
        "setting": {
            "sequence": ["fast", "slow"],
            "iteration": 0,
            "factor": 2,
        },
    }


@pytest.fixture
def config(valid_config_data: dict) -> Configuration:
    """Return a fresh validated Configuration instance."""
    return Configuration(valid_config_data)


@pytest.fixture
def machine(config: Configuration) -> Enigma:
    """Return a fresh Enigma machine instance."""
    return Enigma(config)


@pytest.fixture
def tmp_config_path(tmp_path: Path, valid_config_data: dict) -> Path:
    """Write valid configuration JSON to a temporary path."""
    path = tmp_path / "config.json"
    path.write_text(json.dumps(valid_config_data), encoding="utf-8")
    return path
