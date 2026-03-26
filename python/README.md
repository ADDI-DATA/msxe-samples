# MSX-E Python API

Python API and samples for communicating with MSX-E DAQ modules via SOAP, using the [zeep](https://docs.python-zeep.org/en/master/index.html) library.

## Installation

```bash
pip install -r requirements.txt
```

Or just install the single required dependency:

```bash
pip install zeep
```

## Structure

```
python/
├── msxe_api/                              # Lightweight Python API (self-contained)
│   ├── __init__.py
│   ├── msxe.py                            # MSXEClient – low-level SOAP client
│   ├── common.py                          # MXCommonAPI – device management
│   ├── msxe1516.py                        # MSXE1516API – digital I/O & watchdog
│   ├── msxe3211.py                        # MSXE3211API – temperature (TC + RTD)
│   └── wsdl/                              # Bundled WSDL definitions
│       ├── MXCommon.wsdl
│       ├── MSXE1516.wsdl
│       └── MSXExxxx.wsdl
├── samples/
│   ├── common/
│   │   └── sample_device_info.py          # Module type, hostname, uptime, temperature
│   ├── msxe_1516/
│   │   └── sample_digital_io_read_write.py  # LED chaser on all output channels
│   └── msxe_3211/
│       ├── sample_acquisition_info.py     # Acquisition channel count and info
│       ├── sample_temperature_config.py   # Channel type and sampling rate config
│       ├── sample_temperature_diagnostic.py  # Per-channel sensor diagnostic
│       ├── sample_temperature_polling.py  # Timed polling — tabular output
│       ├── sample_temperature_continuous.py  # Live display — Ctrl+C to stop
│       ├── sample_temperature_csv_logger.py  # Data logger — CSV export
│       └── sample_temperature_dashboard.py   # Live matplotlib chart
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

- **Proxy**: the library automatically bypasses corporate HTTP proxies for SOAP
  calls to the device. If you also need proxy bypass for schema fetching, set
  `trust_env=False` on the session (already done by default).
- **WSDL discovery**: to list all available SOAP operations for a given WSDL:
  ```bash
  python -m zeep msxe_api/wsdl/MSXE1516.wsdl
  ```
