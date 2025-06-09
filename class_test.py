from src.cts_environmental_chamber import CTSEnvironmentalChamber
import logging

logging.basicConfig(level=logging.DEBUG)

chamber = CTSEnvironmentalChamber(
    serial_device='/dev/ttyUSB0',
)
actual, set_temp = chamber.get_temperature()

print(f"Actual Temperature: {actual}°C, Set Temperature: {set_temp}°C")
