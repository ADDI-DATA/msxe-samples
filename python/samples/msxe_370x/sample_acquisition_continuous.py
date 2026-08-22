"""Sample: Continuous MSX-E 3701/3700 streaming with live statistics.

Demonstrates:
  - Unbounded streaming through the data server
  - Handling each block of samples in your own callback
  - Computing per-channel peak-to-peak on the fly, without writing any file
  - Ctrl+C to stop cleanly, always releasing the acquisition

acquire_continuous() delivers one block of BLOCK_SEQUENCES sequences per call to
the callback. Return False from the callback to stop; returning None (as here)
keeps the stream running.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from msxe_api import MSXE370xAPI
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1]  # channels to acquire; this order sets the column order
DIVISION_FACTOR = 12  # mux settling factor, 5..255
BLOCK_SEQUENCES = 512  # sequences delivered to the callback per block


def main():
    # Step 1 — Open the 370x API (SOAP :5555, data server :8989).
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — This callback runs once per received block. `counts` is a float64
    # array [BLOCK_SEQUENCES, n_channels] of raw counts, already in memory.
    def on_block(counts, meta):
        spans = counts.max(axis=0) - counts.min(axis=0)
        line = "  ".join(
            f"Ch{ch}: p-p {span:>9.0f} counts" for ch, span in zip(CHANNELS, spans)
        )
        print("\r" + line, end="", flush=True)
        # Return False here to stop the stream; None keeps it running.

    # Step 3 — Stream until Ctrl+C. acquire_continuous() always stops the
    # sequence and closes the data socket on exit, including on an exception.
    print("Streaming… press Ctrl+C to stop.")
    try:
        msxe.acquire_continuous(
            on_block,
            TRANSDUCER_SELECTION,
            CHANNELS,
            block_sequences=BLOCK_SEQUENCES,
            division_factor=DIVISION_FACTOR,
        )
    except KeyboardInterrupt:
        print()  # finish the live line on Ctrl+C


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
