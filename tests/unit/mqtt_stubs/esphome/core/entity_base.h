#pragma once

#include "esphome/core/helpers.h"
#include "esphome/core/preferences.h"
#include <cstring>

namespace esphome {
static constexpr uint8_t ENTITY_FIELD_INTERNAL_SHIFT = 24;

class EntityBase {
 public:
  template<typename T> ESPPreferenceObject make_entity_preference() {
    return global_preferences->make_preference<T>(key_);
  }
  bool is_internal() const { return internal_; }
  const char *test_name() const { return name_; }
  uint32_t get_entity_key() const { return key_; }

 protected:
  friend class Application;
  void configure_entity_(const char *name, uint32_t key, uint32_t fields) {
    name_ = name;
    internal_ = ((fields >> ENTITY_FIELD_INTERNAL_SHIFT) & 1) != 0;
    key_ = key != 0 ? key : fnv1_hash_object_id(name, std::strlen(name));
  }

 private:
  uint32_t key_{};
  const char *name_{""};
  bool internal_{false};
};
}  // namespace esphome
