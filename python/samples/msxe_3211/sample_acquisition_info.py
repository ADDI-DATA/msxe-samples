"""Sample: Query acquisition channel information on the MSX-E 3211.

Demonstrates:
  - acquisition_get_number_of_channels()
  - acquisition_get_channel_info()

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

# Acquisition channel type names (from AcquisitionGetChannelInfo ulType)
ACQUISITION_TYPE_NAMES = {
    0: "DigitalIO",
    1: "AnalogInput",
    2: "IncrementalCounter",
    3: "Temperature",
    4: "Pressure",
    5: "AnalogInputICP",
    6: "Transducer",
    7: "SinCos",
    8: "Pressure3311",
}


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ── Number of acquisition channels ────────────────────────────
    num_channels = msxe.acquisition_get_number_of_channels()
    print(f"Acquisition channels: {num_channels}")
    print("-" * 50)

    # ── Channel info per channel ──────────────────────────────────
    print(f"{'Ch':>3s}  {'Type':>4s}  {'TypeName':<16s}  {'HW Pos':>6s}  {'Index':>5s}")
    print("-" * 50)

    for ch in range(num_channels):
        ch_type, hw_position, ch_index = msxe.acquisition_get_channel_info(ch)
        type_name = ACQUISITION_TYPE_NAMES.get(ch_type, f"Unknown({ch_type})")
        print(f"{ch:3d}  {ch_type:4d}  {type_name:<16s}  {hw_position:6d}  {ch_index:5d}")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
