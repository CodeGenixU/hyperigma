"""Minimal runnable example using the Hyperigma package."""

from pathlib import Path

from hyperigma import Configuration, Enigma


def main() -> None:
    config_path = Path(__file__).resolve().parent / "configurations" / "example.json"
    config = Configuration(config_path)

    message = "HELLOWORLD1234564Ukar"
    encoded = Enigma(config).encode(message)
    decoded = Enigma(config).decode(encoded)

    print(f"Original: {message}")
    print(f"Encoded:  {encoded}")
    print(f"Decoded:  {decoded}")
    assert decoded == message


if __name__ == "__main__":
    main()
