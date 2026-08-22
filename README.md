# MSX-E Samples

Official code samples for [ADDI-DATA](https://www.addi-data.com) **MSX-E** DAQ modules — helping you connect to your device and start acquiring data in minutes.

---

## About MSX-E

MSX-E is a family of compact, Ethernet-based data acquisition modules designed for industrial environments. They communicate over a **SOAP/HTTP** interface, making them easy to integrate into any software stack.

This repository covers the following modules:

| Module | Description |
|--------|-------------|
| **MSX-E 1516** | 16-channel digital I/O |
| **MSX-E 3211 TC** | 16-channel thermocouple temperature acquisition |
| **MSX-E 3211 RTD** | 16-channel RTD temperature acquisition |
| **MSX-E 3601** | 8/2-channel 24-bit dynamic-signal analog input, up to 128 kHz |
| **MSX-E 3701 / 3700** | 16/8-channel inductive length measurement (Half-Bridge, LVDT, Mahr, Knaebel) |

For full product specifications, datasheets, and user manuals, visit the product pages on **[addi-data.com](https://www.addi-data.com)** — manuals are available for download directly from each product page.

---

## What's in this Repository

Ready-to-run samples and a lightweight API client to interact with MSX-E modules:

- **Device management** — query module info, hostname, uptime, board temperature
- **Digital I/O** — configure ports, read/write channels, I/O watchdog
- **Temperature acquisition** — configure TC/RTD channels, start auto-refresh, read values
- **Analog input** — simultaneous 24-bit sampling streamed over the data server
- **Length measurement** — transducer database, position polling and streaming, peak-hold gauging, connection diagnostics

| Language | Status | Folder |
|----------|--------|--------|
| **Python** | Available | [python/](python/) |
| **C#** | Coming Soon | [csharp/](csharp/) |
| **C/C++** | Coming Soon | [cpp/](cpp/) |

See the language-specific README for setup instructions and the full sample list.

---

## License

MIT — see [LICENSE](LICENSE)

## Support

- Product pages & documentation: [addi-data.com](https://www.addi-data.com)
- Bug reports and questions: info@addi-data.com
