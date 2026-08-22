"""Sample: Data logger for the MSX-E 3701/3700, exporting to CSV.

Demonstrates:
  - Logging auto-refresh readings for a fixed duration
  - Writing a timestamped CSV with raw counts and millimetres per channel
  - Reporting how many rows were captured

The output opens directly in Excel or any analysis tool: the first column is the
elapsed time in seconds, followed by counts and mm for each channel.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import csv
import time

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1, 2, 3]  # channels to log
DIVISION_FACTOR = 12  # mux settling factor, 5..255
TRANSDUCER_RANGE_MM = 2.0  # the transducer's range, for the mm conversion
DURATION_S = 10.0  # how long to log for
SAMPLE_INTERVAL_S = 0.05  # delay between two logged rows
OUTPUT = "length_log.csv"  # output file, written next to this script


def main():
    # Step 1 — Open the 370x API and start auto-refresh.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)
    msxe.auto_refresh_start(
        TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR
    )
    try:
        # Step 2 — Log to CSV until DURATION_S has elapsed. Times are relative
        # to the start of the run so the file is self-contained.
        rows = 0
        header = ["t_s"]
        for ch in CHANNELS:
            header += [f"ch{ch}_counts", f"ch{ch}_mm"]
        with open(OUTPUT, "w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(header)
            started = time.time()
            while time.time() - started < DURATION_S:
                counts, meta = msxe.auto_refresh_get_values()
                row = [f"{time.time() - started:.3f}"]
                for c in counts:
                    row += [c, f"{counts_to_mm(c, TRANSDUCER_RANGE_MM):.8f}"]
                writer.writerow(row)
                rows += 1
                time.sleep(SAMPLE_INTERVAL_S)

        # Step 3 — Report what was written.
        print(f"Wrote {rows} rows for {len(CHANNELS)} channels to {OUTPUT}")
    finally:
        # Step 4 — Always release the acquisition so the next run starts clean.
        msxe.auto_refresh_stop()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
