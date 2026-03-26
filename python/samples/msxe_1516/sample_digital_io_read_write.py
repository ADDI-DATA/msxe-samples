"""Sample: Digital I/O read/write and LED chaser (chenillard) on the MSX-E 1516.

Demonstrates:
  - Querying the number of digital I/O channels
  - Initializing ports as output
  - Writing individual channels
  - Writing all channels at once (bitmask)
  - Reading all channels
  - LED chaser pattern (chenillard) across all output channels
  - Releasing port configuration
"""

import sys
import time
sys.path.insert(0, "../..")

from msxe_api import MSXE1516API
from msxe_api.msxe import MSXEError
from msxe_api.msxe1516 import PORT_INPUT, PORT_OUTPUT

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

CHASER_DELAY_S = 0.2   # delay between each LED step
CHASER_CYCLES = 1       # number of full chaser cycles


def main():
    msxe = MSXE1516API(MSXE_ADDRESS, MSXE_PORT)

    # ── Query number of channels ─────────────────────────────────
    num_channels = msxe.get_number_of_digital_io()
    print(f"Number of digital I/O channels: {num_channels}")

    # ── Initialize all ports as output ──────────────────────────
    num_ports = msxe.init_all_ports(PORT_OUTPUT)
    print(f"All {num_ports} ports initialized as OUTPUT")

    # ── Chenillard (LED chaser) ──────────────────────────────────
    print(f"\nChenillard: {CHASER_CYCLES} cycles, {CHASER_DELAY_S}s delay")
    print("-" * 40)

    for cycle in range(CHASER_CYCLES):
        # Forward: channel 0 -> last channel
        for ch in range(num_channels):
            msxe.write_all_channels(1 << ch)
            print(f"  Cycle {cycle + 1} >> Channel {ch:2d} ON")
            time.sleep(CHASER_DELAY_S)

        # Backward: last channel -> channel 0
        for ch in range(num_channels - 2, 0, -1):
            msxe.write_all_channels(1 << ch)
            print(f"  Cycle {cycle + 1} << Channel {ch:2d} ON")
            time.sleep(CHASER_DELAY_S)

    # ── All OFF ──────────────────────────────────────────────────
    msxe.write_all_channels(0x00)
    print("\nAll channels OFF")

    # ── Read back final state ────────────────────────────────────
    all_values = msxe.read_all_channels()
    print(f"All channels bitmask: 0x{all_values:04X}")

    # ── Release all ports ────────────────────────────────────────
    msxe.release_all_ports()
    print("All ports released")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted — cleaning up")
        msxe = MSXE1516API(MSXE_ADDRESS, MSXE_PORT)
        msxe.write_all_channels(0x00)
        msxe.release_all_ports()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
