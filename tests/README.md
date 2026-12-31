# Three-Way Valve Tests

The component is tested on three levels. The central
[pipeline](https://github.com/Nebensound/pipeline) of the organization runs all
of them for every pull request, and every line of the Python and C++ code, the
tests included, has to be covered.

| Level                 | Folder                                                 | What it tests                                                            |
| --------------------- | ------------------------------------------------------ | ------------------------------------------------------------------------ |
| Python tests          | `test_config_validation.py`, `test_code_generation.py` | The configuration schema and the C++ code generated from a configuration |
| C++ unit tests        | [`cpp`](cpp/README.md)                                 | The curve functions and the class that moves the valve                   |
| ESPHome compile tests | [`esphome`](esphome/README.md)                         | Complete configurations, compiled into firmware                          |

## Python Tests

The tests run against the real ESPHome, which [uv](https://docs.astral.sh/uv/)
installs with the versions of `uv.lock`:

```bash
uv run pytest
```

- `test_config_validation.py` calls the validators of ports, offsets and curves
  one by one.
- `test_code_generation.py` hands a whole configuration to ESPHome and reads the
  positions, the curve and the actions from the code it generates. Nothing is
  compiled.

## C++ Unit Tests

```bash
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

They need CMake 3.14 or later, a compiler for C++17 and an internet connection,
since CMake downloads Google Test. See [cpp/README.md](cpp/README.md).

## ESPHome Compile Tests

```bash
for file in tests/esphome/test_*.yaml; do uv run esphome compile "$file"; done
```

See [esphome/README.md](esphome/README.md).

## Writing New Tests

- An option of the configuration: a test in `test_config_validation.py` for its
  validator, and one in `test_code_generation.py` for the code it leads to.
- The behaviour of the valve: a test in `cpp`.
- A new feature of the component: a configuration in `esphome` that uses it.
