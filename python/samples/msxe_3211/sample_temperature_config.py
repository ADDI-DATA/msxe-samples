"""Sample: Temperature channel configuration on the MSX-E 3211.

Demonstrates:
  - temperature_get_number_of_channels()
  - temperature_get_channel_sensor_class()
  - temperature_get_configuration()
  - temperature_set_channel_type()
  - temperature_set_sampling_rate()
  - configure_all_channels()       (auto-detect TC/RTD/NTC)
  - configure_all_thermocouples()   (TC-only convenience)
  - configure_all_rtd()             (RTD-only convenience)
  - print_channel_configuration()

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.

Sensor class constants:
  SENSOR_CLASS_RTD (0), SENSOR_CLASS_TC (1), SENSOR_CLASS_NTC (2)

Thermocouple types:
  TC_TYPE_B, TC_TYPE_E, TC_TYPE_J, TC_TYPE_K,
  TC_TYPE_N, TC_TYPE_R, TC_TYPE_S, TC_TYPE_T

RTD types:
  RTD_PT100, RTD_PT500, RTD_PT1000, RTD_NI100, RTD_NI1000
"""

import sys
sys.path.insert(0, "../..")

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import (
    SENSOR_CLASS_RTD, SENSOR_CLASS_TC, SENSOR_CLASS_NTC,
    SENSOR_CLASS_NAMES,
    TC_TYPE_K, TC_TYPE_J, TC_TYPE_NAMES,
    RTD_PT100, RTD_PT1000,
    rtd_type_name,
)

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555


def main():
    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    # ══════════════════════════════════════════════════════════════
    # 1. Query number of temperature channels
    # ══════════════════════════════════════════════════════════════
    num_channels = msxe.temperature_get_number_of_channels()
    print(f"Temperature channels: {num_channels}")

    # ══════════════════════════════════════════════════════════════
    # 2. Query sensor class for all channels at once
    # ══════════════════════════════════════════════════════════════
    sensor_classes = msxe.temperature_get_channel_sensor_class()
    print(f"\nSensor classes (raw list): {sensor_classes}")
    for ch, sc in enumerate(sensor_classes):
        print(f"  Channel {ch:2d}: {SENSOR_CLASS_NAMES.get(sc, f'Unknown({sc})')}")

    # ══════════════════════════════════════════════════════════════
    # 3. Query per-channel configuration (class, type, sampling rate)
    # ══════════════════════════════════════════════════════════════
    print(f"\nPer-channel configuration:")
    msxe.print_channel_configuration()

    # ══════════════════════════════════════════════════════════════
    # 4. Auto-detect and configure all channels
    #    This is the recommended approach — works on any version.
    # ══════════════════════════════════════════════════════════════
    print(f"\n--- configure_all_channels(tc_type=K, rtd_type=PT100) ---")
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured: {counts}")
    msxe.print_channel_configuration()

    # ══════════════════════════════════════════════════════════════
    # 5. Set a single channel to a different type
    # ══════════════════════════════════════════════════════════════
    sensor_class_ch0, _, _ = msxe.temperature_get_configuration(0)

    if sensor_class_ch0 == SENSOR_CLASS_TC:
        # Switch channel 0 from Type K to Type J
        print(f"\n--- Set channel 0 to TC Type J ---")
        msxe.temperature_set_channel_type(0, TC_TYPE_J)
    elif sensor_class_ch0 == SENSOR_CLASS_RTD:
        # Switch channel 0 from PT100 to PT1000
        print(f"\n--- Set channel 0 to RTD PT1000 ---")
        msxe.temperature_set_channel_type(0, RTD_PT1000)

    # Verify the change
    sc, st, sr = msxe.temperature_get_configuration(0)
    class_name = SENSOR_CLASS_NAMES.get(sc, "?")
    if sc == SENSOR_CLASS_TC:
        type_name = TC_TYPE_NAMES.get(st, f"?({st})")
    elif sc == SENSOR_CLASS_RTD:
        type_name = rtd_type_name(st)
    else:
        type_name = str(st)
    print(f"  Channel 0 now: {class_name} {type_name} @ {sr} Hz")

    # ══════════════════════════════════════════════════════════════
    # 6. Change sampling rate for a channel group
    #    Channels are grouped by 2: group 0 = ch0+ch1, group 1 = ch2+ch3, etc.
    # ══════════════════════════════════════════════════════════════
    print(f"\n--- Set sampling rate for group 0 (ch0+ch1) to 320 Hz ---")
    msxe.temperature_set_sampling_rate(channel_group=0, base_sampling_rate=320)

    # Verify
    for ch in [0, 1]:
        _, _, rate = msxe.temperature_get_configuration(ch)
        print(f"  Channel {ch} sampling rate: {rate} Hz")

    # ══════════════════════════════════════════════════════════════
    # 7. Restore: reconfigure all channels back to defaults
    # ══════════════════════════════════════════════════════════════
    print(f"\n--- Restore all channels to defaults ---")
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Restored: {counts}")

    # Restore sampling rate to 160 Hz
    for group in range(num_channels // 2):
        msxe.temperature_set_sampling_rate(channel_group=group, base_sampling_rate=160)

    msxe.print_channel_configuration()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
