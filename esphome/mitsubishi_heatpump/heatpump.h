#pragma once
#include "esphome/components/climate/climate.h"
#include "esphome/components/uart/uart.h"
#include "esphome/core/component.h"
#include "protocol.h"
#include "misc.h"

namespace esphome { namespace mitsubishi_heatpump {

class MitsubishiHeatPump : public climate::Climate,
                           public Component,
                           public uart::UARTDevice {
 public:
  void setup() override;
  void loop() override;

 protected:
  climate::ClimateTraits traits() override;
  void control(const climate::ClimateCall &call) override;

 private:
  uint32_t last_query_{0};
};

} }
