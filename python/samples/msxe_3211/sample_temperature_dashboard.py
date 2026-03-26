"""Sample: Live temperature dashboard with matplotlib on the MSX-E 3211.

Demonstrates a real-time temperature visualization:
  - Auto-detect and configure all channels (TC or RTD)
  - Start auto-refresh acquisition
  - Display a live-updating matplotlib chart with all channels
  - Close the window or press Ctrl+C to stop

Requirements:
  pip install matplotlib

Works with both thermocouple (TC) and RTD versions of the MSX-E 3211.
"""

import sys
sys.path.insert(0, "../..")

import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
from datetime import datetime

from msxe_api import MSXE3211API
from msxe_api.msxe import MSXEError
from msxe_api.msxe3211 import TC_TYPE_K, RTD_PT100, REFRESH_UNIT_MS

MSXE_ADDRESS = "192.168.99.99"
MSXE_PORT = 5555

REFRESH_TIME_MS = 500       # acquisition refresh period on the device
HISTORY_LENGTH = 120        # number of data points to display (= 60 seconds at 500 ms)
UPDATE_INTERVAL_MS = 500    # matplotlib animation interval


# ── Global state ──────────────────────────────────────────────────
msxe = None
num_channels = 0
time_data = deque(maxlen=HISTORY_LENGTH)
channel_data = []       # list of deques, one per channel
lines = []              # matplotlib line objects


def setup_device():
    """Connect, configure, and start acquisition."""
    global msxe, num_channels, channel_data

    msxe = MSXE3211API(MSXE_ADDRESS, MSXE_PORT)

    num_channels = msxe.temperature_get_number_of_channels()
    counts = msxe.configure_all_channels(tc_type=TC_TYPE_K, rtd_type=RTD_PT100)
    print(f"Configured {num_channels} channels: {counts}")

    channel_data = [deque(maxlen=HISTORY_LENGTH) for _ in range(num_channels)]

    channel_mask = (1 << num_channels) - 1
    msxe.auto_refresh_start(
        channel_mask=channel_mask,
        refresh_time=REFRESH_TIME_MS,
        refresh_time_unit=REFRESH_UNIT_MS,
        force_start=1,
    )
    print(f"Auto-refresh started ({REFRESH_TIME_MS} ms)")


def setup_plot():
    """Create the matplotlib figure and axes."""
    global lines

    fig, ax = plt.subplots(figsize=(12, 6))
    fig.canvas.manager.set_window_title("MSX-E 3211 — Live Temperature Dashboard")

    colors = plt.cm.tab20.colors
    for ch in range(num_channels):
        line, = ax.plot([], [], label=f"Ch{ch}", color=colors[ch % len(colors)],
                        linewidth=1.5)
        lines.append(line)

    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Temperature (°C)")
    ax.set_title("MSX-E 3211 — Real-Time Temperature Monitoring")
    ax.legend(loc="upper left", fontsize=7, ncol=4)
    ax.grid(True, alpha=0.3)

    return fig, ax


def update(frame, ax):
    """Animation callback: read new values and update the chart."""
    try:
        _, _, counter, values = msxe.auto_refresh_get_values(blocking=0)
    except MSXEError:
        return lines

    elapsed = len(time_data) * (REFRESH_TIME_MS / 1000.0)
    time_data.append(elapsed)

    for ch in range(min(num_channels, len(values))):
        channel_data[ch].append(values[ch])

    x = list(time_data)
    y_min, y_max = float("inf"), float("-inf")

    for ch in range(num_channels):
        y = list(channel_data[ch])
        lines[ch].set_data(x[:len(y)], y)
        if y:
            y_min = min(y_min, min(y))
            y_max = max(y_max, max(y))

    if x:
        ax.set_xlim(max(0, x[-1] - HISTORY_LENGTH * REFRESH_TIME_MS / 1000.0), x[-1] + 1)
    if y_min < y_max:
        margin = max((y_max - y_min) * 0.1, 1.0)
        ax.set_ylim(y_min - margin, y_max + margin)

    return lines


def main():
    setup_device()
    fig, ax = setup_plot()

    ani = animation.FuncAnimation(
        fig, update, fargs=(ax,),
        interval=UPDATE_INTERVAL_MS, blit=False, cache_frame_data=False,
    )

    print("Dashboard running — close the window to stop")

    try:
        plt.tight_layout()
        plt.show()
    except KeyboardInterrupt:
        pass
    finally:
        msxe.auto_refresh_stop()
        print("Auto-refresh stopped")


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"\nMSXE error: {e}")
    except Exception as e:
        print(f"\nError: {e}")
