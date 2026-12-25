# Hyperigma

Hyperigma is a dependency-free Python framework for experimenting with
configurable classical cipher machines. Its initial machine model is an
Enigma-style machine that transforms configured characters through a plugboard,
an ordered rotor assembly, a complement reflector, and the reverse rotor path.

The machine is stateful: encoding advances the rotor positions after every
character. Decoding uses the same reversible operation, so independent
operations should use separate `Enigma` instances.

> **Disclaimer:** Hyperigma is an educational and experimental classical cipher
> framework, not modern secure cryptography.

## Requirements

- Python `>= 3.10`
- Zero runtime dependencies

## Installation

Install from source in editable mode (with test and dev tools):

```bash
python -m pip install -e ".[test,dev]"
```

Or install only the core package:

```bash
python -m pip install .
```

## Quick start

```python
from hyperigma import Configuration, Enigma

config = Configuration("examples/configurations/example.json")

encoder = Enigma(config)
encoded = encoder.encode("HELLOWORLD1234564Ukar")

decoder = Enigma(config)
decoded = decoder.decode(encoded)

assert decoded == "HELLOWORLD1234564Ukar"
```

You can also run the included example script:

```bash
python examples/basic_machine.py
```

`Enigma` accepts a validated `Configuration` object. Passing a file path
directly to `Enigma` is not supported; construct `Configuration` first.

## Configuration

See [`examples/configurations/example.json`](examples/configurations/example.json)
for a complete working example. Its top-level fields are:

```json
{
  "setting": {
    "sequence": ["a", "b", "c"],
    "iteration": 25,
    "factor": 10
  },
  "plugs": ["ABCD", "@[{()}]?", "0123456789"],
  "characters": ["..."],
  "rotors": {
    "a": ["..."],
    "b": ["..."],
    "c": ["..."]
  }
}
```

- `characters` defines the non-empty character domain used by the machine.
- `plugs` defines disjoint cyclic plug paths. Every character may belong to at
  most one path, and every plug character must exist in `characters`.
- `rotors` maps rotor names to integer wiring permutations of `0..len(characters)-1`.
- `setting.sequence` selects the non-empty rotor order.
- `setting.iteration` sets the non-negative initial machine pointer.
- `setting.factor` sets the positive integer rotation base for rotor stepping.

## Components

See [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) for the complete reference of
every class, method, input/output type, exception, and signal-flow detail.

- `Configuration` loads JSON files or dictionaries and assembles the machine.
- `CharacterSet` validates characters and converts between characters and indices.
- `Plug` represents one cyclic plug mapping.
- `PlugRegistry` is the mutable setup-time collection of plug cycles.
- `Plugboard` is the immutable runtime snapshot created from a registry.
- `Rotor` stores immutable forward and reverse wiring.
- `RotorState` stores a rotor's active position.
- `Shaft` validates and orders rotors.
- `Axle` links rotor states, performs forward and reverse traversal, and steps rotors.
- `Enigma` coordinates the complete transformation.

## Development

Run the test suite:

```bash
pytest
```

Run linting:

```bash
ruff check src tests examples
```

Build distributions:

```bash
python -m build
python -m twine check dist/*
```

## Project layout

```text
pyproject.toml
src/hyperigma/
├── __init__.py
├── machine/
│   └── enigma.py
└── components/
    ├── character/
    ├── configuration/
    ├── DTO/
    ├── exceptions/
    ├── mechanism/
    ├── plug/
    └── rotor/
examples/
├── basic_machine.py
└── configurations/example.json
tests/
├── conftest.py
├── unit/
└── integration/
```

## License

Hyperigma is distributed under the GNU General Public License, version 3.
See [`LICENSE`](LICENSE).
