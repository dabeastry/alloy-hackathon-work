from time import monotonic, sleep

import serial

PORT = "/dev/ttyAMA0"
BAUD_RATE = 460800
STOP = b"\xA5\x25"
START_SCAN = b"\xA5\x20"
SCAN_HEADER = bytes.fromhex("a5 5a 05 00 00 40 81")

with serial.Serial(PORT, BAUD_RATE, timeout=3) as port:
    try:
        port.write(STOP)
        sleep(0.1)
        port.reset_input_buffer()

        port.write(START_SCAN)
        reply = port.read(7)
        if reply != SCAN_HEADER:
            raise SystemExit(
                f"No valid scan header: {reply.hex(' ') or '(no bytes received)'}"
            )

        print("Scanning. Press Ctrl+C to stop.", flush=True)
        next_print = 0.0

        while True:
            point = port.read(5)
            if len(point) != 5:
                raise SystemExit("Scan timed out.")

            flags, a0, a1, d0, d1 = point
            if (flags & 3) not in (1, 2) or not (a0 & 1):
                raise SystemExit(f"Lost packet sync: {point.hex(' ')}")

            angle_deg = ((a0 | (a1 << 8)) >> 1) / 64
            distance_mm = (d0 | (d1 << 8)) / 4

            now = monotonic()
            if distance_mm > 0 and now >= next_print:
                print(f"{angle_deg:6.1f} deg  {distance_mm:7.1f} mm", flush=True)
                next_print = now + 0.2

    except KeyboardInterrupt:
        print("\nScan stopped.")
    finally:
        port.write(STOP)