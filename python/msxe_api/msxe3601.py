"""MSX-E 3601 dynamic-signal analog input — Python API and constants."""

# ── Gains (literal multipliers placed into the per-channel gain array) ──
GAIN_X1, GAIN_X10, GAIN_X100 = 1, 10, 100

# ── Voltage range (vmax) per gain, by input type ──
GAIN_RANGE_SE = {1: 10.0, 10: 1.0, 100: 0.1}
GAIN_RANGE_DIFF = {1: 5.0, 10: 0.5, 100: 0.05}

# ── Per-channel mask bit meanings ──
COUPLING_AC, COUPLING_DC = 0, 1
INPUT_SE, INPUT_DIFF = 0, 1
ICP_OFF, ICP_ON = 0, 1

# ── Data-format bitfield (selects optional stream fields) ──
DATA_FORMAT_TIMESTAMP = 1  # adds 2 words: seconds + microseconds
DATA_FORMAT_SEQ_COUNTER = 4  # adds 1 word
DATA_FORMAT_HW_TRIGGER = 8  # adds 1 word

# ── Trigger ──
TRIGGER_NONE, TRIGGER_HW_DIGITAL, TRIGGER_SYNCHRO, TRIGGER_BOTH = 0, 1, 2, 3
TRIGGER_EDGE_RISING, TRIGGER_EDGE_FALLING, TRIGGER_EDGE_BOTH = 1, 2, 3

# ── Sequence status (AnalogInputGetSequenceStatus -> ulValue) ──
SEQ_STATUS_DISABLED = 0
SEQ_STATUS_RUNNING = 1
SEQ_STATUS_END = 2
SEQ_STATUS_WAIT_TRIGGER = 3
SEQ_STATUS_PLD_FIFO_OVERFLOW = 4
SEQ_STATUS_INT_FIFO_OVERFLOW = 5

SEQ_STATUS_NAMES = {
    0: "disabled",
    1: "running",
    2: "end-of-sequence",
    3: "waiting-for-trigger",
    4: "PLD-FIFO-overflow",
    5: "internal-FIFO-overflow",
}

# ── ADC full-scale count (24-bit) ──
COUNTS_FULL_SCALE = 8388607.0  # 2**23 - 1

# ── Legal sample frequencies in Hz ──
FREQUENCIES = [
    1000.0,
    1280.0,
    1562.5,
    1600.0,
    1666.67,
    2000.0,
    2500.0,
    3125.0,
    3200.0,
    3333.33,
    4000.0,
    5000.0,
    6250.0,
    6400.0,
    6666.67,
    8000.0,
    10000.0,
    12500.0,
    12800.0,
    13333.33,
    16000.0,
    16666.67,
    20000.0,
    25000.0,
    32000.0,
    33333.33,
    40000.0,
    50000.0,
    64000.0,
    66666.67,
    80000.0,
    100000.0,
    128000.0,
]

from .msxe import MSXEClient, MSXEError, resp_get_int


def _per_channel(value, channels, default):
    """Normalize an int (applied to all) or a dict/list into {channel: value}."""
    if isinstance(value, dict):
        return {ch: value.get(ch, default) for ch in channels}
    if isinstance(value, (list, tuple)):
        return {ch: value[i] for i, ch in enumerate(channels)}
    return {ch: value for ch in channels}


def _mask_from(per_channel, active_bit=1):
    """Build a bitmask: set channel's bit when its value equals active_bit."""
    mask = 0
    for ch, val in per_channel.items():
        if val == active_bit:
            mask |= 1 << ch
    return mask


class MSXE3601API:
    """High-level wrapper for the MSX-E 3601 analog input module.

    Controls acquisition over SOAP (port 5555) and reads the streamed samples
    over the data server (TCP, port 8989), returning numpy arrays of volts.

    Args:
        address: device IP address.
        port: SOAP control port (default 5555).
        data_port: data-server TCP port (default 8989).
        client: optional injected MSXEClient (testing).
        data_client: optional injected MSXE3601DataClient (testing).
    """

    NUM_GAIN_SLOTS = 8

    def __init__(
        self, address, port=5555, data_port=8989, client=None, data_client=None
    ):
        self.address = address
        self.port = int(port)
        self.data_port = int(data_port)
        self._client = client or MSXEClient(address, port, wsdl_name="MSXE360x")
        if data_client is None:
            # Imported lazily to avoid a circular import: data_client imports
            # constants from this module at import time.
            from .data_client import MSXE3601DataClient

            data_client = MSXE3601DataClient(address, data_port)
        self._data = data_client
        self._fmt = None  # SequenceFormat from the last init_and_start_sequence

    # ── Acquisition control ──────────────────────────────────────────
    def init_and_start_sequence(
        self,
        channels,
        frequency_hz,
        *,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
        icp=False,
        n_sequences=0,
        data_format=0,
        trigger_mask=TRIGGER_NONE,
        trigger_edge=TRIGGER_EDGE_RISING,
        trigger_count=0,
    ):
        """Configure and start an acquisition sequence.

        Args:
            channels: list of channel indices to acquire (ascending).
            frequency_hz: sample rate; must be one of FREQUENCIES.
            gains/coupling/input_type/icp: int (all channels) or per-channel
                dict/list. ICP requires AC coupling + single-ended.
            n_sequences: 0 = continuous, >0 = finite count.
            data_format: OR of DATA_FORMAT_* flags.
        """
        if frequency_hz not in FREQUENCIES:
            raise ValueError(f"frequency {frequency_hz} Hz not in legal FREQUENCIES")
        channels = sorted(channels)
        g = _per_channel(gains, channels, GAIN_X1)
        cpl = _per_channel(coupling, channels, COUPLING_DC)
        itype = _per_channel(input_type, channels, INPUT_SE)
        if icp is True:
            icp = ICP_ON
        elif icp is False:
            icp = ICP_OFF
        icpm = _per_channel(icp, channels, ICP_OFF)

        for ch in channels:
            if icpm[ch] == ICP_ON and not (
                cpl[ch] == COUPLING_AC and itype[ch] == INPUT_SE
            ):
                raise ValueError(
                    f"channel {ch}: ICP requires AC coupling and single-ended input"
                )

        channel_mask = _mask_from({ch: 1 for ch in channels})
        gain_array = [g.get(ch, GAIN_X1) for ch in range(self.NUM_GAIN_SLOTS)]
        coupling_mask = _mask_from(cpl, active_bit=COUPLING_DC)
        se_diff_mask = _mask_from(itype, active_bit=INPUT_DIFF)
        icp_mask = _mask_from(icpm, active_bit=ICP_ON)

        from .data_client import SequenceFormat

        self._fmt = SequenceFormat(
            channels=channels,
            gains=g,
            input_types=itype,
            has_timestamp=bool(data_format & DATA_FORMAT_TIMESTAMP),
            has_seq_counter=bool(data_format & DATA_FORMAT_SEQ_COUNTER),
            has_hw_trigger=bool(data_format & DATA_FORMAT_HW_TRIGGER),
        )

        resp = self._client.call(
            "AnalogInputInitAndStartSequence",
            ulChannelMask=channel_mask,
            ulNbrOfSequence=n_sequences,
            ulNbrMaxSequenceToTransfer=0,
            dFrequencySelection=float(frequency_hz),
            pulGainArray={"ulValue": gain_array},
            ulICPMask=icp_mask,
            ulTriggerMask=trigger_mask,
            ulTriggerMode=0,
            ulHardwareTriggerEdge=trigger_edge,
            ulHardwareTriggerCount=trigger_count,
            ulByTriggerNbrOfSeqToAcquire=0,
            ulDataFormat=data_format,
            ulCouplingSelectionMask=coupling_mask,
            ulSeDiffSelectionMask=se_diff_mask,
            ulOption1=0,
            ulOption2=0,
            ulOption3=0,
            ulOption4=0,
            ulOption5=0,
            ulOption6=0,
        )
        MSXEClient.check_response(resp, "AnalogInputInitAndStartSequence")

    def get_sequence_status(self):
        """Return the current sequence status (SEQ_STATUS_*).

        The device returns error -4 when no sequence is initialized; this is
        reported as SEQ_STATUS_DISABLED rather than raising.
        """
        resp = self._client.call("AnalogInputGetSequenceStatus")
        try:
            MSXEClient.check_response(resp, "AnalogInputGetSequenceStatus")
        except MSXEError as e:
            if e.return_value == -4:
                return SEQ_STATUS_DISABLED
            raise
        return resp_get_int(resp, "ulValue")

    def stop_and_release_sequence(self):
        """Stop and release the current acquisition sequence.

        Idempotent: the device returns error -4 when no sequence is active,
        which is treated as a successful no-op.
        """
        resp = self._client.call("AnalogInputStopAndReleaseSequence")
        try:
            MSXEClient.check_response(resp, "AnalogInputStopAndReleaseSequence")
        except MSXEError as e:
            if e.return_value != -4:
                raise

    # ── Data path ────────────────────────────────────────────────────
    def open_data_stream(self):
        """Open the data-server socket (do this before init_and_start_sequence)."""
        self._data.open()

    def read_sequences(self, n_sequences):
        """Read *n_sequences* from the data stream → (volts, meta).

        init_and_start_sequence must have been called to set the stream format.
        """
        if self._fmt is None:
            raise RuntimeError("no sequence format; call init_and_start_sequence first")
        return self._data.read_sequences(self._fmt, n_sequences)

    def stream(self, block_sequences=512):
        """Yield (volts, meta) blocks continuously until the caller stops."""
        if self._fmt is None:
            raise RuntimeError("no sequence format; call init_and_start_sequence first")
        while True:
            yield self._data.read_sequences(self._fmt, block_sequences)

    def close_data_stream(self):
        """Close the data-server socket."""
        self._data.close()

    # ── Convenience ──────────────────────────────────────────────────
    def acquire_finite(
        self,
        channels,
        frequency_hz,
        n_sequences,
        *,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
        icp=False,
        data_format=DATA_FORMAT_SEQ_COUNTER,
    ):
        """Open stream, capture exactly n_sequences, stop, close → (volts, meta)."""
        self.open_data_stream()
        try:
            self.init_and_start_sequence(
                channels,
                frequency_hz,
                gains=gains,
                coupling=coupling,
                input_type=input_type,
                icp=icp,
                n_sequences=n_sequences,
                data_format=data_format,
            )
            return self.read_sequences(n_sequences)
        finally:
            try:
                self.stop_and_release_sequence()
            finally:
                self.close_data_stream()

    def acquire_continuous(
        self,
        callback,
        channels,
        frequency_hz,
        *,
        block_sequences=512,
        gains=GAIN_X1,
        coupling=COUPLING_DC,
        input_type=INPUT_SE,
        icp=False,
        data_format=DATA_FORMAT_SEQ_COUNTER,
    ):
        """Continuously stream, invoking ``callback(volts, meta)`` per block.

        Starts an unbounded acquisition and delivers each block of samples to
        *callback* as it arrives — the caller decides what to do with the data
        (print, log, plot, forward, run a test) and controls the loop. The
        stream is always stopped and the data socket closed on exit, whether
        that is a normal stop, an exception, or KeyboardInterrupt.

        Args:
            callback: callable ``(volts, meta) -> bool | None``. ``volts`` is a
                float32 ndarray [block_sequences, n_channels] in volts; ``meta``
                holds optional per-sequence fields (e.g. ``seq_counter``).
                Return ``False`` to stop the acquisition; return ``None``/``True``
                to keep streaming.
            channels, frequency_hz, gains, coupling, input_type, icp,
                data_format: as for :meth:`acquire_finite`.
            block_sequences: number of sequences delivered per callback call.
        """
        self.open_data_stream()
        try:
            self.init_and_start_sequence(
                channels,
                frequency_hz,
                gains=gains,
                coupling=coupling,
                input_type=input_type,
                icp=icp,
                n_sequences=0,  # 0 = continuous / unbounded
                data_format=data_format,
            )
            for volts, meta in self.stream(block_sequences=block_sequences):
                if callback(volts, meta) is False:
                    break
        finally:
            try:
                self.stop_and_release_sequence()
            finally:
                self.close_data_stream()
