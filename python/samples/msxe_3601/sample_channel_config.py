"""Sample: configure MSX-E 3601 channels, then read them back with a short capture.

Shows how per-channel settings (gain, coupling, single-ended/differential) are
passed to the acquisition call, and reads a few sequences to confirm the setup.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from msxe_api import MSXE3601API, MXCommonAPI
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import GAIN_X1, COUPLING_DC, INPUT_SE

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0, 1, 2, 3]  # channels to configure and acquire
FREQUENCY_HZ = 10000.0  # sample rate; must be one of msxe3601.FREQUENCIES


def main():
    # Step 1 — Optional: clear the per-channel input filters via the common API.
    # FilterID 0 = disabled. Not implemented on all firmware, so tolerate failure.
    common = MXCommonAPI(MSXE_ADDRESS, MSXE_PORT)
    try:
        common.set_filter_channels(bytes([0] * (max(CHANNELS) + 1)))
        print("Input filters disabled on channels", CHANNELS)
    except Exception as e:
        print("set_filter_channels not available on this firmware:", e)

    # Step 2 — Open the 3601 acquisition API.
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 3 — Configure + acquire in one call. acquire_finite() applies the
    # per-channel settings (here: gain x1, DC coupling, single-ended on every
    # channel), captures N sequences over the data stream, then stops cleanly.
    volts, _ = msxe.acquire_finite(
        CHANNELS,
        FREQUENCY_HZ,
        n_sequences=16,
        gains=GAIN_X1,  # int = same gain on all channels (or pass a dict per channel)
        coupling=COUPLING_DC,  # COUPLING_DC or COUPLING_AC
        input_type=INPUT_SE,  # INPUT_SE (single-ended) or INPUT_DIFF (differential)
    )

    # Step 4 — Report: volts is a numpy array shaped [n_sequences, n_channels].
    print(f"Captured {volts.shape[0]} sequences x {volts.shape[1]} channels")
    for i, ch in enumerate(CHANNELS):
        print(f"  Ch{ch}: mean={volts[:, i].mean():+.4f} V")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
