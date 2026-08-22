"""Sample: Live transducer display on the MSX-E 3701/3700.

Demonstrates:
  - Starting auto-refresh in continuous mode
  - Reading values in a tight loop
  - Live display with overwrite (single-line refresh)
  - Ctrl+C to stop cleanly, always releasing the acquisition

This is the "digital gauge" pattern: the newest position for every channel,
refreshed on screen until you stop it.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import time

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1, 2, 3]  # channels to display
DIVISION_FACTOR = 12  # mux settling factor, 5..255
TRANSDUCER_RANGE_MM = 2.0  # the transducer's range, for the mm conversion
DISPLAY_INTERVAL_S = 0.1  # how often the on-screen line is refreshed


def main():
    # Step 1 — Open the 370x API and start auto-refresh.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)
    msxe.auto_refresh_start(
        TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR
    )
    try:
        # Step 2 — Refresh one line in place until the user presses Ctrl+C.
        # "\r" returns to the start of the line so the display does not scroll.
        print("Reading… press Ctrl+C to stop.")
        while True:
            counts, meta = msxe.auto_refresh_get_values()
            line = "  ".join(
                f"Ch{ch}:{counts_to_mm(c, TRANSDUCER_RANGE_MM):+9.6f}mm"
                for ch, c in zip(CHANNELS, counts)
            )
            print("\r" + line, end="", flush=True)
            time.sleep(DISPLAY_INTERVAL_S)
    except KeyboardInterrupt:
        print()  # finish the live line on Ctrl+C
    finally:
        # Step 3 — Always release the acquisition so the next run starts clean.
        msxe.auto_refresh_stop()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
