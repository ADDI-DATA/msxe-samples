# MSX-E Python API

Python API and samples for communicating with MSX-E DAQ modules via SOAP, using the [zeep](https://docs.python-zeep.org/en/master/index.html) library.

## Installation

```bash
pip install -r requirements.txt
```

Core dependencies are `zeep` (SOAP) and `numpy` (used by the MSX-E 3601 and
MSX-E 3701/3700 sample data). The MSX-E 3211 and MSX-E 3701/3700 dashboard
samples additionally use `matplotlib`. All WSDL
schemas are bundled, so **no internet access is required** to load a client.

## Structure

```
python/
├── msxe_api/                              # Lightweight Python API (self-contained)
│   ├── __init__.py
│   ├── msxe.py                            # MSXEClient – low-level SOAP client
│   ├── common.py                          # MXCommonAPI – device management
│   ├── msxe1516.py                        # MSXE1516API – digital I/O & watchdog
│   ├── msxe3211.py                        # MSXE3211API – temperature (TC + RTD)
│   ├── msxe3601.py                        # MSXE3601API – analog input + constants
│   ├── msxe370x.py                        # MSXE370xAPI – length measurement + constants
│   ├── data_client.py                     # MSXEDataClient, SequenceFormat, parse/scale helpers
│   └── wsdl/                              # Bundled WSDL definitions (self-contained, offline)
│       ├── MXCommon.wsdl
│       ├── MSXE1516.wsdl
│       ├── MSXExxxx.wsdl
│       ├── MSXE360x.wsdl
│       ├── MSXE360x.xsd
│       ├── MX370x.wsdl
│       ├── MX370x.xsd
│       └── soap_encoding.xsd
├── samples/
│   ├── common/
│   │   └── sample_device_info.py          # Module type, hostname, uptime, temperature
│   ├── msxe_1516/
│   │   └── sample_digital_io_read_write.py  # LED chaser on all output channels
│   ├── msxe_3211/
│   │   ├── sample_acquisition_info.py     # Acquisition channel count and info
│   │   ├── sample_temperature_config.py   # Channel type and sampling rate config
│   │   ├── sample_temperature_diagnostic.py  # Per-channel sensor diagnostic
│   │   ├── sample_temperature_polling.py  # Timed polling — tabular output
│   │   ├── sample_temperature_continuous.py  # Live display — Ctrl+C to stop
│   │   ├── sample_temperature_csv_logger.py  # Data logger — CSV export
│   │   └── sample_temperature_dashboard.py   # Live matplotlib chart
│   ├── msxe_3601/
│   │   ├── sample_channel_config.py          # Channel config + short finite capture
│   │   ├── sample_acquisition_finite.py      # Finite capture → .npy / .csv
│   │   ├── sample_acquisition_callback.py    # Continuous streaming to a user callback (no file)
│   │   ├── sample_acquisition_continuous.py  # Continuous streaming with live RMS (Ctrl+C)
│   │   ├── sample_iepe_accelerometer.py      # IEPE/ICP accelerometer capture
│   │   ├── sample_advanced_acquisition.py    # Mixed gains + differential + timestamps
│   │   └── sample_triggered_acquisition.py   # Hardware-trigger-gated finite capture
│   └── msxe_370x/
│       ├── sample_transducer_types.py        # Supported transducer types + selection_index
│       ├── sample_transducer_database.py     # Read / add / save transducer definitions
│       ├── sample_length_polling.py          # Timed auto-refresh polling — tabular
│       ├── sample_length_continuous.py       # Live position display (Ctrl+C)
│       ├── sample_length_stream.py           # Polling vs streaming throughput
│       ├── sample_length_csv_logger.py       # Auto-refresh logger — CSV export
│       ├── sample_length_dashboard.py        # Live matplotlib chart
│       ├── sample_acquisition_finite.py      # Finite streaming capture → .npy / .csv
│       ├── sample_acquisition_continuous.py  # Continuous streaming via callback
│       ├── sample_minmax_measurement.py      # Peak-hold gauging (runout / TIR)
│       ├── sample_connection_diagnostic.py   # Primary / secondary connection tests
│       └── sample_calibration.py             # Calibration state (guided flow behind a flag)
├── requirements.txt
└── README.md
```

## Running Samples

Edit `MSXE_ADDRESS` and `MSXE_PORT` at the top of any sample file, then run:

```bash
# Common — works with any MSX-E module
cd samples/common
python sample_device_info.py

# MSX-E 1516 — Digital I/O
cd samples/msxe_1516
python sample_digital_io_read_write.py

# MSX-E 3211 — Temperature (TC or RTD)
cd samples/msxe_3211
python sample_acquisition_info.py
python sample_temperature_config.py
python sample_temperature_diagnostic.py
python sample_temperature_polling.py
python sample_temperature_continuous.py   # Ctrl+C to stop
python sample_temperature_csv_logger.py
python sample_temperature_dashboard.py    # requires: pip install matplotlib

# MSX-E 3601 — Analog input (24-bit, streaming over the data server TCP :8989)
cd samples/msxe_3601
python sample_channel_config.py           # Channel config + short finite capture
python sample_acquisition_finite.py       # Finite capture → capture.npy / capture.csv
python sample_acquisition_callback.py     # Continuous streaming to a user callback (Ctrl+C)
python sample_acquisition_continuous.py   # Continuous streaming with live RMS (Ctrl+C)
python sample_iepe_accelerometer.py       # IEPE/ICP accelerometer capture
python sample_advanced_acquisition.py     # Mixed gains + differential + timestamps
python sample_triggered_acquisition.py    # Hardware-trigger-gated finite capture

# MSX-E 3701 / 3700 — Inductive length measurement
cd samples/msxe_370x
python sample_transducer_types.py         # Run first: lists selection_index values
python sample_transducer_database.py      # Read (and optionally add) definitions
python sample_length_polling.py           # Timed polling — tabular
python sample_length_continuous.py        # Live display (Ctrl+C)
python sample_length_stream.py            # Polling vs streaming throughput
python sample_length_csv_logger.py        # Logger → length_log.csv
python sample_length_dashboard.py         # Live chart (requires matplotlib)
python sample_acquisition_finite.py       # Finite capture → capture.npy / capture.csv
python sample_acquisition_continuous.py   # Continuous streaming (Ctrl+C)
python sample_minmax_measurement.py       # Peak-hold gauging
python sample_connection_diagnostic.py    # Connection / short-circuit tests
python sample_calibration.py              # Calibration state
```

## API Overview

### MSXEClient (`msxe.py`)

Low-level SOAP client. Handles WSDL loading, corporate proxy bypass, and SOAP
service binding. WSDL files are bundled in `msxe_api/wsdl/` — no internet
access required.

```python
from msxe_api.msxe import MSXEClient, resp_get_int

client = MSXEClient("192.168.99.99", 5555, wsdl_name="MSXE1516")
resp = client.call("DigitalIOGetNumber")
print(resp_get_int(resp, "ulNumberOfDigitalIO"))
```

### MXCommonAPI (`common.py`)

System-level operations shared by all MSX-E modules:

- `get_module_type()`, `get_hostname()`, `set_hostname()`
- `get_temperature()`, `set_temperature_warning_levels()`
- `get_time()`, `set_time()`, `get_uptime()`
- `reboot()`, `reset_all_io()`, `dataserver_restart()`
- `get_hardware_trigger_state()`, `set_hardware_trigger_filter_time()`
- `init_and_start_synchro_timer()`, `stop_and_release_synchro_timer()`
- `get_subsystem_state()`, `strerror()`

### MSXE1516API (`msxe1516.py`)

MSX-E 1516 digital I/O and watchdog — 16 channels over 8 ports (2 ch/port):

- **Port config**: `init_port()`, `release_port()`, `init_all_ports()`, `release_all_ports()`, `get_number_of_ports()`
- **Read**: `read_channel()`, `read_all_channels()`
- **Write**: `write_channel()`, `write_all_channels()`
- **Short circuit**: `test_short_circuit()`, `rearm_short_circuit()`
- **Events**: `enable_event()`, `disable_event()`
- **Input filter**: `set_input_filter_time()`
- **Synchro latch**: `enable_synchro_latch()`, `disable_synchro_latch()`, `get_synchro_latch_init()`
- **Watchdog**: `watchdog_start()`, `watchdog_stop()`, `watchdog_get_status()`

**Constants**: `PORT_OUTPUT`, `PORT_INPUT`, `WATCHDOG_TIMEBASE_MS`, `WATCHDOG_TIMEBASE_S`

### MSXE3211API (`msxe3211.py`)

MSX-E 3211 temperature acquisition — works with both **TC** and **RTD** versions.
The API auto-detects each channel's sensor class:

- **Acquisition info**: `acquisition_get_number_of_channels()`, `acquisition_get_channel_info()`
- **Auto-refresh**: `auto_refresh_start()`, `auto_refresh_get_values()`, `auto_refresh_stop()`
- **Temperature config**: `temperature_get_number_of_channels()`, `temperature_set_channel_type()`, `temperature_set_sampling_rate()`, `temperature_get_configuration()`, `temperature_get_channel_sensor_class()`
- **Diagnostic**: `temperature_diagnostic()`
- **Convenience**: `configure_all_channels()`, `configure_all_thermocouples()`, `configure_all_rtd()`, `print_channel_configuration()`

**Sensor class**: `SENSOR_CLASS_RTD` (0), `SENSOR_CLASS_TC` (1), `SENSOR_CLASS_NTC` (2)

**Thermocouple types**: `TC_TYPE_B`, `TC_TYPE_E`, `TC_TYPE_J`, `TC_TYPE_K`, `TC_TYPE_N`, `TC_TYPE_R`, `TC_TYPE_S`, `TC_TYPE_T`

**RTD types**: `RTD_PT100`, `RTD_PT500`, `RTD_PT1000`, `RTD_NI100`, `RTD_NI1000`

**Data format**: `DATA_FORMAT_FLOAT_WITH_STATUS` (17, default — °C), `DATA_FORMAT_FLOAT` (16), `DATA_FORMAT_RAW` (0 — raw ADC counts)

### MSXE3601API (`msxe3601.py`)

MSX-E 3601 dynamic-signal analog input — 8/2-ch, 24-bit, up to 128 kHz,
simultaneous sampling, IEPE/ICP, AC/DC, single-ended/differential. Acquisition
is controlled over SOAP (`:5555`); the sample data streams over the **data
server on raw TCP (`:8989`)** and is returned as `numpy` arrays of volts.

- **Acquisition control**: `init_and_start_sequence()`, `get_sequence_status()`, `stop_and_release_sequence()`
- **Data stream**: `open_data_stream()`, `read_sequences()`, `stream()`, `close_data_stream()`
- **Convenience**:
  - `acquire_finite()` — one-call open/start/read/stop/close returning `(volts, meta)`
  - `acquire_continuous(callback, …)` — unbounded streaming that delivers each block to a callback (`return False` to stop); always stops the sequence and closes the data socket on exit

```python
from msxe_api import MSXE3601API
from msxe_api.msxe3601 import GAIN_X1

msxe = MSXE3601API("192.168.99.99")            # SOAP :5555, data :8989

# One-shot finite capture → NumPy array of volts
volts, meta = msxe.acquire_finite(channels=[0, 1, 2, 3], frequency_hz=50000.0,
                                  n_sequences=4096, gains=GAIN_X1)
print(volts.shape)                             # (4096, 4) float32 volts

# Or stream continuously and handle each block in a callback
def on_block(volts, meta):
    print(volts.shape, volts.mean(axis=0))     # already in memory; no file written
    # return False to stop; return None/True to keep streaming

msxe.acquire_continuous(on_block, channels=[0, 1, 2, 3], frequency_hz=50000.0,
                        block_sequences=2048, gains=GAIN_X1)
```

**Gain**: `GAIN_X1`, `GAIN_X10`, `GAIN_X100` — **Coupling/input**: `COUPLING_AC`, `COUPLING_DC`, `INPUT_SE`, `INPUT_DIFF`, `ICP_OFF`, `ICP_ON`

**Data-format flags**: `DATA_FORMAT_TIMESTAMP`, `DATA_FORMAT_SEQ_COUNTER`, `DATA_FORMAT_HW_TRIGGER` — **Sample rates**: `FREQUENCIES` (1 kHz … 128 kHz)

### MSXE370xAPI (`msxe370x.py`)

MSX-E 3701 / 3700 inductive length measurement — 16 or 8 transducers (Half-Bridge,
LVDT, Mahr, Knaebel), 24-bit values. A measurement selects a transducer type from
the device's transducer database; timing is set by a division factor (multiplexer
settling time = factor / transducer frequency; below 10 can distort the
measurement). Values are returned as raw 24-bit counts with an opt-in
`counts_to_mm()` helper, because the count-to-position relationship is established
by the module's calibration.

- **Transducer database**: `db_get_number_of_transducers()`, `db_get_transducer_information()`, `db_get_transducer_type()`, `db_add_transducer()`, `db_del_transducer()`, `db_save_transducers()`
- **Type info**: `get_number_of_types()`, `get_type_information()` — provides the `selection_index` the acquisition calls need
- **Auto-refresh (polling)**: `auto_refresh_start()`, `auto_refresh_get_values()`, `auto_refresh_stop()`
- **Sequence (streaming)**: `init_and_start_sequence()`, `stop_and_release_sequence()`, `acquire_finite()`, `acquire_continuous(callback, …)`
- **Min/max peak-hold**: `minmax_start()`, `minmax_get_status()`, `minmax_stop()`
- **Diagnostics**: `init_primary_connection_test()`, `test_primary_connection()`, `test_primary_short_circuit()`, `test_secondary_connection()`, `test_secondary_short_circuit()`, `rearm_primary()`
- **Compare outputs**: `compare_enable()`, `compare_disable()`, `compare_set_reset_out()` — *these operations are undocumented by the vendor; the wrappers pass raw values through*
- **Calibration**: `calibration_start()`, `calibration_start_with_primary_connection()`, `calibration_get_status()`, `calibration_next_step()`, `calibration_break()`

```python
from msxe_api import MSXE370xAPI
from msxe_api.msxe370x import counts_to_mm

msxe = MSXE370xAPI("192.168.99.99")            # SOAP :5555, data :8989

# Which transducer types the module knows, and their selection_index
for i in range(msxe.get_number_of_types()):
    print(msxe.get_type_information(i))

# Timed polling of two transducers
msxe.auto_refresh_start(channels=[0, 1], transducer_selection=0, division_factor=10)
counts = msxe.auto_refresh_get_values(channels=[0, 1])
print([counts_to_mm(c, range_mm=2.0) for c in counts])
msxe.auto_refresh_stop()
```

**Transducer types**: `TYPE_HB`, `TYPE_LVDT`, `TYPE_KNAEBEL`, `TYPE_HB_MAHR`, `TYPE_LVDT_MAHR` (with `TYPE_NAMES`) —
**Average**: `AVERAGE_NONE`, `AVERAGE_PER_SEQUENCE`, `AVERAGE_PER_CHANNEL` —
**Division factor**: `DIVISION_FACTOR_MIN` (5) … `DIVISION_FACTOR_MAX` (255) —
**Trigger**: build `ulTriggerAction` with `trigger_action(mode=…, edge=…, synchro_mode=…)` using `TRIGGER_MODE_*` and `TRIGGER_EDGE_*` —
**Delay**: `DELAY_NONE`, `DELAY_BETWEEN_STARTS`, `DELAY_BETWEEN_END_AND_START`, `DELAY_UNIT_MS`, `DELAY_UNIT_S` —
**Min/max**: `STOP_CONDITION_DISABLED/_LESS/_GREATER`, `MINMAX_DISABLED/_RUNNING/_END`, `OVERFLOW_NONE/_PLD` —
**Conversion**: `counts_to_mm(counts, range_mm)`, `COUNTS_MAX`

### Data-server client (`data_client.py`)

Low-level TCP client for the MSX-E data server (port 8989), shared by the MSX-E
3601 and the MSX-E 3701/3700 — the transport and 32-bit frame layout are
identical, only the count → engineering-unit conversion differs per board:

- `MSXEDataClient` — board-neutral name for the client (`MSXE3601DataClient` is kept as an alias); `open()`, `read_sequences(fmt, n_sequences)`, `close()`
- `SequenceFormat` — describes the stream layout (channels, gains, optional fields, and a per-board `scale` callable; defaults to the MSX-E 3601 24-bit scaler when omitted)
- `parse_sequences(buf, fmt)` / `scale_counts(...)` — parse raw bytes into engineering units

## Error Handling

All API methods raise `MSXEError` when the device returns a non-zero error code:

```python
from msxe_api.msxe import MSXEError

try:
    msxe.write_channel(0, 1)
except MSXEError as e:
    print(f"Error in {e.function_name}: ret={e.return_value}, errno={e.syserrno}")
```

## Notes

- **Proxy / offline**: the library bypasses corporate HTTP proxies for SOAP
  calls to the device (`trust_env=False`), and the SOAP encoding schema is
  bundled (`wsdl/soap_encoding.xsd`) and pre-seeded into the client cache, so
  loading a WSDL never reaches the internet — no proxy/NTLM failures at startup.
- **WSDL discovery**: to list all available SOAP operations for a given WSDL:
  ```bash
  python -m zeep msxe_api/wsdl/MSXE1516.wsdl
  ```
