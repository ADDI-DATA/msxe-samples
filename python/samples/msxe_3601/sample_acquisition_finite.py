"""Sample: finite MSX-E 3601 capture, saved to .npy and .csv.

Captures a fixed number of sequences on several channels and writes them to
disk, then prints per-channel min / max / RMS.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import numpy as np
from msxe_api import MSXE3601API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import GAIN_X1, COUPLING_DC, INPUT_SE

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0, 1, 2, 3]  # channels to acquire
FREQUENCY_HZ = 50000.0  # sample rate; must be one of msxe3601.FREQUENCIES
N_SEQUENCES = 4096  # number of sequences (one sample per channel each)


def main():
    # Step 1 — Open the 3601 acquisition API (SOAP control on :5555, data on :8989).
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — One-shot finite capture. acquire_finite() opens the data socket,
    # starts the sequence, reads exactly N_SEQUENCES, then stops and closes.
    # Returns (volts, meta): volts is float32 [N_SEQUENCES, n_channels] in volts;
    # meta holds optional per-sequence fields (e.g. seq_counter) when enabled.
    volts, meta = msxe.acquire_finite(
        CHANNELS,
        FREQUENCY_HZ,
        N_SEQUENCES,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
    )

    # Step 3 — Persist the capture: binary .npy (exact) and text .csv (portable).
    np.save("capture.npy", volts)
    np.savetxt(
        "capture.csv",
        volts,
        delimiter=",",
        header=",".join(f"ch{c}" for c in CHANNELS),
        comments="",
    )

    # Step 4 — Quick per-channel statistics over the captured block.
    print(f"Saved {volts.shape[0]} sequences x {volts.shape[1]} channels")
    for i, ch in enumerate(CHANNELS):
        col = volts[:, i]
        rms = float(np.sqrt(np.mean(col**2)))
        print(f"  Ch{ch}: min={col.min():+.4f} max={col.max():+.4f} rms={rms:.4f} V")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
