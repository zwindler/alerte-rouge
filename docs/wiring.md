# Wiring (ESP32 + NeoPixel)

## Connections

```
ESP32 ──────────── 16-LED Ring
─────             ────────────────
5V/VIN ──────── Red (5V)
GPIO4  ──[220Ω]── Green (DI)
GND   ──────── White (GND)

470µF ── (+)->5V , (-)->GND  (as close to the ring as possible)


ESP32 ──────────── Button
─────
3.3V  ──┬── button ── GPIO16
         │
         └──[10kΩ]── GND
```

## Details

**16-LED Ring** - 3-wire connector:
- **Red -> 5V** (ESP VIN pin)
- **Green -> GPIO4** via 220Ω resistor
- **White -> GND**

**470µF capacitor - WATCH POLARITY**
- **Long leg (+) -> 5V**, **short leg (-) -> GND**
- Reversing may destroy the cap
- Place as close to the ring as possible, not to the ESP
- Absorbs current spikes (prevents random resets)

![](../images/wiring.jpg)

**Button**
- Between **3.3V** and **GPIO16**
- **10kΩ** resistor from GPIO16 to **GND** (pull-down)
- ESP reads `1` when pressed, `0` otherwise

## Power

The ESP32 is powered via USB (5V). The LEDs draw 5V from the ESP's VIN pin. This is fine for 16 LEDs at reduced brightness. For 24+ LEDs, use an external 5V supply ≥2A.

## Firmware config

```json
{"num_leds": 16, "has_status_led": false}
```

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Nothing lights up | No common ground | Check shared GND |
| LEDs flicker | Missing 470µF cap | Add the capacitor |
| 1st LED stuck on | Missing data resistor | Add 220Ω on DI |
| Button unresponsive | Missing pull-down | Add 10kΩ GPIO16->GND |
| ESP reboots in loop | 5V/GND short | Check solder joints |
