# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [v2026.08.01] — 2026-08-22

### Added
- `MSXE370xAPI` — Python API for the MSX-E 3701 / 3700 inductive length-measurement
  modules: transducer database, transducer type information, auto-refresh polling,
  sequence streaming over the data server (TCP 8989), min/max peak-hold gauging,
  primary/secondary connection and short-circuit diagnostics, compare outputs and
  calibration. Positions are returned as raw 24-bit counts with an opt-in
  `counts_to_mm()` helper, because the count-to-position relationship is established
  by the module's calibration.
- Bundled WSDL definitions for the MSX-E 370x — `MX370x.wsdl`, `MX370x.xsd`
- Twelve MSX-E 3701 / 3700 samples under `python/samples/msxe_370x/`, covering
  transducer setup, timed polling, live display, streaming, CSV logging, a live
  chart, finite and continuous capture, peak-hold gauging, connection diagnostics
  and calibration state.

### Changed
- The data-server client is now board-neutral: `SequenceFormat` carries an optional
  per-board `scale` callable, so the same TCP client serves both the MSX-E 3601 and
  the MSX-E 3701 / 3700. `MSXEDataClient` is the board-neutral name for the client.
  The MSX-E 3601 behaviour is unchanged — omitting `scale` keeps the 24-bit scaler.

### Supported devices
- MSX-E 3701 (16-channel) and MSX-E 3700 (8-channel) inductive length measurement
  (Half-Bridge, LVDT, Knaebel, Mahr Half-Bridge, Mahr LVDT)

---

## [1.0.0] — 2026-03-26

### Added
- Python API (`msxe_api`) — lightweight SOAP client for MSX-E modules
  - `MSXEClient` — low-level SOAP transport with proxy bypass and response helpers
  - `MXCommonAPI` — device info, hostname, time, temperature, reboot
  - `MSXE1516API` — digital I/O (read/write, port config, events, synchro latch, watchdog)
  - `MSXE3211API` — temperature acquisition for TC and RTD sensors with auto-detect
- Bundled WSDL definitions — `MXCommon.wsdl`, `MSXE1516.wsdl`, `MSXExxxx.wsdl`
- Python samples
  - `common/sample_device_info.py` — module type, hostname, uptime, temperature
  - `msxe_1516/sample_digital_io_read_write.py` — LED chaser (chenillard) on all outputs
  - `msxe_3211/sample_acquisition_info.py` — acquisition channel count and info
  - `msxe_3211/sample_temperature_config.py` — channel type and sampling rate configuration
  - `msxe_3211/sample_temperature_diagnostic.py` — per-channel sensor diagnostic
  - `msxe_3211/sample_temperature_polling.py` — timed temperature polling with tabular output
  - `msxe_3211/sample_temperature_continuous.py` — live continuous temperature display
  - `msxe_3211/sample_temperature_csv_logger.py` — data logger with CSV export
  - `msxe_3211/sample_temperature_dashboard.py` — live matplotlib chart

### Supported devices
- MSX-E 1516 (digital I/O)
- MSX-E 3211 TC (thermocouple — Type B/E/J/K/N/R/S/T)
- MSX-E 3211 RTD (PT100/PT500/PT1000, Ni100/Ni1000)
