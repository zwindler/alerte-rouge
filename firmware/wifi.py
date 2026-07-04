import uasyncio as asyncio
import network

STATUS_MAP = {
    network.STAT_IDLE: "idle",
    network.STAT_CONNECTING: "connecting",
    network.STAT_WRONG_PASSWORD: "wrong_password",
    network.STAT_NO_AP_FOUND: "no_ap",
    network.STAT_CONNECT_FAIL: "fail",
    network.STAT_GOT_IP: "connected",
}


async def connect(cfg, on_status=None):
    ssid = cfg["wifi"]["ssid"]
    pwd = cfg["wifi"]["password"]
    if not ssid:
        raise ValueError("SSID not configured")

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    ip_cfg = cfg["device"]
    if ip_cfg.get("fixed_ip"):
        dns = ip_cfg.get("fixed_dns") or "8.8.8.8"
        wlan.ifconfig((ip_cfg["fixed_ip"], ip_cfg["fixed_mask"], ip_cfg["fixed_gw"], dns))

    wlan.connect(ssid, pwd)

    while not wlan.isconnected():
        status = wlan.status()
        msg = STATUS_MAP.get(status, f"unknown_{status}")
        if on_status:
            on_status(msg)
        if status in (network.STAT_WRONG_PASSWORD, network.STAT_NO_AP_FOUND, network.STAT_CONNECT_FAIL):
            break
        await asyncio.sleep_ms(500)

    if wlan.isconnected():
        if on_status:
            on_status("got_ip")
        return wlan.ifconfig()[0]

    raise ConnectionError(f"WiFi failed: {STATUS_MAP.get(wlan.status(), wlan.status())}")
