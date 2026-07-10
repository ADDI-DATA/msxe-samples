"""Sample: continuous MSX-E 3601 streaming delivered to a user callback.

Continuous, callback-driven counterpart to ``sample_acquisition_finite.py``.
That sample captures one fixed block and writes it to ``capture.npy`` /
``capture.csv``; this one starts an *unbounded* acquisition and hands each block
of samples to a callback as it arrives. You decide inside the callback what to
do with the data — print it, log it, plot it, forward it, run a bench test.
Nothing is written to disk.

The callback receives ``(volts, meta)``:
  - ``volts`` : float32 ndarray [block_sequences, n_channels], in volts
  - ``meta``  : dict of optional per-sequence fields (e.g. ``seq_counter``)

Return ``False`` from the callback to stop the acquisition; return ``None`` /
``True`` to keep streaming (Ctrl+C also stops cleanly).

In this sample the callback simply prints the per-channel values of each block.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from msxe_api import MSXE3601API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import GAIN_X1, COUPLING_DC, INPUT_SE

# Device address / ports (override via environment variables).
# The samples themselves stream over the data server (raw TCP, default :8989);
# the SOAP port is only used to start/stop the acquisition sequence.
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))  # SOAP control
MSXE_DATA_PORT = int(os.environ.get("MSXE_DATA_PORT", "8989"))  # data server (TCP)

CHANNELS = [0, 1, 2, 3]  # channels to acquire
FREQUENCY_HZ = 50000.0  # sample rate; must be one of msxe3601.FREQUENCIES
BLOCK = 2048  # sequences delivered to the callback per call
MAX_BLOCKS = (
    None  # None = stream indefinitely until Ctrl+C; set an int to stop after N blocks
)


def make_block_printer(channels, max_blocks=None):
    """Build the per-block callback used by this sample.

    The returned function is called for every block of samples. Here it just
    prints the values; replace its body with your own processing — the whole
    ``volts`` block is already in memory. A small counter stops the demo after
    ``max_blocks`` blocks; set ``max_blocks=None`` to stream indefinitely.
    """
    state = {"n": 0}

    def on_block(volts, meta):
        state["n"] += 1
        # `volts` is the full block in memory: rows = samples, cols = channels.
        # Print one representative value per channel (the block mean) so the
        # live output stays readable.
        means = volts.mean(axis=0)
        values = "  ".join(f"Ch{c}={means[i]:+.4f}V" for i, c in enumerate(channels))
        print(f"block {state['n']:>3d}  ({volts.shape[0]} seq)  {values}")

        # Return False to stop; returning None keeps the stream running.
        if max_blocks is not None and state["n"] >= max_blocks:
            return False

    return on_block


def main():
    # Step 1 — Open the 3601 acquisition API: SOAP control on :5555, and the
    # sample stream over the data server (raw TCP) on :8989.
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT, data_port=MSXE_DATA_PORT)

    # Start from a clean slate: release any sequence a previous run may have
    # left running. A clean Ctrl+C exit releases it via the finally in
    # acquire_continuous(), but a terminal close / SIGTERM does not — without
    # this, restarting would fail with "sequence already running".
    msxe.stop_and_release_sequence()

    # Step 2 — Register the callback and stream continuously. acquire_continuous()
    # opens the TCP data socket, starts an unbounded sequence, and calls our
    # callback for each block read off the data server until it returns False
    # (or Ctrl+C) — then stops the sequence and closes the socket.
    on_block = make_block_printer(CHANNELS, max_blocks=MAX_BLOCKS)
    print(
        f"Control SOAP :{MSXE_PORT}  |  sample data over data server TCP :{MSXE_DATA_PORT}"
    )
    print(f"Streaming continuously to callback (block={BLOCK} seq)... Ctrl+C to stop")
    msxe.acquire_continuous(
        on_block,
        CHANNELS,
        FREQUENCY_HZ,
        block_sequences=BLOCK,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
    )
    print("Stopped.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted — acquisition stopped")
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
