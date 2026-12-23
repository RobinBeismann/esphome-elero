#pragma once

#include "esphome/core/entity_base.h"

#include <cstdint>
#include <utility>

namespace esphome::elero {

/// Entity slot created by code generation.
///
/// ESPHome 2026.12 keeps the App entity lists in flash, so entities can no longer
/// be registered at run time. A slot is therefore part of the list from the start
/// and stays internal (hidden from the API) until the adapter binds an NVS device
/// to it and calls expose() during setup, before the API server lists entities.
template<typename Base> class NvsEntitySlot : public Base {
 public:
  template<typename... Args> explicit NvsEntitySlot(Args &&...args) : Base(std::forward<Args>(args)...) {
    // Non-empty name and non-zero key: no App lookup and no hashing for unused slots.
    this->configure_entity_("unused", 1, uint32_t{1} << ENTITY_FIELD_INTERNAL_SHIFT);
  }

  /// Name the entity and make it visible. EntityBase keeps a reference to `name`:
  /// it must stay alive and unchanged for the life of the firmware.
  void expose(const char *name, uint32_t key, uint32_t fields = 0) { this->configure_entity_(name, key, fields); }
};

}  // namespace esphome::elero
