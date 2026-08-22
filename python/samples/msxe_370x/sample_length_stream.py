"""Sample: Polling versus streaming on the MSX-E 3701/3700.

Demonstrates:
  - Reading the same channels two different ways
  - Auto-refresh polling over SOAP (simple, one value set per call)
  - Sequence streaming over the data server (fast, blocks of sequences)
  - Comparing the throughput of the two approaches

Use polling when you need the latest value at your own pace; use streaming when
you need every sample at the device's rate.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import time

from msxe_api import MSXE370xAPI
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1]  # channels used by both approaches
DIVISION_FACTOR = 12  # mux settling factor, 5..255
POLL_READS = 20  # how many polled reads to time
STREAM_SEQUENCES = 2048  # how many streamed sequences to time


def main():
    # Step 1 — Open the 370x API.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Polling: one SOAP round-trip per value set.
    msxe.auto_refresh_start(
        TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR
    )
    try:
        started = time.time()
        for _ in range(POLL_READS):
            counts, meta = msxe.auto_refresh_get_values()
        poll_elapsed = time.time() - started
    finally:
        msxe.auto_refresh_stop()

    print(
        f"Polling : {POLL_READS} reads in {poll_elapsed:.3f} s "
        f"({POLL_READS / poll_elapsed:.1f} value sets/s)"
    )
    print(f"          last values: {counts}")

    # Step 3 — Streaming: the device pushes blocks over the data server.
    started = time.time()
    streamed, meta = msxe.acquire_finite(
        TRANSDUCER_SELECTION,
        CHANNELS,
        STREAM_SEQUENCES,
        division_factor=DIVISION_FACTOR,
    )
    stream_elapsed = time.time() - started

    print(
        f"Streaming: {streamed.shape[0]} sequences in {stream_elapsed:.3f} s "
        f"({streamed.shape[0] / stream_elapsed:.1f} sequences/s)"
    )
    print(f"          shape: {streamed.shape}")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
