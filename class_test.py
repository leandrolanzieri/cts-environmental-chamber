from src.cts_chamber import CTSChamber
import logging

logging.basicConfig(level=logging.DEBUG)

chamber = CTSChamber(
    serial_device='/dev/ttyUSB0',
)
actual, set_temp = chamber.get_temperature()

print(f"Actual Temperature: {actual}°C, Set Temperature: {set_temp}°C")
