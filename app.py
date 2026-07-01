"""
app.py
NetScan — a small desktop GUI (Tkinter) to:
  1. Scan for nearby WiFi networks (SSID, signal strength, security)
  2. Scan for devices currently connected to your local network (IP, MAC, hostname)

Run: python app.py
See README.md for platform notes and required permissions.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
from datetime import datetime

from scanner import WifiScanner, LanScanner


class NetScanApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NetScan — WiFi & Device Tracker")
        self.root.geometry("820x560")
        self.root.minsize(680, 460)

        self.wifi_scanner = WifiScanner()
        self.lan_scanner = LanScanner()

        self._build_ui()

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.wifi_frame = ttk.Frame(notebook)
        notebook.add(self.wifi_frame, text="WiFi Networks")
        self._build_wifi_tab()

        self.lan_frame = ttk.Frame(notebook)
        notebook.add(self.lan_frame, text="Connected Devices")
        self._build_lan_tab()

        self.status_var = tk.StringVar(value="Ready.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, anchor="w", relief="sunken")
        status_bar.pack(fill="x", side="bottom")

    def _build_wifi_tab(self):
        top = ttk.Frame(self.wifi_frame)
        top.pack(fill="x", pady=(10, 6), padx=10)

        self.wifi_scan_btn = ttk.Button(top, text="Scan for WiFi networks", command=self.start_wifi_scan)
        self.wifi_scan_btn.pack(side="left")
        ttk.Label(top, text="Detects nearby WiFi networks and signal strength.").pack(side="left", padx=12)

        columns = ("ssid", "signal", "security")
        self.wifi_tree = ttk.Treeview(self.wifi_frame, columns=columns, show="headings")
        self.wifi_tree.heading("ssid", text="Network (SSID)")
        self.wifi_tree.heading("signal", text="Signal")
        self.wifi_tree.heading("security", text="Security")
        self.wifi_tree.column("ssid", width=280)
        self.wifi_tree.column("signal", width=120, anchor="center")
        self.wifi_tree.column("security", width=160, anchor="center")
        self.wifi_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_lan_tab(self):
        top = ttk.Frame(self.lan_frame)
        top.pack(fill="x", pady=(10, 6), padx=10)

        self.lan_scan_btn = ttk.Button(top, text="Scan connected devices", command=self.start_lan_scan)
        self.lan_scan_btn.pack(side="left")
        ttk.Label(top, text="Finds devices currently on your local network.").pack(side="left", padx=12)

        columns = ("ip", "mac", "hostname")
        self.lan_tree = ttk.Treeview(self.lan_frame, columns=columns, show="headings")
        self.lan_tree.heading("ip", text="IP Address")
        self.lan_tree.heading("mac", text="MAC Address")
        self.lan_tree.heading("hostname", text="Hostname")
        self.lan_tree.column("ip", width=160, anchor="center")
        self.lan_tree.column("mac", width=200, anchor="center")
        self.lan_tree.column("hostname", width=260)
        self.lan_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    # ---- WiFi scan ----
    def start_wifi_scan(self):
        self.wifi_scan_btn.config(state="disabled")
        self.status_var.set("Scanning for WiFi networks...")
        for row in self.wifi_tree.get_children():
            self.wifi_tree.delete(row)
        threading.Thread(target=self._run_wifi_scan, daemon=True).start()

    def _run_wifi_scan(self):
        try:
            networks = self.wifi_scanner.scan()
            self.root.after(0, self._populate_wifi, networks)
        except Exception as e:
            self.root.after(0, self._scan_error, "WiFi scan", str(e))
        finally:
            self.root.after(0, lambda: self.wifi_scan_btn.config(state="normal"))

    def _populate_wifi(self, networks):
        if not networks:
            self.status_var.set("No WiFi networks found. Try running as administrator/root.")
            return
        for net in networks:
            self.wifi_tree.insert("", "end", values=(net.get("ssid", ""), net.get("signal", ""), net.get("security", "")))
        self.status_var.set(f"Found {len(networks)} network(s) — {datetime.now().strftime('%H:%M:%S')}")

    # ---- LAN device scan ----
    def start_lan_scan(self):
        self.lan_scan_btn.config(state="disabled")
        self.status_var.set("Scanning local network (this can take a few seconds)...")
        for row in self.lan_tree.get_children():
            self.lan_tree.delete(row)
        threading.Thread(target=self._run_lan_scan, daemon=True).start()

    def _run_lan_scan(self):
        try:
            devices = self.lan_scanner.scan()
            self.root.after(0, self._populate_lan, devices)
        except Exception as e:
            self.root.after(0, self._scan_error, "Device scan", str(e))
        finally:
            self.root.after(0, lambda: self.lan_scan_btn.config(state="normal"))

    def _populate_lan(self, devices):
        if not devices:
            self.status_var.set("No devices found.")
            return
        for dev in devices:
            self.lan_tree.insert("", "end", values=(dev.get("ip", ""), dev.get("mac", ""), dev.get("hostname", "")))
        self.status_var.set(f"Found {len(devices)} device(s) — {datetime.now().strftime('%H:%M:%S')}")

    def _scan_error(self, title, message):
        messagebox.showerror(title, f"Scan failed: {message}")
        self.status_var.set("Scan failed.")


def main():
    root = tk.Tk()
    NetScanApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
