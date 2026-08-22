"""Sample: Live chart of the MSX-E 3701/3700 transducer positions.

Demonstrates:
  - Feeding auto-refresh readings into a scrolling display buffer
  - Plotting one live trace per channel with matplotlib
  - Auto-scaling the Y axis as the positions change
  - Releasing the acquisition when the window is closed

Requires matplotlib:  pip install matplotlib
Close the plot window to stop the acquisition.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

from collections import deque

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm
from msxe_api.msxe import MSXEError

# matplotlib is an optional dependency: only this sample needs it.
try:
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
except ImportError:
    print("matplotlib is required for this sample: pip install matplotlib")
    raise SystemExit(1)

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

TRANSDUCER_SELECTION = 1  # from sample_transducer_types.py (selection_index)
CHANNELS = [0, 1, 2, 3]  # channels to plot
DIVISION_FACTOR = 12  # mux settling factor, 5..255
TRANSDUCER_RANGE_MM = 2.0  # the transducer's range, for the mm conversion
WINDOW = 200  # how many samples stay visible on screen
REDRAW_MS = 100  # chart refresh period in milliseconds


def main():
    # Step 1 — Open the 370x API and start auto-refresh.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)
    msxe.auto_refresh_start(
        TRANSDUCER_SELECTION, CHANNELS, division_factor=DIVISION_FACTOR
    )

    # Step 2 — One fixed-length buffer per channel. A deque with maxlen keeps
    # the newest WINDOW samples and drops the oldest, which makes it scroll.
    buffers = {ch: deque([0.0] * WINDOW, maxlen=WINDOW) for ch in CHANNELS}

    # Step 3 — Build the chart: one line per channel.
    fig, ax = plt.subplots()
    lines = {
        ch: ax.plot(range(WINDOW), list(buffers[ch]), label=f"Ch{ch}")[0]
        for ch in CHANNELS
    }
    ax.set_title("MSX-E 370x live transducer positions")
    ax.set_xlabel("sample")
    ax.set_ylabel("Position (mm)")
    ax.legend(loc="upper right")

    # Step 4 — Called by matplotlib on every frame: read the device, push the
    # values into the buffers and update the traces.
    def update(_frame):
        try:
            counts, meta = msxe.auto_refresh_get_values()
        except MSXEError:
            return list(lines.values())  # skip this frame, keep the window alive
        for ch, c in zip(CHANNELS, counts):
            buffers[ch].append(counts_to_mm(c, TRANSDUCER_RANGE_MM))
            lines[ch].set_ydata(list(buffers[ch]))
        ax.relim()
        ax.autoscale_view(scalex=False, scaley=True)
        return list(lines.values())

    # Keep a reference to the animation: matplotlib discards it otherwise.
    animation = FuncAnimation(
        fig, update, interval=REDRAW_MS, blit=False, cache_frame_data=False
    )
    try:
        # Step 5 — Block until the user closes the window.
        plt.show()
    finally:
        # Step 6 — Always release the acquisition so the next run starts clean.
        del animation
        msxe.auto_refresh_stop()


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
