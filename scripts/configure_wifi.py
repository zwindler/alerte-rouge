#!/usr/bin/env python3
"""Generate config.json and copy it to the ESP32 via mpremote.

Usage: python3 configure_wifi.py [serial_port]   (default: /dev/ttyUSB0)
"""
import json
import sys
import tempfile
import os

PORT = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyUSB0"

ssid = input("WiFi SSID: ").strip()
if not ssid:
    print("No SSID, aborting.")
    sys.exit(1)

import getpass
password = getpass.getpass("Password: ")

config = {
    "wifi": {"ssid": ssid, "password": password},
    "device": {"name": "alerte-rouge", "num_leds": 16, "led_pin": 4, "button_pin": 16,
               "fixed_ip": None, "fixed_mask": None, "fixed_gw": None},
}

tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
json.dump(config, tmp)
tmp.close()

print("Copying to ESP32...")
ret = os.system(
    f"python3 -m mpremote connect {PORT} cp {tmp.name} :config.json"
)
os.unlink(tmp.name)

if ret == 0:
    print(f"\nOK  Config saved. SSID: {ssid}")
else:
    print(f"\nError (code {ret})")
    sys.exit(1)
