"""Sample: Temperature channel diagnostic on the MSX-E 3211.

Demonstrates:
  - temperature_diagnostic()
  - Running diagnostic on all channels to check sensor health

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import (
    TC_TYPE_K, RTD_PT100,
    SENSOR_CLASS_NAMES,
)

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ── Configure all channels ────────────────────────────────────
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured: {counts}")

    # ── Show configuration ────────────────────────────────────────
    msxe.print_channel_configuration()

    # ── Run diagnostic on each channel ────────────────────────────
    num_channels = msxe.temperature_get_number_of_channels()
    print(f"\nDiagnostic results:")
    print("-" * 45)
    print(f"{'Ch':>3s}  {'Class':<4s}  {'Diag Value':>10s}  {'Status'}")
    print("-" * 45)

    all_ok = True
    for ch in range(num_channels):
        sensor_class, sensor_type, _ = msxe.temperature_get_configuration(ch)
        class_name = SENSOR_CLASS_NAMES.get(sensor_class, "?")

        diag_value = msxe.temperature_diagnostic(ch)

        if diag_value == 0:
            status = "OK"
        else:
            status = f"FAULT (0x{diag_value:08X})"
            all_ok = False

        print(f"{ch:3d}  {class_name:<4s}  {diag_value:10d}  {status}")

    print("-" * 45)
    if all_ok:
        print("All channels: OK")
    else:
        print("WARNING: Some channels report faults!")
        print("Check sensor connections and wiring.")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
