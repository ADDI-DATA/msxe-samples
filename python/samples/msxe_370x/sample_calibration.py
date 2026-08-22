"""Sample: Calibration state and guided calibration on the MSX-E 3701/3700.

Demonstrates:
  - Reading the current calibration state (safe, read-only)
  - Running the guided calibration and following its status machine
  - Prompting the operator only at the points where the module waits
  - Decoding the result code and saving the corrections when it succeeded

The whole procedure is ONE run. A single calibration start walks the module
through the primary feedback, then the 0 mm null point, then the displaced
user position — the module itself says when to move the transducer, by
reporting one of the statuses in CAL_STATUS_NEEDS_STEP. Stepping at any other
status would interrupt a measurement that is still running.

The displaced position defaults to half the transducer's range, which is what
the reference implementation uses.

SAFETY: running a calibration overwrites the module's stored correction values
for the selected transducer and channel. The procedure is therefore disabled by
default. Set RUN_CALIBRATION = True only when a transducer is mounted and you
can set it to 0 mm and to the displaced position on request. As shipped, this
sample only reports state.
"""

import os
import sys

# Make `msxe_api` importable when run directly from this folder.
sys.path.insert(0, "../..")

import time

from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import (
    CAL_RESULT_NAMES,
    CAL_RESULT_OK,
    CAL_STATUS_FINISHED,
    CAL_STATUS_NEEDS_STEP,
    CAL_STATUS_PRIMARY_DONE,
    CAL_STATUS_NULL_DONE,
    CAL_STATUS_WAITING_SINGLE_TRANSDUCER,
)
from msxe_api.msxe import MSXEError

# Device address / SOAP port (override via environment variables).
MSXE_ADDRESS = os.environ.get("MSXE_ADDRESS", "192.168.99.99")
MSXE_PORT = int(os.environ.get("MSXE_PORT", "5555"))

RUN_CALIBRATION = False  # set True ONLY with a transducer you can position

CAL_TRANSDUCER_SELECTION = 1  # selection_index from sample_transducer_types.py
CAL_CHANNEL = 0  # channel the transducer is connected to

# The displaced position, in mm. None means half the transducer's range, which
# is what the reference implementation uses.
CAL_USER_POSITION_MM = None

POLL_INTERVAL_S = 0.5  # how often to ask the module what it is doing
MAX_POLLS = 600  # give up rather than wait for ever (about 5 minutes)


def transducer_range_mm(msxe, selection_index):
    """Return (range_mm, name) for the transducer type being calibrated."""
    for index in range(msxe.get_number_of_types()):
        info = msxe.get_type_information(index)
        if info["selection_index"] == selection_index:
            return info["range_mm"], info["name"]
    raise SystemExit(
        f"This module does not offer transducer selection {selection_index}. "
        f"Run sample_transducer_types.py to list the available values."
    )


def read_state_or_none(msxe):
    """Return the calibration state, or None when nothing is running.

    Used only for the read-only pre-check: the module signals "no calibration
    running" by failing this call, which is the expected answer there.
    """
    try:
        return msxe.calibration_get_status()
    except MSXEError:
        return None


def prompt_for(status, channel, user_position_mm):
    """What the operator must do before the module can be stepped on."""
    if status == CAL_STATUS_PRIMARY_DONE:
        return f"Set the transducer on channel {channel} to 0 mm"
    if status == CAL_STATUS_NULL_DONE:
        return (
            f"Set the transducer on channel {channel} to " f"{user_position_mm:.3f} mm"
        )
    if status == CAL_STATUS_WAITING_SINGLE_TRANSDUCER:
        return "Leave only one transducer connected"
    return "Continue"


def run_calibration(msxe, channel, user_position_mm):
    """Follow the calibration to its end and return the final result code.

    Device errors are deliberately NOT caught here: during a calibration an
    error means the run failed, and hiding it makes a bench failure impossible
    to diagnose.
    """
    last_status = None
    stepped_for = None
    for _ in range(MAX_POLLS):
        state = msxe.calibration_get_status()
        status = state["status"]

        if status != last_status:
            print(f"  status {status}: {state['status_text']}")
            last_status = status

        if status == CAL_STATUS_FINISHED:
            return state["digital_value"]

        if status in CAL_STATUS_NEEDS_STEP and status != stepped_for:
            input(
                f"    {prompt_for(status, channel, user_position_mm)}, "
                f"then press Enter…"
            )
            msxe.calibration_next_step()
            stepped_for = status
        else:
            # Either the module is measuring, or it has not yet moved on from
            # the step just taken. Stepping again here would interrupt a
            # measurement, and re-prompting would ask the operator to move the
            # transducer a second time for the same point.
            time.sleep(POLL_INTERVAL_S)

    raise TimeoutError(f"the calibration did not finish within {MAX_POLLS} polls")


def main():
    # Step 1 — Open the 370x API.
    msxe = MSXE370xAPI(MSXE_ADDRESS, MSXE_PORT)

    # Step 2 — Report the current state. Read-only and always safe.
    print("Current calibration state:")
    state = read_state_or_none(msxe)
    if state:
        print(f"  status {state['status']}: {state['status_text']}")
    else:
        print("  no calibration in progress")

    # Step 3 — Stop here unless calibration was explicitly enabled above.
    if not RUN_CALIBRATION:
        print(
            "\nRUN_CALIBRATION is False — state reported only.\n"
            "Set it to True (with a transducer you can position) to calibrate."
        )
        return

    # Step 4 — Work out the displaced position from the transducer itself.
    range_mm, name = transducer_range_mm(msxe, CAL_TRANSDUCER_SELECTION)
    user_position_mm = (
        range_mm / 2.0 if CAL_USER_POSITION_MM is None else CAL_USER_POSITION_MM
    )
    print(f"\nTransducer: {name} — range {range_mm} mm")
    print(f"Calibrating channel {CAL_CHANNEL} at 0 mm and {user_position_mm:.3f} mm.")

    # Step 5 — Clear anything a previous run left behind; a calibration left
    # running blocks the next start.
    try:
        msxe.calibration_break()
    except MSXEError:
        pass  # nothing was running, which is the normal case

    # Step 6 — One start drives the whole procedure.
    finished = False
    try:
        msxe.calibration_start_with_primary_connection(
            CAL_TRANSDUCER_SELECTION, CAL_CHANNEL, user_position_mm
        )
        result = run_calibration(msxe, CAL_CHANNEL, user_position_mm)
        finished = True

        # Step 7 — At the end the reported value is a result code, not a
        # measurement. Anything but 0 means the calibration did NOT succeed.
        meaning = CAL_RESULT_NAMES.get(result, f"undocumented result code {result}")
        if result == CAL_RESULT_OK:
            print(f"\nResult {result}: {meaning}")
            msxe.db_save_transducers()
            print("Corrections saved to the transducer database.")
        else:
            print(f"\nCalibration FAILED — result {result}: {meaning}")
    except KeyboardInterrupt:
        print("\nAborted by the operator.")
    except EOFError:
        print("\nNo answer on the console — this sample needs an operator.")
    except TimeoutError as exc:
        print(f"\nCalibration did not complete: {exc}")
    except MSXEError as exc:
        # The module's own code, rather than a misleading "nothing running".
        print(f"\nThe module refused the calibration: {exc}")
    finally:
        # Step 8 — Anything that did not reach the terminal status is still
        # running and would block the next attempt.
        if not finished:
            try:
                msxe.calibration_break()
                print("Calibration stopped; the module is back in a defined state.")
            except MSXEError:
                pass


if __name__ == "__main__":
    try:
        main()
    except MSXEError as e:
        print(f"MSXE error: {e}")
    except Exception as e:
        print(f"Connection error: {e}")
