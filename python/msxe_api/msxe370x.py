"""MSX-E 3701 / 3700 length measurement — Python API and constants.

The 370x acquires inductive transducers (Half-Bridge, LVDT, Mahr, Knaebel).
Unlike the analog-input modules, a measurement selects a transducer *type* from
a database held on the device rather than a per-channel gain, and the timing is
controlled by a division factor (multiplexer settling time) rather than a
conversion time.
"""

import numpy as np

# ── Channels ──
NUM_CHANNELS = 16

# ── Measurement values ──
# The device reports 24-bit values. The mapping from counts to millimetres is
# established by calibration and is therefore device-state dependent, so the API
# returns raw counts and offers counts_to_mm() as an explicit opt-in helper.
COUNTS_MAX = 0xFFFFFF

# ── Transducer types (ulType in the transducer database) ──
TYPE_HB = 0
TYPE_LVDT = 1
TYPE_KNAEBEL = 2
TYPE_HB_MAHR = 3
TYPE_LVDT_MAHR = 4

TYPE_NAMES = {
    TYPE_HB: "Half-Bridge",
    TYPE_LVDT: "LVDT",
    TYPE_KNAEBEL: "Knaebel",
    TYPE_HB_MAHR: "HB-Mahr",
    TYPE_LVDT_MAHR: "LVDT-Mahr",
}

# ── Average mode / value (auto-refresh, min/max) ──
AVERAGE_NONE, AVERAGE_PER_SEQUENCE, AVERAGE_PER_CHANNEL = 0, 1, 2
AVERAGE_VALUE_MAX = 255

# ── Division factor: mux settling = factor x (1 / transducer frequency) ──
# Values below 10 can distort the measurement.
DIVISION_FACTOR_MIN = 5
DIVISION_FACTOR_MAX = 255

# ── Trigger action bitfield (ulTriggerAction) ──
TRIGGER_MODE_DISABLED, TRIGGER_MODE_ONE_SHOT, TRIGGER_MODE_SEQUENCE = 0, 1, 2
TRIGGER_EDGE_NONE = 0
TRIGGER_EDGE_RISING, TRIGGER_EDGE_FALLING, TRIGGER_EDGE_BOTH = 1, 2, 3

# ── Delay between sequences ──
DELAY_NONE, DELAY_BETWEEN_STARTS, DELAY_BETWEEN_END_AND_START = 0, 1, 2
DELAY_UNIT_MS, DELAY_UNIT_S = 0, 1
DELAY_VALUE_MAX = 65535

# ── Min/Max acquisition ──
STOP_CONDITION_DISABLED, STOP_CONDITION_LESS, STOP_CONDITION_GREATER = 0, 1, 2
MINMAX_DISABLED, MINMAX_RUNNING, MINMAX_END = 0, 1, 2
OVERFLOW_NONE, OVERFLOW_PLD = 0, 1

# ── Calibration status (ulStatus) ──
# CalibrationGetCurrentStatus answers an error (return value -1) when no
# calibration is running at all; these codes describe a running one.
#
# The whole procedure is ONE run: a single calibration start walks the module
# through the primary feedback, the 0 mm null point and the displaced user
# position. Statuses 2, 4 and 7 are the points where the module waits for the
# operator to do something and then be stepped on; every other status means it
# is busy and must be left alone.
CAL_STATUS_PRIMARY_IN_PROGRESS = 1
CAL_STATUS_PRIMARY_DONE = 2  # set the transducer to 0 mm, then step
CAL_STATUS_NULL_IN_PROGRESS = 3
CAL_STATUS_NULL_DONE = 4  # set the transducer to the user position, then step
CAL_STATUS_IN_PROGRESS = 5
CAL_STATUS_FINISHED = 6
CAL_STATUS_WAITING_SINGLE_TRANSDUCER = 7  # connect one transducer, then step
CAL_STATUS_PRIMARY_DIAGNOSTIC = 8

CAL_STATUS_NAMES = {
    CAL_STATUS_PRIMARY_IN_PROGRESS: "primary calibration in progress",
    CAL_STATUS_PRIMARY_DONE: "primary calibration concluded — set 0 mm",
    CAL_STATUS_NULL_IN_PROGRESS: "null-position calibration in progress",
    CAL_STATUS_NULL_DONE: "null calibration concluded — set the user position",
    CAL_STATUS_IN_PROGRESS: "user-position calibration in progress",
    CAL_STATUS_FINISHED: "calibration finished",
    CAL_STATUS_WAITING_SINGLE_TRANSDUCER: (
        "waiting for a single connected transducer (primary open-line diagnostic)"
    ),
    CAL_STATUS_PRIMARY_DIAGNOSTIC: "primary open-line diagnostic in progress",
}

# The statuses at which the module is waiting for the operator; stepping at any
# other status interrupts a measurement that is still running.
CAL_STATUS_NEEDS_STEP = (
    CAL_STATUS_PRIMARY_DONE,
    CAL_STATUS_NULL_DONE,
    CAL_STATUS_WAITING_SINGLE_TRANSDUCER,
)

# At CAL_STATUS_FINISHED the reported digital value is a RESULT code, not a
# measurement. Only 0 means the calibration succeeded.
CAL_RESULT_OK = 0

CAL_RESULT_NAMES = {
    0: "calibration concluded",
    1: "the operator broke off the calibration",
    2: "the primary feedback could not be calibrated",
    3: "the primary feedback could not be calibrated",
    4: "the primary feedback could not be calibrated",
    5: "the primary feedback could not be calibrated",
    6: "the primary feedback could not be calibrated",
    7: "the primary feedback could not be calibrated",
    8: "the 0 mm position could not be found — restart and choose a new 0 mm position",
    9: "the 0 mm position could not be found — restart and choose a new 0 mm position",
    10: "the user position could not be found — restart and choose a new position",
    11: "the user position could not be found — restart and choose a new position",
    12: "the user position could not be found — restart and choose a new position",
    13: "the user position could not be found — restart and choose a new position",
    14: "a primary short circuit occurred",
}


def trigger_action(
    mode=TRIGGER_MODE_DISABLED,
    edge=TRIGGER_EDGE_NONE,
    synchro_mode=TRIGGER_MODE_DISABLED,
):
    """Build the ulTriggerAction bitfield.

    Args:
        mode: hardware trigger mode (bits 3-0) — TRIGGER_MODE_*.
        edge: active edge (bits 7-6) — TRIGGER_EDGE_*; only meaningful when a
            hardware trigger mode is selected.
        synchro_mode: synchro trigger mode (bits 11-8) — TRIGGER_MODE_*.

    Returns:
        int suitable for the ulTriggerAction argument.

    Raises:
        ValueError: if a value is not one of the TRIGGER_* constants — masking
            an invalid value into the bitfield would silently change what the
            caller asked for.
    """
    if mode not in (
        TRIGGER_MODE_DISABLED,
        TRIGGER_MODE_ONE_SHOT,
        TRIGGER_MODE_SEQUENCE,
    ):
        raise ValueError(f"mode {mode} is not a TRIGGER_MODE_* constant")
    if edge not in (
        TRIGGER_EDGE_NONE,
        TRIGGER_EDGE_RISING,
        TRIGGER_EDGE_FALLING,
        TRIGGER_EDGE_BOTH,
    ):
        raise ValueError(f"edge {edge} is not a TRIGGER_EDGE_* constant")
    if synchro_mode not in (
        TRIGGER_MODE_DISABLED,
        TRIGGER_MODE_ONE_SHOT,
        TRIGGER_MODE_SEQUENCE,
    ):
        raise ValueError(
            f"synchro_mode {synchro_mode} is not a TRIGGER_MODE_* constant"
        )
    return mode | (edge << 6) | (synchro_mode << 8)


def counts_to_mm(counts, range_mm):
    """Convert raw 24-bit counts to millimetres over a transducer's range.

    Assumes the full 24-bit span maps linearly across +/- *range_mm*, i.e. count
    0 is -range_mm, mid-scale is 0 and COUNTS_MAX is +range_mm.

    This helper is **opt-in**: the API always returns raw counts, because the
    real count-to-position relationship on this board is established by
    calibration. Verify the mapping against a calibrated transducer before
    relying on it for measurement.

    Args:
        counts: int or numpy array of raw counts.
        range_mm: the transducer's dRange, in millimetres.

    Returns:
        float (or float64 ndarray) position in millimetres.
    """
    span = float(COUNTS_MAX)
    normalised = (np.asarray(counts, dtype=np.float64) / span) * 2.0 - 1.0
    result = normalised * float(range_mm)
    # A scalar in gives a true float out (np.asarray would return a 0-d array).
    if result.ndim == 0:
        return float(result)
    return result


from .msxe import (
    MSXEClient,
    MSXEError,
    resp_get_int,
    resp_get_float,
    resp_get_int_array,
    resp_get_bytes,
)


def _check_channels(channels):
    """Validate a channel list: non-empty, in range, no duplicates."""
    if not channels:
        raise ValueError("at least one channel must be selected")
    for ch in channels:
        if ch < 0 or ch >= NUM_CHANNELS:
            raise ValueError(f"channel index {ch} out of range 0..{NUM_CHANNELS - 1}")
    if len(set(channels)) != len(channels):
        raise ValueError(f"duplicate channel indices in {list(channels)}")


def _check_division_factor(division_factor):
    """Validate the division factor against the device's accepted range."""
    if not DIVISION_FACTOR_MIN <= division_factor <= DIVISION_FACTOR_MAX:
        raise ValueError(
            f"division_factor {division_factor} out of range "
            f"{DIVISION_FACTOR_MIN}..{DIVISION_FACTOR_MAX}"
        )


def _channel_list_param(channels):
    """Build the pulChannelList argument.

    The MX370x type ``unsignedLong16FixedArray`` carries BOTH an iReturnValue
    field and the 16-slot ulValue array. Passing a bare list validates but
    serialises the first element as iReturnValue and nils the array, silently
    dropping the channel list — so the wrapper dict is required.
    """
    padded = list(channels) + [0] * (NUM_CHANNELS - len(channels))
    return {"iReturnValue": 0, "ulValue": padded}


def _decode_name(response, field):
    """Decode a fixed-size byte-array name field into a str."""
    raw = resp_get_bytes(response, field)
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="replace")


class MSXE370xAPI:
    """High-level wrapper for the MSX-E 3701 / 3700 length measurement module.

    A measurement selects a transducer type from the device's transducer
    database. Auto-refresh values are read over SOAP (:5555); sequence sample
    data streams over the data server (TCP :8989). All measurement values are
    returned as raw 24-bit counts — use counts_to_mm() to convert explicitly.

    Args:
        address: device IP address.
        port: SOAP control port (default 5555).
        data_port: data-server TCP port (default 8989).
        data_timeout: data-server socket timeout in seconds; ``None`` blocks
            indefinitely (use for trigger-gated captures).
        client: optional injected MSXEClient (testing).
        data_client: optional injected data client (testing).
    """

    def __init__(
        self,
        address,
        port=5555,
        data_port=8989,
        data_timeout=5.0,
        client=None,
        data_client=None,
    ):
        self.address = address
        self.port = int(port)
        self.data_port = int(data_port)
        self._client = client or MSXEClient(address, port, wsdl_name="MX370x")
        if data_client is None:
            from .data_client import MSXEDataClient

            data_client = MSXEDataClient(address, data_port, timeout=data_timeout)
        self._data = data_client
        self._fmt = None  # SequenceFormat from the last init_and_start_sequence
        self._ar_channels = None  # auto-refresh context

    def _release_all(self):
        """Release every acquisition mode before starting a new one.

        Auto-refresh, sequence and min/max all drive the same transducer
        channels, so a session left running by any of them blocks the others —
        the device answers a start with -100 ("kernel function error"). This was
        confirmed on an MX3701-16-HB: with auto-refresh running,
        TransducerInitAndStartSequence fails with -100 until it is released.

        All three stops are idempotent (the device's idle codes are swallowed),
        so this is always safe to call.
        """
        self.auto_refresh_stop()
        self.stop_and_release_sequence()
        self.minmax_stop()

    # ── Transducer database ─────────────────────────────────────────
    def db_get_number_of_transducers(self):
        """Return how many transducers are defined in the device database."""
        resp = self._client.call("DataBaseGetNumberOfTransducers")
        MSXEClient.check_response(resp, "DataBaseGetNumberOfTransducers")
        return resp_get_int(resp, "ulValue")

    def db_get_transducer_type(self, index):
        """Return the ulType of the transducer at *index* (see TYPE_*)."""
        resp = self._client.call("DataBaseGetTransducerType", ulTransducerIndex=index)
        MSXEClient.check_response(resp, "DataBaseGetTransducerType")
        return resp_get_int(resp, "ulValue")

    def db_get_transducer_information(self, index):
        """Return the full definition of the transducer at *index* as a dict.

        Keys: name, calibrated, type, frequency_hz, impedance_ohm, veff,
        sensitivity_mv_v_mm, range_mm.
        """
        resp = self._client.call(
            "DataBaseGetTransducerInformation", ulTransducerIndex=index
        )
        MSXEClient.check_response(resp, "DataBaseGetTransducerInformation")
        return {
            "name": _decode_name(resp, "cName"),
            "calibrated": resp_get_int(resp, "ulCalibrate"),
            "type": resp_get_int(resp, "ulType"),
            "frequency_hz": resp_get_int(resp, "ulFrequency"),
            "impedance_ohm": resp_get_int(resp, "ulImpedance"),
            "veff": resp_get_float(resp, "dVeff"),
            "sensitivity_mv_v_mm": resp_get_float(resp, "dSensitivity"),
            "range_mm": resp_get_float(resp, "dRange"),
        }

    def db_add_transducer(
        self,
        index,
        name,
        transducer_type,
        frequency_hz,
        impedance_ohm,
        veff,
        sensitivity_mv_v_mm,
        range_mm,
    ):
        """Define (or overwrite) the transducer at *index* in the database.

        The definition is held in RAM until db_save_transducers() persists it.
        The name must be ASCII and at most 99 characters — the device stores it
        in a fixed 100-byte field, so anything longer would be truncated or
        rejected without a clear reason.
        """
        try:
            encoded_name = name.encode("ascii")
        except UnicodeEncodeError:
            raise ValueError(f"transducer name {name!r} must be ASCII")
        if len(encoded_name) > 99:
            raise ValueError(
                f"transducer name is {len(encoded_name)} bytes; the device "
                f"stores at most 99"
            )
        resp = self._client.call(
            "DataBaseAddTransducer",
            ulTransducerIndex=index,
            cName=name,
            ulType=transducer_type,
            ulFrequency=frequency_hz,
            ulImpedance=impedance_ohm,
            dVeff=float(veff),
            dSensitivity=float(sensitivity_mv_v_mm),
            dRange=float(range_mm),
        )
        MSXEClient.check_response(resp, "DataBaseAddTransducer")

    def db_del_transducer(self, index):
        """Delete the transducer definition at *index*."""
        resp = self._client.call("DataBaseDelTransducer", ulTransducerIndex=index)
        MSXEClient.check_response(resp, "DataBaseDelTransducer")

    def db_save_transducers(self):
        """Persist the transducer database on the device."""
        resp = self._client.call("DataBaseSaveTransducers")
        MSXEClient.check_response(resp, "DataBaseSaveTransducers")

    # ── Transducer type information ─────────────────────────────────
    def get_number_of_types(self):
        """Return how many transducer types the device knows about."""
        resp = self._client.call("TransducerGetNbrOfType")
        MSXEClient.check_response(resp, "TransducerGetNbrOfType")
        return resp_get_int(resp, "ulValue")

    def get_type_information(self, index):
        """Return the characteristics of supported transducer type *index*.

        Keys: selection_index, name, calibration_status, type, frequency_hz,
        impedance_ohm, veff, sensitivity_mv_v_mm, range_mm. The
        selection_index is what init_and_start_* takes as transducer_selection.
        """
        resp = self._client.call("TransducerGetTypeInformation", ulIndex=index)
        MSXEClient.check_response(resp, "TransducerGetTypeInformation")
        return {
            "selection_index": resp_get_int(resp, "ulTransducerSelectionIndex"),
            "name": _decode_name(resp, "pcName"),
            "calibration_status": resp_get_int(resp, "ulCalibrationStatus"),
            "type": resp_get_int(resp, "ulType"),
            "frequency_hz": resp_get_int(resp, "ulFrequency"),
            "impedance_ohm": resp_get_int(resp, "ulImpedance"),
            "veff": resp_get_float(resp, "dVeff"),
            "sensitivity_mv_v_mm": resp_get_float(resp, "dSensibility"),
            "range_mm": resp_get_float(resp, "dRange"),
        }

    # ── Auto-refresh (SOAP polling) ─────────────────────────────────
    def auto_refresh_start(
        self,
        transducer_selection,
        channels,
        *,
        division_factor=12,
        average_mode=AVERAGE_NONE,
        average_value=0,
        trigger_action=0,
        trigger_count=0,
        trigger_filter_time=0,
        by_trigger_seq=0,
    ):
        """Start auto-refresh acquisition on *channels*.

        Args:
            transducer_selection: transducer type index from the device
                database (see get_type_information()['selection_index']).
            channels: list of channel indices.
            division_factor: multiplexer settling factor, 5..255. The switching
                time between channels is division_factor / transducer frequency;
                values below 10 can distort the measurement.
            average_mode / average_value: AVERAGE_* and 0..255.
            trigger_action: bitfield built with trigger_action().

        Any auto-refresh left running by a previous session is released first,
        so a fresh start never fails because one was already active.
        """
        channels = sorted(channels)
        _check_channels(channels)
        _check_division_factor(division_factor)
        if not 0 <= average_value <= AVERAGE_VALUE_MAX:
            raise ValueError(
                f"average_value {average_value} out of range 0..{AVERAGE_VALUE_MAX}"
            )
        self._release_all()
        mask = 0
        for ch in channels:
            mask |= 1 << ch
        resp = self._client.call(
            "TransducerInitAndStartAutoRefresh",
            ulTransducerSelection=transducer_selection,
            ulChannelMask=mask,
            ulAverageMode=average_mode,
            ulAverageValue=average_value,
            ulDivisionFactor=division_factor,
            ulTriggerAction=trigger_action,
            ulHardwareTriggerCount=trigger_count,
            ulHardwareTriggerFilterTime=trigger_filter_time,
            ulByTriggerNbrOfSeqToAcquire=by_trigger_seq,
            ulOption1=0,
            ulOption2=0,
            ulOption3=0,
            ulOption4=0,
        )
        MSXEClient.check_response(resp, "TransducerInitAndStartAutoRefresh")
        # Record the context only once the device accepted the start.
        self._ar_channels = channels

    def auto_refresh_get_values(self):
        """Return (counts, meta) for the active auto-refresh channels.

        counts: list of raw 24-bit counts, one per active channel in ascending
        channel order. meta: {'counter': int} — the device's auto-refresh
        counter, which increments on every refresh.

        The device answers with a 17-element array: element 0 is the counter and
        elements 1..16 are channels 0..15.
        """
        if self._ar_channels is None:
            raise RuntimeError("no auto-refresh running; call auto_refresh_start first")
        resp = self._client.call("TransducerGetAutoRefreshValues")
        MSXEClient.check_response(resp, "TransducerGetAutoRefreshValues")
        values = resp_get_int_array(resp, "ulValue")
        if len(values) < NUM_CHANNELS + 1:
            # The device always answers with counter + 16 channel values; a
            # short array means the reply was truncated or mis-deserialised.
            raise RuntimeError(
                f"TransducerGetAutoRefreshValues answered {len(values)} values, "
                f"expected {NUM_CHANNELS + 1} (counter + {NUM_CHANNELS} channels)"
            )
        counts = [values[ch + 1] for ch in self._ar_channels]
        return counts, {"counter": values[0]}

    def auto_refresh_stop(self):
        """Stop and release auto-refresh.

        Idempotent: when nothing is running the device reports an
        "already released" error, which is treated as a successful no-op.
        """
        resp = self._client.call("TransducerStopAndReleaseAutoRefresh")
        try:
            MSXEClient.check_response(resp, "TransducerStopAndReleaseAutoRefresh")
        except MSXEError as e:
            if e.return_value not in (-4, -100):
                raise
        finally:
            self._ar_channels = None

    # ── Sequence (streaming over :8989) ─────────────────────────────
    def init_and_start_sequence(
        self,
        transducer_selection,
        channels,
        *,
        division_factor=12,
        n_sequences=0,
        max_seq_to_transfer=0,
        delay_mode=DELAY_NONE,
        delay_time_unit=DELAY_UNIT_MS,
        delay_value=0,
        trigger_action=0,
        trigger_count=0,
        trigger_filter_time=0,
        by_trigger_seq=0,
    ):
        """Configure and start a sequence acquisition.

        Args:
            transducer_selection: transducer type index from the device database.
            channels: list of channel indices; this order defines the column
                order of the streamed data.
            n_sequences: 0 = continuous, > 0 = finite count.
            max_seq_to_transfer: minimum number of sequences the device
                accumulates before sending a block; 0 lets the API derive it.

        Values stream over the data server as raw 24-bit counts.
        """
        channels = list(channels)
        _check_channels(channels)
        _check_division_factor(division_factor)
        if delay_value < 0 or delay_value > DELAY_VALUE_MAX:
            raise ValueError(
                f"delay_value {delay_value} out of range 0..{DELAY_VALUE_MAX}"
            )
        self._release_all()

        xfer = max_seq_to_transfer
        if xfer <= 0:
            xfer = max(1, min(512, (n_sequences + 1) // 2)) if n_sequences > 0 else 512
        xfer = max(1, min(xfer, 65535))
        if n_sequences > 0:
            xfer = min(xfer, max(1, n_sequences))

        from .data_client import SequenceFormat

        fmt = SequenceFormat(
            channels=channels,
            gains={ch: 1 for ch in channels},
            input_types={ch: 0 for ch in channels},
            scale=lambda raw, ch, g, it: raw.astype("float64"),
        )
        resp = self._client.call(
            "TransducerInitAndStartSequence",
            ulTransducerSelection=transducer_selection,
            ulNbrOfChannel=len(channels),
            pulChannelList=_channel_list_param(channels),
            ulDivisionFactor=division_factor,
            ulNbrOfSequence=n_sequences,
            ulNbrMaxSequenceToTransfer=xfer,
            ulDelayMode=delay_mode,
            ulDelayTimeUnit=delay_time_unit,
            ulDelayValue=delay_value,
            ulTriggerAction=trigger_action,
            ulHardwareTriggerCount=trigger_count,
            ulHardwareTriggerFilterTime=trigger_filter_time,
            ulByTriggerNbrOfSeqToAcquire=by_trigger_seq,
            ulOption1=0,
            ulOption2=0,
            ulOption3=0,
            ulOption4=0,
        )
        MSXEClient.check_response(resp, "TransducerInitAndStartSequence")
        # Publish the stream layout only once the device accepted the sequence.
        self._fmt = fmt

    def stop_and_release_sequence(self):
        """Stop and release the sequence.

        Idempotent: when no sequence is running this module reports -1 with
        syserrno 1 (hardware-confirmed on an MX3701-16-HB), and a finite
        sequence releases itself once it completes. -4 and -100 are accepted
        for the same reason. All are treated as a successful no-op, so that
        starting a sequence — which releases any previous one first — never
        fails just because nothing was running.
        """
        resp = self._client.call("TransducerStopAndReleaseSequence")
        try:
            MSXEClient.check_response(resp, "TransducerStopAndReleaseSequence")
        except MSXEError as e:
            if e.return_value not in (-1, -4, -100):
                raise

    def open_data_stream(self):
        """Open the data-server socket (before init_and_start_sequence)."""
        self._data.open()

    def read_sequences(self, n_sequences):
        """Read *n_sequences* from the data stream → (counts, meta).

        counts is a float64 ndarray [n_sequences, n_channels] of raw 24-bit
        counts (use counts_to_mm() to convert).
        """
        if self._fmt is None:
            raise RuntimeError("no sequence format; call init_and_start_sequence first")
        return self._data.read_sequences(self._fmt, n_sequences)

    def stream(self, block_sequences=512):
        """Yield (counts, meta) blocks continuously until the caller stops."""
        if self._fmt is None:
            raise RuntimeError("no sequence format; call init_and_start_sequence first")
        while True:
            yield self._data.read_sequences(self._fmt, block_sequences)

    def close_data_stream(self):
        """Close the data-server socket."""
        self._data.close()

    def acquire_finite(
        self,
        transducer_selection,
        channels,
        n_sequences,
        *,
        division_factor=12,
    ):
        """Open stream, capture exactly n_sequences, stop, close → (counts, meta)."""
        self.open_data_stream()
        try:
            self.init_and_start_sequence(
                transducer_selection,
                channels,
                division_factor=division_factor,
                n_sequences=n_sequences,
                max_seq_to_transfer=0,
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
        transducer_selection,
        channels,
        *,
        block_sequences=512,
        division_factor=12,
    ):
        """Continuously stream, invoking ``callback(counts, meta)`` per block.

        Return ``False`` from *callback* to stop; ``None``/``True`` keeps going.
        The stream is always stopped and the socket closed on exit.
        """
        self.open_data_stream()
        try:
            self.init_and_start_sequence(
                transducer_selection,
                channels,
                division_factor=division_factor,
                n_sequences=0,
                max_seq_to_transfer=block_sequences,
            )
            for counts, meta in self.stream(block_sequences=block_sequences):
                if callback(counts, meta) is False:
                    break
        finally:
            try:
                self.stop_and_release_sequence()
            finally:
                self.close_data_stream()

    # ── Min/Max peak-hold acquisition ───────────────────────────────
    def minmax_start(
        self,
        transducer_selection,
        channels,
        *,
        division_factor=12,
        stop_channels=None,
        stop_condition=STOP_CONDITION_DISABLED,
        stop_value=0,
    ):
        """Start a min/max (peak-hold) acquisition on *channels*.

        The device tracks the minimum and maximum value seen on each channel.
        Optionally it stops itself when a channel in *stop_channels* crosses
        *stop_value* in the direction given by *stop_condition*.

        Args:
            stop_channels: channels that can trigger the stop condition; None
                means no channel does.
            stop_condition: STOP_CONDITION_DISABLED / _LESS / _GREATER.
            stop_value: 24-bit comparison value.

        No values are sent to the data server in this mode — read them with
        minmax_get_status().
        """
        channels = sorted(channels)
        _check_channels(channels)
        _check_division_factor(division_factor)
        if not 0 <= stop_value <= COUNTS_MAX:
            raise ValueError(f"stop_value {stop_value} out of range 0..{COUNTS_MAX}")
        self._release_all()
        mask = 0
        for ch in channels:
            mask |= 1 << ch
        stop_mask = 0
        for ch in stop_channels or []:
            stop_mask |= 1 << ch
        resp = self._client.call(
            "TransducerInitAndStartMinMaxAcquisition",
            ulTransducerSelection=transducer_selection,
            ulChannelMask=mask,
            ulDivisionFactor=division_factor,
            ulStopChannelMask=stop_mask,
            ulStopCondition=stop_condition,
            ulStopValue=stop_value,
            ulOption1=0,
            ulOption2=0,
            ulOption3=0,
            ulOption4=0,
        )
        MSXEClient.check_response(resp, "TransducerInitAndStartMinMaxAcquisition")

    def minmax_get_status(self):
        """Return the current min/max acquisition state as a dict.

        Keys: flag (MINMAX_*), overflow (OVERFLOW_*), min_values and max_values
        (lists of 16 raw counts, indexed by channel).
        """
        resp = self._client.call("TransducerGetMinMaxStatus")
        MSXEClient.check_response(resp, "TransducerGetMinMaxStatus")
        return {
            "flag": resp_get_int(resp, "ulFlag"),
            "overflow": resp_get_int(resp, "ulOverFlow"),
            "min_values": resp_get_int_array(resp, "pulMinValues"),
            "max_values": resp_get_int_array(resp, "pulMaxValues"),
        }

    def minmax_stop(self):
        """Stop and release the min/max acquisition (idempotent)."""
        resp = self._client.call("TransducerStopAndReleaseMinMaxAcquisition")
        try:
            MSXEClient.check_response(resp, "TransducerStopAndReleaseMinMaxAcquisition")
        except MSXEError as e:
            if e.return_value not in (-4, -100):
                raise

    # ── Connection diagnostics ──────────────────────────────────────
    def init_primary_connection_test(self):
        """Record the current primary-circuit state as the reference.

        Connect all transducers first: test_primary_connection() compares the
        live state against the reference saved here.
        """
        resp = self._client.call("TransducerInitPrimaryConnectionTest")
        MSXEClient.check_response(resp, "TransducerInitPrimaryConnectionTest")

    def test_primary_connection(self):
        """Return the primary-circuit connection status.

        Compares the live state against the reference recorded by
        init_primary_connection_test(); a difference means at least one of the
        connected transducers is not correctly connected.
        """
        resp = self._client.call("TransducerTestPrimaryConnection")
        MSXEClient.check_response(resp, "TransducerTestPrimaryConnection")
        return resp_get_int(resp, "ulValue")

    def test_primary_short_circuit(self):
        """Return the primary-circuit short-circuit status."""
        resp = self._client.call("TransducerTestPrimaryShortCircuit")
        MSXEClient.check_response(resp, "TransducerTestPrimaryShortCircuit")
        return resp_get_int(resp, "ulValue")

    def test_secondary_connection(self, channel):
        """Return the secondary-circuit (measurement signal) status of *channel*."""
        resp = self._client.call("TransducerTestSecondaryConnection", ulChannel=channel)
        MSXEClient.check_response(resp, "TransducerTestSecondaryConnection")
        return resp_get_int(resp, "ulValue")

    def test_secondary_short_circuit(self, channel):
        """Return the secondary-circuit short-circuit status of *channel*."""
        resp = self._client.call(
            "TransducerTestSecondaryShortCircuit", ulChannel=channel
        )
        MSXEClient.check_response(resp, "TransducerTestSecondaryShortCircuit")
        return resp_get_int(resp, "ulValue")

    def rearm_primary(self):
        """Switch the outputs back on after a primary short-circuit was resolved."""
        resp = self._client.call("TransducerRearmPrimary")
        MSXEClient.check_response(resp, "TransducerRearmPrimary")
        return resp_get_int(resp, "ulValue")

    # ── Compare (limit) outputs ─────────────────────────────────────
    # NOTE: these three operations exist in the WSDL but are documented nowhere
    # in the shipped SOAP documentation, and no shipped sample (C, C#, VB,
    # LabVIEW, Delphi) calls them. The argument names and types below are taken
    # from the WSDL; the meaning of the values is NOT documented, so no
    # constants are invented here. Verify the encodings against the hardware
    # before relying on them.
    def compare_enable(self, compare_test, compare_value, out_high_time):
        """Enable the compare (limit) output.

        The encodings of *compare_test*, *compare_value* and *out_high_time*
        are not documented by the vendor — pass raw device values.
        """
        resp = self._client.call(
            "TransducerInitEnableCompare",
            ulCompareTest=compare_test,
            ulCompareValue=compare_value,
            ulCompareOutHighTime=out_high_time,
            ulOption1=0,
        )
        MSXEClient.check_response(resp, "TransducerInitEnableCompare")

    def compare_disable(self):
        """Disable the compare (limit) output."""
        resp = self._client.call("TransducerDisableCompare", ulOption1=0)
        MSXEClient.check_response(resp, "TransducerDisableCompare")

    def compare_set_reset_out(self, state):
        """Set or reset the compare output directly.

        The encoding of *state* is not documented by the vendor.
        """
        resp = self._client.call(
            "TransducerSetResetCompareOut", ulState=state, ulOption1=0
        )
        MSXEClient.check_response(resp, "TransducerSetResetCompareOut")

    # ── Calibration ─────────────────────────────────────────────────
    def calibration_start(self, transducer_index, channel, position_mm):
        """Begin a guided calibration point.

        Args:
            transducer_index: index of the transducer in the device database.
            channel: channel the transducer is connected to.
            position_mm: the physical position actually applied, in millimetres.
        """
        resp = self._client.call(
            "CalibrationStart",
            ulTransducerIndex=transducer_index,
            ulChannel=channel,
            dPosition=float(position_mm),
        )
        MSXEClient.check_response(resp, "CalibrationStart")

    def calibration_start_with_primary_connection(
        self, transducer_index, channel, position_mm
    ):
        """Begin a calibration point that also runs the primary-connection check."""
        resp = self._client.call(
            "CalibrationStartWithPrimaryConnection",
            ulTransducerIndex=transducer_index,
            ulChannel=channel,
            dPosition=float(position_mm),
            ulReserved=0,
        )
        MSXEClient.check_response(resp, "CalibrationStartWithPrimaryConnection")

    def calibration_get_status(self):
        """Return the current calibration state as a dict.

        Keys: status (int, see CAL_STATUS_NAMES), status_text (str) and
        digital_value (the last measured raw count).
        """
        resp = self._client.call("CalibrationGetCurrentStatus")
        MSXEClient.check_response(resp, "CalibrationGetCurrentStatus")
        status = resp_get_int(resp, "ulStatus")
        return {
            "status": status,
            "status_text": CAL_STATUS_NAMES.get(status, f"status {status}"),
            "digital_value": resp_get_int(resp, "ulDigitalValue"),
        }

    def calibration_next_step(self):
        """Advance to the next calibration step."""
        resp = self._client.call("CalibrationNextStep")
        MSXEClient.check_response(resp, "CalibrationNextStep")

    def calibration_break(self):
        """Abort the calibration procedure."""
        resp = self._client.call("CalibrationBreak")
        MSXEClient.check_response(resp, "CalibrationBreak")
