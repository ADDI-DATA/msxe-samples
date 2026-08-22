"""Sample: Finite MSX-E 3701/3700 capture, saved to .npy and .csv.

Demonstrates:
  - Capturing an exact number of sequences through the data server
  - Letting acquire_finite() handle the socket, start and cleanup for you
  - Saving the block as binary .npy and portable .csv
  - Printing per-channel min / max / average

A "sequence" is one sample on every selected channel, so the result is a
[N_SEQUENCES, len(CHANNELS)] array of raw 24-bit counts. Unlike the polling
samples, the data streams over the data server (TCP :8989), which is far faster.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import numpy as np

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1]  # channels to acquire; this order sets the column order
DIVISION_FACTOR = 12  # mux settling factor, 5..255
TRANSDUCER_RANGE_MM = 2.0  # the transducer's range, for the mm conversion
N_SEQUENCES = 2048  # sequences to capture (one sample per channel each)


def main():
    # Step 1 — Open the 370x API (SOAP :5555, data server :8989).
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — One-shot finite capture. acquire_finite() opens the data socket,
    # starts the sequence, reads exactly N_SEQUENCES, then stops and closes.
    counts, meta = msxe.acquire_finite(
        TRANSDUCER_SELECTION,
        CHANNELS,
        N_SEQUENCES,
        division_factor=DIVISION_FACTOR,
    )

    # Step 3 — Persist the capture: binary .npy (exact) and text .csv.
    np.save("capture.npy", counts)
    np.savetxt(
        "capture.csv",
        counts,
        delimiter=",",
        header=",".join(f"ch{ch}" for ch in CHANNELS),
        comments="",
    )

    # Step 4 — Per-channel statistics, in counts and millimetres.
    print(f"Captured {counts.shape[0]} sequences x {counts.shape[1]} channels")
    for i, ch in enumerate(CHANNELS):
        column = counts[:, i]
        print(
            f"  Ch{ch}: min={column.min():>10.0f} max={column.max():>10.0f} "
            f"avg={column.mean():>12.1f} counts "
            f"({counts_to_mm(column.mean(), TRANSDUCER_RANGE_MM):+.6f} mm)"
        )
    print("Wrote capture.npy and capture.csv")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
