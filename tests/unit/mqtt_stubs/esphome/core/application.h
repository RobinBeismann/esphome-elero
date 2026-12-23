#pragma once

#include <cstdint>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

#include "esphome/components/button/button.h"
#include "esphome/components/cover/cover.h"
#include "esphome/components/light/light_state.h"
#include "esphome/core/helpers.h"

namespace esphome {
namespace light {
class LightState;
}

class Application {
 public:
  std::string get_name() const { return "test-gateway"; }
  void register_light(light::LightState *state, const char *name, uint32_t key, uint32_t fields) {
    state->configure_entity_(name, key, fields);
  }
};
inline Application App;
}  // namespace esphome
