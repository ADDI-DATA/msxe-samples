"""Sample: Temperature polling on the MSX-E 3211.

Demonstrates:
  - Querying the number of temperature channels
  - Auto-detecting sensor class (RTD, TC, or NTC) per channel
  - Configuring channels with appropriate types
  - Starting auto-refresh acquisition
  - Polling temperature values at regular intervals
  - Stopping acquisition

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
import time
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import TC_TYPE_K, RTD_PT100, REFRESH_UNIT_MS

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

POLL_INTERVAL_S = 1.0   # seconds between each poll
POLL_COUNT = 10          # number of readings


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ── Auto-detect sensor class and configure all channels ──────
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured: {counts}")

    # ── Show current configuration ───────────────────────────────
    num_channels = msxe.temperature_get_number_of_channels()
    msxe.print_channel_configuration()

    # ── Start auto-refresh (all channels, 500 ms refresh) ───────
    channel_mask = (1 << num_channels) - 1
    msxe.auto_refresh_start(
        channel_mask=channel_mask,
        refresh_time=500,
        refresh_time_unit=REFRESH_UNIT_MS,
        force_start=1,
    )
    print(f"\nAuto-refresh started (mask=0x{channel_mask:04X}, 500 ms)")

    # ── Poll temperature values ──────────────────────────────────
    print(f"\nPolling {POLL_COUNT} readings, {POLL_INTERVAL_S}s apart:")
    print("-" * 60)

    header = "  Time  |" + "".join(f"  Ch{ch:2d}  " for ch in range(num_channels))
    print(header)
    print("-" * 60)

    for i in range(POLL_COUNT):
        ts_low, ts_high, counter, values = msxe.auto_refresh_get_values(blocking=1)

        row = f" {i * POLL_INTERVAL_S:5.1f}s |"
        for ch in range(min(num_channels, len(values))):
            row += f" {values[ch]:6.1f}°"
        print(row)

        time.sleep(POLL_INTERVAL_S)

    # ── Stop auto-refresh ────────────────────────────────────────
    msxe.auto_refresh_stop()
    print("\nAuto-refresh stopped")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted — stopping acquisition")
        msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)
        msxe.auto_refresh_stop()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
