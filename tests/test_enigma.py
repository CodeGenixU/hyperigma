import importlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))
PACKAGE = PROJECT_ROOT.name

Enigma = importlib.import_module(f"{PACKAGE}.Enigma").Enigma
CharacterSet = importlib.import_module(
    f"{PACKAGE}.components.character.character_set"
).CharacterSet
Configuration = importlib.import_module(
    f"{PACKAGE}.components.configuration.configuration"
).Configuration
exceptions = importlib.import_module(f"{PACKAGE}.components.exceptions")
ConfigurationLoadError = exceptions.ConfigurationLoadError
ConfigurationValidationError = exceptions.ConfigurationValidationError
InvalidCharacterError = exceptions.InvalidCharacterError
PlugRegistryValidationError = exceptions.PlugRegistryValidationError
Axle = importlib.import_module(f"{PACKAGE}.components.mechanism.axle").Axle
Shaft = importlib.import_module(f"{PACKAGE}.components.mechanism.shaft").Shaft
Plug = importlib.import_module(f"{PACKAGE}.components.plug.plug").Plug
PlugRegistry = importlib.import_module(
    f"{PACKAGE}.components.plug.plug_registry"
).PlugRegistry
Plugboard = importlib.import_module(
    f"{PACKAGE}.components.plug.plugboard"
).Plugboard
Rotor = importlib.import_module(f"{PACKAGE}.components.rotor.rotor").Rotor


def valid_config():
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


class CharacterSetTests(unittest.TestCase):
    def test_character_indexes_follow_configured_order(self):
        characters = CharacterSet(["C", "A", "B"])

        self.assertEqual(characters.fcode("A"), 1)
        self.assertEqual(characters.bcode(2), "B")
        self.assertEqual(len(characters), 3)


class PlugTests(unittest.TestCase):
    def test_plugboard_maps_cycles_in_both_directions(self):
        board = Plugboard(PlugRegistry([Plug("ABC")]))

        self.assertEqual(board.fplug("A"), "B")
        self.assertEqual(board.bplug("A"), "C")
        self.assertEqual(board.fplug("D"), "D")

    def test_registry_rejects_overlapping_cycles(self):
        with self.assertRaises(PlugRegistryValidationError):
            PlugRegistry(["ABC", "CD"])


class RotorTests(unittest.TestCase):
    def test_forward_and_backward_wiring_are_inverses_at_each_offset(self):
        rotor = Rotor([2, 0, 3, 1])

        for pointer in range(4):
            for index in range(4):
                with self.subTest(pointer=pointer, index=index):
                    self.assertEqual(
                        rotor.bcode(rotor.fcode(index, pointer), pointer),
                        index,
                    )

    def test_axle_steps_rotors_at_their_thresholds(self):
        shaft = Shaft(
            4,
            ["fast", "slow"],
            {"fast": [0, 1, 2, 3], "slow": [0, 1, 2, 3]},
        )
        axle = Axle(shaft, rotation_base=2)
        fast, slow = list(axle.get_rotors())

        axle.rotate(1)
        self.assertEqual((fast.pointer, slow.pointer), (1, 0))

        axle.rotate(2)
        self.assertEqual((fast.pointer, slow.pointer), (0, 1))


class ConfigurationAndMachineTests(unittest.TestCase):
    def test_missing_setting_is_reported_as_structured_validation_error(self):
        config_data = valid_config()
        del config_data["setting"]["factor"]

        with self.assertRaises(ConfigurationValidationError) as raised:
            Configuration(config_data)

        self.assertIn(
            ("setting.factor", "missing_key"),
            [(error.field, error.code) for error in raised.exception.errors],
        )

    def test_loads_configuration_from_json_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(valid_config()), encoding="utf-8")

            config = Configuration(path)

        self.assertTrue(config.validate())

    def test_invalid_json_file_raises_configuration_load_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text("{", encoding="utf-8")

            with self.assertRaises(ConfigurationLoadError):
                Configuration(path)

    def test_separate_machine_instances_round_trip_encoded_text(self):
        config = Configuration(valid_config())

        encoded = Enigma(config).encode("ABCDAB")
        decoded = Enigma(config).decode(encoded)

        self.assertEqual(decoded, "ABCDAB")

    def test_machine_rejects_characters_outside_its_character_set(self):
        machine = Enigma(Configuration(valid_config()))

        with self.assertRaises(InvalidCharacterError):
            machine.encode("!")


if __name__ == "__main__":
    unittest.main()
