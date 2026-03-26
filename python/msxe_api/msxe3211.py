from .msxe import (
    MSXEClient,
    resp_get_int,
    resp_get_float,
    resp_get_float_array,
    resp_get_int_array,
)


# ── Sensor class constants (from TemperatureGetConfiguration ulClass) ────
SENSOR_CLASS_RTD = 0
SENSOR_CLASS_TC = 1
SENSOR_CLASS_NTC = 2

SENSOR_CLASS_NAMES = {
    SENSOR_CLASS_RTD: "RTD",
    SENSOR_CLASS_TC: "TC",
    SENSOR_CLASS_NTC: "NTC",
}

# ── Thermocouple type constants (ulType when sensor class = TC) ──────────
TC_TYPE_B = 1
TC_TYPE_E = 4
TC_TYPE_J = 9
TC_TYPE_K = 10
TC_TYPE_N = 13
TC_TYPE_R = 17
TC_TYPE_S = 18
TC_TYPE_T = 19

TC_TYPE_NAMES = {
    TC_TYPE_B: "B", TC_TYPE_E: "E", TC_TYPE_J: "J", TC_TYPE_K: "K",
    TC_TYPE_N: "N", TC_TYPE_R: "R", TC_TYPE_S: "S", TC_TYPE_T: "T",
}

# ── RTD type constants (ulType when sensor class = RTD) ──────────────────
# For RTD, ulType encodes the resistance value + subtype:
#   PT subtype = 0, Ni subtype = 1
#   ulType = resistance_value + subtype
#   e.g. PT100 = 100, PT500 = 500, PT1000 = 1000
#        Ni100 = 101, Ni1000 = 1001
RTD_SUBTYPE_PT = 0
RTD_SUBTYPE_NI = 1

RTD_PT100 = 100
RTD_PT500 = 500
RTD_PT1000 = 1000
RTD_NI100 = 101
RTD_NI1000 = 1001

RTD_SUBTYPE_NAMES = {RTD_SUBTYPE_PT: "PT", RTD_SUBTYPE_NI: "Ni"}

# ── NTC type constants (ulType when sensor class = NTC) ──────────────────
NTC_G10K4D453 = 1

# ── Refresh time unit constants ──────────────────────────────────────────
REFRESH_UNIT_US = 0
REFRESH_UNIT_MS = 1
REFRESH_UNIT_S = 2


def rtd_type_name(ul_type):
    """Return a human-readable name for an RTD ulType value.

    E.g. 100 -> "PT100", 1001 -> "Ni1000".
    """
    subtype = ul_type & 1
    resistance = ul_type - subtype
    prefix = RTD_SUBTYPE_NAMES.get(subtype, "?")
    return f"{prefix}{resistance}"


# ── Data format constants for AcquisitionAutoRefreshInitAndStart ───────────
# data_format controls how values are encoded in the SOAP response:
#   0  = raw unsigned long (32-bit ADC counts cast to double — NOT temperatures)
#   16 = float values (32-bit float temperatures)
#   17 = float values with status
DATA_FORMAT_RAW = 0
DATA_FORMAT_FLOAT = 16
DATA_FORMAT_FLOAT_WITH_STATUS = 17


class MSXE3211API:
    """High-level wrapper for MSX-E 3211 SOAP operations.

    Covers temperature acquisition for all sensor classes (RTD, TC, NTC):
    channel configuration, polling, and auto-refresh continuous reading.

    Args:
        address: IP address of the MSX-E device.
        port: SOAP server port (default 5555).
    """

    def __init__(self, address, port=5555):
        self._client = MSXEClient(address, port, wsdl_name="MSXExxxx")

    # ── Acquisition – Channel info ───────────────────────────────

    def acquisition_get_number_of_channels(self, option=0):
        """Return the total number of acquisition channels."""
        resp = self._client.call("AcquisitionGetNumberOfChannels", option)
        MSXEClient.check_response(resp, "AcquisitionGetNumberOfChannels")
        return resp_get_int(resp, "ulValue")

    def acquisition_get_channel_info(self, channel, option=0):
        """Return (type, hw_position, channel_index) for a channel."""
        resp = self._client.call("AcquisitionGetChannelInfo", channel, option)
        MSXEClient.check_response(resp, "AcquisitionGetChannelInfo")
        return (
            resp_get_int(resp, "ulType"),
            resp_get_int(resp, "ulHwPosition"),
            resp_get_int(resp, "ulChannelIndex"),
        )

    # ── Acquisition – Auto-refresh (continuous) ──────────────────

    def auto_refresh_start(
        self,
        channel_mask=0xFFFF,
        average_value=1,
        refresh_time=1000,
        refresh_time_unit=REFRESH_UNIT_MS,
        trigger_mask=0,
        trigger_mode=0,
        hw_trigger_edge=0,
        hw_trigger_count=0,
        by_trigger_nbr=0,
        data_format=DATA_FORMAT_FLOAT_WITH_STATUS,
        force_start=0,
        option1=0,
        option2=0,
        option3=0,
    ):
        """Initialize and start auto-refresh acquisition.

        Args:
            channel_mask: Bitmask of channels to acquire (default all 16).
            average_value: Number of samples to average per reading.
            refresh_time: Refresh period value.
            refresh_time_unit: REFRESH_UNIT_US/MS/S (default ms).
            data_format: DATA_FORMAT_FLOAT_WITH_STATUS (17, default) for
                         temperatures in °C. DATA_FORMAT_RAW (0) for raw
                         ADC counts.
            force_start: 1 to force restart if already running.
        """
        resp = self._client.call(
            "AcquisitionAutoRefreshInitAndStart",
            channel_mask,
            average_value,
            refresh_time,
            refresh_time_unit,
            trigger_mask,
            trigger_mode,
            hw_trigger_edge,
            hw_trigger_count,
            by_trigger_nbr,
            data_format,
            force_start,
            option1,
            option2,
            option3,
        )
        MSXEClient.check_response(resp, "AcquisitionAutoRefreshInitAndStart")

    def auto_refresh_get_values(self, blocking=1):
        """Read the latest auto-refresh values.

        Args:
            blocking: 1 = wait for new data, 0 = return immediately.

        Returns:
            (timestamp_low, timestamp_high, counter, values)
            where values is a list of float temperatures per channel.
        """
        resp = self._client.call("AcquisitionAutoRefreshGetValues", blocking)
        MSXEClient.check_response(resp, "AcquisitionAutoRefreshGetValues")
        return (
            resp_get_int(resp, "ulTimeStampLow"),
            resp_get_int(resp, "ulTimeStampHigh"),
            resp_get_int(resp, "ulCounterValue"),
            resp_get_float_array(resp, "dValue"),
        )

    def auto_refresh_stop(self):
        """Stop and release auto-refresh acquisition."""
        resp = self._client.call("AcquisitionAutoRefreshStopAndRelease")
        MSXEClient.check_response(resp, "AcquisitionAutoRefreshStopAndRelease")

    # ── Temperature – Configuration ──────────────────────────────

    def temperature_get_number_of_channels(self, option=0):
        """Return the number of temperature channels."""
        resp = self._client.call("TemperatureGetNumberOfChannels", option)
        MSXEClient.check_response(resp, "TemperatureGetNumberOfChannels")
        return resp_get_int(resp, "ulValue")

    def temperature_get_channel_sensor_class(self, option=0):
        """Return a list of sensor class values for all channels.

        Each value is SENSOR_CLASS_RTD (0), SENSOR_CLASS_TC (1),
        or SENSOR_CLASS_NTC (2).
        """
        resp = self._client.call("TemperatureGetChannelSensorClass", option)
        MSXEClient.check_response(resp, "TemperatureGetChannelSensorClass")
        return resp_get_int_array(resp, "ulType")

    def temperature_set_channel_type(self, channel, sensor_type, option=0):
        """Set the sensor type for a channel.

        Args:
            channel: Channel number (0-based).
            sensor_type: Type value depending on sensor class:
              - TC:  TC_TYPE_B/E/J/K/N/R/S/T
              - RTD: RTD_PT100/PT500/PT1000/NI100/NI1000
              - NTC: NTC_G10K4D453
        """
        resp = self._client.call(
            "TemperatureSetChannelType", channel, sensor_type, option
        )
        MSXEClient.check_response(resp, "TemperatureSetChannelType")

    def temperature_set_sampling_rate(self, channel_group, base_sampling_rate, option=0):
        """Set the sampling rate for a temperature channel group.

        Args:
            channel_group: Channel group index (channels are grouped by 2).
            base_sampling_rate: Sampling rate in Hz (5, 10, 20, 40, 80,
                                160, 320, 640, 1000, 2000).
        """
        resp = self._client.call(
            "TemperatureSetSamplingRate", channel_group, base_sampling_rate, option
        )
        MSXEClient.check_response(resp, "TemperatureSetSamplingRate")

    def temperature_get_configuration(self, channel, option=0):
        """Return (sensor_class, sensor_type, base_sampling_rate) for a channel.

        sensor_class: SENSOR_CLASS_RTD/TC/NTC
        sensor_type:  depends on sensor_class (see temperature_set_channel_type)
        """
        resp = self._client.call("TemperatureGetConfiguration", channel, option)
        MSXEClient.check_response(resp, "TemperatureGetConfiguration")
        return (
            resp_get_int(resp, "ulClass"),
            resp_get_int(resp, "ulType"),
            resp_get_int(resp, "ulBaseSamplingRate"),
        )

    def temperature_diagnostic(self, channel, option=0):
        """Run diagnostic on a temperature channel.

        Returns the diagnostic status value.
        """
        resp = self._client.call("TemperatureDiagnostic", channel, option)
        MSXEClient.check_response(resp, "TemperatureDiagnostic")
        return resp_get_int(resp, "ulValue")

    # ── Convenience: configure all channels ──────────────────────

    def configure_all_thermocouples(self, tc_type=TC_TYPE_K):
        """Configure all TC channels with the same thermocouple type.

        Only sets channels whose sensor class is SENSOR_CLASS_TC.
        RTD/NTC channels are skipped.

        Returns:
            The number of TC channels configured.
        """
        return self._configure_all_by_class(SENSOR_CLASS_TC, tc_type)

    def configure_all_rtd(self, rtd_type=RTD_PT100):
        """Configure all RTD channels with the same RTD type.

        Only sets channels whose sensor class is SENSOR_CLASS_RTD.
        TC/NTC channels are skipped.

        Args:
            rtd_type: RTD_PT100 (default), RTD_PT500, RTD_PT1000,
                      RTD_NI100, or RTD_NI1000.

        Returns:
            The number of RTD channels configured.
        """
        return self._configure_all_by_class(SENSOR_CLASS_RTD, rtd_type)

    def configure_all_channels(self, tc_type=TC_TYPE_K, rtd_type=RTD_PT100, ntc_type=NTC_G10K4D453):
        """Auto-detect each channel's sensor class and configure accordingly.

        Args:
            tc_type:  Type to set for thermocouple channels (default K).
            rtd_type: Type to set for RTD channels (default PT100).
            ntc_type: Type to set for NTC channels (default G10K4D453).

        Returns:
            dict with counts: {"RTD": n, "TC": n, "NTC": n}
        """
        type_map = {
            SENSOR_CLASS_RTD: rtd_type,
            SENSOR_CLASS_TC: tc_type,
            SENSOR_CLASS_NTC: ntc_type,
        }
        num_channels = self.temperature_get_number_of_channels()
        counts = {"RTD": 0, "TC": 0, "NTC": 0}

        for ch in range(num_channels):
            sensor_class, _, _ = self.temperature_get_configuration(ch)
            class_name = SENSOR_CLASS_NAMES.get(sensor_class, "Unknown")
            sensor_type = type_map.get(sensor_class)
            if sensor_type is not None:
                self.temperature_set_channel_type(ch, sensor_type)
                counts[class_name] = counts.get(class_name, 0) + 1

        return counts

    def _configure_all_by_class(self, target_class, sensor_type):
        """Configure all channels matching a given sensor class."""
        num_channels = self.temperature_get_number_of_channels()
        configured = 0
        for ch in range(num_channels):
            sensor_class, _, _ = self.temperature_get_configuration(ch)
            if sensor_class == target_class:
                self.temperature_set_channel_type(ch, sensor_type)
                configured += 1
        return configured

    def print_channel_configuration(self):
        """Print the configuration of all temperature channels."""
        num_channels = self.temperature_get_number_of_channels()
        print(f"Temperature channels: {num_channels}")
        for ch in range(num_channels):
            sensor_class, sensor_type, sampling_rate = self.temperature_get_configuration(ch)
            class_name = SENSOR_CLASS_NAMES.get(sensor_class, f"Unknown({sensor_class})")

            if sensor_class == SENSOR_CLASS_TC:
                type_name = TC_TYPE_NAMES.get(sensor_type, f"Unknown({sensor_type})")
            elif sensor_class == SENSOR_CLASS_RTD:
                type_name = rtd_type_name(sensor_type)
            elif sensor_class == SENSOR_CLASS_NTC:
                type_name = f"NTC({sensor_type})"
            else:
                type_name = str(sensor_type)

            print(f"  Channel {ch:2d}: {class_name:3s} {type_name:8s} @ {sampling_rate} Hz")
