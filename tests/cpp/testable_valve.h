/**
 * @file testable_valve.h
 * @brief The valve the C++ tests work on, with the curve of "evenes easyflow"
 */

#pragma once

#include <gtest/gtest.h>

#include "../../components/three_way_valve/valve/three_wah_valve.h"

/** The points of `MIXER_CURVES['evenes easyflow']` in the Python code, which names
 * the flow first; here x is the position and y the flow. */
constexpr esphome::three_way_valve::CurvePoint MIXER_CURVE[] = {
    {0.0f, 0.0f}, {0.1f, 0.01f}, {0.2f, 0.1f}, {0.3f, 0.2f},  {0.4f, 0.3f}, {0.5f, 0.5f},
    {0.6f, 0.7f}, {0.7f, 0.8f},  {0.8f, 0.9f}, {0.9f, 0.99f}, {1.0f, 1.0f},
};

/** Opens the curve functions, which the valve keeps to itself, to the tests. */
class TestableValve : public esphome::three_way_valve::ThreeWayValve
{
public:
  using ThreeWayValve::get_flow;
  using ThreeWayValve::get_pos;

  void use_mixer_curve()
  {
    for (const auto &point : MIXER_CURVE)
      this->add_curve_point(point.y, point.x);
  }
};
