"""Integration tests for full Hyperigma machine pipelines."""

from pathlib import Path

import pytest

from hyperigma import Configuration, Enigma

pytestmark = pytest.mark.integration


def test_round_trip_with_separate_machine_instances(config: Configuration) -> None:
    message = "ABCDABCDAB"
    encoded = Enigma(config).encode(message)
    decoded = Enigma(config).decode(encoded)

    assert decoded == message
    assert encoded != message


def test_state_isolation_between_machines_sharing_configuration(config: Configuration) -> None:
    m1 = Enigma(config)
    m2 = Enigma(config)

    m1.encode("ABC")
    assert m1.pointer == 3
    assert m2.pointer == 0
    assert m2.encode("ABC") == Enigma(config).encode("ABC")


def test_single_call_matches_successive_char_calls(config: Configuration) -> None:
    m_batch = Enigma(config)
    m_step = Enigma(config)

    batch_out = m_batch.encode("ABCDAB")
    step_out = "".join(m_step.encode(ch) for ch in "ABCDAB")

    assert batch_out == step_out
    assert m_batch.pointer == m_step.pointer


def test_loads_example_configuration_regardless_of_cwd(monkeypatch, tmp_path: Path) -> None:
    example_cfg = (
        Path(__file__).resolve().parents[2] / "examples" / "configurations" / "example.json"
    )
    monkeypatch.chdir(tmp_path)

    cfg = Configuration(example_cfg)
    msg = "HELLOWORLD1234564Ukar"
    encoded = Enigma(cfg).encode(msg)
    decoded = Enigma(cfg).decode(encoded)

    assert decoded == msg
