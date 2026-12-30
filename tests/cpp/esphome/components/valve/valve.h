/**
 * @file valve.h
 * @brief Mock ESPHome valve component header
 */

#pragma once

#include <optional>

namespace esphome
{
  namespace valve
  {
    class ValveCall
    {
    public:
      bool get_stop() const { return stop_; }
      std::optional<bool> get_toggle() const { return toggle_; }
      std::optional<float> get_position() const { return position_; }

      bool stop_ = false;
      std::optional<bool> toggle_;
      std::optional<float> position_;
    };

    class ValveTraits
    {
    public:
      bool is_assumed_state = true;
      bool supports_position = false;
      bool supports_toggle = false;

      void set_is_assumed_state(bool state) { is_assumed_state = state; }
      void set_supports_position(bool supported) { supports_position = supported; }
      void set_supports_toggle(bool supported) { supports_toggle = supported; }
    };

    class Valve
    {
    public:
      virtual ValveTraits get_traits() = 0;
      virtual void control(const ValveCall &call) = 0;
      virtual ~Valve() = default;
    };
  } // namespace valve
} // namespace esphome
