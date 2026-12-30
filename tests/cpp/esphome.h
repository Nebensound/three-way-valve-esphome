/**
 * @file esphome.h
 * @brief Mock ESPHome header for standalone C++ testing
 */

#pragma once

#include <cstdint>
#include <cstdlib>
#include <vector>

// Mock minimal ESPHome core functionality
namespace esphome
{
  class Component
  {
  public:
    virtual void setup() = 0;
    virtual ~Component() = default;
  };
} // namespace esphome
