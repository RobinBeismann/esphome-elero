import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.core import CORE, app_lists
from esphome.core.entity_helpers import register_device_class, register_unit_of_measurement

from ..elero import CONF_ELERO_ID, CONF_REGISTRY_ID, DeviceRegistry, OutputAdapter, elero_ns

DEPENDENCIES = ["elero"]
AUTO_LOAD = ["json", "cover", "light", "button", "binary_sensor", "sensor", "text_sensor"]
CODEOWNERS = ["@manuschillerdev"]

NvsAdapter = elero_ns.class_("NvsAdapter", cg.Component, OutputAdapter)
NvsLightState = elero_ns.class_("NvsLightState", cg.Component)
NvsCoverSlot = elero_ns.class_("NvsCoverSlot")
NvsButtonSlot = elero_ns.class_("NvsButtonSlot")
NvsGroupCover = elero_ns.class_("NvsGroupCover")
NvsSensorSlot = elero_ns.class_("NvsSensorSlot")
NvsTextSensorSlot = elero_ns.class_("NvsTextSensorSlot")
NvsBinarySensorSlot = elero_ns.class_("NvsBinarySensorSlot")

# Keep in sync with DeviceRegistry::MAX_DEVICES.
MAX_DEVICES = 48
MAX_GROUPS = 16
# Keep in sync with ELERO_COVER_ACTIONS; a C++ assertion checks the count.
COVER_ACTION_BUTTON_COUNT = 4

# Light slots are Components: ESPHome only registers components whose ID is in the config.
_LIGHT_SLOT_IDS = [f"light_slot_{i}_id" for i in range(MAX_DEVICES)]
_GROUP_LIGHT_SLOT_IDS = [f"group_light_slot_{i}_id" for i in range(MAX_GROUPS)]

CONF_NVS_ADAPTER_ID = "nvs_adapter_id"
CONF_MAX_COVERS = "max_covers"
CONF_MAX_LIGHTS = "max_lights"
CONF_MAX_REMOTES = "max_remotes"
CONF_MAX_GROUPS = "max_groups"

# ESPHome 2026.12 generates the entity lists at build time, so the number of entity
# slots is fixed there. Unused slots stay hidden but cost RAM: keep the defaults
# modest and let larger installations raise them up to the registry capacity.
CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ELERO_ID): cv.use_id(elero_ns.class_("Elero")),
        cv.GenerateID(CONF_REGISTRY_ID): cv.use_id(DeviceRegistry),
        cv.GenerateID(CONF_NVS_ADAPTER_ID): cv.declare_id(NvsAdapter),
        **{cv.GenerateID(key): cv.declare_id(NvsLightState) for key in _LIGHT_SLOT_IDS + _GROUP_LIGHT_SLOT_IDS},
        cv.Optional(CONF_MAX_COVERS, default=24): cv.int_range(min=1, max=MAX_DEVICES),
        cv.Optional(CONF_MAX_LIGHTS, default=8): cv.int_range(min=1, max=MAX_DEVICES),
        cv.Optional(CONF_MAX_REMOTES, default=8): cv.int_range(min=1, max=MAX_DEVICES),
        cv.Optional(CONF_MAX_GROUPS, default=8): cv.int_range(min=1, max=MAX_GROUPS),
    }
)


def _add_entity(platform, var_id):
    """Create one hidden entity slot and add it to ESPHome's generated entity list."""
    var = cg.new_Pvariable(var_id)
    CORE.register_platform_component(platform, var)
    app_lists.add_entity(platform, var)
    return var


def _new_entity(platform, cpp_type, name):
    return _add_entity(platform, cv.declare_id(cpp_type)(f"elero_nvs_{name}"))


async def _new_light(var_id):
    var = _add_entity("light", var_id)
    await cg.register_component(var, {})
    return var


async def to_code(config):
    registry = await cg.get_variable(config[CONF_REGISTRY_ID])

    # Enable NVS persistence on the unified device registry.
    cg.add(registry.set_nvs_enabled(True))
    cg.add_define("ELERO_COVER_ACTION_BUTTON_COUNT", COVER_ACTION_BUTTON_COUNT)

    # If elero_mqtt is loaded, it handles entity publishing via MQTT discovery.
    # Otherwise, create an NVS adapter that binds NVS devices to entity slots at boot.
    if "elero_mqtt" not in CORE.loaded_integrations:
        cg.add(registry.set_hub_mode(cg.RawExpression("elero::HubMode::NATIVE")))

        cg.add_define("USE_ENTITY_DEVICE_CLASS")
        cg.add_define("USE_ENTITY_UNIT_OF_MEASUREMENT")
        cg.add_define("ELERO_RSSI_CLASS", register_device_class("signal_strength"))
        cg.add_define("ELERO_PROBLEM_CLASS", register_device_class("problem"))
        cg.add_define("ELERO_DBM_UNIT", register_unit_of_measurement("dBm"))

        adapter = cg.new_Pvariable(config[CONF_NVS_ADAPTER_ID])
        cg.add(adapter.set_registry(registry))
        cg.add(registry.add_adapter(adapter))
        await cg.register_component(adapter, config)

        for i in range(config[CONF_MAX_COVERS]):
            cover = _new_entity("cover", NvsCoverSlot, f"cover_{i}")
            buttons = [
                _new_entity("button", NvsButtonSlot, f"cover_{i}_button_{j}") for j in range(COVER_ACTION_BUTTON_COUNT)
            ]
            cg.add(adapter.add_cover_slot(cover, *buttons))
        for i in range(config[CONF_MAX_LIGHTS]):
            cg.add(adapter.add_light_slot(await _new_light(config[_LIGHT_SLOT_IDS[i]])))
        for i in range(config[CONF_MAX_GROUPS]):
            group_cover = _new_entity("cover", NvsGroupCover, f"group_cover_{i}")
            cg.add(adapter.add_group_slot(group_cover, await _new_light(config[_GROUP_LIGHT_SLOT_IDS[i]])))
        diagnostics = min(MAX_DEVICES, config[CONF_MAX_COVERS] + config[CONF_MAX_LIGHTS] + config[CONF_MAX_REMOTES])
        for i in range(diagnostics):
            rssi = _new_entity("sensor", NvsSensorSlot, f"rssi_{i}")
            state = _new_entity("text_sensor", NvsTextSensorSlot, f"state_{i}")
            problem = _new_entity("binary_sensor", NvsBinarySensorSlot, f"problem_{i}")
            cg.add(adapter.add_diagnostic_slot(rssi, state, problem))
