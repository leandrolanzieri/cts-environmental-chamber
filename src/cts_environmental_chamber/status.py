from dataclasses import dataclass

@dataclass
class CTSStatus:
    """
    Represents the status of the CTS Environmental Chamber.
    """
    running: bool
    "Whether the chamber is currently running."

    error: bool
    "Whether there is an error in the chamber."

    paused: bool
    "Whether the chamber is currently paused."

    humidity_on: bool
    "Whether the humidity control is currently on."

    dew_point_above_setpoint: bool
    "Whether the dew point is above the setpoint."

    dew_point_below_setpoint: bool
    "Whether the dew point is below the setpoint."

    deep_dehumidity_on: bool
    "Whether the deep dehumidification is currently on."
