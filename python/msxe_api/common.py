import base64
from .msxe import MSXEClient, resp_get_int, resp_get_float, resp_get_bytes


class MXCommonAPI:
    """High-level wrapper for MXCommon SOAP operations.

    Provides system-level functions shared by all MSX-E modules:
    device info, time, temperature, hostname, reboot, etc.

    Args:
        address: IP address of the MSX-E device.
        port: SOAP server port (default 5555).
    """

    def __init__(self, address, port=5555):
        self._client = MSXEClient(address, port, wsdl_name="MXCommon")

    # ── Device information ───────────────────────────────────────────

    def get_module_type(self):
        """Return the module type as a decoded string."""
        resp = self._client.call("GetModuleType")
        MSXEClient.check_response(resp, "GetModuleType")
        return resp_get_bytes(resp, "sArray").decode("utf-8", errors="replace").rstrip("\x00")

    def get_hostname(self):
        """Return the device hostname as a string."""
        resp = self._client.call("GetHostname")
        MSXEClient.check_response(resp, "GetHostname")
        return resp_get_bytes(resp, "sArray").decode("utf-8", errors="replace").rstrip("\x00")

    def set_hostname(self, hostname):
        """Set the device hostname."""
        b64 = base64.b64encode(hostname.encode("utf-8"))
        resp = self._client.call("SetHostname", b64)
        MSXEClient.check_response(resp, "SetHostname")

    def get_client_connections(self):
        """Return active client connections as a decoded string."""
        resp = self._client.call("GetClientConnections")
        MSXEClient.check_response(resp, "GetClientConnections")
        return resp_get_bytes(resp, "sArray").decode("utf-8", errors="replace").rstrip("\x00")

    def strerror(self, errnum):
        """Return the error description for a given error number."""
        resp = self._client.call("Strerror", errnum)
        MSXEClient.check_response(resp, "Strerror")
        return resp_get_bytes(resp, "sArray").decode("utf-8", errors="replace").rstrip("\x00")

    # ── System control ───────────────────────────────────────────────

    def reboot(self):
        """Reboot the MSX-E device."""
        resp = self._client.call("Reboot")
        MSXEClient.check_response(resp, "Reboot")

    def reset_all_io(self, option=0):
        """Reset all I/O functionalities."""
        resp = self._client.call("ResetAllIOFunctionalities", option)
        MSXEClient.check_response(resp, "ResetAllIOFunctionalities")

    def dataserver_restart(self, action=0, option=0):
        """Restart the data server."""
        resp = self._client.call("DataserverRestart", action, option)
        MSXEClient.check_response(resp, "DataserverRestart")

    # ── Temperature ──────────────────────────────────────────────────

    def get_temperature(self, option=0):
        """Return (temperature_value, temperature_status, info)."""
        resp = self._client.call("GetModuleTemperatureValueAndStatus", option)
        MSXEClient.check_response(resp, "GetModuleTemperatureValueAndStatus")
        return (
            resp_get_float(resp, "dTemperatureValue"),
            resp_get_int(resp, "ulTemperatureStatus"),
            resp_get_int(resp, "ulInfo"),
        )

    def set_temperature_warning_levels(self, min_level, max_level, option=0):
        """Configure temperature warning thresholds."""
        resp = self._client.call(
            "SetModuleTemperatureWarningLevels", min_level, max_level, option
        )
        MSXEClient.check_response(resp, "SetModuleTemperatureWarningLevels")

    # ── Time ─────────────────────────────────────────────────────────

    def get_time(self):
        """Return (low_time, high_time) representing the device time."""
        resp = self._client.call("GetTime")
        MSXEClient.check_response(resp, "GetTime")
        return resp_get_int(resp, "ulLowTime"), resp_get_int(resp, "ulHighTime")

    def set_time(self, low_time, high_time):
        """Set the device system time."""
        resp = self._client.call("SetTime", low_time, high_time)
        MSXEClient.check_response(resp, "SetTime")

    def get_uptime(self):
        """Return the device uptime in seconds."""
        resp = self._client.call("GetUpTime")
        MSXEClient.check_response(resp, "GetUpTime")
        return resp_get_int(resp, "ulUpTime")

    def sys_to_hardware_clock(self):
        """Sync system clock to hardware clock."""
        resp = self._client.call("SysToHardwareClock")
        MSXEClient.check_response(resp, "SysToHardwareClock")

    def hardware_clock_to_sys(self):
        """Sync hardware clock to system clock."""
        resp = self._client.call("HardwareClockToSys")
        MSXEClient.check_response(resp, "HardwareClockToSys")

    # ── Hardware trigger ─────────────────────────────────────────────

    def set_hardware_trigger_filter_time(self, filter_time, option=0):
        """Set the hardware trigger filter time."""
        resp = self._client.call("SetHardwareTriggerFilterTime", filter_time, option)
        MSXEClient.check_response(resp, "SetHardwareTriggerFilterTime")

    def get_hardware_trigger_filter_time(self, option=0):
        """Return (filter_time, info01, info02)."""
        resp = self._client.call("GetHardwareTriggerFilterTime", option)
        MSXEClient.check_response(resp, "GetHardwareTriggerFilterTime")
        return (
            resp_get_int(resp, "ulFilterTime"),
            resp_get_int(resp, "ulInfo01"),
            resp_get_int(resp, "ulInfo02"),
        )

    def get_hardware_trigger_state(self, option=0):
        """Return (state, info01, info02)."""
        resp = self._client.call("GetHardwareTriggerState", option)
        MSXEClient.check_response(resp, "GetHardwareTriggerState")
        return (
            resp_get_int(resp, "ulState"),
            resp_get_int(resp, "ulInfo01"),
            resp_get_int(resp, "ulInfo02"),
        )

    # ── Synchro timer ────────────────────────────────────────────────

    def init_and_start_synchro_timer(
        self,
        time_base,
        reload_value,
        nbr_of_cycle,
        trigger_mode,
        option01=0,
        option02=0,
        option03=0,
        option04=0,
    ):
        """Initialize and start the synchronisation timer."""
        resp = self._client.call(
            "InitAndStartSynchroTimer",
            time_base,
            reload_value,
            nbr_of_cycle,
            trigger_mode,
            option01,
            option02,
            option03,
            option04,
        )
        MSXEClient.check_response(resp, "InitAndStartSynchroTimer")

    def stop_and_release_synchro_timer(self, option=0):
        """Stop and release the synchronisation timer."""
        resp = self._client.call("StopAndReleaseSynchroTimer", option)
        MSXEClient.check_response(resp, "StopAndReleaseSynchroTimer")

    # ── Subsystem state ──────────────────────────────────────────────

    def get_subsystem_state(self, subsystem_id):
        """Return the state value of a subsystem."""
        resp = self._client.call("GetSubSystemState", subsystem_id)
        MSXEClient.check_response(resp, "GetSubSystemState")
        return resp_get_int(resp, "ulValue")

    def get_subsystem_id_from_name(self, name):
        """Return the subsystem ID for a given name."""
        b64 = base64.b64encode(name.encode("utf-8"))
        resp = self._client.call("GetSubsystemIDFromName", b64)
        MSXEClient.check_response(resp, "GetSubsystemIDFromName")
        return resp_get_int(resp, "ulValue")

    def get_subsystem_name_from_id(self, subsystem_id):
        """Return the subsystem name for a given ID."""
        resp = self._client.call("GetSubsystemNameFromID", subsystem_id)
        MSXEClient.check_response(resp, "GetSubsystemNameFromID")
        return resp_get_bytes(resp, "sArray").decode("utf-8", errors="replace").rstrip("\x00")

    # ── Password ─────────────────────────────────────────────────────

    def change_password(self, prev_user, prev_password, new_user, new_password):
        """Change the device login credentials."""
        resp = self._client.call(
            "ChangePassword",
            base64.b64encode(prev_user.encode("utf-8")),
            base64.b64encode(prev_password.encode("utf-8")),
            base64.b64encode(new_user.encode("utf-8")),
            base64.b64encode(new_password.encode("utf-8")),
        )
        MSXEClient.check_response(resp, "ChangePassword")
