"""Sample: Timed polling of the MSX-E 3701/3700 transducer channels.

Demonstrates:
  - Starting auto-refresh once and reading it repeatedly
  - Printing raw 24-bit counts as a fixed-width table
  - Converting counts to millimetres with the opt-in helper
  - Reporting per-channel min / max / average at the end

Values are raw counts: the counts-to-millimetre relationship is established by
calibration, so counts_to_mm() is applied explicitly here rather than by the API.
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
CHANNELS = [0, 1, 2, 3]  # channels to read
DIVISION_FACTOR = 12  # mux settling factor, 5..255 (below 10 can distort)
TRANSDUCER_RANGE_MM = 2.0  # the transducer's range, for the mm conversion
N_READS = 20  # number of table rows to print
INTERVAL_S = 0.5  # delay between two readings


def main():
    # Step 1 — Open the 370x API.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Start auto-refresh once; the device keeps sampling in the
    # background, so each read below returns the most recent values.
    msxe.auto_refresh_start(
        TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR
    )
    try:
        # Step 3 — Poll at our own interval and print one row per reading.
        print(f"{'#':>3}  " + "  ".join(f"Ch{ch:<9}" for ch in CHANNELS))
        history = []
        for i in range(N_READS):
            counts, meta = msxe.auto_refresh_get_values()
            history.append(counts)
            row = "  ".join(f"{c:>9}" for c in counts)
            print(f"{i:>3}  {row}")
            time.sleep(INTERVAL_S)

        # Step 4 — Summarise, in counts and in millimetres.
        print(f"\nSummary over {len(history)} readings:")
        for i, ch in enumerate(CHANNELS):
            column = [row[i] for row in history]
            average = sum(column) / len(column)
            print(
                f"  Ch{ch}: min={min(column):>9} max={max(column):>9} "
                f"avg={average:>12.1f} counts "
                f"({counts_to_mm(average, TRANSDUCER_RANGE_MM):+.6f} mm)"
            )
    finally:
        # Step 5 — Always release the acquisition so the next run starts clean.
        msxe.auto_refresh_stop()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
