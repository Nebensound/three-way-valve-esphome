"""Tests for the validation of the configuration."""

import pytest
from esphome.config_validation import Invalid
from three_way_valve.valve import (
    ANGLE_MAPPING,
    MIXER_CURVES,
    PORT_FUNCTIONS,
    ensure_dict,
    validate_curve_point,
    validate_mixer_curve,
    validate_ports,
    validate_position_offset,
)


class TestValidatePositionOffset:
    """Test suite for validate_position_offset function."""

    # STEPS unit tests
    def test_valid_steps_positive(self) -> None:
        """Test valid positive steps offset."""
        result = validate_position_offset("10steps")
        assert result == {"unit": "STEPS", "value": 10.0}

    def test_valid_steps_negative(self) -> None:
        """Test valid negative steps offset."""
        result = validate_position_offset("-7steps")
        assert result == {"unit": "STEPS", "value": -7.0}

    def test_valid_steps_with_spaces(self) -> None:
        """Test valid steps offset with spaces."""
        result = validate_position_offset("  10 steps  ")
        assert result == {"unit": "STEPS", "value": 10.0}

    def test_valid_step_singular(self) -> None:
        """Test 'step' singular form."""
        result = validate_position_offset("1step")
        assert result == {"unit": "STEPS", "value": 1.0}

    def test_float_steps(self) -> None:
        """Test fractional steps offset."""
        result = validate_position_offset("3.14159steps")
        assert result == {"unit": "STEPS", "value": 3.14159}

    # DEGREES unit tests
    def test_valid_degrees_positive(self) -> None:
        """Test valid positive degrees offset."""
        result = validate_position_offset("45.5deg")
        assert result == {"unit": "DEGREES", "value": 45.5}

    def test_valid_degrees_negative(self) -> None:
        """Test valid negative degrees offset."""
        result = validate_position_offset("-90deg")
        assert result == {"unit": "DEGREES", "value": -90.0}

    def test_valid_degree_singular(self) -> None:
        """Test 'degree' singular form."""
        result = validate_position_offset("1degree")
        assert result == {"unit": "DEGREES", "value": 1.0}

    def test_valid_degrees_plural(self) -> None:
        """Test 'degrees' plural form."""
        result = validate_position_offset("180degrees")
        assert result == {"unit": "DEGREES", "value": 180.0}

    def test_valid_degrees_symbol(self) -> None:
        """Test degrees with ° symbol."""
        result = validate_position_offset("90°")
        assert result == {"unit": "DEGREES", "value": 90.0}

    # REVOLUTIONS unit tests
    def test_valid_revolutions(self) -> None:
        """Test revolutions unit."""
        result = validate_position_offset("2.5revolutions")
        assert result == {"unit": "REVOLUTIONS", "value": 2.5}

    def test_valid_revolution_singular(self) -> None:
        """Test 'revolution' singular form."""
        result = validate_position_offset("1revolution")
        assert result == {"unit": "REVOLUTIONS", "value": 1.0}

    def test_valid_rev_short(self) -> None:
        """Test 'rev' short form."""
        result = validate_position_offset("0.5rev")
        assert result == {"unit": "REVOLUTIONS", "value": 0.5}

    # RADIANS unit tests
    def test_valid_radians(self) -> None:
        """Test radians unit."""
        result = validate_position_offset("3.14159radians")
        assert result == {"unit": "RADIANS", "value": 3.14159}

    def test_valid_radian_singular(self) -> None:
        """Test 'radian' singular form."""
        result = validate_position_offset("1radian")
        assert result == {"unit": "RADIANS", "value": 1.0}

    def test_valid_rad_short(self) -> None:
        """Test 'rad' short form."""
        result = validate_position_offset("1.57rad")
        assert result == {"unit": "RADIANS", "value": 1.57}

    # ARCMINUTES unit tests
    def test_valid_arcminutes(self) -> None:
        """Test arcminutes unit."""
        result = validate_position_offset("60arcminutes")
        assert result == {"unit": "ARCMINUTES", "value": 60.0}

    def test_valid_arcminute_singular(self) -> None:
        """Test 'arcminute' singular form."""
        result = validate_position_offset("1arcminute")
        assert result == {"unit": "ARCMINUTES", "value": 1.0}

    def test_valid_arcmin_short(self) -> None:
        """Test 'arcmin' short form."""
        result = validate_position_offset("30arcmin")
        assert result == {"unit": "ARCMINUTES", "value": 30.0}

    def test_valid_amin_short(self) -> None:
        """Test 'amin' short form."""
        result = validate_position_offset("45amin")
        assert result == {"unit": "ARCMINUTES", "value": 45.0}

    def test_valid_arcminutes_apostrophe(self) -> None:
        """Test arcminutes with ' symbol."""
        result = validate_position_offset("90'")
        assert result == {"unit": "ARCMINUTES", "value": 90.0}

    # ARCSECONDS unit tests
    def test_valid_arcseconds(self) -> None:
        """Test arcseconds unit."""
        result = validate_position_offset("3600arcseconds")
        assert result == {"unit": "ARCSECONDS", "value": 3600.0}

    def test_valid_arcsecond_singular(self) -> None:
        """Test 'arcsecond' singular form."""
        result = validate_position_offset("1arcsecond")
        assert result == {"unit": "ARCSECONDS", "value": 1.0}

    def test_valid_arcsec_short(self) -> None:
        """Test 'arcsec' short form."""
        result = validate_position_offset("1800arcsec")
        assert result == {"unit": "ARCSECONDS", "value": 1800.0}

    def test_valid_asec_short(self) -> None:
        """Test 'asec' short form."""
        result = validate_position_offset("900asec")
        assert result == {"unit": "ARCSECONDS", "value": 900.0}

    def test_valid_arcseconds_quote(self) -> None:
        """Test arcseconds with the double quote as symbol."""
        result = validate_position_offset('3600"')
        assert result == {"unit": "ARCSECONDS", "value": 3600.0}

    # General tests
    def test_zero_offset(self) -> None:
        """Test zero offset."""
        result = validate_position_offset("0steps")
        assert result == {"unit": "STEPS", "value": 0.0}

    def test_invalid_unit(self) -> None:
        """Test invalid unit suffix."""
        with pytest.raises(Invalid) as excinfo:
            validate_position_offset("10meters")
        assert "must end with a valid unit" in str(excinfo.value)

    def test_invalid_number(self) -> None:
        """Test invalid number format."""
        with pytest.raises(Invalid) as excinfo:
            validate_position_offset("abcsteps")
        assert "Invalid number" in str(excinfo.value)

    def test_no_unit(self) -> None:
        """Test offset without unit."""
        with pytest.raises(Invalid) as excinfo:
            validate_position_offset("10")
        assert "must end with a valid unit" in str(excinfo.value)


class TestValidatePorts:
    """Test suite for validate_ports function."""

    def test_valid_ports_123(self) -> None:
        """Test valid port assignment 1-2-3."""
        ports = {"supply": 1, "buffer": 2, "return": 3}
        result = validate_ports(ports)
        assert result == {"supply": 1, "buffer": 2, "return": 3}

    def test_valid_ports_132(self) -> None:
        """Test valid port assignment 1-3-2."""
        ports = {"supply": 1, "return": 2, "buffer": 3}
        result = validate_ports(ports)
        assert result == {"supply": 1, "return": 2, "buffer": 3}

    def test_valid_ports_213(self) -> None:
        """Test valid port assignment 2-1-3."""
        ports = {"buffer": 1, "supply": 2, "return": 3}
        result = validate_ports(ports)
        assert result == {"buffer": 1, "supply": 2, "return": 3}

    def test_valid_ports_312(self) -> None:
        """Test valid port assignment 3-1-2."""
        ports = {"return": 1, "supply": 2, "buffer": 3}
        result = validate_ports(ports)
        assert result == {"return": 1, "supply": 2, "buffer": 3}

    def test_case_insensitive_keys(self) -> None:
        """Test that port keys are case-insensitive."""
        ports = {"SUPPLY": 1, "Buffer": 2, "ReTuRn": 3}
        result = validate_ports(ports)
        # Result should be normalized to lowercase
        assert result == {"supply": 1, "buffer": 2, "return": 3}

    def test_missing_port_key(self) -> None:
        """Test missing port key raises error."""
        ports = {"supply": 1, "buffer": 2}  # Missing 'return'
        with pytest.raises(Invalid) as excinfo:
            validate_ports(ports)
        assert "must include exactly" in str(excinfo.value)

    def test_extra_port_key(self) -> None:
        """Test extra port key raises error."""
        ports = {"supply": 1, "buffer": 2, "return": 3, "extra": 4}
        with pytest.raises(Invalid) as excinfo:
            validate_ports(ports)
        assert "must include exactly" in str(excinfo.value)

    def test_duplicate_port_numbers(self) -> None:
        """Test duplicate port numbers raise error."""
        ports = {"supply": 1, "buffer": 1, "return": 3}
        with pytest.raises(Invalid) as excinfo:
            validate_ports(ports)
        assert "must be used exactly once" in str(excinfo.value)

    def test_invalid_port_numbers(self) -> None:
        """Test port numbers other than 1,2,3 raise error."""
        ports = {"supply": 1, "buffer": 2, "return": 4}
        with pytest.raises(Invalid) as excinfo:
            validate_ports(ports)
        assert "must be used exactly once" in str(excinfo.value)


class TestAngleMapping:
    """Test suite for ANGLE_MAPPING logic."""

    def test_angle_mapping_exists_for_valid_configs(self) -> None:
        """Test that angle mappings exist for all valid port configurations."""
        valid_configs = [
            (0, 1, 2),  # supply, buffer, return
            (0, 2, 1),  # supply, return, buffer
            (1, 0, 2),  # buffer, supply, return
            (2, 0, 1),  # return, supply, buffer
        ]
        for config in valid_configs:
            assert config in ANGLE_MAPPING
            angles = ANGLE_MAPPING[config]
            assert "open" in angles
            assert "closed" in angles
            assert "blocked" in angles

    def test_angle_mapping_open_closed_90_degrees_apart(self) -> None:
        """Test that open and closed positions are 90 degrees apart."""
        for config, angles in ANGLE_MAPPING.items():
            # Calculate the minimum angular difference (accounting for 360° wrap)
            diff = abs(angles["open"] - angles["closed"])
            # Normalize to range [0, 360]
            if diff > 180:
                diff = 360 - diff
            assert diff == 90, f"Config {config} has open/closed diff of {diff}°"

    def test_angle_mapping_blocked_positions(self) -> None:
        """Test blocked positions are correct (0 or 180)."""
        for config, angles in ANGLE_MAPPING.items():
            assert angles["blocked"] in [0, 180], (
                f"Config {config} has blocked={angles['blocked']}, expected 0 or 180"
            )

    def test_supply_port_1_configs(self) -> None:
        """Test configurations where supply is at port 1."""
        # (0, 1, 2): supply at index 0 -> port 1
        angles = ANGLE_MAPPING[(0, 1, 2)]
        assert angles == {"open": 270, "closed": 180, "blocked": 0}

        # (0, 2, 1): supply at index 0 -> port 1
        angles = ANGLE_MAPPING[(0, 2, 1)]
        assert angles == {"open": 180, "closed": 270, "blocked": 0}

    def test_buffer_port_1_config(self) -> None:
        """Test configuration where buffer is at port 1."""
        # (1, 0, 2): buffer at index 0 -> port 1
        angles = ANGLE_MAPPING[(1, 0, 2)]
        assert angles == {"open": 270, "closed": 0, "blocked": 180}

    def test_return_port_1_config(self) -> None:
        """Test configuration where return is at port 1."""
        # (2, 0, 1): return at index 0 -> port 1
        angles = ANGLE_MAPPING[(2, 0, 1)]
        assert angles == {"open": 0, "closed": 270, "blocked": 180}


class TestPortFunctions:
    """Test suite for PORT_FUNCTIONS constant."""

    def test_port_functions_mapping(self) -> None:
        """Test that PORT_FUNCTIONS maps correctly."""
        assert PORT_FUNCTIONS == {"supply": 0, "buffer": 1, "return": 2}

    def test_port_functions_keys(self) -> None:
        """Test all required keys exist."""
        assert "supply" in PORT_FUNCTIONS
        assert "buffer" in PORT_FUNCTIONS
        assert "return" in PORT_FUNCTIONS

    def test_port_functions_values_unique(self) -> None:
        """Test that function indices are unique."""
        values = list(PORT_FUNCTIONS.values())
        assert len(values) == len(set(values))


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_very_large_offset(self) -> None:
        """Test very large offset values."""
        result = validate_position_offset("999999steps")
        assert result == {"unit": "STEPS", "value": 999999.0}

    def test_very_small_negative_offset(self) -> None:
        """Test very small negative offset."""
        result = validate_position_offset("-0.0001deg")
        assert result == {"unit": "DEGREES", "value": -0.0001}

    def test_scientific_notation_offset(self) -> None:
        """Test offset with scientific notation."""
        result = validate_position_offset("1.5e2steps")
        assert result == {"unit": "STEPS", "value": 150.0}

    def test_ports_as_strings(self) -> None:
        """Test ports given as string numbers."""
        ports = {"supply": "1", "buffer": "2", "return": "3"}
        result = validate_ports(ports)
        assert result == {"supply": 1, "buffer": 2, "return": 3}


class TestMixerCurveValidation:
    """Test suite for mixer_curve validation."""

    def test_predefined_curve_evenes_easyflow(self) -> None:
        """Test predefined 'evenes easyflow' curve type."""
        result = validate_mixer_curve("evenes easyflow")
        assert result["type"] == "evenes easyflow"
        assert len(result["points"]) == 11
        assert result["points"][0] == (0.0, 0.0)
        assert result["points"][-1] == (1.0, 1.0)

    def test_predefined_curve_linear(self) -> None:
        """Test predefined 'linear' curve type."""
        result = validate_mixer_curve("linear")
        assert result["type"] == "linear"
        assert len(result["points"]) == 2
        assert result["points"] == [(0.0, 0.0), (1.0, 1.0)]

    def test_predefined_curve_case_insensitive(self) -> None:
        """Test that predefined curve types are case insensitive."""
        result1 = validate_mixer_curve("LINEAR")
        result2 = validate_mixer_curve("Linear")
        result3 = validate_mixer_curve("  linear  ")
        assert result1["type"] == "linear"
        assert result2["type"] == "linear"
        assert result3["type"] == "linear"

    def test_unknown_predefined_curve(self) -> None:
        """Test that unknown curve type raises error."""
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve("unknown")
        assert "Unknown mixer curve type" in str(exc_info.value)
        assert "'evenes easyflow'" in str(exc_info.value)
        assert "'linear'" in str(exc_info.value)

    def test_valid_custom_curve_list_notation(self) -> None:
        """Test valid custom mixer curve with list notation."""
        curve = [[0.0, 0.0], [0.5, 0.3], [1.0, 1.0]]
        result = validate_mixer_curve(curve)
        assert result["type"] == "custom"
        assert result["points"] == [(0.0, 0.0), (0.5, 0.3), (1.0, 1.0)]

    def test_valid_custom_curve_dict_flow_position_notation(self) -> None:
        """Test valid custom curve with dict flow/position notation."""
        curve = [
            {"flow": 0.0, "position": 0.0},
            {"flow": 0.5, "position": 0.3},
            {"flow": 1.0, "position": 1.0},
        ]
        result = validate_mixer_curve(curve)
        assert result["type"] == "custom"
        assert result["points"] == [(0.0, 0.0), (0.5, 0.3), (1.0, 1.0)]

    def test_valid_custom_curve_dict_xy_notation(self) -> None:
        """Test valid custom curve with dict x/y notation."""
        curve = [{"x": 0.0, "y": 0.0}, {"x": 0.5, "y": 0.3}, {"x": 1.0, "y": 1.0}]
        result = validate_mixer_curve(curve)
        assert result["type"] == "custom"
        assert result["points"] == [(0.0, 0.0), (0.5, 0.3), (1.0, 1.0)]

    def test_custom_curve_must_have_at_least_two_points(self) -> None:
        """Test that curve with less than 2 points raises error."""
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve([(0.0, 0.0)])
        assert "at least 2 points" in str(exc_info.value)

    def test_custom_curve_must_start_at_zero(self) -> None:
        """Test that curve must start at flow=0.0."""
        curve = [[0.1, 0.0], [1.0, 1.0]]
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve(curve)
        assert "start at flow=0.0" in str(exc_info.value)

    def test_custom_curve_must_end_at_one(self) -> None:
        """Test that curve must end at flow=1.0."""
        curve = [[0.0, 0.0], [0.9, 0.9]]
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve(curve)
        assert "end at flow=1.0" in str(exc_info.value)

    def test_custom_curve_points_must_be_sorted(self) -> None:
        """Test that curve points must be sorted by flow value."""
        curve = [[0.0, 0.0], [1.0, 1.0], [0.5, 0.5]]  # Out of order
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve(curve)
        assert "sorted by flow value" in str(exc_info.value)

    def test_custom_curve_duplicate_flow_values(self) -> None:
        """Test that duplicate flow values are rejected."""
        curve = [[0.0, 0.0], [0.5, 0.3], [0.5, 0.4], [1.0, 1.0]]
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve(curve)
        assert "sorted by flow value" in str(exc_info.value)

    def test_custom_curve_flow_values_out_of_range(self) -> None:
        """Test that flow values outside 0-1 range are rejected."""
        curve = [[0.0, 0.0], [1.5, 0.5]]
        with pytest.raises(Invalid):
            validate_mixer_curve(curve)

    def test_custom_curve_position_values_out_of_range(self) -> None:
        """Test that position values outside 0-1 range are rejected."""
        curve = [[0.0, -0.1], [0.5, 0.5], [1.0, 1.0]]
        with pytest.raises(Invalid):
            validate_mixer_curve(curve)

    def test_custom_curve_invalid_point_format(self) -> None:
        """Test that invalid point format is rejected."""
        curve = [[0.0, 0.0], [0.5], [1.0, 1.0]]  # Second point has only one value
        with pytest.raises(Invalid) as exc_info:
            validate_mixer_curve(curve)
        assert "must be a list" in str(exc_info.value) or "must have" in str(
            exc_info.value
        )

    def test_predefined_curves_exist(self) -> None:
        """Test that predefined mixer curves are properly defined."""
        assert "evenes easyflow" in MIXER_CURVES
        assert "linear" in MIXER_CURVES

        # Validate evenes easyflow curve
        evenes_curve = MIXER_CURVES["evenes easyflow"]
        assert len(evenes_curve) == 11
        assert evenes_curve[0] == (0.0, 0.0)
        assert evenes_curve[-1] == (1.0, 1.0)

        # Validate linear curve
        linear_curve = MIXER_CURVES["linear"]
        assert len(linear_curve) == 2
        assert linear_curve[0] == (0.0, 0.0)
        assert linear_curve[-1] == (1.0, 1.0)


class TestCurvePointValidation:
    """Test suite for individual curve point validation."""

    def test_valid_list_point(self) -> None:
        """Test valid point as list."""
        result = validate_curve_point([0.5, 0.3])
        assert result == (0.5, 0.3)

    def test_valid_dict_flow_position_point(self) -> None:
        """Test valid point as dict with flow/position."""
        result = validate_curve_point({"flow": 0.5, "position": 0.3})
        assert result == (0.5, 0.3)

    def test_valid_dict_xy_point(self) -> None:
        """Test valid point as dict with x/y."""
        result = validate_curve_point({"x": 0.5, "y": 0.3})
        assert result == (0.5, 0.3)

    def test_dict_missing_flow_key(self) -> None:
        """Test dict point missing flow key (when using flow/position notation)."""
        with pytest.raises(Invalid) as exc_info:
            validate_curve_point({"position": 0.3})
        assert "must have either" in str(exc_info.value)

    def test_dict_missing_x_key(self) -> None:
        """Test dict point missing x key (when using x/y notation)."""
        with pytest.raises(Invalid) as exc_info:
            validate_curve_point({"y": 0.3})
        assert "must have either" in str(exc_info.value)

    def test_dict_mixed_notations(self) -> None:
        """Test dict point with mixed notations."""
        with pytest.raises(Invalid) as exc_info:
            validate_curve_point({"flow": 0.5, "y": 0.3})
        assert "must have either" in str(exc_info.value)

    def test_list_wrong_length(self) -> None:
        """Test list with wrong number of elements."""
        with pytest.raises(Invalid):
            validate_curve_point([0.5])
        with pytest.raises(Invalid):
            validate_curve_point([0.5, 0.3, 0.1])

    def test_invalid_type(self) -> None:
        """Test invalid point type."""
        with pytest.raises(Invalid) as exc_info:
            validate_curve_point("not a point")
        assert "must be a list" in str(exc_info.value) or "dict" in str(exc_info.value)


class TestValveTypeConfiguration:
    """Test suite for backward compatibility and integration."""

    def test_string_curve_types_work(self) -> None:
        """Test that string curve types work correctly."""
        linear = validate_mixer_curve("linear")
        evenes = validate_mixer_curve("evenes easyflow")

        assert linear["type"] == "linear"
        assert evenes["type"] == "evenes easyflow"
        assert isinstance(linear["points"], list)
        assert isinstance(evenes["points"], list)


class TestEnsureDict:
    """Test suite for ensure_dict function."""

    def test_mapping_stays(self) -> None:
        """Test that a mapping is given back."""
        assert ensure_dict({"supply": 1}) == {"supply": 1}

    def test_anything_else_is_refused(self) -> None:
        """Test that a list is no mapping."""
        with pytest.raises(Invalid) as excinfo:
            ensure_dict(["supply"])
        assert "Must be a mapping" in str(excinfo.value)
