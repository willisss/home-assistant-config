#pragma once
#include "esphome/components/climate/climate.h"

namespace esphome { namespace mitsubishi_heatpump {

extern const uint8_t PROTOCOL_QUERY_FRAME[];
void protocol_process_byte(uint8_t data, climate::Climate *cl);
void protocol_apply_call(const climate::ClimateCall &call, climate::Climate *cl);

} }
