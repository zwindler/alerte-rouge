import uasyncio as asyncio
from machine import Pin

DEBOUNCE_MS = 30


async def monitor(on_release, pin=None):
    if pin is None:
        pin = Pin(16, Pin.IN)
    elif isinstance(pin, int):
        pin = Pin(pin, Pin.IN)
    state = 0

    while True:
        val = pin.value()

        if state == 0 and val:
            state = 1
        elif state == 1 and val:
            state = 2
        elif state == 1 and not val:
            state = 0
        elif state == 2 and not val:
            state = 3
        elif state == 3 and not val:
            state = 0
            await on_release()
        elif state == 3 and val:
            state = 2

        await asyncio.sleep_ms(DEBOUNCE_MS)
