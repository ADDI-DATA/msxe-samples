"""Sample: continuous MSX-E 3601 streaming with a live per-channel RMS display.

Starts an unbounded acquisition and reads it block-by-block off the data
stream, updating a single live line. Press Ctrl+C to stop cleanly.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import numpy as np
from msxe_api import MSXE3601API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import GAIN_X1, COUPLING_DC, INPUT_SE, DATA_FORMAT_SEQ_COUNTER

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0, 1, 2, 3]  # channels to acquire
FREQUENCY_HZ = 50000.0  # sample rate; must be one of msxe3601.FREQUENCIES
BLOCK = 2048  # sequences read per loop iteration


def main():
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 1 — Open the data socket BEFORE starting (so no initial samples are
    # missed), then start an unbounded sequence (n_sequences=0 = continuous).
    # DATA_FORMAT_SEQ_COUNTER adds a per-sequence counter to the stream.
    msxe.open_data_stream()
    msxe.init_and_start_sequence(
        CHANNELS,
        FREQUENCY_HZ,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
        n_sequences=0,
        data_format=DATA_FORMAT_SEQ_COUNTER,
    )
    print("Streaming... Ctrl+C to stop")

    # Step 2 — Read the stream in blocks. stream() yields (volts, meta) tuples;
    # each `volts` is float32 [BLOCK, n_channels]. We compute and show the RMS
    # per channel, overwriting one line for a live display.
    try:
        for volts, _ in msxe.stream(block_sequences=BLOCK):
            rms = np.sqrt(np.mean(volts**2, axis=0))
            line = "  ".join(f"Ch{c}:{rms[i]:.4f}V" for i, c in enumerate(CHANNELS))
            sys.stdout.write("\r" + line)
            sys.stdout.flush()
    except KeyboardInterrupt:
        print()  # finish the live line on Ctrl+C
    finally:
        # Step 3 — Always stop the acquisition and close the data socket.
        msxe.stop_and_release_sequence()
        msxe.close_data_stream()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
