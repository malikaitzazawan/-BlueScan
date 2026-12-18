# BlueScan

**BlueScan** is a Python command-line tool for discovering nearby Bluetooth Low Energy (BLE) advertisements and performing a conservative, read-only GATT inventory of a specifically selected, authorized lab device.

## Features

- Scan BLE advertisements for a configurable duration.
- Display device name, address/identifier, and RSSI signal strength.
- Let the operator select one device for inspection.
- Connect only after the operator confirms ownership or explicit permission.
- Enumerate GATT services and characteristics.
- Display characteristic properties.
- Flag write-capable characteristics for review.
- Save results as a JSON report.

## Important security limitation

A characteristic's `Write` or `Write Without Response` property does **not** establish whether authentication is required. BlueScan therefore reports `REVIEW_REQUIRED` and `UNKNOWN_NOT_PROBED`; it does not claim that a characteristic is unauthenticated. Confirm the security configuration using the firmware/configuration of a device you own.

BlueScan does not write to characteristics, bypass pairing, attempt unauthorized access, or connect automatically to every discovered device.

## Requirements

- Python 3.11 or newer
- A BLE-capable adapter
- Windows 11 (supported build), Linux with BlueZ, or macOS 10.15+
- Bluetooth enabled and OS permissions configured

Bleak platform support varies. See the official documentation:
https://bleak.readthedocs.io/en/stable/

## Installation

### Windows PowerShell

```powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Choose a scan duration and output file:

```bash
python main.py --scan-duration 15 --output reports/lab-scan.json
```

The program displays discovered devices. It asks whether you want to inspect one of your authorized lab devices. It will connect only after you select a device and confirm permission.

## Example report

A sample structure is provided in `reports/sample-report.json`. It is illustrative, not a real scan of hardware.

## Troubleshooting

- Ensure Bluetooth is switched on.
- Confirm the computer has a BLE-capable adapter.
- Close other applications that may be holding the adapter.
- On Linux, check that BlueZ is installed and running.
- Some devices do not advertise a name.
- Some devices do not allow connections or expose GATT services.
- RSSI and discovered services can vary by adapter, operating system, device state, and distance.

## Project structure

```text
BlueScan/
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
└── reports/
    └── sample-report.json
```

## Authorized-use notice

Use this tool only with devices you own or have explicit permission to test, in an isolated lab. Do not connect to or inspect strangers' devices.

## License

For educational use. Add a license file if you choose a specific open-source license.
