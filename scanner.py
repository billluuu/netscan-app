"""
scanner.py
Platform-aware scanning helpers for:
  - WifiScanner: nearby WiFi networks (SSID, signal, security)
  - LanScanner: devices currently on your local network (via ARP table)

Only uses the Python standard library, so no pip installs are required.
Some scans need admin/root privileges depending on OS (see README.md).
"""

import platform
import subprocess
import re
import socket
import concurrent.futures


def get_os():
    return platform.system()  # 'Windows', 'Linux', 'Darwin'


class WifiScanner:
    """Scans for nearby WiFi networks."""

    def scan(self):
        os_name = get_os()
        if os_name == "Windows":
            return self._scan_windows()
        elif os_name == "Linux":
            return self._scan_linux()
        elif os_name == "Darwin":
            return self._scan_macos()
        else:
            raise RuntimeError(f"Unsupported OS: {os_name}")

    def _run(self, cmd, timeout=20):
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return result.stdout
        except Exception:
            return ""

    def _scan_windows(self):
        output = self._run(["netsh", "wlan", "show", "networks", "mode=bssid"])
        networks = []
        current = {}
        for raw_line in output.splitlines():
            line = raw_line.strip()
            if line.startswith("SSID") and "BSSID" not in line:
                if current:
                    networks.append(current)
                ssid = line.split(":", 1)[1].strip() if ":" in line else ""
                current = {"ssid": ssid or "(hidden)", "signal": "", "security": ""}
            elif line.startswith("Signal") and current:
                current["signal"] = line.split(":", 1)[1].strip()
            elif line.startswith("Authentication") and current:
                current["security"] = line.split(":", 1)[1].strip()
        if current:
            networks.append(current)
        return networks

    def _scan_linux(self):
        output = self._run(["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list"])
        networks = []
        for line in output.splitlines():
            if not line.strip():
                continue
            parts = line.split(":")
            if len(parts) >= 3:
                ssid, signal, security = parts[0], parts[1], parts[2]
                networks.append({
                    "ssid": ssid or "(hidden)",
                    "signal": f"{signal}%" if signal else "",
                    "security": security or "Open",
                })
        if not networks:
            # Fallback for systems without NetworkManager
            output = self._run(["iwlist", "scan"])
            for match in re.finditer(r'ESSID:"([^"]*)"', output):
                networks.append({"ssid": match.group(1) or "(hidden)", "signal": "", "security": ""})
        return networks

    def _scan_macos(self):
        airport_path = (
            "/System/Library/PrivateFrameworks/Apple80211.framework"
            "/Versions/Current/Resources/airport"
        )
        output = self._run([airport_path, "-s"])
        networks = []
        lines = output.splitlines()
        if len(lines) > 1:
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 3:
                    ssid = parts[0]
                    rssi = parts[2]
                    networks.append({"ssid": ssid, "signal": f"{rssi} dBm", "security": ""})
        return networks


class LanScanner:
    """Finds devices on the local network using the system ARP table."""

    def get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _ping_sweep(self, subnet_prefix, count=254):
        """Ping every host on a /24 subnet to populate the ARP cache."""
        os_name = get_os()

        def ping(ip):
            if os_name == "Windows":
                cmd = ["ping", "-n", "1", "-w", "300", ip]
            else:
                cmd = ["ping", "-c", "1", "-W", "1", ip]
            try:
                subprocess.run(cmd, capture_output=True, timeout=2)
            except Exception:
                pass

        ips = [f"{subnet_prefix}.{i}" for i in range(1, count + 1)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=64) as executor:
            executor.map(ping, ips)

    def scan(self, do_ping_sweep=True):
        if do_ping_sweep:
            local_ip = self.get_local_ip()
            prefix = ".".join(local_ip.split(".")[:3])
            self._ping_sweep(prefix)

        output = self._run_arp()
        devices = []
        for ip, mac in self._parse_arp(output):
            devices.append({"ip": ip, "mac": mac, "hostname": self._resolve_hostname(ip)})
        return devices

    def _run_arp(self):
        try:
            result = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=10)
            return result.stdout
        except Exception:
            return ""

    def _parse_arp(self, output):
        pattern = re.compile(
            r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}).*?"
            r"([0-9A-Fa-f]{2}[:\-][0-9A-Fa-f]{2}[:\-][0-9A-Fa-f]{2}"
            r"[:\-][0-9A-Fa-f]{2}[:\-][0-9A-Fa-f]{2}[:\-][0-9A-Fa-f]{2})"
        )
        results = []
        for line in output.splitlines():
            match = pattern.search(line)
            if match:
                ip, mac = match.group(1), match.group(2)
                if ip.startswith("224.") or ip.startswith("255.") or ip == "0.0.0.0":
                    continue
                results.append((ip, mac.upper().replace("-", ":")))

        seen = set()
        unique = []
        for ip, mac in results:
            if ip not in seen:
                seen.add(ip)
                unique.append((ip, mac))
        return unique

    def _resolve_hostname(self, ip):
        try:
            return socket.gethostbyaddr(ip)[0]
        except Exception:
            return "Unknown"
