"""Sample: advanced MSX-E 3601 acquisition — per-channel mixed gains, differential
inputs, and a timestamped data format, in a single finite capture.

==============================================================================
Configuration reference  (all options of init_and_start_sequence / acquire_finite)
==============================================================================
Every option below was exercised on a FLOATING-INPUT system (no signal wired
in): all combinations streamed correctly and the scaled values stayed within the
expected range for the chosen gain / input type. What floating tests do NOT
prove: absolute accuracy (needs a known reference voltage) and hardware-trigger
firing (needs an external edge).

  channels      list of channel indices: 0..7 (MSX-E3601) or 0..1 (MSX-E3601-2)

  frequency_hz  one of msxe3601.FREQUENCIES — 33 discrete rates, 1 kHz .. 128 kHz.
                THROUGHPUT NOTE: over the SSH tunnel, sustained transfer measured
                ~0.3 MB/s, so real-time 128 kHz x 8ch (~4.6 MB/s) lags and will
                eventually overflow the device buffer when tunneled. Use a direct
                LAN connection for sustained high-rate streaming.

  gains         GAIN_X1 / GAIN_X10 / GAIN_X100   (an int applies to all channels,
                or pass a per-channel dict {ch: gain}). Input range by gain:
                      single-ended (SE):  +/-10 V   / +/-1 V   / +/-0.1 V
                      differential (DIFF): +/-5 V   / +/-0.5 V / +/-0.05 V
                floating check: x10 SE ~0.013 V, x100 SE ~0.013 V, x1 DIFF ~0.66 V.

  input_type    INPUT_SE (single-ended) / INPUT_DIFF (differential)
                (int for all channels, or per-channel dict)

  coupling      COUPLING_DC / COUPLING_AC   (int or per-channel dict)

  icp           False / True, or per-channel dict. ICP (IEPE) is only valid with
                AC coupling + single-ended on that channel (enforced by the API).
                With no sensor the channel rails to ~10 V (the current source).

  n_sequences   0 = continuous (stream until stopped); >0 = finite count.

  data_format   0 = channels only; or a bitwise-OR of:
                  DATA_FORMAT_TIMESTAMP   -> adds seconds + microseconds per sequence
                  DATA_FORMAT_SEQ_COUNTER -> adds a per-sequence counter
                  DATA_FORMAT_HW_TRIGGER  -> adds hardware-trigger info
                (these appear in the returned `meta` dict)

  trigger_mask  TRIGGER_NONE / TRIGGER_HW_DIGITAL / TRIGGER_SYNCHRO / TRIGGER_BOTH
  trigger_edge  TRIGGER_EDGE_RISING / TRIGGER_EDGE_FALLING / TRIGGER_EDGE_BOTH
  trigger_count number of qualifying edges to ignore before firing (1..65535)
==============================================================================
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
    GAIN_X10,
    GAIN_X100,
    COUPLING_DC,
    INPUT_SE,
    INPUT_DIFF,
    DATA_FORMAT_TIMESTAMP,
    DATA_FORMAT_SEQ_COUNTER,
)

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

CHANNELS = [0, 1, 2, 3]
FREQUENCY_HZ = 10000.0  # must be one of msxe3601.FREQUENCIES
N_SEQUENCES = 1000

# Per-channel configuration (dict keyed by channel index). Mixing gains and
# input types across channels in a single acquisition is fully supported.
GAINS = {0: GAIN_X1, 1: GAIN_X10, 2: GAIN_X100, 3: GAIN_X1}
INPUT_TYPES = {0: INPUT_SE, 1: INPUT_SE, 2: INPUT_DIFF, 3: INPUT_DIFF}


def main():
    # Step 1 — Open the 3601 API (SOAP control on :5555, data on :8989).
    msxe = MSXE3601API(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Finite capture with per-channel mixed gains + input types and a
    # timestamped + counter data format. acquire_finite() applies the config,
    # streams N_SEQUENCES, then stops and closes. Each channel is scaled with
    # its own gain/input-type range when converted to volts.
    volts, meta = msxe.acquire_finite(
        CHANNELS,
        FREQUENCY_HZ,
        N_SEQUENCES,
        gains=GAINS,
        coupling=COUPLING_DC,
        input_type=INPUT_TYPES,
        data_format=DATA_FORMAT_TIMESTAMP | DATA_FORMAT_SEQ_COUNTER,
    )

    # Step 3 — Per-channel report; the label shows the gain/input type in effect.
    gain_name = {GAIN_X1: "x1", GAIN_X10: "x10", GAIN_X100: "x100"}
    print(f"Captured {volts.shape[0]} sequences x {volts.shape[1]} channels")
    for i, ch in enumerate(CHANNELS):
        col = volts[:, i]
        g = gain_name[GAINS[ch]]
        it = "DIFF" if INPUT_TYPES[ch] == INPUT_DIFF else "SE"
        print(f"  Ch{ch} [{g:>4} {it:>4}]: min={col.min():+.4f} max={col.max():+.4f} V")

    # Step 4 — Optional metadata is present because we enabled it in data_format.
    if "timestamp_s" in meta:
        t0_s = int(meta["timestamp_s"][0])
        t0_us = int(meta["timestamp_us"][0])
        print(f"  first-sequence timestamp: {t0_s}.{t0_us:06d} s")
    if "seq_counter" in meta:
        sc = meta["seq_counter"]
        print(f"  sequence counter: {int(sc[0])}..{int(sc[-1])}")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
