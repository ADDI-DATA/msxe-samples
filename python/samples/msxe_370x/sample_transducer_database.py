"""Sample: Inspect the MSX-E 3701/3700 transducer database.

Demonstrates:
  - Reading how many transducers are defined on the device
  - Printing each definition (name, type, electrical characteristics, range)
  - Adding and persisting a definition (disabled by default)

Note: the database is 1-indexed — the first transducer is at index 1.

SAFETY: adding or deleting entries changes the module's stored configuration.
The write part is therefore disabled; set ADD_EXAMPLE_TRANSDUCER = True only if
you intend to modify the device database.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import TYPE_NAMES, TYPE_LVDT
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

ADD_EXAMPLE_TRANSDUCER = False  # set True only to modify the device database

# The example definition written when ADD_EXAMPLE_TRANSDUCER is True.
EXAMPLE_INDEX = 2  # the database is 1-indexed; 1 is usually already in use
EXAMPLE_NAME = "example-probe"
EXAMPLE_TYPE = TYPE_LVDT
EXAMPLE_FREQUENCY_HZ = 10000
EXAMPLE_IMPEDANCE_OHM = 200
EXAMPLE_VEFF = 3.0
EXAMPLE_SENSITIVITY = 80.0  # mV/V/mm
EXAMPLE_RANGE_MM = 2.0


def main():
    # Step 1 — Open the 370x API.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — List what is currently defined on the device. The database is
    # 1-indexed, so a count of N means valid indices are 1..N.
    count = msxe.db_get_number_of_transducers()
    print(f"{count} transducer(s) defined in the device database:\n")
    for index in range(1, count + 1):
        try:
            info = msxe.db_get_transducer_information(index)
        except MSXEError as e:
            print(f"  [{index}] could not be read: {e}")
            continue
        kind = TYPE_NAMES.get(info["type"], f"type {info['type']}")
        calibrated = "yes" if info["calibrated"] else "no"
        print(f"  [{index}] {info['name']} ({kind}), calibrated: {calibrated}")
        print(
            f"        {info['frequency_hz']} Hz, {info['impedance_ohm']} Ohm, "
            f"{info['veff']} Vrms"
        )
        print(
            f"        sensitivity {info['sensitivity_mv_v_mm']} mV/V/mm, "
            f"range {info['range_mm']} mm"
        )
        print()

    # Step 3 — Optionally add a definition and persist it.
    if not ADD_EXAMPLE_TRANSDUCER:
        print(
            "ADD_EXAMPLE_TRANSDUCER is False — the database was only read.\n"
            "Set it to True to add and save the example definition."
        )
        return

    print(f"Adding '{EXAMPLE_NAME}' at index {EXAMPLE_INDEX}…")
    msxe.db_add_transducer(
        EXAMPLE_INDEX,
        EXAMPLE_NAME,
        EXAMPLE_TYPE,
        EXAMPLE_FREQUENCY_HZ,
        EXAMPLE_IMPEDANCE_OHM,
        EXAMPLE_VEFF,
        EXAMPLE_SENSITIVITY,
        EXAMPLE_RANGE_MM,
    )
    # Step 4 — The definition lives in RAM until it is saved.
    msxe.db_save_transducers()
    print("Saved. Re-reading the entry:")
    print(" ", msxe.db_get_transducer_information(EXAMPLE_INDEX))


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
