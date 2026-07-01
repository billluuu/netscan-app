# NetScan — WiFi & Device Tracker

A lightweight cross-platform desktop app (Python + Tkinter) that:

1. **Scans nearby WiFi networks** — SSID, signal strength, security type
2. **Scans devices connected to your local network** — IP address, MAC address, hostname

No external Python packages required — built entirely on the standard library.

## ⚠️ Use responsibly

Only scan networks and devices you own or have explicit permission to scan. Scanning WiFi networks or devices that aren't yours without authorization may violate local laws (e.g., computer misuse / unauthorized access laws) even if the tool itself is passive. This project is intended for auditing your **own** home or office network.

## Requirements

- Python 3.8+
- Tkinter (usually bundled with Python; on Linux you may need to install it separately — see below)
- OS-level networking tools already installed on most systems:
  - **Windows**: `netsh` (built-in)
  - **Linux**: `nmcli` (NetworkManager) or `iwlist` as fallback, plus `arp`
  - **macOS**: the built-in `airport` utility and `arp`

## Installation

```bash
git clone https://github.com/your-username/netscan-app.git
cd netscan-app
```

No `pip install` needed — the app only uses Python's standard library.

**Linux users**: if Tkinter isn't installed:
```bash
sudo apt install python3-tk        # Debian/Ubuntu
sudo dnf install python3-tkinter   # Fedora
```

## Running the App

```bash
python app.py
```

Two tabs will open:
- **WiFi Networks** — click "Scan for WiFi networks" to list nearby networks
- **Connected Devices** — click "Scan connected devices" to list devices on your LAN

## Permissions

Some scans need elevated privileges:

- **Windows**: WiFi scanning generally works without admin rights; if results are empty, try running as Administrator.
- **Linux**: WiFi scanning via `nmcli` usually works as a regular user. The `iwlist` fallback may require `sudo`.
- **macOS**: The `airport` utility works without root for most setups.
- **LAN device scanning** (ARP + ping sweep) works without elevated privileges on all platforms, but may be slower or blocked by strict firewalls.

## Project Structure

```
.
├── app.py          # Tkinter GUI — tabs, tables, threading
├── scanner.py       # WifiScanner and LanScanner classes (OS-aware)
└── README.md        # This file
```

## How It Works

- **WifiScanner** detects your OS and shells out to the native WiFi listing command (`netsh`, `nmcli`/`iwlist`, or `airport`), then parses the output into a clean list.
- **LanScanner** finds your local subnet, does a quick threaded ping sweep to populate your system's ARP cache, then reads `arp -a` and resolves hostnames where possible.
- Scans run on a background thread so the GUI never freezes.

## Known Limitations

- WiFi scan results depend entirely on OS-native tools being present and working — output format can vary slightly by OS version.
- Hostname resolution for LAN devices depends on reverse DNS / mDNS being available on your network; devices without it show as "Unknown".
- Ping sweep covers a /24 subnet (up to 254 hosts) — very large networks may take a few extra seconds.

## Possible Improvements

- Export scan results to CSV
- Auto-refresh on a timer
- Bluetooth device scanning tab (would require an additional library like `bleak`)
- Vendor lookup from MAC address (OUI database)

## License

Free to use and modify.
