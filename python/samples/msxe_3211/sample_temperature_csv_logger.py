"""Sample: Log temperature data to a CSV file on the MSX-E 3211.

Demonstrates a simple data acquisition pipeline:
  - Auto-detect and configure all channels (TC or RTD)
  - Start auto-refresh acquisition
  - Log timestamped temperature readings to a CSV file
  - Ctrl+C to stop cleanly

Output CSV format:
  timestamp, counter, ch0, ch1, ch2, ..., ch15

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
import csv
import time
from datetime import datetime
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import TC_TYPE_K, RTD_PT100, REFRESH_UNIT_MS

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

REFRESH_TIME_MS = 500       # acquisition refresh period
LOG_INTERVAL_S = 1.0        # seconds between CSV rows
CSV_FILENAME = "temperature_log.csv"


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ── Setup ─────────────────────────────────────────────────────
    num_channels = msxe.temperature_get_number_of_channels()
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured {num_channels} channels: {counts}")

    channel_mask = (1 << num_channels) - 1
    msxe.auto_refresh_start(
        channel_mask=channel_mask,
        refresh_time=REFRESH_TIME_MS,
        refresh_time_unit=REFRESH_UNIT_MS,
        force_start=1,
    )
    print(f"Auto-refresh started ({REFRESH_TIME_MS} ms)")

    # ── Open CSV and write header ─────────────────────────────────
    csv_file = open(CSV_FILENAME, "w", newline="")
    writer = csv.writer(csv_file)

    header = ["timestamp", "counter"] + [f"ch{i}" for i in range(num_channels)]
    writer.writerow(header)
    csv_file.flush()
    print(f"Logging to {CSV_FILENAME} — press Ctrl+C to stop\n")

    # ── Acquisition loop ──────────────────────────────────────────
    sample_count = 0
    try:
        while True:
            ts_low, ts_high, counter, values = msxe.auto_refresh_get_values(
                blocking=1
            )

            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            row = [now, counter] + [f"{v:.2f}" for v in values]
            writer.writerow(row)
            csv_file.flush()

            sample_count += 1

            # Print progress
            temps = "  ".join(f"{v:.1f}" for v in values[:4])
            print(f"  [{sample_count:5d}] {now}  Ch0-3: {temps} ...")

            time.sleep(LOG_INTERVAL_S)

    except KeyboardInterrupt:
        print()

    # ── Cleanup ───────────────────────────────────────────────────
    csv_file.close()
    msxe.auto_refresh_stop()
    print(f"\nStopped after {sample_count} samples")
    print(f"Data saved to {CSV_FILENAME}")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"\nMSXE error: {e}")
    except Exception as e:
        print(f"\nConnection error: {e}")
