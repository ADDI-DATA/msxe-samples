"""Sample: MSX-E 3601 IEPE/ICP accelerometer capture.

IEPE (a.k.a. ICP) sensors need a constant-current supply and AC coupling. On
the 3601 the ICP current source can only be used with AC coupling and a
single-ended input, so this sample enables icp=True with COUPLING_AC + INPUT_SE.
With no sensor connected, the open input rails to ~10 V (the current source
charging an open line) — connect an accelerometer to see a real vibration trace.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import numpy as np
from msxe_api import MSXE3601API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import GAIN_X1, COUPLING_AC, INPUT_SE

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0]  # single accelerometer channel
FREQUENCY_HZ = 25000.0  # sample rate; must be one of msxe3601.FREQUENCIES
N_SEQUENCES = 8192  # number of samples to capture


def main():
    # Step 1 — Open the 3601 acquisition API.
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Finite capture with ICP enabled. The mandatory combination for
    # IEPE is icp=True + COUPLING_AC + INPUT_SE (enforced by the API).
    volts, _ = msxe.acquire_finite(
        CHANNELS,
        FREQUENCY_HZ,
        N_SEQUENCES,
        gains=GAIN_X1,
        coupling=COUPLING_AC,
        input_type=INPUT_SE,
        icp=True,
    )

    # Step 3 — Report peak and RMS for the accelerometer channel (in volts;
    # convert to engineering units using your sensor's mV/g sensitivity).
    col = volts[:, 0]
    print(f"IEPE capture ch{CHANNELS[0]}: {col.shape[0]} samples @ {FREQUENCY_HZ} Hz")
    print(f"  peak={np.max(np.abs(col)):.4f} V  rms={np.sqrt(np.mean(col**2)):.4f} V")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
