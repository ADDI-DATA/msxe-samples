"""Sample: Transducer connection diagnostics on the MSX-E 3701/3700.

Demonstrates:
  - Recording the primary-circuit reference state
  - Checking the primary circuit for a broken connection
  - Checking the primary and secondary circuits for short circuits
  - Checking each channel's secondary (measurement) circuit

Wiring: connect all transducers before running. The primary check compares the
live state against the reference recorded at the start, so a transducer that is
disconnected afterwards shows up as a difference. With no transducers connected
the module refuses the primary test — that is reported rather than treated as a
failure of the sample.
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

CHANNELS = [0, 1, 2, 3]  # channels to check on the secondary circuit
REARM_AFTER_SHORT = False  # set True to switch the outputs back on


def report(label, call):
    """Run a diagnostic and print its status, or why the module refused it."""
    try:
        print(f"  {label}: {call()}")
    except MSXEError as e:
        print(f"  {label}: not available ({e})")


def main():
    # Step 1 — Open the 370x API.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Record the reference state of the primary circuit with all
    # transducers connected. The check below compares against this.
    print("Primary circuit:")
    report(
        "reference recorded      ", lambda: msxe.init_primary_connection_test() or "ok"
    )
    report("connection status       ", msxe.test_primary_connection)
    report("short-circuit status    ", msxe.test_primary_short_circuit)

    # Step 3 — Secondary circuit: per channel.
    print("\nSecondary (measurement) circuit per channel:")
    for ch in CHANNELS:
        report(
            f"Ch{ch} connection        ", lambda c=ch: msxe.test_secondary_connection(c)
        )
        report(
            f"Ch{ch} short-circuit     ",
            lambda c=ch: msxe.test_secondary_short_circuit(c),
        )

    # Step 4 — Optionally switch the outputs back on after a resolved short.
    if REARM_AFTER_SHORT:
        print("\nRe-arming the primary outputs…")
        report("rearm status            ", msxe.rearm_primary)
    else:
        print(
            "\nREARM_AFTER_SHORT is False — outputs were not re-armed.\n"
            "Set it to True after resolving a primary short circuit."
        )


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
