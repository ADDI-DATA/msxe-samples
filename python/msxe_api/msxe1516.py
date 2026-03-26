import base64
from .msxe import MSXEClient, resp_get_int


# Port configuration constants
PORT_INPUT = 0
PORT_OUTPUT = 1

# MSX-E 1516: 2 channels per port
CHANNELS_PER_PORT = 2

# Watchdog time base constants
WATCHDOG_TIMEBASE_MS = 0
WATCHDOG_TIMEBASE_S = 1


class MSXE1516API:
    """High-level wrapper for MSX-E 1516 SOAP operations.

    Covers all Digital I/O and Watchdog features of the MSX-E 1516 module.

    Args:
        address: IP address of the MSX-E device.
        port: SOAP server port (default 5555).
    """

    def __init__(self, address, port=5555):
        self._client = MSXEClient(address, port, wsdl_name="MSXE1516")

    # ── Digital I/O – Query ──────────────────────────────────────────

    def get_number_of_digital_io(self):
        """Return the total number of digital I/O channels."""
        resp = self._client.call("DigitalIOGetNumber")
        MSXEClient.check_response(resp, "DigitalIOGetNumber")
        return resp_get_int(resp, "ulNumberOfDigitalIO")

    # ── Digital I/O – Port Configuration ─────────────────────────────

    def init_port(self, port_index, configuration):
        """Initialize a port with a given configuration.

        Args:
            port_index: Port number (0-based).
            configuration: PORT_OUTPUT (0) or PORT_INPUT (1).
        """
        resp = self._client.call(
            "DigitalIOInitPortConfiguration", port_index, configuration
        )
        MSXEClient.check_response(resp, "DigitalIOInitPortConfiguration")

    def get_number_of_ports(self):
        """Return the number of ports (2 channels per port on MSX-E 1516)."""
        num_channels = self.get_number_of_digital_io()
        return num_channels // CHANNELS_PER_PORT

    def init_all_ports(self, configuration):
        """Initialize all ports with the same configuration.

        Args:
            configuration: PORT_OUTPUT (1) or PORT_INPUT (0).

        Returns:
            The number of ports that were initialized.
        """
        num_ports = self.get_number_of_ports()
        for port in range(num_ports):
            self.init_port(port, configuration)
        return num_ports

    def release_all_ports(self):
        """Release all ports."""
        num_ports = self.get_number_of_ports()
        for port in range(num_ports):
            self.release_port(port)

    def release_port(self, port_index):
        """Release a previously initialized port."""
        resp = self._client.call("DigitalIOReleasePortConfiguration", port_index)
        MSXEClient.check_response(resp, "DigitalIOReleasePortConfiguration")

    # ── Digital I/O – Read ───────────────────────────────────────────

    def read_channel(self, channel):
        """Read the value of a single digital I/O channel.

        Returns the channel value (0 or 1).
        """
        resp = self._client.call("DigitalIOReadChannelValue", channel)
        MSXEClient.check_response(resp, "DigitalIOReadChannelValue")
        return resp_get_int(resp, "ulValue")

    def read_all_channels(self):
        """Read all digital I/O channel values at once.

        Returns a bitmask of all channel states.
        """
        resp = self._client.call("DigitalIOReadAllChannelsValue")
        MSXEClient.check_response(resp, "DigitalIOReadAllChannelsValue")
        return resp_get_int(resp, "ulValue")

    # ── Digital I/O – Write ──────────────────────────────────────────

    def write_channel(self, channel, value):
        """Write a value to a single digital output channel.

        Args:
            channel: Channel number (0-based).
            value: 0 (low) or 1 (high).
        """
        resp = self._client.call("DigitalIOWriteChannelValue", channel, value)
        MSXEClient.check_response(resp, "DigitalIOWriteChannelValue")

    def write_all_channels(self, value):
        """Write a bitmask value to all digital output channels.

        Args:
            value: Bitmask where each bit corresponds to a channel.
        """
        resp = self._client.call("DigitalIOWriteAllChannelsValue", value)
        MSXEClient.check_response(resp, "DigitalIOWriteAllChannelsValue")

    # ── Digital I/O – Short Circuit ──────────────────────────────────

    def test_short_circuit(self, option=0):
        """Test for short circuit on digital outputs.

        Returns the short circuit status value.
        """
        resp = self._client.call("DigitalIOTestShortCircuit", option)
        MSXEClient.check_response(resp, "DigitalIOTestShortCircuit")
        return resp_get_int(resp, "ulValue")

    def rearm_short_circuit(self, option=0):
        """Rearm short circuit detection after a short circuit event."""
        resp = self._client.call("DigitalIORearmShortCircuit", option)
        MSXEClient.check_response(resp, "DigitalIORearmShortCircuit")

    # ── Digital I/O – Events ─────────────────────────────────────────

    def enable_event(
        self, event_logic, mask, data_format=0, option01=0, option02=0, option03=0
    ):
        """Initialize and enable a digital I/O event.

        Args:
            event_logic: Event trigger logic.
            mask: Byte mask for channel selection (bytes or bytearray).
            data_format: Data format option.
            option01-03: Additional options.
        """
        if isinstance(mask, (bytes, bytearray)):
            b64_mask = base64.b64encode(mask)
        else:
            b64_mask = mask
        resp = self._client.call(
            "DigitalIOInitAndEnableEvent",
            event_logic,
            b64_mask,
            data_format,
            option01,
            option02,
            option03,
        )
        MSXEClient.check_response(resp, "DigitalIOInitAndEnableEvent")

    def disable_event(self, option=0):
        """Disable and release a previously enabled event."""
        resp = self._client.call("DigitalIODisableAndReleaseEvent", option)
        MSXEClient.check_response(resp, "DigitalIODisableAndReleaseEvent")

    # ── Digital I/O – Input Filter ───────────────────────────────────

    def set_input_filter_time(self, filter_time, option01=0, option02=0):
        """Configure the input filter time for digital inputs.

        Args:
            filter_time: Filter time value in microseconds.
            option01, option02: Additional options.
        """
        resp = self._client.call(
            "DigitalIOSetInputFilterTime", filter_time, option01, option02
        )
        MSXEClient.check_response(resp, "DigitalIOSetInputFilterTime")

    # ── Digital I/O – Synchronous Latch ──────────────────────────────

    def enable_synchro_latch(self, data_format=0, option01=0, option02=0, option03=0):
        """Initialize and enable synchronous latching of digital inputs.

        Captures all input channel states simultaneously on a trigger.
        """
        resp = self._client.call(
            "DigitalIOInitAndEnableSynchroLatch",
            data_format,
            option01,
            option02,
            option03,
        )
        MSXEClient.check_response(resp, "DigitalIOInitAndEnableSynchroLatch")

    def disable_synchro_latch(self, option=0):
        """Disable and release synchronous latching."""
        resp = self._client.call("DigitalIODisableAndReleaseSynchroLatch", option)
        MSXEClient.check_response(resp, "DigitalIODisableAndReleaseSynchroLatch")

    def get_synchro_latch_init(self, option=0):
        """Query the current synchronous latch configuration.

        Returns (data_format, enable_disable, option01, option02, option03).
        """
        resp = self._client.call("DigitalIOGetSynchroLatchInit", option)
        MSXEClient.check_response(resp, "DigitalIOGetSynchroLatchInit")
        return (
            resp_get_int(resp, "ulDataFormat"),
            resp_get_int(resp, "ulEnableDisable"),
            resp_get_int(resp, "ulOption01"),
            resp_get_int(resp, "ulOption02"),
            resp_get_int(resp, "ulOption03"),
        )

    # ── IO Watchdog ──────────────────────────────────────────────────

    def watchdog_start(self, time_base, time_value, option1=0, option2=0):
        """Initialize and start the I/O watchdog timer.

        Args:
            time_base: WATCHDOG_TIMEBASE_MS (0) or WATCHDOG_TIMEBASE_S (1).
            time_value: Timeout value in the chosen time base unit.
            option1, option2: Additional options.
        """
        resp = self._client.call(
            "IOWatchdogInitAndStart", time_base, time_value, option1, option2
        )
        MSXEClient.check_response(resp, "IOWatchdogInitAndStart")

    def watchdog_stop(self, option=0):
        """Stop and release the I/O watchdog."""
        resp = self._client.call("IOWatchdogStopAndRelease", option)
        MSXEClient.check_response(resp, "IOWatchdogStopAndRelease")

    def watchdog_get_status(self, option=0):
        """Query the watchdog status and remaining value.

        Returns (status, value, info).
        """
        resp = self._client.call("IOWatchdogGetStatusAndValue", option)
        MSXEClient.check_response(resp, "IOWatchdogGetStatusAndValue")
        return (
            resp_get_int(resp, "ulStatus"),
            resp_get_int(resp, "ulValue"),
            resp_get_int(resp, "ulInfo"),
        )
