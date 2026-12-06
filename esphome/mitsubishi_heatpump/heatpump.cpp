#include "heatpump.h"
#include "esphome/core/log.h"

namespace esphome { namespace mitsubishi_heatpump {

void MitsubishiHeatPump::setup() {
  ESP_LOGI(TAG, "Mitsubishi CN105 climate initialized.");
}

void MitsubishiHeatPump::loop() {
  const uint32_t now = millis();
  if (now - last_query_ > 2000) {
    last_query_ = now;
    this->write_array(PROTOCOL_QUERY_FRAME, sizeof(PROTOCOL_QUERY_FRAME));
  }

  while (this->available()) {
    uint8_t data = this->read();
    protocol_process_byte(data, this);
  }
}

climate::ClimateTraits MitsubishiHeatPump::traits() {
  auto traits = climate::ClimateTraits();
  traits.set_supports_current_temperature(true);
  traits.set_supports_auto_mode(true);
  traits.set_supports_cool_mode(true);
  traits.set_supports_heat_mode(true);
  traits.set_supports_dry_mode(true);
  traits.set_supports_fan_mode(true);
  return traits;
}

void MitsubishiHeatPump::control(const climate::ClimateCall &call) {
  protocol_apply_call(call, this);
}

} }
