#pragma once

#include "esphome/core/preferences.h"
#include <string>

// Model the blob commit boundary. Closing a handle discards any staged write.
using nvs_handle_t = esphome::ESPPreferences *;
using esp_err_t = int;
constexpr auto ESP_OK = 0;
constexpr auto ESP_ERR_NVS_NOT_FOUND = 1;
constexpr auto ESP_ERR_NVS_INVALID_LENGTH = 2;
constexpr auto NVS_READONLY = 0;
constexpr auto NVS_READWRITE = 1;

inline esp_err_t nvs_open(const char *, int, nvs_handle_t *handle) {
  *handle = esphome::global_preferences;
  return *handle ? ESP_OK : -1;
}
inline void nvs_close(nvs_handle_t handle) { handle->staged_blobs.clear(); }
inline esp_err_t nvs_commit(nvs_handle_t handle) {
  if (handle->fail_blob_commit) return -1;
  for (auto &[key, data] : handle->staged_blobs) handle->blobs.insert_or_assign(key, std::move(data));
  handle->staged_blobs.clear();
  return ESP_OK;
}
inline esp_err_t nvs_get_blob(nvs_handle_t handle, const char *key, void *dest, size_t *length) {
  const auto it = handle->blobs.find(key);
  if (it == handle->blobs.end()) return ESP_ERR_NVS_NOT_FOUND;
  if (dest && *length < it->second.size()) return ESP_ERR_NVS_INVALID_LENGTH;
  *length = it->second.size();
  if (dest) std::memcpy(dest, it->second.data(), *length);
  return ESP_OK;
}
inline esp_err_t nvs_set_blob(nvs_handle_t handle, const char *key, const void *src, size_t length) {
  if (handle->fail_blob_save) return -1;
  const auto *bytes = static_cast<const uint8_t *>(src);
  handle->staged_blobs[key].assign(bytes, bytes + length);
  return ESP_OK;
}
