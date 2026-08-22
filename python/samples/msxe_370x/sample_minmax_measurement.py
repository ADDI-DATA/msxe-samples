"""Sample: Min/max peak-hold gauging on the MSX-E 3701/3700.

Demonstrates:
  - Starting a min/max (peak-hold) acquisition
  - Polling the acquisition state while it runs
  - Reading the per-channel minimum and maximum in millimetres
  - Stopping the acquisition cleanly

This is the classic gauging pattern: rotate or traverse the part, then read the
span (max - min) per channel — runout / TIR style measurements. No data is sent
to the data server in this mode; the values are read from the status call.

Note: the module applies ONE transducer selection to every channel of a min/max
acquisition. If the channels carry different transducer types, gauge them in
separate acquisitions rather than together.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import time

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm, MINMAX_END, OVERFLOW_PLD
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1]  # channels to gauge
DIVISION_FACTOR = 12  # mux settling factor, 5..255
MEASURE_SECONDS = 5.0  # how long to accumulate peaks for


def transducer_range_mm(msxe, selection_index):
    """Return (range_mm, name) of the transducer type the acquisition will use.

    Read from the module rather than hardcoded, so the millimetre figures stay
    consistent with what the device is actually measuring with — a fixed
    constant silently produces wrong values on a bench with different probes.
    """
    for index in range(msxe.get_number_of_types()):
        info = msxe.get_type_information(index)
        if info["selection_index"] == selection_index:
            return info["range_mm"], info["name"]
    raise SystemExit(
        f"This module does not offer transducer selection {selection_index}. "
        f"Run sample_transducer_types.py to list the available selection_index "
        f"values."
    )


def main():
    # Step 1 — Open the 370x API and find out what we are measuring with.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)
    range_mm, name = transducer_range_mm(msxe, TRANSDUCER_SELECTION)
    print(
        f"Transducer: {name} — range {range_mm} mm (selection {TRANSDUCER_SELECTION})"
    )

    # Step 2 — Start the peak-hold acquisition.
    msxe.minmax_start(TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR)
    try:
        # Step 3 — Let the device accumulate peaks. Move the part now.
        print(f"Measuring for {MEASURE_SECONDS:.0f} s — move the part…")
        deadline = time.time() + MEASURE_SECONDS
        while time.time() < deadline:
            state = msxe.minmax_get_status()
            if state["flag"] == MINMAX_END:
                print("\nDevice reported end of sequence.")
                break
            time.sleep(0.5)

        # Step 4 — Read the final peaks and report each channel in millimetres.
        state = msxe.minmax_get_status()
        if state["overflow"] == OVERFLOW_PLD:
            print("WARNING: the device reported a PLD overflow.")
        print("\nPeak-hold result:")
        for ch in CHANNELS:
            low = state["min_values"][ch]
            high = state["max_values"][ch]
            low_mm = counts_to_mm(low, range_mm)
            high_mm = counts_to_mm(high, range_mm)
            print(
                f"  Ch{ch}: min={low_mm:+9.6f} mm  max={high_mm:+9.6f} mm  "
                f"span={high_mm - low_mm:.6f} mm"
            )
            # The raw counts stay visible: calibration is what ties them to a
            # physical position, so they are the traceable value.
            print(f"        raw counts: min={low} max={high}")
    finally:
        # Step 5 — Always release the acquisition so the next run starts clean.
        msxe.minmax_stop()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
