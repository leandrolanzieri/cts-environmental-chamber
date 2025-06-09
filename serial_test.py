import serial
import argparse

def prepare_frame(address, data):
    """
    Prepares a frame with STX, CHK, ETX. Each data byte and CHK have MSB set (bit 7 = 1).
    STX = 0x82, ETX = 0x83 (i.e., 0x02 | 0x80 and 0x03 | 0x80)
    """
    # Set MSB for each data byte
    data = [b | 0x80 for b in data]
    data = [address] + data

    # Calculate CHK as XOR of all data bytes, then set MSB
    chk = 0
    for b in data:
        chk ^= b
    chk |= 0x80

    # Build final frame
    frame = bytes([0x02] + data + [chk, 0x03])
    return frame

if __name__ == "__main__":
    # Header
    print("=" * 60)
    print("CTS Environmental Chamber Serial Test Utility")
    print("=" * 60)
    print("This tool allows you to send custom frames to the chamber via serial port.")
    print("You can specify the serial port, baudrate, parity, and stopbits via arguments.")
    print("Example usage:")
    print("  python serial_test.py --port /dev/ttyUSB0 --baudrate 19200 --parity ODD --stopbits 1")
    print()
    print("At the prompt, enter bytes as hex values, space-separated.")
    print("The first byte is the address, followed by data bytes (if any).")
    print("Example input: 81 54")
    print("Type 'exit' or 'quit' to leave the program.")
    print("=" * 60)
    print()

    parser = argparse.ArgumentParser(description="Serial test utility for CTS environmental chamber.")
    parser.add_argument('--port', default='/dev/ttyUSB0', help='Serial port (default: /dev/ttyUSB0)')
    parser.add_argument('--baudrate', type=int, default=19200, help='Baudrate (default: 19200)')
    parser.add_argument('--parity', default='ODD', choices=['NONE', 'EVEN', 'ODD', 'MARK', 'SPACE'], help='Parity (default: ODD)')
    parser.add_argument('--stopbits', type=float, default=1, choices=[1, 1.5, 2], help='Stop bits (default: 1)')
    args = parser.parse_args()

    # Map string parity to pyserial constant
    parity_map = {
        'NONE': serial.PARITY_NONE,
        'EVEN': serial.PARITY_EVEN,
        'ODD': serial.PARITY_ODD,
        'MARK': serial.PARITY_MARK,
        'SPACE': serial.PARITY_SPACE
    }
    stopbits_map = {
        1: serial.STOPBITS_ONE,
        1.5: serial.STOPBITS_ONE_POINT_FIVE,
        2: serial.STOPBITS_TWO
    }

    # Configure the serial port
    ser = serial.Serial(
        port=args.port,
        baudrate=args.baudrate,
        bytesize=serial.EIGHTBITS,
        parity=parity_map[args.parity],
        stopbits=stopbits_map[args.stopbits],
        timeout=1,
        xonxoff=False,
        rtscts=False,
        dsrdtr=False
    )

    try:
        while True:
            user_input = input("\nEnter bytes to send: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ('exit', 'quit'):
                break
            try:
                byte_values = [int(b, 16) for b in user_input.split()]
                if not byte_values:
                    print("No bytes entered.")
                    continue
                address = byte_values[0]
                data = byte_values[1:]
                frame = prepare_frame(address, data)
                ser.write(frame)
                print(f"    >>> Sent: {[hex(b) for b in frame]}")
                response = ser.read(100)
                if len(response) == 0:
                    print("    <<< No response received.")
                else:
                    print(f"    <<< Response received: {[hex(b) for b in response]}")
            except ValueError:
                print("Invalid input. Please enter hex bytes separated by spaces (e.g. '81 54').")
    finally:
        ser.close()
