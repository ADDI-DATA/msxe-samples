"""Sample: List the transducer types supported by the MSX-E 3701/3700.

Demonstrates:
  - Querying how many transducer types the device knows
  - Reading each type's characteristics (frequency, impedance, sensitivity, range)
  - Finding the selection_index every acquisition call needs

Run this first: the selection_index printed here is what the other samples pass
as TRANSDUCER_SELECTION.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import TYPE_NAMES
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))


def main():
    # Step 1 — Open the 370x API (SOAP control on :5555).
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Ask the device how many transducer types it supports.
    count = msxe.get_number_of_types()
    print(f"The module supports {count} transducer type(s):\n")

    # Step 3 — Print each type. selection_index is the value to pass as
    # TRANSDUCER_SELECTION in the acquisition samples.
    for index in range(count):
        info = msxe.get_type_information(index)
        kind = TYPE_NAMES.get(info["type"], f"type {info['type']}")
        print(f"  [{index}] {info['name']} ({kind})")
        print(f"        selection_index : {info['selection_index']}")
        print(f"        frequency       : {info['frequency_hz']} Hz")
        print(f"        impedance       : {info['impedance_ohm']} Ohm")
        print(f"        nominal voltage : {info['veff']} Vrms")
        print(f"        sensitivity     : {info['sensitivity_mv_v_mm']} mV/V/mm")
        print(f"        range           : {info['range_mm']} mm")
        print()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
