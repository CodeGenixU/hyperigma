import logging

from ..components import (
    Axle,
    Configuration,
    InvalidCharacterError,
    Plugboard,
    ValidationError,
)

logger = logging.getLogger(__name__)

class Enigma:
    """Coordinate the configured rotors and plugboard for Enigma encoding."""

    def __init__(
        self,
        config: Configuration = None
    ) -> None:
        """
        Initialize the Enigma machine from a validated configuration.

        Args:
            config: Configuration containing the character set, plugboard, and shaft.

        Raises:
            ValueError: If no configuration is provided.
            TypeError: If config is not a Configuration instance.
            ValidationError: If the configuration is invalid.
        """
        logger.debug("Initializing Enigma machine components")

        if config is None:
            raise ValueError("Configuration must be provided to initialize Enigma")

        if not isinstance(config, Configuration):
            raise TypeError("config must be a Configuration instance")

        if not config.validate():
            raise ValidationError("Invalid Enigma configuration")
        self.character_set = config.characters
        self.pointer = config.iteration
        self.size = config.size
        self.factor = config.factor
        self.axle = Axle(shaft = config.shaft, initial_position = self.pointer, rotation_base = config.factor)
        self.plugboard = Plugboard(config.registry)

        # Log initialization
        logger.info("Enigma initialized")

    def reflector(self, index: int) -> int:
        """
        Reflect an index across the configured character range.

        Args:
            index: Character index to reflect.

        Returns:
            The reflected character index.
        """
        return (self.size - 1) - index
    
    def encode_char(self, char: str) -> str:
        """
        Encode one character and advance the machine.
        
        Args:
            char (str): Character to encode or decode.
            
        Returns:
            str: Encoded or decoded character.
            
        Raises:
            InvalidCharacterError: If character is not in configured character set.
        """

        if char not in self.character_set:
            raise InvalidCharacterError(
                f"Character '{char}' is not in the configured character set"
            )

        # 1. Plugboard forward mapping
        c1 = self.plugboard.forward(char)

        # 2. Convert character to index
        idx = self.character_set.to_index(c1)

        # 3. Pass forward through rotor states (from position 0 to N-1)
        r1 = self.axle.forward(idx)

        # 4. Reflector pass (reverses signal)
        refl = self.reflector(r1)

        # 5. Pass backward through rotor states (from position N-1 down to 0)
        r2 = self.axle.backward(refl)

        # 6. Convert index back to character
        c2 = self.character_set.to_character(r2)

        # 7. Plugboard backward mapping
        final_char = self.plugboard.backward(c2)

        self.pointer += 1  # Increment pointer for next character
        # 8. Step rotors for next character
        self.axle.rotate(self.pointer)

        return final_char

    def encode(self, text: str) -> str:
        """Encode a complete text string.

        Args:
            text: Text to encode.

        Returns:
            The encoded text.
        """
        return "".join(self.encode_char(c) for c in text)

    def decode(self, text: str) -> str:
        """Decode a complete text string using the same reversible process.

        Args:
            text: Text to decode.

        Returns:
            The decoded text.
        """
        return self.encode(text)
    