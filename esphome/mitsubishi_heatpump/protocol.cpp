#include "protocol.h"
#include "misc.h"
#include "esphome/core/log.h"

namespace esphome { namespace mitsubishi_heatpump {

const uint8_t PROTOCOL_QUERY_FRAME[] = {0x01, 0x30, 0x01};
static uint8_t buffer[64];
static uint8_t pos = 0;

void protocol_process_byte(uint8_t data, climate::Climate *cl) {
  if (pos == 0 && data != 0x02)
    return;

  buffer[pos++] = data;

  if (pos >= 10) {
    float room = buffer[5];
    cl->current_temperature = room;
    cl->publish_state();
    pos = 0;
  }
}

void protocol_apply_call(const climate::ClimateCall &call, climate::Climate *cl) {
}

} }
