"""
Mocker for the control of a CTS environmental chamber.
"""

import logging
from typing import Any

from pyvisa_mock.base.base_mocker import BaseMocker, scpi_raw_regex

__author__ = "Leandro Lanzieri"
__copyright__ = "Deutsches Elektronen-Synchrotron, DESY"
__license__ = "LGPL-3.0"

_LOGGER = logging.getLogger(__name__)

class CTSChamberMocker(BaseMocker):
    """
    A mocker for a CTS environmental chamber.
    """

    LINE_TERMINATION = None
    """The line termination character for the mocker."""

    def __init__(
        self,
        call_delay: float = 0.0,
    ):
        super().__init__(call_delay=call_delay)
        self._temperature_current = 25.0
        "The current temperature in degrees Celsius."

        self._temperature_setpoint = 25.0
        "The setpoint temperature in degrees Celsius."

        self._humidity_current = 50.0
        "The current humidity in percent."

        self._humidity_setpoint = 50.0
        "The setpoint humidity in percent."

        self._running = False
        "Flag indicating if the chamber is running."

        self._paused = False
        "Flag indicating if the chamber is paused."

    def set_current_temperature(self, temperature: float) -> None:
        """
        Set the current temperature of the chamber.
        """
        self._temperature_current = temperature

    def set_current_humidity(self, humidity: float) -> None:
        """
        Set the current humidity of the chamber.
        """
        self._humidity_current = humidity

    def _format_float(self, value: float) -> str:
        """
        Format a float value to a string with 5 characters, 1 decimal place.
        """
        return f"{value:05.1f}"

    @scpi_raw_regex(r"a0 (?P<value>.*)")
    def _set_temperature_setpoint(self, value: str) -> bytearray:
        """
        Set the temperature setpoint of the chamber.
        """
        _value = float(value)
        if _value < -40.0 or _value > 180.0:
            raise ValueError(f"Temperature setpoint {_value} out of range (-40 to 180 °C)")
        self._temperature_setpoint = _value

        response = "a"
        return self._create_frame(response)

    @scpi_raw_regex(r"a1 (?P<value>.*)")
    def _set_humidity_setpoint(self, value: str) -> bytearray:
        """
        Set the humidity setpoint of the chamber.
        """
        _value = float(value)
        if _value < 0.0 or _value > 100.0:
            raise ValueError(f"Humidity setpoint {_value} out of range (0 to 100 %)")
        self._humidity_setpoint = _value

        response = "a"
        return self._create_frame(response)

    @scpi_raw_regex(r"A0")
    def _get_temperature(self) -> bytearray:
        """
        Get the current temperature of the chamber.
        """
        response = "A0 "
        response += self._format_float(self._temperature_current) + " "
        response += self._format_float(self._temperature_setpoint)

        return self._create_frame(response)

    @scpi_raw_regex(r"A1")
    def _get_humidity(self) -> bytearray:
        """
        Get the current humidity of the chamber.
        """
        response = "A1 "
        response += self._format_float(self._humidity_current) + " "
        response += self._format_float(self._humidity_setpoint)

        return self._create_frame(response)

    @scpi_raw_regex(r"s1 (?P<value>.*)")
    def _set_running(self, value: str) -> bytearray:
        """
        Set the running state of the chamber.

        Args:
            value: The value to set the running state to (e.g., "1" for running, "0" for stopped).

        Returns:
            A bytearray response indicating the success of the operation.
        """
        self._running = value == "1"
        response = "s1"
        return self._create_frame(response)

    @scpi_raw_regex(r"s3 (?P<value>.*)")
    def _set_paused(self, value: str) -> bytearray:
        """
        Set the paused state of the chamber.

        Args:
            value: The value to set the paused state to (e.g., "1" for paused, "0" for stopped).

        Returns:
            A bytearray response indicating the success of the operation.
        """
        self._paused = value == "1"
        response = "s3"
        return self._create_frame(response)

    def _humidity_active(self) -> bool:
        """
        Check if the humidity control is active.

        Returns:
            True if humidity control is active, False otherwise.
        """
        return self._running and not self._paused \
            and self._humidity_setpoint != self._humidity_current

    @scpi_raw_regex(r"S")
    def _get_state(self) -> bytearray:
        """
        Get the current state of the chamber.

        Returns:
            A bytearray response containing the current state.
        """
        response = "S"
        response += "1" if self._running else "0"
        response += "0" #error
        response += "1" if not self._paused else "0"
        response += "1" if self._humidity_active() else "0"
        response += "0" # dew_gt_7
        response += "0" # dew_lt_7
        response += "0" # deep dehumidity
        response += "0" # reg supply air
        response += "0" # error number

        return self._create_frame(response)

    def _verify_frame_checksum(self, frame: bytearray):
        """
        Verify the checksum of the frame.

        Args:
            frame: The bytearray frame to verify.

        Raises:
            AssertionError: If the checksum does not match.
        """
        checksum = 0
        for byte in frame[:-1]:
            checksum ^= byte

        print(f"Calculated checksum: {checksum}, Frame checksum: {frame[-1]}")
        assert checksum == frame[-1], "Checksum verification failed"

    def _process_frame(self, frame: bytearray) -> str:
        """
        Process the received SCPI bytearray frame.

        Args:
            frame: The bytearray frame to process.

        Returns:
            The processed SCPI command as a string.

        Raises:
            AssertionError: If the frame does not start with the start character or end with the
                line termination character.
            ValueError: If the frame is malformed or does not contain a valid SCPI command.
        """
        assert frame.startswith(b"\x02"), "SCPI command must start with the start character"
        assert frame.endswith(b"\x03"), "SCPI command must end with the line termination character"

        # Remove start and end characters
        frame = frame[1:-1]

        # Unset MSB
        frame = bytearray(byte & 0x7F for byte in frame)

        self._verify_frame_checksum(frame)

        # Remove the checksum byte
        frame = frame[:-1]

        # Remove address
        frame = frame[1:]

        return frame.decode("ascii").strip()

    def _create_frame(self, scpi_string: str) -> bytearray:
        """
        Create a SCPI bytearray frame from a SCPI command string.

        Args:
            scpi_string: The SCPI command string to convert into a frame.

        Returns:
            A bytearray representing the SCPI command frame.

        Raises:
            ValueError: If the SCPI command string is empty.
        """
        frame = bytearray(scpi_string.encode("ascii"))

        # Add address
        frame.insert(0, 0x01)

        # Add checksum byte
        checksum = 0
        for byte in frame:
            checksum ^= byte

        frame.append(checksum)

        # Set MSB
        frame = bytearray(byte | 0x80 for byte in frame)

        # Add start and end characters
        frame.insert(0, 0x02)
        frame.append(0x03)
        return frame


    def send(self, frame: bytearray) -> Any:
        """
        Parse received SCPI bytearray frame and pass the SCPI string to the base class.

        Args:
            frame: The bytearray frame to process.

        Returns:
            The response from the base class after processing the SCPI command.

        Raises:
            AssertionError: If the frame does not start with the start character or end with the
                line termination character.
            ValueError: If the frame is malformed or does not contain a valid SCPI command.
        """
        scpi_string = self._process_frame(frame)
        return super().send(scpi_string)
