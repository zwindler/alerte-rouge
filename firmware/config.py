import json
import os

CONFIG_FILE = "/config.json"

DEFAULT = {
    "wifi": {"ssid": "", "password": ""},
    "device": {
        "name": "alerte-rouge",
        "led_pin": 4,
        "button_pin": 16,
        "num_leds": 16,
        "led_brightness": 0.5,
        "status_brightness": 0.15,
        "has_status_led": False,
        "config_key": "",
        "fixed_ip": None,
        "fixed_mask": None,
        "fixed_gw": None,
        "fixed_dns": None,
    },
}


def load():
    try:
        with open(CONFIG_FILE) as f:
            cfg = json.load(f)
        for k, v in DEFAULT.items():
            if k not in cfg:
                cfg[k] = dict(v) if isinstance(v, dict) else v
            elif isinstance(v, dict):
                for k2, v2 in v.items():
                    if k2 not in cfg[k]:
                        cfg[k][k2] = v2
        return cfg
    except OSError:
        return dict(DEFAULT)


def save(cfg):
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f)
    try:
        os.remove(CONFIG_FILE)
    except OSError:
        pass
    os.rename(tmp, CONFIG_FILE)
