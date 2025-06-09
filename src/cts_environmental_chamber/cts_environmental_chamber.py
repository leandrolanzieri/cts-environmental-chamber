"""
Module for the control of the CTS environmental chamber.
"""

import logging
import re
from time import sleep, time
from typing import Optional

import pyvisa
import pyvisa.constants

__author__ = "Leandro Lanzieri"
__copyright__ = "Deutsches Elektronen-Synchrotron, DESY"
__license__ = "LGPL-3.0"

_LOGGER = logging.getLogger(__name__)


class CTSEnvironmentalChamber:
    """
    Implements the control of the CTS environmental chamber.

    Args:
        serial_device (str): The serial device to use for communication, in
            case RS-232 or USB (via an adapter) is used.
        ascii_protocol_address (Optional[int]): The ASCII protocol address to use for communication.
        resource_path (Optional[str]): The resource path to use for communication.
            Cannot be used together with serial_device nor gpib_device. Default is None.
        resource_manager (pyvisa.Optional[ResourceManager]): The resource manager to use
            for communication. If None, a new resource manager will be created. Default
            is None.
        communication_timeout (int): The communication timeout in milliseconds. Default
            is 1000.
        operation_complete_polling_interval (int): Interval between checks for operation
            completion (in seconds). Default is 0.1.
    """

    RS232_BAUDRATE = 19200
    """Baud rate for the RS232 communication."""

    RS323_BITS = 8
    """Number of bits for the RS232 communication."""

    RS232_STOP_BITS = pyvisa.constants.StopBits.one
    """Number of stop bits for the RS232 communication."""

    RS232_PARITY = pyvisa.constants.Parity.odd
    """Parity for the RS232 communication."""

    RS232_FLOW_CONTROL = pyvisa.constants.ControlFlow.none
    """Flow control for the RS232 communication."""

    DEFAULT_ASCII_PROTOCOL_ADDRESS = 0x81
    """Default ASCII protocol address for the device."""

    def __init__(
        self,
        serial_device: Optional[str] = None,
        ascii_protocol_address: Optional[int] = None,
        resource_path: Optional[str] = None,
        resource_manager: Optional[pyvisa.ResourceManager] = None,
        communication_timeout: int = 3000,
        operation_complete_timeout: int = 5,
    ):
        self._communication_timeout = communication_timeout
        self._operation_complete_timeout = operation_complete_timeout
        self._resource_manager = resource_manager or pyvisa.ResourceManager("@py")

        self._serial_device: Optional[str] = None

        assert serial_device is not None
        self._serial_device = serial_device
        self._resource_path = f"ASRL{serial_device}::INSTR"

        if ascii_protocol_address is None:
            ascii_protocol_address = self.DEFAULT_ASCII_PROTOCOL_ADDRESS

        self._ascii_protocol_address = ascii_protocol_address
        assert 0x81 <= self._ascii_protocol_address <= 0xA0, (
            "ASCII protocol address must be between 0x81 and 0xFF"
        )

        self._resource: pyvisa.resources.SerialInstrument = (
            self._resource_manager.open_resource(self._resource_path)
        )

        self._resource.timeout = self._communication_timeout
        self._resource.baud_rate = self.RS232_BAUDRATE
        self._resource.data_bits = self.RS323_BITS
        self._resource.stop_bits = self.RS232_STOP_BITS
        self._resource.parity = self.RS232_PARITY
        self._resource.flow_control = self.RS232_FLOW_CONTROL
        self._resource.read_termination = chr(0x03)  # ETX (End of Text)

    def _prepare_frame(self, data: str) -> bytes:
        """
        Prepares a frame to be sent to the device.

        Args:
            data: The bytes to send.

        Returns:
            The prepared frame.
        """
        data_bytes = data.encode("ascii")  # Convert string to bytes
        # convert to bytearray
        data_bytes = bytearray(data_bytes)

        # set MSB of all data
        for i in range(len(data_bytes)):
            data_bytes[i] |= 0x80

        # add the ASCII protocol address in the first byte
        data_bytes.insert(0, self._ascii_protocol_address)

        # calculate the checksum
        checksum = 0
        for byte in data_bytes:
            checksum ^= byte

        # set MSB of the checksum
        checksum |= 0x80

        # build the final frame
        frame = bytearray([0x02]) + data_bytes + bytearray([checksum, 0x03])
        return frame

    def _query(self, data: str):
        """
        Sends bytes to the device.

        Args:
            data: The bytes to send.
        """
        frame = self._prepare_frame(data)

        _LOGGER.debug(f"Sending frame: {frame.hex()}")
        self._resource.write_raw(frame)

        try:
            response = self._resource.read_raw()
        except Exception as e:
            _LOGGER.exception(f"Error reading from device: {e}")
            return None

        response = bytearray(response)
        _LOGGER.debug(f"Received frame: {response.hex()}")

        assert response[0] == 0x02, "Response does not start with STX (0x02)"
        assert response[-1] == 0x03, "Response does not end with ETX (0x03)"

        # verify checksum
        checksum = 0
        for byte in response[1:-2]:  # Exclude STX and ETX
            checksum ^= byte

        if checksum != response[-2]:  # Checksum is the second last byte
            _LOGGER.error("Checksum mismatch in response")
            return None

        # Exclude MSB from all bytes
        for i in range(len(response)):
            response[i] &= 0x7F

        return response[2:-2].decode("ascii")  # Exclude STX and ETX, and checksum

    def get_temperature(self) -> tuple[float, float]:
        message = "A0"
        response = self._query(message)
        print(f"Response: {response}")
        if response is None:
            raise RuntimeError("Failed to get temperature")

        assert response.startswith("A0"), "Unexpected response format"
        assert len(response) == 14, f"Unexpected response length {len(response)}"

        pattern = r"^A0 (?:\d{3}|-\d{2})\.\d (?:\d{3}|-\d{2})\.\d$"
        if re.match(pattern, response):
            actual_temperature, set_temperature = response[3:].split()
            return float(actual_temperature), float(set_temperature)
        else:
            _LOGGER.error(f"Response does not match expected format: {response}")
            raise ValueError(f"Invalid response format: {response}")


    def close(self):
        """
        Closes the connection to the device.
        """
        try:
            self._resource.close()
        except Exception as e:
            _LOGGER.exception(f"Error closing resource: {e}")

    def __del__(self):
        self.close()
