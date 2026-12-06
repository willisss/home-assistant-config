import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.components import climate, uart

mitsubishi_ns = cg.esphome_ns.namespace("mitsubishi_heatpump")
MitsubishiHeatPump = mitsubishi_ns.class_(
    "MitsubishiHeatPump",
    climate.Climate,
    uart.UARTDevice
)

CONFIG_SCHEMA = climate.CLIMATE_SCHEMA.extend({
    cv.GenerateID(): cv.declare_id(MitsubishiHeatPump),
}).extend(uart.UART_DEVICE_SCHEMA)

def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    yield climate.register_climate(var, config)
    yield uart.register_uart_device(var, config)
