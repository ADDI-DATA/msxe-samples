"""Sample: Query device information via MXCommon SOAP interface.

Works with any MSX-E module (1516, 3211, etc.).

Demonstrates:
  - Getting the module type
  - Getting the hostname
  - Getting active client connections
  - Getting device uptime
  - Getting module temperature
  - Looking up error descriptions with Strerror
"""

import sys
sys.path.insert(0, "../..")

from msxe_api import MXCommonAPI
from msxe_api.msxe import MSXEError

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555


def main():
    common = MXCommonAPI(MSXE_ADDRESS, MSXE_PORT)

    # ── Module type ──────────────────────────────────────────────
    module_type = common.get_module_type()
    print(f"Module type  : {module_type}")

    # ── Hostname ─────────────────────────────────────────────────
    hostname = common.get_hostname()
    print(f"Hostname     : {hostname}")

    # ── Client connections ───────────────────────────────────────
    connections = common.get_client_connections()
    print(f"Connections  : {connections}")

    # ── Uptime ───────────────────────────────────────────────────
    uptime = common.get_uptime()
    hours = uptime // 3600
    minutes = (uptime % 3600) // 60
    seconds = uptime % 60
    print(f"Uptime       : {hours}h {minutes}m {seconds}s")

    # ── Temperature ──────────────────────────────────────────────
    temp_value, temp_status, temp_info = common.get_temperature()
    print(f"Temperature  : {temp_value:.1f} °C  (status={temp_status})")

    # ── Strerror ─────────────────────────────────────────────────
    error_desc = common.strerror(0)
    print(f"Strerror(0)  : {error_desc}")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
