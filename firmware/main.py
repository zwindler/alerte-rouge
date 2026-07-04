import uasyncio as asyncio
import sys

import boot
import config
import wifi
import leds
import alerts
import button
import http_server


def log(msg):
    print(f"[alerte-rouge] {msg}")


async def main():
    log("Starting...")

    cfg = config.load()
    device_cfg = cfg["device"]
    led_ctrl = leds.LEDController(
        pin=device_cfg.get("led_pin", 4),
        num_leds=device_cfg.get("num_leds", 16),
        brightness=device_cfg.get("led_brightness", 0.5),
        has_status_led=device_cfg.get("has_status_led", False),
        status_brightness=device_cfg.get("status_brightness", 0.15),
    )
    alert_engine = alerts.AlertEngine()

    # Booting indicator before the (possibly slow) WiFi connect
    led_ctrl.show_idle()

    try:
        ip = await wifi.connect(cfg)
        log(f"WiFi connected: {ip}")
        boot.setup_webrepl()
    except Exception as e:
        log(f"WiFi failed: {e}")

    http_task = asyncio.create_task(
        http_server.start(alert_engine, config_module=config, on_status=lambda s: log("HTTP ready"))
    )

    async def on_button_release():
        if alert_engine.current():
            alert_engine.ack()
            log(f"Alert acknowledged. Remaining: {alert_engine.count}")

    button_pin = cfg["device"].get("button_pin", 16)
    button_task = asyncio.create_task(button.monitor(on_button_release, pin=button_pin))

    led_ctrl.set_status("ready")
    log("Ready")

    led_task = asyncio.create_task(_led_loop(led_ctrl, alert_engine))
    wifi_task = asyncio.create_task(_wifi_watch(cfg))

    await asyncio.gather(http_task, button_task, led_task, wifi_task)


async def _wifi_watch(cfg):
    import network
    wlan = network.WLAN(network.STA_IF)
    while True:
        await asyncio.sleep(10)
        if not wlan.isconnected():
            log("WiFi lost, reconnecting...")
            try:
                ip = await wifi.connect(cfg)
                log(f"WiFi reconnected: {ip}")
            except Exception as e:
                log(f"Reconnection failed: {e}")


async def _led_loop(led_ctrl, engine):
    while True:
        alert = engine.current()
        led_ctrl.set_alert(alert)
        if alert:
            led_ctrl.set_status("alert")
        else:
            led_ctrl.set_status("ready")
        await led_ctrl.run()


def _signal_error():
    try:
        from machine import Pin
        import neopixel
        pin = config.load()["device"].get("led_pin", 4)
        np = neopixel.NeoPixel(Pin(pin), 1)
        np[0] = (255, 0, 0)
        np.write()
    except Exception:
        pass

try:
    asyncio.run(main())
except KeyboardInterrupt:
    log("Stopped")
except Exception as e:
    log(f"Fatal error: {e}")
    _signal_error()
    raise
