"""Load, validate, and assemble Enigma machine configuration."""

import json
from pathlib import Path

from ..character import CharacterSet
from ..DTO import InvalidValue
from ..exceptions import (
    CharacterSetValidationError,
    ConfigurationLoadError,
    ConfigurationValidationError,
    PlugRegistryValidationError,
    ShaftValidationError,
)
from ..mechanism import Shaft
from ..plug import PlugRegistry


class Configuration:
    """
    Data structure for loading, parsing, and validating Enigma machine configuration.
    """
    def __init__(self, config: dict | str | Path | None = None) -> None:
        """
        Initialize Configuration from a dictionary or JSON file path.
        
        Args:
            config (Union[dict, str, Path]): Config dict or file path.
        """
        
        self.characters: CharacterSet = None   
        self.registry: PlugRegistry = None
        self.shaft: Shaft = None

        self.iteration: int = None
        self.factor: int = None
        
        self.size: int = None

        if config is not None:
            if isinstance(config, dict):
                self._load_from_dict(config)
            elif isinstance(config, (str, Path)):
                self._load_from_dict(self._read_json_file(config))
            else:
                raise TypeError("Config must be a dict, Path or str.")

    @staticmethod
    def _read_json_file(file_path: str | Path) -> dict:
        """Read a JSON configuration file.

        Args:
            file_path: Path to the JSON configuration file.

        Returns:
            The decoded configuration dictionary.

        Raises:
            ConfigurationError: If the file cannot be read or decoded.
        """
        try:
            with open(file_path, encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError as e:
            raise ConfigurationLoadError(f"Configuration file not found: {file_path}") from e
        except json.JSONDecodeError as e:
            raise ConfigurationLoadError(
                f"Invalid JSON in configuration file '{file_path}' "
                f"(line {e.lineno}, column {e.colno})"
            ) from e
        except OSError as e:
            raise ConfigurationLoadError(f"Could not read configuration file '{file_path}': {e}") from e

    def _load_from_dict(self, config: dict) -> None:
        """Load and validate configuration data from a dictionary.

        Args:
            config: Configuration dictionary to load.

        Raises:
            ValidationError: If any configuration component is invalid.
        """
        # Perform comprehensive pretest
        
        errors = Configuration.validate_schema(config)
        if errors:
            raise ConfigurationValidationError("Invalid configuration", errors=errors)

        char_errors = CharacterSet.test(config["characters"])
        if char_errors:
            raise CharacterSetValidationError("Invalid character set", errors=char_errors)

        plug_errors = PlugRegistry.test(config["plugs"])
        if plug_errors:
            raise PlugRegistryValidationError("Invalid plugregistry", errors=plug_errors)

        character_set = CharacterSet(config["characters"])
        registry = PlugRegistry(config["plugs"])

        shaft_errors = Shaft.test(len(character_set), config["setting"]["sequence"], config["rotors"])
        if shaft_errors:
            raise ShaftValidationError("Invalid rotor assembly", errors=shaft_errors)

        shaft = Shaft(len(character_set), config["setting"]["sequence"], config["rotors"])

        self.add_characters(character_set)
        self.add_plug_registry(registry)
        self.add_shaft(shaft)
        self.factor = config["setting"]["factor"]
        self.iteration = config["setting"]["iteration"]

    @staticmethod
    def validate_schema(config: dict) -> list[InvalidValue]:
            """Validate a configuration dictionary against the expected schema.

            Args:
                config: Configuration dictionary to validate.

            Returns:
                Validation errors, or an empty list when valid.
            """
    
            errors = []

            required_keys = ["characters", "rotors", "setting", "plugs"]
            required_setting_keys = ["sequence", "iteration", "factor"]
            
            if not isinstance(config, dict):
                errors.append(InvalidValue(
                    field="config",
                    code="invalid_type",
                    message="Configuration must be a dictionary",
                ))
                return errors
    
            # Check for required top-level keys
            for key in required_keys:
                if key not in config:
                    errors.append(InvalidValue(
                        field=key,
                        code="missing_key",
                        message=f"Missing required key '{key}'",
                    ))
            if errors:
                return errors

            rotors = config.get("rotors")
            if not isinstance(rotors, dict):
                errors.append(InvalidValue(
                    field="rotors",
                    code="invalid_type",
                    message="'rotors' must be a dictionary",
                ))
                        
            # Validate 'setting' structure
            setting = config.get("setting")
            if not isinstance(setting, dict):
                errors.append(InvalidValue(
                    field="setting",
                    code="invalid_type",
                    message="'setting' must be a dictionary",
                ))
            else:
                for s_key in required_setting_keys:
                    if s_key not in setting:
                        errors.append(InvalidValue(
                            field=f"setting.{s_key}",
                            code="missing_key",
                            message=f"Missing setting key '{s_key}'",
                        ))
                    elif s_key == "iteration":
                        val = setting[s_key]
                        if not isinstance(val, int) or isinstance(val, bool):
                            errors.append(InvalidValue(
                                field="setting.iteration",
                                code="invalid_type",
                                message="'iteration' must be an integer",
                            ))
                        elif val < 0:
                            errors.append(InvalidValue(
                                field="setting.iteration",
                                code="out_of_range",
                                message="'iteration' must be non-negative",
                            ))
                    elif s_key == "factor":
                        val = setting[s_key]
                        if not isinstance(val, int) or isinstance(val, bool):
                            errors.append(InvalidValue(
                                field="setting.factor",
                                code="invalid_type",
                                message="'factor' must be an integer",
                            ))
                        elif val <= 0:
                            errors.append(InvalidValue(
                                field="setting.factor",
                                code="out_of_range",
                                message="'factor' must be a positive integer",
                            ))
                    elif s_key == "sequence":
                        sequence = setting[s_key]
                        if not isinstance(sequence, (list, tuple)) or not all(isinstance(i, str) for i in sequence):
                            errors.append(InvalidValue(
                                field="setting.sequence",
                                code="invalid_type",
                                message="'sequence' must be a list of strings",
                            ))
                        elif len(sequence) == 0:
                            errors.append(InvalidValue(
                                field="setting.sequence",
                                code="empty_sequence",
                                message="'sequence' cannot be empty",
                            ))
                        elif isinstance(rotors, dict):
                            for i in sequence:
                                if i not in rotors:
                                    errors.append(InvalidValue(
                                        field=f"setting.sequence[{i}]",
                                        code="unknown_rotor",
                                        message=f"Rotor '{i}' not defined in 'rotors'",
                                    ))
                                else:
                                    wiring = rotors.get(i)
                                    if (
                                        not isinstance(wiring, (list, tuple))
                                        or not all(isinstance(j, int) and not isinstance(j, bool) for j in wiring)
                                    ):
                                        errors.append(InvalidValue(
                                            field=f"rotors.{i}",
                                            code="invalid_type",
                                            message="Rotor wiring must be a list of integers",
                                        ))
                
            characters = config.get("characters")
            if not isinstance(characters, (list, tuple)) or not all(True if isinstance(i, str) and len(i) == 1 else False for i in characters):
                errors.append(InvalidValue(
                    field="characters",
                    code="invalid_type",
                    message="'characters' must be a list of single character strings",
                ))
            
                        
            
            plugs = config.get("plugs")
            if not isinstance(plugs, (list, tuple)) or not all(isinstance(i, str) for i in plugs):
                errors.append(InvalidValue(
                    field="plugs",
                    code="invalid_type",
                    message="'plugs' must be a list of strings",
                ))
            
                        
            return errors

    def add_characters(self,character: CharacterSet) -> None:
        """Add a character set to the configuration.

        Args:
            character: Character set to add.
        """
        if not isinstance(character, CharacterSet):
            raise CharacterSetValidationError(
                "Invalid character set",
                errors=[InvalidValue(
                    field="characters",
                    code="invalid_type",
                    message="Expected a CharacterSet instance",
                )],
            )
        self.characters = character
        self.size = len(character)

    def add_plug_registry(self, registry: PlugRegistry) -> None:
        """Add a plug registry to the configuration.

        Args:
            registry: PlugRegistry to add.
        """
        if self.characters is None:
            raise PlugRegistryValidationError(
                "Invalid plugregistry",
                errors=[InvalidValue(
                    field="characters",
                    code="missing_dependency",
                    message="CharacterSet must be set before adding a plugregistry",
                )],
            )
        if self.registry is not None:
            raise PlugRegistryValidationError(
                "Invalid plugregistry",
                errors=[InvalidValue(
                    field="plugregistry",
                    code="already_set",
                    message="PlugRegistry has already been set",
                )],
            )
        if not isinstance(registry, PlugRegistry):
            raise PlugRegistryValidationError(
                "Invalid plugregistry",
                errors=[InvalidValue(
                    field="plugregistry",
                    code="invalid_type",
                    message="Expected a PlugRegistry instance",
                )],
            )
        conflicts = set(registry.characters()).difference(self.characters.characters)
        if conflicts:
            raise PlugRegistryValidationError(
                "Invalid plugregistry",
                errors=[InvalidValue(
                    field="plugs",
                    code="unknown_character",
                    message="Contains characters outside the configured character set",
                    extra_info=sorted(conflicts),
                )],
            )
        self.registry = registry

    def add_shaft(self, shaft: Shaft) -> None:
        """Add a rotor shaft to the configuration.

        Args:
            shaft: Shaft to add.
        """
        if self.characters is None:
                    raise ShaftValidationError(
                        "Invalid rotor shaft",
                        errors=[InvalidValue(
                            field="characters",
                            code="missing_dependency",
                            message="CharacterSet must be set before adding a shaft",
                        )],
                    )
        if self.shaft is not None:
            raise ShaftValidationError(
                "Invalid rotor shaft",
                errors=[InvalidValue(
                    field="shaft",
                    code="already_set",
                    message="Shaft has already been set",
                )],
            )
        if not isinstance(shaft, Shaft):
                    raise ShaftValidationError(
                        "Invalid rotor shaft",
                        errors=[InvalidValue(
                            field="shaft",
                            code="invalid_type",
                            message="Expected a Shaft instance",
                        )],
                    )
        if shaft.size != self.size:
            raise ShaftValidationError(
                "Invalid rotor assembly",
                errors=[InvalidValue(
                    field="rotors",
                    code="size_mismatch",
                    message=f"Rotor size {shaft.size} does not match character set size {self.size}",
                )],
            )
        self.shaft = shaft

    def validate(self) -> bool:
        """Validate that all required components are configured.

        Returns:
            True when the configuration is complete and valid.
        """

        if self.characters is None or not isinstance(self.characters, CharacterSet):
            return False
        if self.registry is None or not isinstance(self.registry, PlugRegistry):
            return False
        if self.shaft is None or not isinstance(self.shaft, Shaft):
            return False
        if not isinstance(self.iteration, int) or isinstance(self.iteration, bool):
            return False
        if not isinstance(self.factor, int) or isinstance(self.factor, bool):
            return False
        return True
