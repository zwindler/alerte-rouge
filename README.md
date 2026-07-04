# Alerte Rouge

**Connected beacon** - an ESP32 + NeoPixel ring that lights up with alert patterns, driven by Prometheus/Alertmanager or any webhook.

![](images/alerte-rouge.png)

This project is inspired by the Blinky product from [ENIX](https://enix.io/fr/), which is no longer maintained. Thanks for their awesome idea.

The enclosure (base + dome cap) is **3D printable** without supports. The firmware is **open source** MicroPython. Everything is in this repository.

Trivia: Alerte rouge is french for "Red alert". This inspiration comes from the Star Trek alert levels (colors), not the computer real time strategy game.

## Shopping list

| Qty | Component | Usage |
|---|---|---|
| 1 | ESP32 (dev board CP2102, USB) | Brain of the project |
| 1 | NeoPixel Ring/strip (WS2812, any size) | Alert display |
| 1 | Capacitor 470µF (6.3V+) | LED current smoothing |
| 1 | Resistor 220Ω | Data line (GPIO4 -> DI) |
| 1 | Resistor 10kΩ (probably not necessary) | Button pull-down |
| 1 | Push button (momentary NO) | Alert acknowledgment |
| 1 | 3D filament (≈40g) | Enclosure (PETG/PLA) |

## Wiring

| ESP32 pin | -> | Component |
|---|---|---|
| `5V` / `VIN` | -> | NeoPixel **5V** (red) |
| `GPIO4` | ->[220Ω]-> | NeoPixel **DI** (green) |
| `GND` | -> | NeoPixel **GND** (white) |
| `3.3V` -> button -> `GPIO16` | | button, with a 10kΩ pull-down from `GPIO16` to `GND` |

Add a 470µF capacitor across the ring's 5V/GND (**watch polarity**) to smooth current spikes.

Full diagram, power notes and troubleshooting: [docs/wiring.md](docs/wiring.md).

## Getting started

### 1. Install tools

```bash
pip install esptool mpremote
```

> **Find your serial port** - replace `/dev/ttyUSB0` in every command below with your board's port:
> - **Linux**: usually `/dev/ttyUSB0`. If you get `permission denied`, add yourself to the `dialout` group (`sudo usermod -aG dialout $USER`, then re-login) or prefix commands with `sudo`.
> - **macOS**: `/dev/cu.usbserial-*` (run `ls /dev/cu.*`) - requires the [Silicon Labs CP210x VCP driver](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers).
> - **Windows**: `COMx` (see Device Manager) - same CP210x driver.
>
> `python3 -m mpremote connect list` lists detected ports. Pass yours to every `make` command with `PORT=...`.

### 2. Flash MicroPython

Download the firmware: https://micropython.org/download/ESP32_GENERIC/

```bash
make flash PORT=/dev/ttyUSB0 FIRMWARE=ESP32_GENERIC-20260406-v1.28.0.bin
```

### 3. Deploy the code

```bash
make deploy PORT=/dev/ttyUSB0
```

### 4. Configure WiFi (interactive script)

```bash
python3 scripts/configure_wifi.py
```

Then reset:

```bash
make reset PORT=/dev/ttyUSB0
```

### 5. Test

First find the IP the ESP got from DHCP - it's printed on the serial console at boot:

```bash
make monitor PORT=/dev/ttyUSB0   # look for "WiFi connected: <ip>" - Ctrl-] to quit
```

Then, replacing `<ESP_IP>` with that address:

```bash
curl http://<ESP_IP>/api/status
curl -X POST http://<ESP_IP>/api/alert \
  -H 'Content-Type: application/json' \
  -d '{"pattern":"rainbow","duration":10}'
```

### 6. (Optional) Advanced config

Open `http://<ESP_IP>/` in a browser for the web config page (change patterns, brightness, static IP...).

The config page is disabled by default. To enable it, set a `config_key` in the device configuration - the page will be password-protected.

```bash
# Enable web config via mpremote
python3 -m mpremote connect /dev/ttyUSB0 exec "
import json
with open('/config.json') as f:
    c = json.load(f)
c['device']['config_key'] = 'CHANGE-ME-use-a-strong-key'
with open('/config.json', 'w') as f:
    json.dump(c, f)
"
```

> **Security note** - the web config page is **disabled by default** (no `config_key` is set, so `GET /` and `POST /api/config` are refused). Only enable it if you actually need it, and pick a **strong** `config_key` - don't reuse the placeholder above. The key is sent in the request body over plain HTTP (no TLS), so only turn the page on for a network you trust.

## Configuration

Settings live in `/config.json` on the device (created by `scripts/configure_wifi.py`, or edited via the web config page / REPL). Any missing key falls back to the default below.

### `wifi`

| Key | Default | Description |
|---|---|---|
| `ssid` | `""` | WiFi network name (required) |
| `password` | `""` | WiFi password |

### `device`

| Key | Default | Description |
|---|---|---|
| `name` | `"alerte-rouge"` | Device name |
| `led_pin` | `4` | GPIO driving the NeoPixel data line |
| `button_pin` | `16` | GPIO for the acknowledgment button |
| `num_leds` | `16` | Number of LEDs on the ring/strip |
| `led_brightness` | `0.5` | Alert brightness (0.0-1.0) |
| `status_brightness` | `0.15` | Idle/status brightness (0.0-1.0) |
| `has_status_led` | `false` | Reserve LED #0 as a fixed status indicator |
| `config_key` | `""` | Password for the web config page; empty = page disabled |
| `fixed_ip` | `null` | Static IP (leave `null` for DHCP) |
| `fixed_mask` | `null` | Subnet mask (used with `fixed_ip`) |
| `fixed_gw` | `null` | Gateway (used with `fixed_ip`) |
| `fixed_dns` | `null` | DNS server (used with `fixed_ip`; defaults to `8.8.8.8`) |

## Prometheus / Alertmanager

Point an Alertmanager webhook receiver at the beacon. Firing alerts are pushed (identified by their `fingerprint`, falling back to `alertname`); resolved notifications acknowledge the matching alert automatically - so you need `send_resolved: true`.

```yaml
# alertmanager.yml
receivers:
  - name: alerte-rouge
    webhook_configs:
      - url: http://<ESP_IP>/api/webhook/prometheus
        send_resolved: true
```

The alert `severity` label maps to a pattern:

| `severity` | Pattern |
|---|---|
| `critical` | `flash_red` |
| `warning` | `rotate_orange` |
| `info` | `rotate_blue` |

Any other value falls back to `flash_red`. The displayed title uses the `summary` annotation (or `alertname` if absent).

## Google Calendar (temporarily removed)

An earlier version shipped a Google Calendar bridge - a small Docker service (plus an Apps Script variant) that polled a calendar and fired the beacon ahead of upcoming events. It has been pulled from the repository for now: getting it running required every user to create their own Google Cloud OAuth application and download a `credentials.json`, which is far too much friction for a hobby beacon. The feature will return once there's a simpler, credential-free way to wire it up.

## WebREPL (optional)

`boot.py` starts MicroPython's WebREPL if a `firmware/webrepl_cfg.py` file is present. That file is intentionally **not** tracked in git (it holds a password). To enable WebREPL, copy the template and set your own password:

```bash
cp firmware/webrepl_cfg.example.py firmware/webrepl_cfg.py
# then edit PASS (4-9 characters) before deploying
```

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Board not found / `could not open port` | Wrong port, or missing USB driver | Check `ls /dev/cu.*` (macOS) / Device Manager (Windows); install the CP210x driver (see step 1) |
| `permission denied` on the port (Linux) | User not in `dialout` group | `sudo usermod -aG dialout $USER` then re-login, or prefix with `sudo` |
| `make flash` can't find the `.bin` | File not in the repo root | Move the downloaded `ESP32_GENERIC-*.bin` to the repo root, or pass `FIRMWARE=/path/to/file.bin` |
| WiFi won't connect | Wrong credentials, or a 5 GHz network | Re-run `scripts/configure_wifi.py`; the ESP32 only supports **2.4 GHz**. Watch `make monitor` for the reason (`wrong_password`, `no_ap`...) |
| Can't reach `<ESP_IP>` | Wrong IP, or different network | Re-read the IP via `make monitor`; make sure your computer is on the same LAN |
| LEDs don't light / flicker | Wiring | See [docs/wiring.md](docs/wiring.md) |

## 3D enclosure

The file `cad/gyrophare.scad` (OpenSCAD) generates:
- **Base** : ESP32 cutout, USB-C hole, button hole, joint groove
- **Cap** : beacon cone with joint lip

Print without supports, 0.2mm layer height recommended.

The enclosure is designed for a specific set of dimensions. If your hardware differs, you'll need to remix the CAD file:

| Part | Dimension | Value |
|------|-----------|-------|
| ESP32 board | Length | ≤ 51.6 mm |
| ESP32 board | Width | ≤ 28.8 mm |
| ESP32 board | Height (PCB + components) | ≤ 4.6 mm |
| USB-C plug | Width | ≤ 9 mm |
| USB-C plug | Height | ≤ 4.5 mm |
| NeoPixel ring | Outer diameter | 48 mm |
| NeoPixel ring | Inner diameter | ≥ 30.7 mm |
| NeoPixel ring | Thickness | ≤ 3 mm |
| Button | Diameter | ≤ 6 mm |

See [docs/cad.md](docs/cad.md) for customization, STL generation, and rendering instructions.

![](cad/preview-assembly-side.png)

## Repository structure

```
alerte-rouge/
├── firmware/
│   ├── main.py          # Async orchestration (main loop, init)
│   ├── config.py        # JSON configuration (wifi, device)
│   ├── wifi.py          # Async WiFi connection (with auto-reconnect)
│   ├── alerts.py        # Alert engine: LIFO stack, timeout, ack
│   ├── leds.py          # NeoPixel driver + 16 light patterns
│   ├── button.py        # GPIO debounced press/release detection
│   ├── http_server.py   # microdot HTTP server + REST API + config page
│   ├── microdot.py      # Micro HTTP framework for MicroPython
│   ├── boot.py          # Optional WebREPL at startup
│   └── webrepl_cfg.example.py  # WebREPL password template (copy to webrepl_cfg.py)
├── cad/
│   └── gyrophare.scad   # Parametric 3D enclosure (OpenSCAD)
├── docs/
│   ├── wiring.md        # Detailed wiring diagram
│   └── cad.md           # CAD customization & STL generation
├── scripts/
│   └── configure_wifi.py# Interactive WiFi setup from your PC
├── Makefile             # flash, deploy, repl, reset...
└── LICENSE              # MPL 2.0
```

## Features

- 16 light patterns (rainbow, police, beacon, comet, kitt...)
- Configurable LED count (set `num_leds` in config, works with any NeoPixel ring/strip)
- LIFO alert stack with auto-timeout and button acknowledgment
- HTTP API : POST `/api/alert`, GET `/api/patterns`, GET/POST `/api/config`
- Prometheus webhook (POST `/api/webhook/prometheus`)
- Embedded web config page
- Configurable static IP

## Available patterns

`flash_red`, `flash_green`, `flash_blue`, `rotate_red`, `rotate_orange`, `rotate_blue`, `kitt`, `police`, `pulse`, `solid`, `gyrophare`, `rainbow`, `comet`, `wave`, `theater`, `strobe`

Beware, `strobe` is quite violent for the eyes 😂.

## License

Mozilla Public License 2.0
