"""MSX-E data-server (TCP :8989) client, frame parser and per-board scaling.

The TCP transport and 32-bit-word frame layout are identical across modules;
each board supplies its own count -> engineering-unit conversion via
``SequenceFormat.scale`` (defaulting to the MSX-E 3601 24-bit scaler).
"""

import socket as _socket
from typing import Callable, NamedTuple, Optional

import numpy as np

from .msxe3601 import (
    GAIN_RANGE_SE,
    GAIN_RANGE_DIFF,
    INPUT_DIFF,
    COUNTS_FULL_SCALE,
)


class SequenceFormat(NamedTuple):
    """Describes how one acquisition sequence is laid out in the data stream."""

    channels: list  # active channel indices, ascending
    gains: dict  # channel -> gain
    input_types: dict  # channel -> board-specific per-channel mode
    has_timestamp: bool = False
    has_seq_counter: bool = False
    has_hw_trigger: bool = False
    # count -> engineering-unit conversion; None uses the 3601 (24-bit) scaler
    scale: Optional[Callable] = None

    @property
    def words_per_sequence(self) -> int:
        return (
            (2 if self.has_timestamp else 0)
            + (1 if self.has_seq_counter else 0)
            + (1 if self.has_hw_trigger else 0)
            + len(self.channels)
        )

    @property
    def bytes_per_sequence(self) -> int:
        return 4 * self.words_per_sequence


def parse_sequences(buf, fmt):
    """Parse a byte buffer of whole sequences into (volts, meta).

    Args:
        buf: bytes; a whole number of sequences is parsed, trailing partial
             bytes are ignored.
        fmt: SequenceFormat describing the layout.

    Returns:
        (volts, meta) where volts is float32 [n_seq, n_channels] and meta is a
        dict possibly containing 'timestamp_s', 'timestamp_us', 'seq_counter',
        'hw_trigger' as uint32 ndarrays of length n_seq.
    """
    words = np.frombuffer(buf, dtype="<u4")
    wps = fmt.words_per_sequence
    n_seq = len(words) // wps
    words = words[: n_seq * wps].reshape(n_seq, wps)

    col = 0
    meta = {}
    if fmt.has_timestamp:
        meta["timestamp_s"] = words[:, col]
        meta["timestamp_us"] = words[:, col + 1]
        col += 2
    if fmt.has_seq_counter:
        meta["seq_counter"] = words[:, col]
        col += 1
    if fmt.has_hw_trigger:
        meta["hw_trigger"] = words[:, col]
        col += 1

    raw = words[:, col : col + len(fmt.channels)]
    scaler = fmt.scale or scale_counts
    volts = scaler(raw, fmt.channels, fmt.gains, fmt.input_types)
    return volts, meta


def scale_counts(raw, channels, gains, input_types):
    """Convert raw 24-bit ADC counts to volts, per channel.

    Args:
        raw: uint32 ndarray shaped [n_sequences, n_channels], columns aligned
             to *channels*.
        channels: list of active channel indices (ascending, column order).
        gains: dict channel -> gain (1/10/100).
        input_types: dict channel -> INPUT_SE/INPUT_DIFF.

    Returns:
        float32 ndarray [n_sequences, n_channels] in volts.
    """
    out = np.empty(raw.shape, dtype=np.float32)
    for col, ch in enumerate(channels):
        ranges = GAIN_RANGE_DIFF if input_types[ch] == INPUT_DIFF else GAIN_RANGE_SE
        vmax = ranges[gains[ch]]
        counts = raw[:, col].astype(np.float64)
        out[:, col] = (vmax * (counts - COUNTS_FULL_SCALE) / COUNTS_FULL_SCALE).astype(
            np.float32
        )
    return out


class MSXE3601DataClient:
    """Raw TCP client for the MSX-E 3601 data server (default port 8989).

    Args:
        address: device IP address.
        port: data-server TCP port (default 8989).
        timeout: socket timeout in seconds.
        sock: optional pre-connected socket (used for testing); when given,
              `open()` is a no-op.
    """

    def __init__(self, address, port=8989, timeout=5.0, sock=None):
        self.address = address
        self.port = int(port)
        self.timeout = timeout
        self._sock = sock

    def open(self):
        """Open and connect the data socket (if not already provided)."""
        if self._sock is None:
            self._sock = _socket.create_connection(
                (self.address, self.port), timeout=self.timeout
            )

    def read_sequences(self, fmt, n_sequences):
        """Block until *n_sequences* are received; return (volts, meta).

        Raises:
            ConnectionError: if the peer closes before enough data arrives.
        """
        if self._sock is None:
            raise RuntimeError("data socket not open; call open() first")
        need = fmt.bytes_per_sequence * n_sequences
        chunks = []
        got = 0
        while got < need:
            block = self._sock.recv(min(65536, need - got))
            if not block:
                raise ConnectionError(f"data server closed after {got}/{need} bytes")
            chunks.append(block)
            got += len(block)
        return parse_sequences(b"".join(chunks), fmt)

    def close(self):
        """Close the data socket."""
        if self._sock is not None:
            self._sock.close()
            self._sock = None


# Board-neutral alias - the TCP data-server transport is identical across
# modules; only SequenceFormat.scale differs per board.
MSXEDataClient = MSXE3601DataClient
