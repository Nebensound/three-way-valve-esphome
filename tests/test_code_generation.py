"""Tests for the generated C++ code, with ESPHome's own validation and generator."""

import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from esphome.__main__ import generate_cpp_contents
from esphome.config import read_config
from esphome.config_validation import Invalid
from esphome.core import CORE

COMPONENTS = Path(__file__).parent.parent / "components"
VALID_PORTS = {"supply": 1, "buffer": 2, "return": 3}

type Generate = Callable[..., str]


@pytest.fixture
def generate(tmp_path: Path) -> Iterator[Generate]:
    """Give a function that generates the C++ code of a valve with these options."""

    def run(actions: list[dict[str, Any]] | None = None, **options: object) -> str:
        valve = {
            "platform": "three_way_valve",
            "name": "Valve",
            "id": "mixer",
            "stepper": "motor",
            # One degree of the valve is ten steps of the motor.
            "gear_ratio": 18,
            "motor_steps_per_rev": 200,
            "ports": VALID_PORTS,
        } | options
        config = {
            "esphome": {"name": "valve-test", "on_boot": actions or []},
            "host": None,
            "external_components": [
                {
                    "source": {"type": "local", "path": str(COMPONENTS)},
                    "components": ["three_way_valve"],
                }
            ],
            "stepper": [
                {
                    "platform": "a4988",
                    "id": "motor",
                    "step_pin": 1,
                    "dir_pin": 2,
                    "max_speed": "250 steps/s",
                }
            ],
            "valve": [{k: v for k, v in valve.items() if v is not None}],
        }
        CORE.config_path = tmp_path / "valve.yaml"
        CORE.config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
        CORE.config = read_config({})
        assert CORE.config is not None, "ESPHome refused the configuration"
        generate_cpp_contents(CORE.config)
        return CORE.cpp_main_section

    yield run
    CORE.reset()


def positions(code: str) -> dict[str, int]:
    """Read the positions the generated code sets, in steps."""
    return {
        name: int(steps)
        for name, steps in re.findall(r"mixer->set_pos_(\w+)\((-?\d+)\);", code)
    }


@pytest.mark.parametrize(
    ("ports", "closed", "opened", "blocked"),
    [
        ({"supply": 1, "buffer": 2, "return": 3}, -1800, -2700, 0),
        ({"supply": 1, "return": 2, "buffer": 3}, -2700, -1800, 0),
        ({"buffer": 1, "supply": 2, "return": 3}, 0, -2700, -1800),
        ({"return": 1, "supply": 2, "buffer": 3}, -2700, 0, -1800),
    ],
)
def test_ports_set_the_positions(
    generate: Generate, ports: dict[str, int], closed: int, opened: int, blocked: int
) -> None:
    """Each assignment the valve supports gives its own positions."""
    assert positions(generate(ports=ports)) == {
        "closed": closed,
        "open": opened,
        "block": blocked,
        "all_open": -1800,
    }


@pytest.mark.parametrize(
    "ports",
    [
        {"buffer": 1, "return": 2, "supply": 3},
        {"return": 1, "buffer": 2, "supply": 3},
    ],
)
def test_ports_that_cannot_mix_are_refused(
    generate: Generate, ports: dict[str, int]
) -> None:
    """The message names the assignment that was chosen."""
    chosen = f"supply: 3, buffer: {ports['buffer']}, return: {ports['return']}"
    with pytest.raises(Invalid, match=chosen):
        generate(ports=ports)


@pytest.mark.parametrize(
    ("offset", "steps"),
    [
        ("10steps", 10),
        ("-10.9steps", -10),
        ("0.5rev", 1800),
        ("3.14159265rad", 1799),
        # An angle counts against the direction of the units above.
        ("90deg", -900),
        ("-90deg", 900),
        ("60arcmin", -10),
        ("3600arcsec", -10),
    ],
)
def test_offset_moves_every_position(
    generate: Generate, offset: str, steps: int
) -> None:
    """The offset is converted to steps and added to all four positions."""
    assert positions(generate(position_offset=offset)) == {
        "closed": -1800 + steps,
        "open": -2700 + steps,
        "block": steps,
        "all_open": -1800 + steps,
    }


def test_offset_in_steps_requires_the_steps_of_the_motor(generate: Generate) -> None:
    """The default offset is given in steps as well."""
    with pytest.raises(Invalid, match="motor_steps_per_rev is required"):
        generate(motor_steps_per_rev=None)


def test_other_offsets_assume_a_motor_with_200_steps(generate: Generate) -> None:
    """Without the steps of the motor, 200 per revolution hold."""
    code = generate(motor_steps_per_rev=None, position_offset="0deg")
    assert positions(code)["open"] == -2700


def curve(code: str) -> list[tuple[float, float]]:
    """Read the points of the curve the generated code adds."""
    found = re.findall(r"mixer->add_curve_point\(([\d.]+)f, ([\d.]+)f\);", code)
    return [(float(flow), float(position)) for flow, position in found]


def test_default_curve_is_the_one_of_the_evenes_easyflow(generate: Generate) -> None:
    """All eleven points reach the valve, in their order."""
    points = curve(generate())
    assert len(points) == 11
    assert points[:3] == [(0.0, 0.0), (0.1, 0.01), (0.2, 0.1)]
    assert points[-1] == (1.0, 1.0)


def test_custom_curve_reaches_the_valve(generate: Generate) -> None:
    """The points are added as they are written."""
    written = [[0.0, 0.0], {"flow": 0.5, "position": 0.3}, {"x": 1.0, "y": 1.0}]
    points = curve(generate(mixer_curve=written))
    assert points == [(0.0, 0.0), (0.5, 0.3), (1.0, 1.0)]


def test_valve_gets_its_stepper(generate: Generate) -> None:
    """The stepper of the configuration drives the valve."""
    assert "mixer->set_stepper(motor);" in generate()


@pytest.mark.parametrize(
    ("action", "cpp_class"),
    [
        ("valve.block", "ThreeWayValveBlockAction"),
        ("valve.open_all", "ThreeWayValveOpenAllAction"),
    ],
)
def test_actions_name_their_valve(
    generate: Generate, action: str, cpp_class: str
) -> None:
    """Both actions are created with the valve they move."""
    code = generate(actions=[{"then": [{action: {"id": "mixer"}}]}])
    assert re.search(rf"{cpp_class}<>\(mixer\);", code)
