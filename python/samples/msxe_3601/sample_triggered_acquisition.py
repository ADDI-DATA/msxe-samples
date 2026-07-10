"""Sample: MSX-E 3601 hardware-trigger-gated finite capture.

Arms a finite acquisition that only starts delivering data once an external
hardware trigger edge is seen on the digital trigger input. Without a trigger
source wired up, the read blocks until the data-socket timeout and reports it.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import numpy as np
from msxe_api import MSXE3601API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3601 import (
    GAIN_X1,
    COUPLING_DC,
    INPUT_SE,
    TRIGGER_HW_DIGITAL,
    TRIGGER_EDGE_RISING,
    DATA_FORMAT_HW_TRIGGER,
    SEQ_STATUS_NAMES,
)

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0, 1]  # channels to acquire
FREQUENCY_HZ = 20000.0  # sample rate; must be one of msxe3601.FREQUENCIES
N_SEQUENCES = 1024  # sequences to capture once triggered


def main():
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 1 — Open the data socket, then arm a finite sequence that waits for a
    # hardware trigger:
    #   trigger_mask=TRIGGER_HW_DIGITAL  -> use the digital hardware trigger
    #   trigger_edge=TRIGGER_EDGE_RISING -> fire on a rising edge
    #   trigger_count=1                  -> act on the 1st qualifying edge
    #   DATA_FORMAT_HW_TRIGGER           -> tag each sequence with trigger info
    msxe.open_data_stream()
    msxe.init_and_start_sequence(
        CHANNELS,
        FREQUENCY_HZ,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
        n_sequences=N_SEQUENCES,
        trigger_mask=TRIGGER_HW_DIGITAL,
        trigger_edge=TRIGGER_EDGE_RISING,
        trigger_count=1,
        data_format=DATA_FORMAT_HW_TRIGGER,
    )

    # Step 2 — Show the armed state (typically "waiting-for-trigger").
    print("Armed; status:", SEQ_STATUS_NAMES.get(msxe.get_sequence_status()))
    print("Waiting for trigger and data...")

    # Step 3 — Block until the triggered data arrives, then show a preview.
    # (If no trigger occurs, read_sequences raises on the socket timeout.)
    try:
        volts, meta = msxe.read_sequences(N_SEQUENCES)
        print(f"Captured {volts.shape[0]} sequences after trigger")
        print("  ch0 first 5 samples (V):", np.round(volts[:5, 0], 4))
    finally:
        # Step 4 — Always stop the sequence and close the data socket.
        msxe.stop_and_release_sequence()
        msxe.close_data_stream()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
