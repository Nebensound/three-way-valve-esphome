/**
 * @file test_curve_functions.cpp
 * @brief Unit tests for curve interpolation functions (get_flow and get_pos)
 *
 * Tests the template functions used for non-linear valve mixing.
 */

#include <cmath>
#include <gtest/gtest.h>

// The header under test and the curve (includes mock ESPHome headers)
#include "testable_valve.h"

/**
 * Test fixture for curve function tests
 */
class CurveFunctionsTest : public ::testing::Test
{
protected:
  // Tolerance for floating point comparisons
  static constexpr float EPSILON = 1e-6f;

  TestableValve valve;

  void SetUp() override { valve.use_mixer_curve(); }

  bool near_equal(float a, float b, float epsilon = EPSILON) { return std::abs(a - b) < epsilon; }
};

/**
 * Test exact curve points for get_flow
 */
TEST_F(CurveFunctionsTest, GetFlowExactCurvePoints)
{
  // Test all exact points in the mixer curve
  for (const auto &point : MIXER_CURVE)
  {
    float result = valve.get_flow(point.x);
    EXPECT_TRUE(near_equal(result, point.y))
        << "get_flow(" << point.x << ") = " << result << ", expected " << point.y;
  }
}

/**
 * Test get_flow with position below minimum
 */
TEST_F(CurveFunctionsTest, GetFlowBelowMinimum)
{
  float result = valve.get_flow(-0.5f);
  EXPECT_EQ(result, MIXER_CURVE[0].y);
}

/**
 * Test get_flow with position above maximum
 */
TEST_F(CurveFunctionsTest, GetFlowAboveMaximum)
{
  float result = valve.get_flow(1.5f);
  EXPECT_EQ(result, std::end(MIXER_CURVE)[-1].y);
}

/**
 * Test get_flow interpolation at midpoint
 */
TEST_F(CurveFunctionsTest, GetFlowInterpolationMidpoint)
{
  // Between 0.0 and 0.1: midpoint should give average of y values
  float result = valve.get_flow(0.05f);
  float expected = (0.0f + 0.01f) / 2.0f;
  EXPECT_TRUE(near_equal(result, expected))
      << "get_flow(0.05) = " << result << ", expected " << expected;
}

/**
 * Test get_flow interpolation at quarter point
 */
TEST_F(CurveFunctionsTest, GetFlowInterpolationQuarter)
{
  // Between 0.0 (y=0.0) and 0.1 (y=0.01): at x=0.025 (25%)
  float result = valve.get_flow(0.025f);
  float expected = 0.0f + 0.25f * (0.01f - 0.0f);
  EXPECT_TRUE(near_equal(result, expected))
      << "get_flow(0.025) = " << result << ", expected " << expected;
}

/**
 * Test get_flow at zero position
 */
TEST_F(CurveFunctionsTest, GetFlowZeroPosition)
{
  float result = valve.get_flow(0.0f);
  EXPECT_EQ(result, 0.0f);
}

/**
 * Test get_flow at full position
 */
TEST_F(CurveFunctionsTest, GetFlowFullPosition)
{
  float result = valve.get_flow(1.0f);
  EXPECT_EQ(result, 1.0f);
}

/**
 * Test get_flow monotonic increase
 */
TEST_F(CurveFunctionsTest, GetFlowMonotonicIncrease)
{
  float prev = valve.get_flow(0.0f);
  for (int i = 1; i <= 100; ++i)
  {
    float x = i * 0.01f;
    float current = valve.get_flow(x);
    EXPECT_GE(current, prev) << "Flow not monotonic at position " << x;
    prev = current;
  }
}

/**
 * Test exact curve points for get_pos
 */
TEST_F(CurveFunctionsTest, GetPosExactCurvePoints)
{
  // Test all exact points in the mixer curve
  for (const auto &point : MIXER_CURVE)
  {
    float result = valve.get_pos(point.y);
    EXPECT_TRUE(near_equal(result, point.x))
        << "get_pos(" << point.y << ") = " << result << ", expected " << point.x;
  }
}

/**
 * Test get_pos with flow below minimum
 */
TEST_F(CurveFunctionsTest, GetPosBelowMinimum)
{
  float result = valve.get_pos(-0.5f);
  EXPECT_EQ(result, MIXER_CURVE[0].x);
}

/**
 * Test get_pos with flow above maximum
 */
TEST_F(CurveFunctionsTest, GetPosAboveMaximum)
{
  float result = valve.get_pos(1.5f);
  EXPECT_EQ(result, std::end(MIXER_CURVE)[-1].x);
}

/**
 * Test get_pos interpolation at midpoint
 */
TEST_F(CurveFunctionsTest, GetPosInterpolationMidpoint)
{
  // Between y=0.0 and y=0.01: midpoint y=0.005 should give x between 0.0 and 0.1
  float result = valve.get_pos(0.005f);
  float expected = (0.0f + 0.1f) / 2.0f;
  EXPECT_TRUE(near_equal(result, expected))
      << "get_pos(0.005) = " << result << ", expected " << expected;
}

/**
 * Test get_pos at zero flow
 */
TEST_F(CurveFunctionsTest, GetPosZeroFlow)
{
  float result = valve.get_pos(0.0f);
  EXPECT_EQ(result, 0.0f);
}

/**
 * Test get_pos at full flow
 */
TEST_F(CurveFunctionsTest, GetPosFullFlow)
{
  float result = valve.get_pos(1.0f);
  EXPECT_EQ(result, 1.0f);
}

/**
 * Test get_pos monotonic increase
 */
TEST_F(CurveFunctionsTest, GetPosMonotonicIncrease)
{
  float prev = valve.get_pos(0.0f);
  for (int i = 1; i <= 100; ++i)
  {
    float y = i * 0.01f;
    float current = valve.get_pos(y);
    EXPECT_GE(current, prev) << "Position not monotonic at flow " << y;
    prev = current;
  }
}

/**
 * Test inverse functions: position -> flow -> position
 */
TEST_F(CurveFunctionsTest, InverseFunctionsPosToFlowToPos)
{
  for (int i = 0; i <= 10; ++i)
  {
    float pos = i * 0.1f;
    float flow = valve.get_flow(pos);
    float pos_back = valve.get_pos(flow);
    EXPECT_TRUE(near_equal(pos, pos_back, 1e-5f))
        << "Round trip failed: " << pos << " -> " << flow << " -> " << pos_back;
  }
}

/**
 * Test inverse functions: flow -> position -> flow
 */
TEST_F(CurveFunctionsTest, InverseFunctionsFlowToPosToFlow)
{
  for (int i = 0; i <= 10; ++i)
  {
    float flow = i * 0.1f;
    float pos = valve.get_pos(flow);
    float flow_back = valve.get_flow(pos);
    EXPECT_TRUE(near_equal(flow, flow_back, 1e-5f))
        << "Round trip failed: " << flow << " -> " << pos << " -> " << flow_back;
  }
}

/**
 * Test curve non-linearity
 */
TEST_F(CurveFunctionsTest, CurveIsNonLinear)
{
  // At x=0.1, flow should be much less than linear (0.1)
  float result = valve.get_flow(0.1f);
  EXPECT_LT(result, 0.05f) << "Curve should be non-linear at low positions";

  // At x=0.9, flow should be much more than would be linear from (0.5, 0.5)
  result = valve.get_flow(0.9f);
  EXPECT_GT(result, 0.95f) << "Curve should be non-linear at high positions";
}

/**
 * Test curve midpoint balance
 */
TEST_F(CurveFunctionsTest, CurveMidpointBalance)
{
  float result = valve.get_flow(0.5f);
  EXPECT_TRUE(near_equal(result, 0.5f)) << "Curve should pass through (0.5, 0.5)";
}

/**
 * A valve without a curve maps flow and position to each other as they are
 */
TEST(CurveFunctions, NoCurveIsLinear)
{
  TestableValve valve;
  EXPECT_EQ(valve.get_flow(0.3f), 0.3f);
  EXPECT_EQ(valve.get_pos(0.3f), 0.3f);
}

/**
 * A value that is no number lies on no stretch of the curve and takes its end
 */
TEST_F(CurveFunctionsTest, NotANumberTakesTheEndOfTheCurve)
{
  EXPECT_EQ(valve.get_flow(std::nanf("")), 1.0f);
  EXPECT_EQ(valve.get_pos(std::nanf("")), 1.0f);
}

/**
 * A curve of two points is a straight line between them
 */
TEST(CurveFunctions, TwoPointsGiveALine)
{
  TestableValve valve;
  valve.add_curve_point(0.0f, 0.0f);
  valve.add_curve_point(1.0f, 1.0f);
  EXPECT_EQ(valve.get_flow(0.5f), 0.5f);
  EXPECT_EQ(valve.get_pos(0.5f), 0.5f);
}

/**
 * A point names its flow first and its position second, as the README says
 */
TEST(CurveFunctions, APointIsAFlowAndAPosition)
{
  TestableValve valve;
  valve.add_curve_point(0.0f, 0.0f);
  valve.add_curve_point(0.5f, 0.3f);
  valve.add_curve_point(1.0f, 1.0f);
  EXPECT_EQ(valve.get_pos(0.5f), 0.3f);
  EXPECT_EQ(valve.get_flow(0.3f), 0.5f);
}

/**
 * A curve of one point holds its value everywhere
 */
TEST(CurveFunctions, OnePointHoldsEverywhere)
{
  TestableValve valve;
  valve.add_curve_point(0.7f, 0.5f);
  EXPECT_EQ(valve.get_flow(0.0f), 0.7f);
  EXPECT_EQ(valve.get_flow(0.5f), 0.7f);
  EXPECT_EQ(valve.get_flow(1.0f), 0.7f);
}

/**
 * The curve bends as far below the line at its start as above it at its end
 */
TEST_F(CurveFunctionsTest, CurveIsSymmetric)
{
  EXPECT_NEAR(0.1f - valve.get_flow(0.1f), valve.get_flow(0.9f) - 0.9f, 0.02f);
}

/**
 * Values just inside the ends stay just inside the flow
 */
TEST_F(CurveFunctionsTest, ValuesCloseToTheEnds)
{
  EXPECT_LT(valve.get_flow(0.0001f), 0.001f);
  EXPECT_GT(valve.get_flow(0.9999f), 0.999f);
}
