# Hyperigma API Reference

Complete reference for every public class, method, DTO, and exception in `hyperigma` (`0.1.0`).

---

## Table of Contents

1. [Imports & Quick Start](#1-imports--quick-start)
2. [How the Machine Works (Signal Pipeline)](#2-how-the-machine-works-signal-pipeline)
3. [Machine Coordinator (`hyperigma.machine.enigma`)](#3-machine-coordinator-hyperigmamachineenigma)
   - [`Enigma`](#enigma) (`__init__`, `reflector`, `encode_char`, `encode`, `decode`)
4. [Configuration (`hyperigma.components.configuration`)](#4-configuration-hyperigmacomponentsconfiguration)
   - [`Configuration`](#configuration)
5. [Character Domain (`hyperigma.components.character`)](#5-character-domain-hyperigmacomponentscharacter)
   - [`CharacterSet`](#characterset)
6. [Plugboard (`hyperigma.components.plug`)](#6-plugboard-hyperigmacomponentsplug)
   - [`Plug`](#plug)
   - [`PlugRegistry`](#plugregistry)
   - [`Plugboard`](#plugboard)
7. [Rotors (`hyperigma.components.rotor`)](#7-rotors-hyperigmacomponentsrotor)
   - [`Rotor`](#rotor)
   - [`RotorState`](#rotorstate)
8. [Rotor Mechanism (`hyperigma.components.mechanism`)](#8-rotor-mechanism-hyperigmacomponentsmechanism)
   - [`Shaft`](#shaft)
   - [`Axle`](#axle)
9. [Validation DTO & Exceptions](#9-validation-dto--exceptions)
   - [`InvalidValue`](#invalidvalue)
   - [Exception Hierarchy](#exception-hierarchy)
10. [Configuration JSON Reference](#10-configuration-json-reference)

---

## 1. Imports & Quick Start

Top-level public imports:

```python
from hyperigma import Configuration, Enigma, __version__
```

Component-level imports (for building or testing parts independently):

```python
from hyperigma.components import (
    Axle,
    CharacterSet,
    Configuration,
    InvalidCharacterError,
    InvalidValue,
    Plug,
    Plugboard,
    PlugRegistry,
    Rotor,
    RotorState,
    Shaft,
    ValidationError,
)
```

Minimal round-trip example:

```python
from hyperigma import Configuration, Enigma

config = Configuration({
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
})

encoded = Enigma(config).encode("ABCDAB")
decoded = Enigma(config).decode(encoded)
assert decoded == "ABCDAB"
```

---

## 2. How the Machine Works (Signal Pipeline)

Each call to `Enigma.encode_char(char)` processes one character through 8 steps:

```text
char
  └─▶ 1. Plugboard.forward(char)      (cyclic forward character swap)
  └─▶ 2. CharacterSet.to_index(c1)    (character -> integer index 0..N-1)
  └─▶ 3. Axle.forward(idx)            (forward through RotorState 0 -> K-1)
  └─▶ 4. Enigma.reflector(r1)         (complement reflection: (N - 1) - r1)
  └─▶ 5. Axle.backward(refl)          (backward through RotorState K-1 -> 0)
  └─▶ 6. CharacterSet.to_character(r2)(integer index -> character)
  └─▶ 7. Plugboard.backward(c2)       (cyclic backward character swap)
  └─▶ 8. pointer += 1; Axle.rotate(pointer)   (step rotors for next character)
```

Because `Plugboard.backward` is the exact inverse of `Plugboard.forward`, `Axle.backward` is the exact inverse of `Axle.forward` at the current rotor positions, and `reflector` is an involution (`reflector(reflector(x)) == x`), encoding and decoding are symmetric. Two `Enigma` instances initialised from the same `Configuration` will therefore invert each other's output.

---

## 3. Machine Coordinator (`hyperigma.machine.enigma`)

### `Enigma`

Coordinates `CharacterSet`, `Plugboard`, `Axle`, and the complement reflector for stateful character-by-character encoding and decoding.

**Attributes:**
- `character_set: CharacterSet` — Configured character domain.
- `pointer: int` — Current step counter (starts at `config.iteration`, increments by `1` after each character).
- `size: int` — Number of characters in `characterSet`.
- `factor: int` — Configured rotation base.
- `axle: Axle` — Linked chain of `RotorState` objects.
- `plugboard: Plugboard` — Immutable runtime plugboard snapshot.

#### `Enigma.__init__(config: Configuration | None = None) -> None`
- **Inputs:**
  - `config` (`Configuration`): A validated `Configuration` instance.
- **Outputs:** `None`.
- **Raises:**
  - `ValueError`: If `config` is `None`.
  - `TypeError`: If `config` is not a `Configuration` instance.
  - `ValidationError`: If `config.validate()` returns `False`.
- **How it works:** Validates `config`, copies scalar settings (`size`, `factor`, `pointer`), constructs a fresh `Axle` (creating independent `RotorState` objects) and a `Plugboard` snapshot from `config.registry`.

#### `Enigma.reflector(index: int) -> int`
- **Inputs:**
  - `index` (`int`): Character index in `0 .. size - 1`.
- **Outputs:** `int` — Reflected index `(self.size - 1) - index`.
- **How it works:** Mirrors the index across the character range (an involution: applying it twice returns `index`).

#### `Enigma.encode_char(char: str) -> str`
- **Inputs:**
  - `char` (`str`): Single character present in `self.character_set`.
- **Outputs:** `str` — Transformed character.
- **Raises:**
  - `InvalidCharacterError`: If `char` is not in `self.character_set`.
- **How it works:** Executes the 8-step signal pipeline above, increments `self.pointer`, and calls `self.axle.rotate(self.pointer)` to advance rotors for the next character.

#### `Enigma.encode(text: str) -> str`
- **Inputs:**
  - `text` (`str`): Input string of characters in `self.character_set`.
- **Outputs:** `str` — Encoded string of the same length.
- **Raises:**
  - `InvalidCharacterError`: If any character in `text` is outside `self.character_set`.
- **How it works:** Calls `self.encode_char(c)` for each character `c` in `text` and joins the results. Advances machine state for each character processed.

#### `Enigma.decode(text: str) -> str`
- **Inputs:**
  - `text` (`str`): Encoded string.
- **Outputs:** `str` — Decoded string.
- **How it works:** Delegates directly to `self.encode(text)`. Use a fresh `Enigma(config)` instance (or one at the same initial state) to decode a message produced by another `Enigma(config)` instance.

---

## 4. Configuration (`hyperigma.components.configuration`)

### `Configuration`

Loads, validates, and assembles machine components from a dictionary, a JSON file path, or manual component calls.

**Attributes:**
- `characters: CharacterSet | None`
- `registry: PlugRegistry | None`
- `shaft: Shaft | None`
- `iteration: int | None`
- `factor: int | None`
- `size: int | None`

#### `Configuration.__init__(config: dict | str | Path | None = None) -> None`
- **Inputs:**
  - `config` (`dict | str | Path | None`): Configuration dictionary, path to a JSON file, or `None` to construct an empty `Configuration` for manual assembly.
- **Outputs:** `None`.
- **Raises:**
  - `TypeError`: If `config` is not `None`, `dict`, `str`, or `Path`.
  - `ConfigurationLoadError`: If a file path is missing, unreadable, or contains invalid JSON.
  - `ConfigurationValidationError`: If structural/schema validation fails.
  - `CharacterSetValidationError`, `PlugRegistryValidationError`, `ShaftValidationError`: If component validation fails.

#### `Configuration.validate_schema(config: dict) -> list[InvalidValue]` *(staticmethod)*
- **Inputs:**
  - `config` (`dict`): Raw configuration dictionary.
- **Outputs:** `list[InvalidValue]` — List of structural errors (empty when valid).
- **How it works:** Checks that `config` is a `dict` with required top-level keys (`characters`, `rotors`, `setting`, `plugs`), validates `setting` (`sequence` non-empty list/tuple of strings referencing defined `rotors`, `iteration >= 0` non-bool `int`, `factor > 0` non-bool `int`), validates `rotors` values as lists/tuples of non-bool `int`, validates `characters` as single-character strings, and validates `plugs` as strings.

#### `Configuration.add_characters(character: CharacterSet) -> None`
- **Inputs:**
  - `character` (`CharacterSet`): Validated character set.
- **Outputs:** `None`.
- **Raises:**
  - `CharacterSetValidationError`: If `character` is not a `CharacterSet` instance.
- **How it works:** Sets `self.characters` and `self.size = len(character)`.

#### `Configuration.add_plug_registry(registry: PlugRegistry) -> None`
- **Inputs:**
  - `registry` (`PlugRegistry`): Validated plug registry.
- **Outputs:** `None`.
- **Raises:**
  - `PlugRegistryValidationError`: If `characters` is not set yet (`missing_dependency`), `registry` was already set (`already_set`), `registry` is the wrong type (`invalid_type`), or any plug character is not in `self.characters` (`unknown_character`).

#### `Configuration.add_shaft(shaft: Shaft) -> None`
- **Inputs:**
  - `shaft` (`Shaft`): Validated rotor shaft.
- **Outputs:** `None`.
- **Raises:**
  - `ShaftValidationError`: If `characters` is not set yet (`missing_dependency`), `shaft` was already set (`already_set`), `shaft` is the wrong type (`invalid_type`), or `shaft.size != self.size` (`size_mismatch`).

#### `Configuration.validate() -> bool`
- **Inputs:** None.
- **Outputs:** `bool` — `True` when `characters`, `registry`, `shaft`, `iteration` (non-bool `int`), and `factor` (non-bool `int`) are all present and valid; `False` otherwise.

---

## 5. Character Domain (`hyperigma.components.character`)

### `CharacterSet`

Manages the ordered alphabet of unique single-character strings and maps between characters and integer indices `0 .. size - 1`.

**Attributes:**
- `characters: tuple[str, ...]`
- `char_to_idx: dict[str, int]`
- `idx_to_char: dict[int, str]`
- `size: int`

#### `CharacterSet.__init__(characters: list[str] | tuple[str, ...]) -> None`
- **Inputs:**
  - `characters` (`list[str] | tuple[str, ...]`): Non-empty sequence of unique 1-character strings.
- **Raises:**
  - `CharacterSetValidationError`: If validation via `test()` fails.

#### `CharacterSet.to_index(char: str) -> int`
- **Inputs:** `char` (`str`).
- **Outputs:** `int` — Index of `char` (`0 .. size - 1`).
- **Raises:** `InvalidCharacterError` if `char` is not in the set.

#### `CharacterSet.to_character(index: int) -> str`
- **Inputs:** `index` (`int`).
- **Outputs:** `str` — Character at `index`.
- **Raises:** `IndexError` if `index < 0` or `index >= size`.

#### `CharacterSet.test(characters: list[str] | tuple[str, ...]) -> list[InvalidValue]` *(staticmethod)*
- **Inputs:** `characters`.
- **Outputs:** `list[InvalidValue]` — Checks `list`/`tuple` type (`invalid_type`), non-empty (`empty_characters`), 1-character strings (`invalid_character`), and uniqueness (`duplicate_character`).

#### Dunder methods
- `__len__() -> int`: Returns `self.size`.
- `__contains__(char: str) -> bool`: Returns `char in self.characters`.
- `__repr__() -> str`: Returns `"CharacterSet([...])"` in index order.

---

## 6. Plugboard (`hyperigma.components.plug`)

### `Plug`

Represents a single cyclic character swap (e.g. `"ABC"` maps `A -> B -> C -> A` forward, and `A -> C -> B -> A` backward). Characters not in the cycle map to themselves.

#### `Plug.__init__(plug_cycle: list[str] | tuple[str, ...] | str) -> None`
- **Inputs:** `plug_cycle` — Non-empty string/list/tuple of unique single-character strings.
- **Raises:** `PlugValidationError` if `test(plug_cycle)` returns errors.
- **How it works:** Precomputes `_f_map` and `_b_map` dictionaries for O(1) lookups.

#### `Plug.forward(character: str) -> str`
- **Inputs:** `character` (`str`).
- **Outputs:** `str` — Next character in the cycle, or `character` if unmapped.

#### `Plug.backward(character: str) -> str`
- **Inputs:** `character` (`str`).
- **Outputs:** `str` — Previous character in the cycle, or `character` if unmapped.

#### `Plug.contains(character: str) -> bool`
- **Inputs:** `character` (`str`).
- **Outputs:** `bool` — `True` if `character` belongs to this cycle.

#### `Plug.test(cycle) -> list[InvalidValue]` *(staticmethod)*
- **Inputs:** `cycle`.
- **Outputs:** `list[InvalidValue]` — Validates type (`str | list | tuple`), non-empty (`empty_cycle`), 1-char strings (`invalid_character`), and uniqueness (`duplicate_character`).

#### Dunder methods
- `__str__() -> str`: Joined cycle string (e.g. `"ABC"`).
- `__repr__() -> str`: `"Plug(('A', 'B', 'C'))"`.

---

### `PlugRegistry`

Mutable setup-time collection of disjoint `Plug` cycles.

#### `PlugRegistry.__init__(plugs: list[Plug] | tuple[Plug, ...] | list[str] | tuple[str, ...] | None = None) -> None`
- **Inputs:** `plugs` — Optional sequence of `Plug` objects or cycle strings, or `None` for an empty registry.
- **Raises:** `PlugRegistryValidationError` if `plugs` is invalid or has overlapping characters.

#### `PlugRegistry.add_plug(plug: Plug) -> None`
- **Inputs:** `plug` (`Plug`).
- **Outputs:** `None`.
- **Raises:** `PlugRegistryValidationError` if `plug` is not a `Plug`, fails `Plug.test`, or shares any character with existing plugs (`overlapping_characters`).

#### `PlugRegistry.characters() -> set[str]`
- **Inputs:** None.
- **Outputs:** `set[str]` — Copy of all characters present across registered plug cycles.

#### `PlugRegistry.test(plugs) -> list[InvalidValue]` *(staticmethod)*
- **Inputs:** `plugs`.
- **Outputs:** `list[InvalidValue]` — Validates `list`/`tuple` type, each cycle via `Plug.test`, and cross-cycle disjointness (`overlapping_characters`).

---

### `Plugboard`

Immutable runtime snapshot created from a `PlugRegistry`. Modifying the `PlugRegistry` afterward does not affect an existing `Plugboard`.

#### `Plugboard.__init__(registry: PlugRegistry) -> None`
- **Inputs:** `registry` (`PlugRegistry`).
- **Raises:** `PlugboardValidationError` if `registry` is not a `PlugRegistry` instance.

#### `Plugboard.forward(character: str) -> str`
- **Inputs:** `character` (`str`).
- **Outputs:** `str` — Forward-mapped character via its matching `Plug`, or `character` if unmapped.

#### `Plugboard.backward(character: str) -> str`
- **Inputs:** `character` (`str`).
- **Outputs:** `str` — Backward-mapped character via its matching `Plug`, or `character` if unmapped.

---

## 7. Rotors (`hyperigma.components.rotor`)

### `Rotor`

Immutable, stateless rotor wiring specification (a permutation of `0 .. size - 1`).

#### `Rotor.__init__(wiring: list[int] | tuple[int, ...], size: int | None = None, name: str | None = None) -> None`
- **Inputs:**
  - `wiring`: Permutation of `0 .. size - 1`.
  - `size`: Expected alphabet size (defaults to `len(wiring)` if `None`).
  - `name`: Optional rotor label.
- **Raises:** `RotorValidationError` if `test(wiring, self.size)` returns errors.
- **How it works:** Stores `self.rotor` as an immutable tuple and precomputes `self.reverse_rotor` so `reverse_rotor[wiring[i]] == i`.

#### `Rotor.forward(n: int, pointer: int) -> int`
- **Inputs:** `n` (`int` index), `pointer` (`int` rotor offset).
- **Outputs:** `int` — `(self.rotor[(n + pointer) % size] - pointer) % size`.

#### `Rotor.backward(n: int, pointer: int) -> int`
- **Inputs:** `n` (`int` index), `pointer` (`int` rotor offset).
- **Outputs:** `int` — `(self.reverse_rotor[(n + pointer) % size] - pointer) % size`. Exact inverse of `forward(n, pointer)`.

#### `Rotor.test(rotor: list[int] | tuple[int, ...], size: int) -> list[InvalidValue]` *(staticmethod)*
- **Inputs:** `rotor`, `size`.
- **Outputs:** `list[InvalidValue]` — Validates type (`list`/`tuple`), length (`size_mismatch`), non-bool `int` elements (`invalid_type`), and permutation completeness (`extra_indices`, `duplicate_indices`, `missing_indices`).

#### Dunder methods
- `__len__() -> int`: Returns `self.size`.
- `__repr__() -> str`: `"Rotor(name=..., size=...)"`.

---

### `RotorState`

Mutable runtime state for a single `Rotor` mounted at a given `position` on an `Axle`.

#### `RotorState.__init__(rotor: Rotor, position: int = 0, rotation_base: int = 0, initial_position: int = 0, name: str | None = None) -> None`
- **Inputs:**
  - `rotor` (`Rotor`): Underlying immutable rotor wiring.
  - `position` (`int >= 0`, non-bool): Slot index (`0` = fastest/first rotor).
  - `rotation_base` (`int >= 0`, non-bool): Stepping base; `0` falls back to `rotor.size`.
  - `initial_position` (`int >= 0`, non-bool): Initial machine pointer.
  - `name` (`str | None`): Optional override; defaults to `rotor.name`.
- **Raises:** `RotorStateValidationError` on invalid types/booleans/negative values.
- **How it works:** Initialises `self.pointer = (initial_position // (self.rotation_base ** self.position)) % self.rotation_base` and doubly-linked pointers `next` / `prev`.

#### `RotorState.rotate(steps: int = 1) -> None`
- **Inputs:** `steps` (`int`, default `1`).
- **Outputs:** `None`.
- **How it works:** Advances `self.pointer = (self.pointer + steps) % self.rotation_base`.

#### `RotorState.forward(n: int) -> int` / `RotorState.backward(n: int) -> int`
- **Inputs:** `n` (`int`).
- **Outputs:** `int` — Delegates to `self.rotor.forward(n, self.pointer)` / `self.rotor.backward(n, self.pointer)`.

---

## 8. Rotor Mechanism (`hyperigma.components.mechanism`)

### `Shaft`

Validates and stores an ordered list of `Rotor` objects matching a character-set size `n`.

#### `Shaft.__init__(n: int, sequence: list[str] | list[Rotor] | tuple[str, ...] | tuple[Rotor, ...], rotors: dict[str, Rotor] | dict[str, list[int]] | None = None) -> None`
- **Inputs:**
  - `n`: Character-set size (positive non-bool `int`).
  - `sequence`: Ordered rotor names or `Rotor` objects.
  - `rotors`: Mapping from rotor name to wiring list or `Rotor` (required when `sequence` contains names).
- **Raises:** `ShaftValidationError` if `test(...)` returns errors.

#### `Shaft.add_rotor(rotor: Rotor) -> None`
- **Inputs:** `rotor` (`Rotor`).
- **Outputs:** `None`.
- **Raises:** `ShaftValidationError` if `len(rotor) != self.size`.

#### `Shaft.test(n, sequence, rotors=None) -> list[InvalidValue]` *(staticmethod)*
- **Outputs:** `list[InvalidValue]` — Validates `n > 0` (non-bool `int`), `sequence` types, `rotors` dictionary lookup (`unknown_rotor`), wiring lengths (`size_mismatch`), and `Rotor.test(...)`.

#### `Shaft.get() -> Iterator[Rotor]`
- **Outputs:** Yields `Rotor` objects in `self.sequence` order.

---

### `Axle`

Doubly-linked chain of `RotorState` objects built from a `Shaft`.

#### `Axle.__init__(shaft: Shaft, initial_position: int = 0, rotation_base: int = 0) -> None`
- **Inputs:**
  - `shaft` (`Shaft`): Ordered rotor definitions.
  - `initial_position` (`int`): Initial machine pointer.
  - `rotation_base` (`int`): Stepping base (`<= 0` falls back to `shaft.size`).
- **Raises:** `AxleValidationError` if `shaft` is not a `Shaft` instance.

#### `Axle.get_rotors() -> Iterator[RotorState]`
- **Outputs:** Yields `RotorState` instances from `head` (position `0`) to `tail`.

#### `Axle.forward(n: int) -> int`
- **Inputs:** `n` (`int`).
- **Outputs:** `int` — Transforms `n` forward from `head` to `tail`.

#### `Axle.backward(n: int) -> int`
- **Inputs:** `n` (`int`).
- **Outputs:** `int` — Transforms `n` backward from `tail` to `head`.

#### `Axle.rotate(pointer: int) -> None`
- **Inputs:** `pointer` (`int`).
- **Outputs:** `None`.
- **How it works:** For each `RotorState` in the chain, if `pointer % (self.rotation_base ** temp.position) == 0`, calls `temp.rotate()`. Position `0` therefore rotates on every character (`pointer % 1 == 0`), position `1` every `rotation_base` characters, position `2` every `rotation_base ** 2` characters, and so on.

---

## 9. Validation DTO & Exceptions

### `InvalidValue` (`hyperigma.components.DTO`)

Dataclass describing a single validation failure:
- `field: str` — Dot/bracket path to the invalid field (e.g. `"setting.factor"`, `"plugs[0]"`).
- `message: str` — Human-readable explanation.
- `extra_info: Any | None = None` — Optional context (e.g. conflicting characters or duplicate indices).
- `code: str | None = None` — Machine-readable error category (e.g. `"missing_key"`, `"invalid_type"`, `"out_of_range"`).
- `__str__() -> str`: Formats as `"{field}: [{code}] {message} ({extra_info})"` (omitting `code`/`extra_info` if `None`).

### Exception Hierarchy (`hyperigma.components.exceptions`)

```text
EnigmaError (base Exception)
├── InvalidCharacterError
├── ConfigurationError
│   └── ConfigurationLoadError
└── ValidationError (carries .errors: list[InvalidValue], .component: str | None)
    └── ComponentValidationError
        ├── ConfigurationValidationError  (component = "configuration")
        ├── CharacterSetValidationError   (component = "character_set")
        ├── PlugValidationError           (component = "plug")
        ├── PlugRegistryValidationError   (component = "plugregistry")
        ├── PlugboardValidationError      (component = "plugboard")
        ├── RotorValidationError          (component = "rotor")
        ├── RotorStateValidationError     (component = "rotor_state")
        └── ShaftValidationError          (component = "shaft")
            └── AxleValidationError       (component = "axle")
```

---

## 10. Configuration JSON Reference

| Key | Type | Constraints | Description |
|---|---|---|---|
| `characters` | `list[str]` | Non-empty, unique 1-char strings | Ordered alphabet (`0 .. N-1`) |
| `plugs` | `list[str]` | Strings of unique 1-char strings; disjoint across entries; all chars in `characters` | Cyclic plugboard swaps |
| `rotors` | `dict[str, list[int]]` | Each referenced rotor must be a permutation of `0 .. N-1` (no `bool`) | Named rotor wirings |
| `setting.sequence` | `list[str]` | Non-empty; every name must exist in `rotors` | Rotor order from fastest (`0`) to slowest |
| `setting.iteration` | `int` | `>= 0` (no `bool`) | Initial machine pointer |
| `setting.factor` | `int` | `> 0` (no `bool`) | Rotation base for rotor stepping |

See [`examples/configurations/example.json`](../examples/configurations/example.json) for a full 100-character example.
