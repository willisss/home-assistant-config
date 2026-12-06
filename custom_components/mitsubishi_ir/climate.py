"""Climate platform for Mitsubishi MSZ-AP style units driven by an SG17B-compatible IR protocol.

IR is one way: the entity state is assumed, and a press on the physical remote
changes the unit without telling Home Assistant. Frames are generated from the
requested state (see mitsu144.py) and sent through remote.send_command.

Kill switch / removal: delete the `platform: mitsubishi_ir` entry (package file
config/packages/mitsubishi_ir_pilot.yaml) and reload or restart. SmartIR is untouched.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol

from homeassistant.components.climate import PLATFORM_SCHEMA, ClimateEntity
from homeassistant.components.climate.const import (
    PRESET_ECO,
    PRESET_NONE,
    PRESET_SLEEP,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import (
    ATTR_TEMPERATURE,
    CONF_NAME,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import Event, EventStateChangedData, callback
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.restore_state import RestoreEntity

from .mitsu144 import FAN, MODE_CODE, VANE, WIDE, State, to_broadlink

_LOGGER = logging.getLogger(__name__)

CONF_UNIQUE_ID = "unique_id"
CONF_CONTROLLER = "controller_entity"
CONF_DELAY = "delay"
CONF_TEMPERATURE_SENSOR = "temperature_sensor"
CONF_HUMIDITY_SENSOR = "humidity_sensor"
CONF_POWER_SENSOR = "power_sensor"

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional(CONF_NAME, default="Mitsubishi IR"): cv.string,
        vol.Optional(CONF_UNIQUE_ID): cv.string,
        vol.Required(CONF_CONTROLLER): cv.entity_id,
        vol.Optional(CONF_DELAY, default=0.6): cv.positive_float,
        vol.Optional(CONF_TEMPERATURE_SENSOR): cv.entity_id,
        vol.Optional(CONF_HUMIDITY_SENSOR): cv.entity_id,
        # Accepted for config parity with SmartIR; not used for on/off truth (see AB#506).
        vol.Optional(CONF_POWER_SENSOR): cv.entity_id,
    }
)

HVAC_TO_MODE = {
    HVACMode.COOL: "cool",
    HVACMode.HEAT: "heat",
    HVACMode.DRY: "dry",
    HVACMode.AUTO: "auto",
    HVACMode.FAN_ONLY: "fan_only",
}
MODE_ORDER = [HVACMode.OFF, HVACMode.AUTO, HVACMode.COOL, HVACMode.DRY, HVACMode.HEAT, HVACMode.FAN_ONLY]
assert set(HVAC_TO_MODE.values()) == set(MODE_CODE)

FAN_MODES = ["auto", "quiet", "low", "normal", "high", "highest"]
SWING_MODES = ["auto", "high", "mid_high", "middle", "mid_low", "low", "swing"]
SWING_H_MODES = ["swing", "far_left", "left", "center", "right", "far_right"]
PRESETS = [PRESET_NONE, PRESET_SLEEP, PRESET_ECO]


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([MitsubishiIRClimate(hass, config)])


class MitsubishiIRClimate(ClimateEntity, RestoreEntity):
    """Assumed-state climate entity that generates Mitsubishi IR frames."""

    _attr_should_poll = False
    _attr_assumed_state = True
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = 16
    _attr_max_temp = 31
    _attr_target_temperature_step = 1
    _attr_hvac_modes = MODE_ORDER
    _attr_fan_modes = FAN_MODES
    _attr_swing_modes = SWING_MODES
    _attr_swing_horizontal_modes = SWING_H_MODES
    _attr_preset_modes = PRESETS
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.SWING_MODE
        | ClimateEntityFeature.SWING_HORIZONTAL_MODE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, hass, config) -> None:
        self.hass = hass
        self._attr_name = config[CONF_NAME]
        self._attr_unique_id = config.get(CONF_UNIQUE_ID)
        self._controller = config[CONF_CONTROLLER]
        self._delay = config[CONF_DELAY]
        self._temp_sensor = config.get(CONF_TEMPERATURE_SENSOR)
        self._hum_sensor = config.get(CONF_HUMIDITY_SENSOR)

        self._attr_hvac_mode = HVACMode.OFF
        self._last_on_mode = HVACMode.COOL
        self._attr_target_temperature = 24
        self._attr_fan_mode = "auto"
        self._attr_swing_mode = "auto"
        self._attr_swing_horizontal_mode = "center"
        self._attr_preset_mode = PRESET_NONE
        self._attr_current_temperature = None
        self._attr_current_humidity = None

        self._lock = asyncio.Lock()
        self._gen = 0

    # -- lifecycle ---------------------------------------------------------
    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            a = last.attributes
            if last.state in [m.value for m in MODE_ORDER]:
                self._attr_hvac_mode = HVACMode(last.state)
            if a.get("last_on_operation") in [m.value for m in HVAC_TO_MODE]:
                self._last_on_mode = HVACMode(a["last_on_operation"])
            if (t := a.get(ATTR_TEMPERATURE)) is not None:
                self._attr_target_temperature = int(t)
            if a.get("fan_mode") in FAN_MODES:
                self._attr_fan_mode = a["fan_mode"]
            if a.get("swing_mode") in SWING_MODES:
                self._attr_swing_mode = a["swing_mode"]
            if a.get("swing_horizontal_mode") in SWING_H_MODES:
                self._attr_swing_horizontal_mode = a["swing_horizontal_mode"]
            if a.get("preset_mode") in PRESETS:
                self._attr_preset_mode = a["preset_mode"]

        for sensor in (self._temp_sensor, self._hum_sensor):
            if sensor:
                self.async_on_remove(
                    async_track_state_change_event(self.hass, sensor, self._sensor_changed)
                )
                self._apply_sensor(sensor, self.hass.states.get(sensor))

    @callback
    def _sensor_changed(self, event: Event[EventStateChangedData]) -> None:
        self._apply_sensor(event.data["entity_id"], event.data["new_state"])
        self.async_write_ha_state()

    def _apply_sensor(self, entity_id: str, state) -> None:
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        try:
            value = float(state.state)
        except ValueError:
            return
        if entity_id == self._temp_sensor:
            self._attr_current_temperature = value
        elif entity_id == self._hum_sensor:
            self._attr_current_humidity = value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"last_on_operation": self._last_on_mode.value, "controller_entity": self._controller}

    # -- frame building ----------------------------------------------------
    def _frame_state(self) -> State:
        power = self._attr_hvac_mode != HVACMode.OFF
        mode_enum = self._attr_hvac_mode if power else self._last_on_mode
        mode = HVAC_TO_MODE[mode_enum]
        econo = self._attr_preset_mode == PRESET_ECO and mode == "cool"
        return State(
            power=power,
            mode=mode,
            # dry and fan-only always send 24 C on this protocol
            temp=24 if mode in ("dry", "fan_only") else int(self._attr_target_temperature),
            fan=FAN[self._attr_fan_mode],
            vane=0 if econo else VANE[self._attr_swing_mode],  # econo forces vane auto
            wide=WIDE[self._attr_swing_horizontal_mode],
            econo=econo,
            night=self._attr_preset_mode == PRESET_SLEEP,
        )

    async def _async_send(self) -> None:
        """Send the current state. Rapid changes are coalesced: only the newest is sent."""
        self.async_write_ha_state()
        self._gen += 1
        gen = self._gen
        async with self._lock:
            if gen != self._gen:
                return
            payload = to_broadlink(self._frame_state())
            await self.hass.services.async_call(
                "remote",
                "send_command",
                {"entity_id": self._controller, "command": [f"b64:{payload}"]},
                blocking=True,
            )
            await asyncio.sleep(self._delay)

    # -- commands ----------------------------------------------------------
    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        if hvac_mode != HVACMode.OFF:
            self._last_on_mode = hvac_mode
        self._attr_hvac_mode = hvac_mode
        await self._async_send()

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(self._last_on_mode)

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (t := kwargs.get(ATTR_TEMPERATURE)) is not None:
            self._attr_target_temperature = max(16, min(31, int(round(t))))
        if (mode := kwargs.get("hvac_mode")) is not None:
            await self.async_set_hvac_mode(HVACMode(mode))
            return
        await self._async_send()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        self._attr_fan_mode = fan_mode
        await self._async_send()

    async def async_set_swing_mode(self, swing_mode: str) -> None:
        self._attr_swing_mode = swing_mode
        await self._async_send()

    async def async_set_swing_horizontal_mode(self, swing_horizontal_mode: str) -> None:
        self._attr_swing_horizontal_mode = swing_horizontal_mode
        await self._async_send()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        self._attr_preset_mode = preset_mode
        await self._async_send()
