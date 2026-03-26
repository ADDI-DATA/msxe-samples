"""Sample: Continuous temperature reading on the MSX-E 3211.

Demonstrates:
  - Auto-detecting sensor class (RTD, TC, or NTC) per channel
  - Starting auto-refresh in continuous mode
  - Reading values in a tight loop (blocking call)
  - Live display with overwrite (single-line refresh)
  - Ctrl+C to stop cleanly

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
import os
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import TC_TYPE_K, RTD_PT100, REFRESH_UNIT_MS

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

REFRESH_TIME_MS = 500    # auto-refresh period on the device


def clear_line():
    """Move cursor to beginning of line and clear it."""
    sys.stdout.write("\r" + " " * (os.get_terminal_size().columns - 1) + "\r")
    sys.stdout.flush()


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ── Setup: auto-detect and configure ─────────────────────────
    num_channels = msxe.temperature_get_number_of_channels()
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured: {counts}")
    msxe.print_channel_configuration()

    channel_mask = (1 << num_channels) - 1
    msxe.auto_refresh_start(
        channel_mask=channel_mask,
        refresh_time=REFRESH_TIME_MS,
        refresh_time_unit=REFRESH_UNIT_MS,
        force_start=1,
    )
    print(f"Auto-refresh started ({REFRESH_TIME_MS} ms)")

    # ── Print header ─────────────────────────────────────────────
    header = " #    |" + "".join(f"  Ch{ch:2d}  " for ch in range(num_channels))
    print("-" * len(header))
    print(header)
    print("-" * len(header))

    # ── Continuous read loop ─────────────────────────────────────
    sample = 0
    try:
        while True:
            ts_low, ts_high, counter, values = msxe.auto_refresh_get_values(blocking=1)
            sample += 1

            row = f" {sample:4d} |"
            for ch in range(min(num_channels, len(values))):
                row += f" {values[ch]:6.1f}°"

            clear_line()
            sys.stdout.write(row)
            sys.stdout.flush()

    except KeyboardInterrupt:
        print()  # newline after the live line

    # ── Cleanup ──────────────────────────────────────────────────
    msxe.auto_refresh_stop()
    print(f"\nStopped after {sample} readings")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"\nMSXE error: {e}")
    except Exception as e:
        print(f"\nConnection error: {e}")
