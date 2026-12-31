"""Configuration schema and code generation of the three-way valve."""

import math
from itertools import pairwise
from typing import Any, cast

import esphome.automation as auto
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import stepper, valve
from esphome.const import CONF_ID
from esphome.core import ID
from esphome.cpp_generator import MockObj, TemplateArguments

Config = dict[str, Any]
CurvePoint = tuple[float, float]

three_way_ns = cg.esphome_ns.namespace("three_way_valve")
ThreeWayValve = three_way_ns.class_("ThreeWayValve", cg.Component, valve.Valve)
ThreeWayValveBlockAction = three_way_ns.class_("ThreeWayValveBlockAction", auto.Action)
ThreeWayValveOpenAllAction = three_way_ns.class_(
    "ThreeWayValveOpenAllAction", auto.Action
)

PORT_FUNCTIONS = {"supply": 0, "buffer": 1, "return": 2}
CONF_STEPPER = "stepper"
CONF_GEAR_RATIO = "gear_ratio"
CONF_MOTOR_STEPS_PER_REV = "motor_steps_per_rev"
CONF_PORTS = "ports"
CONF_POSITION_OFFSET = "position_offset"
CONF_MIXER_CURVE = "mixer_curve"

# The motor assumed without motor_steps_per_rev
DEFAULT_MOTOR_STEPS_PER_REV = 200
MIN_CURVE_POINTS = 2
# A point of the curve is a flow and a position.
COORDINATES = 2

# The suffixes of each unit, tried in this order (based on servoxxd)
OFFSET_UNITS = {
    "STEPS": ("steps", "step"),
    "REVOLUTIONS": ("rev", "revolutions", "revolution"),
    "DEGREES": ("deg", "degrees", "degree", "°"),
    "RADIANS": ("rad", "radians", "radian"),
    "ARCMINUTES": ("arcmin", "arcminute", "arcminutes", "'", "amin"),
    "ARCSECONDS": ("arcsec", "arcsecond", "arcseconds", '"', "asec"),
}


def validate_position_offset(value: object) -> Config:
    """Validate position offset with unit (like servoxxd).

    Supports units: steps, rev/revolutions, deg/degrees, rad/radians,
    arcmin/arcminutes, arcsec/arcseconds

    Returns: {"value": float, "unit": str}
    Example: "10steps" -> {"value": 10.0, "unit": "STEPS"}
    """
    value_str = cv.string(value).strip()

    for unit, suffixes in OFFSET_UNITS.items():
        for suffix in suffixes:
            if value_str.lower().endswith(suffix):
                try:
                    number = float(value_str[: -len(suffix)].strip())
                except ValueError as err:
                    msg = f"Invalid number for offset: {value}"
                    raise cv.Invalid(msg) from err
                return {"value": number, "unit": unit}

    msg = (
        "Position offset must end with a valid unit. "
        "Supported units: steps, rev/revolutions, deg/degrees/°, "
        "rad/radians, arcmin/arcminutes/', arcsec/arcseconds/\". "
        "Example: 10steps, 0.5rev, 45deg, 1.57rad, 60arcmin, 3600arcsec"
    )
    raise cv.Invalid(msg)


def validate_ports(value: Config) -> dict[str, int]:
    """Validate the ports, a mapping from function to port number (1, 2, 3).

    The names of the functions are case-insensitive.

    Example:
      ports:
        supply: 1
        buffer: 2
        return: 3

    """
    # Accept any case for keys, normalize to lowercase
    key_map = {k.lower(): k for k in value}
    expected = {"supply", "buffer", "return"}
    if set(key_map) != expected:
        msg = (
            "The 'ports' mapping must include exactly 'supply', 'buffer', and 'return'."
        )
        raise cv.Invalid(msg)
    ports = [int(value[key_map[k]]) for k in expected]
    if sorted(ports) != [1, 2, 3]:
        msg = "Each port number (1, 2, 3) must be used exactly once."
        raise cv.Invalid(msg)
    # Return mapping in lower-case keys
    return {k: int(value[key_map[k]]) for k in expected}


def ensure_dict(value: object) -> Config:
    """Validate that the value is a mapping."""
    if not isinstance(value, dict):
        msg = "Must be a mapping (dictionary)!"
        raise cv.Invalid(msg)
    return cast("Config", value)


# Predefined mixer curves for known valve types, each point a flow and a position
MIXER_CURVES = {
    "evenes easyflow": [
        (0.0, 0.0),
        (0.01, 0.1),
        (0.1, 0.2),
        (0.2, 0.3),
        (0.3, 0.4),
        (0.5, 0.5),
        (0.7, 0.6),
        (0.8, 0.7),
        (0.9, 0.8),
        (0.99, 0.9),
        (1.0, 1.0),
    ],
    "linear": [
        (0.0, 0.0),
        (1.0, 1.0),
    ],
}


def validate_curve_point(value: object) -> CurvePoint:
    """Validate a single curve point.

    It is [flow, position], {flow: x, position: y} or {x: x, y: y}.
    """
    if isinstance(value, dict):
        point = cast("Config", value)
        if "flow" in point and "position" in point:
            coordinates = [point["flow"], point["position"]]
        elif "x" in point and "y" in point:
            coordinates = [point["x"], point["y"]]
        else:
            msg = (
                "Curve point dict must have either 'flow' and 'position' keys "
                "or 'x' and 'y' keys"
            )
            raise cv.Invalid(msg)
    else:
        coordinates = cast("list[Any]", value) if isinstance(value, list) else []
    if len(coordinates) != COORDINATES:
        msg = (
            "Curve point must be a list [flow, position] "
            "or dict {flow: x, position: y} or {x: x, y: y}"
        )
        raise cv.Invalid(msg)
    in_range = cv.float_range(min=0.0, max=1.0)
    return (in_range(coordinates[0]), in_range(coordinates[1]))


def validate_mixer_curve(value: object) -> Config:
    """Validate the mixer curve, a predefined type or a list of points."""
    if isinstance(value, str):
        curve_type = value.lower().strip()
        if curve_type not in MIXER_CURVES:
            available = ", ".join(f"'{name}'" for name in MIXER_CURVES)
            msg = f"Unknown mixer curve type '{value}'. Available types: {available}"
            raise cv.Invalid(msg)
        return {"type": curve_type, "points": MIXER_CURVES[curve_type]}

    written = cast("list[object]", value) if isinstance(value, list) else []
    if len(written) < MIN_CURVE_POINTS:
        msg = (
            "Mixer curve must be a predefined type (e.g., 'linear') "
            "or a list with at least 2 points"
        )
        raise cv.Invalid(msg)

    points = [validate_curve_point(point) for point in written]

    for i, (point, following) in enumerate(pairwise(points)):
        if point[0] >= following[0]:
            msg = (
                "Mixer curve points must be sorted by flow value. "
                f"Point {i} (flow={point[0]}) >= Point {i + 1} (flow={following[0]})"
            )
            raise cv.Invalid(msg)

    if points[0][0] != 0.0:
        msg = "Mixer curve must start at flow=0.0"
        raise cv.Invalid(msg)
    if points[-1][0] != 1.0:
        msg = "Mixer curve must end at flow=1.0"
        raise cv.Invalid(msg)

    return {"type": "custom", "points": points}


# ESPHome gives the parameter `default` the type of its own default value.
optional: Any = cv.Optional

CONFIG_SCHEMA = (  # pyright: ignore[reportUnknownVariableType]
    valve.valve_schema(ThreeWayValve)
    .extend(
        {
            cv.GenerateID(): cv.declare_id(ThreeWayValve),
            cv.Required(CONF_STEPPER): cv.use_id(stepper.Stepper),
            cv.Required(CONF_GEAR_RATIO): cv.float_,
            cv.Optional(CONF_MOTOR_STEPS_PER_REV): cv.int_,
            cv.Required(CONF_PORTS): cv.All(ensure_dict, validate_ports),
            optional(CONF_POSITION_OFFSET, default="0steps"): validate_position_offset,
            optional(CONF_MIXER_CURVE, default="evenes easyflow"): validate_mixer_curve,
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
)

ANGLE_MAPPING: dict[tuple[int, ...], dict[str, int]] = {
    (0, 1, 2): {"open": 270, "closed": 180, "blocked": 0},  # supply, buffer, return
    (0, 2, 1): {"open": 180, "closed": 270, "blocked": 0},  # supply, return, buffer
    (1, 0, 2): {"open": 270, "closed": 0, "blocked": 180},  # buffer, supply, return
    (2, 0, 1): {"open": 0, "closed": 270, "blocked": 180},  # return, supply, buffer
}


def angles_of(ports: dict[str, int]) -> dict[str, int]:
    """Give the angles of a port assignment, and refuse one the valve cannot mix."""
    # The functions in the order of the ports 1, 2 and 3
    functions = sorted(ports, key=lambda function: ports[function])
    angles = ANGLE_MAPPING.get(tuple(PORT_FUNCTIONS[f] for f in functions))
    if angles is None:
        chosen = ", ".join(
            f"{function}: {ports[function]}" for function in PORT_FUNCTIONS
        )
        msg = (
            "Invalid port assignment!\n"
            f"  Current: {chosen}\n\n"
            "  Only assignments where 'open' and 'closed' are 90° apart "
            "are supported by this valve.\n"
            "  In the unsupported assignments, they are 180° apart, "
            "making mixing impossible.\n\n"
            "  Allowed examples:\n"
            "    - supply: 1, buffer: 2, return: 3\n"
            "    - supply: 1, return: 2, buffer: 3\n"
            "    - buffer: 1, supply: 2, return: 3\n"
            "    - return: 1, supply: 2, buffer: 3\n\n"
            "Please use one of the supported assignments "
            "matching your valve's labeling."
        )
        raise cv.Invalid(msg)
    return angles


def motor_steps_of(config: Config) -> int:
    """Give the motor's steps per revolution, which an offset in steps requires."""
    if CONF_MOTOR_STEPS_PER_REV in config:
        return config[CONF_MOTOR_STEPS_PER_REV]
    if config[CONF_POSITION_OFFSET]["unit"] == "STEPS":
        msg = (
            "motor_steps_per_rev is required when position_offset unit is 'steps'. "
            "Please specify motor_steps_per_rev or use a different unit "
            "(rev, deg, rad, arcmin, arcsec)."
        )
        raise cv.Invalid(msg)
    return DEFAULT_MOTOR_STEPS_PER_REV


def offset_steps(offset: Config, motor_steps: int, gear_ratio: float) -> int:
    """Convert a position offset to steps.

    A positive offset counts in the direction of the motor's steps in every unit.
    """
    value = offset["value"]
    steps_per_deg = motor_steps * gear_ratio / 360.0
    steps = {
        "STEPS": value,
        "REVOLUTIONS": value * motor_steps * gear_ratio,
        "DEGREES": value * steps_per_deg,
        "RADIANS": (value / (2 * math.pi)) * motor_steps * gear_ratio,
        "ARCMINUTES": (value / 21600.0) * 360.0 * steps_per_deg,
        "ARCSECONDS": (value / 1296000.0) * 360.0 * steps_per_deg,
    }
    return int(steps[offset["unit"]])


async def to_code(config: Config) -> None:
    """Generate the C++ code of one valve."""
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await valve.register_valve(var, config)

    stepper_var = await cg.get_variable(config[CONF_STEPPER])
    cg.add(var.set_stepper(stepper_var))

    for flow, position in config[CONF_MIXER_CURVE]["points"]:
        cg.add(var.add_curve_point(flow, position))

    angles = angles_of(config[CONF_PORTS])
    motor_steps = motor_steps_of(config)
    gear_ratio = config[CONF_GEAR_RATIO]
    steps_per_deg = -motor_steps * gear_ratio / 360.0
    offset = offset_steps(config[CONF_POSITION_OFFSET], motor_steps, gear_ratio)

    cg.add(var.set_pos_closed(int(angles["closed"] * steps_per_deg) + offset))
    cg.add(var.set_pos_open(int(angles["open"] * steps_per_deg) + offset))
    cg.add(var.set_pos_block(int(angles["blocked"] * steps_per_deg) + offset))
    cg.add(var.set_pos_all_open(int(180 * steps_per_deg) + offset))


# Action schemas
VALVE_ACTION_SCHEMA = cv.Schema(
    {cv.Required(CONF_ID): cv.use_id(ThreeWayValve)}  # pyright: ignore[reportUnknownArgumentType]
)


@auto.register_action("valve.block", ThreeWayValveBlockAction, VALVE_ACTION_SCHEMA)
async def valve_block_action_to_code(
    config: Config, action_id: ID, template_arg: TemplateArguments, _args: object
) -> MockObj:
    """Generate the action that blocks the valve."""
    valve_var = await cg.get_variable(config[CONF_ID])
    return cg.new_Pvariable(action_id, template_arg, valve_var)


@auto.register_action("valve.open_all", ThreeWayValveOpenAllAction, VALVE_ACTION_SCHEMA)
async def valve_open_all_action_to_code(
    config: Config, action_id: ID, template_arg: TemplateArguments, _args: object
) -> MockObj:
    """Generate the action that opens all ports."""
    valve_var = await cg.get_variable(config[CONF_ID])
    return cg.new_Pvariable(action_id, template_arg, valve_var)
