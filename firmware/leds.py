import uasyncio as asyncio
import neopixel
from machine import Pin

STATUS_COLORS = {
    "booting":      (255, 80, 0),
    "wifi":         (100, 0, 0),
    "mqtt":         (100, 40, 0),
    "ready":        (0, 100, 0),
    "alert":        (100, 0, 0),
}

SEVERITY_COLORS = {
    "critical":     (255, 0, 0),
    "warning":      (255, 80, 0),
    "info":         (0, 0, 255),
}

PATTERN_COLORS = {
    "flash_red":     (255, 0, 0),
    "flash_green":   (0, 255, 0),
    "flash_blue":    (0, 0, 255),
    "rotate_blue":   (0, 0, 255),
    "rotate_orange": (255, 80, 0),
    "rotate_red":    (255, 0, 0),
    "kitt":          (200, 0, 0),
    "gyrophare":     (255, 0, 0),
    "rainbow":       (255, 255, 255),
    "comet":         (255, 255, 200),
    "wave":          (0, 100, 255),
    "theater":       (255, 255, 255),
    "strobe":        (255, 255, 255),
}

ALL_PATTERNS = [
    "flash_red", "flash_green", "flash_blue",
    "rotate_red", "rotate_orange", "rotate_blue",
    "kitt", "police", "pulse", "solid",
    "gyrophare", "rainbow", "comet", "wave", "theater", "strobe",
]


class LEDController:
    def __init__(self, pin, num_leds=24, brightness=0.5, has_status_led=False, status_brightness=0.15):
        self.np = neopixel.NeoPixel(Pin(pin), num_leds)
        self._num_leds = num_leds
        self._brightness = brightness
        self._status_brightness = status_brightness
        self._has_status_led = has_status_led
        self._alert = None
        self._status = "booting"
        self._rainbow_offset = 0
        self._wave_offset = 0

        if has_status_led:
            self._ring_start = 1
        else:
            self._ring_start = 0
        self._ring_end = num_leds - 1
        self._ring_size = self._ring_end - self._ring_start + 1

    def _dim(self, color, factor=1.0):
        b = self._brightness * factor
        return tuple(int(c * b) for c in color)

    def _dim_status(self, color):
        return tuple(int(c * self._status_brightness) for c in color)

    def set_alert(self, alert):
        self._alert = alert

    def set_status(self, name):
        self._status = name

    def _clear(self):
        for i in range(self._ring_start, self._num_leds):
            self.np[i] = (0, 0, 0)

    def _fill_ring(self, color):
        for i in range(self._ring_start, self._ring_end + 1):
            self.np[i] = color

    async def run(self):
        if self._alert:
            await self._show_alert(self._alert)
        else:
            self.show_idle()
            await asyncio.sleep_ms(500)

    def show_idle(self):
        self._clear()
        color = self._dim_status(STATUS_COLORS.get(self._status, (0, 0, 100)))
        if self._has_status_led:
            self.np[0] = color
        elif self._ring_size > 0:
            self.np[self._ring_start] = color
        self.np.write()

    async def _show_alert(self, alert):
        sev = alert.get("severity", "critical")
        pattern = alert.get("pattern", "flash_red")
        color = PATTERN_COLORS.get(pattern, (255, 0, 0))

        if self._has_status_led:
            self.np[0] = self._dim_status(STATUS_COLORS["alert"])

        if "flash" in pattern:
            await self._pattern_flash(color)
        elif "rotate" in pattern:
            await self._pattern_rotate(color)
        elif pattern == "kitt":
            await self._pattern_kitt()
        elif pattern == "police":
            await self._pattern_police()
        elif pattern == "pulse":
            await self._pattern_pulse(color)
        elif pattern == "gyrophare":
            await self._pattern_gyrophare()
        elif pattern == "rainbow":
            await self._pattern_rainbow(alert)
        elif pattern == "comet":
            await self._pattern_comet()
        elif pattern == "wave":
            await self._pattern_wave()
        elif pattern == "theater":
            await self._pattern_theater()
        elif pattern == "strobe":
            await self._pattern_strobe(alert)
        else:
            await self._pattern_solid(color)

    async def _pattern_flash(self, color):
        c = self._dim(color)
        self._fill_ring(c)
        self.np.write()
        await asyncio.sleep_ms(200)
        self._clear()
        self.np.write()
        await asyncio.sleep_ms(200)

    async def _pattern_rotate(self, color):
        c = self._dim(color)
        s = self._ring_start
        r = self._ring_size
        half = r // 2
        for i in range(r):
            self._clear()
            self.np[s + i] = c
            self.np[s + (i + half) % r] = c
            self.np.write()
            await asyncio.sleep_ms(60)

    async def _pattern_kitt(self):
        c = self._dim(PATTERN_COLORS["kitt"])
        s = self._ring_start
        r = self._ring_size
        arc = max(6, r * 5 // 8)
        start = s
        end = start + arc - 1
        for led in range(start, end + 1):
            self._clear()
            self.np[led] = c
            self.np.write()
            await asyncio.sleep_ms(60)
        for led in range(end - 1, start - 1, -1):
            self._clear()
            self.np[led] = c
            self.np.write()
            await asyncio.sleep_ms(60)

    async def _pattern_police(self):
        mid = (self._ring_start + self._ring_end) // 2
        c1 = self._dim((255, 0, 0))
        c2 = self._dim((0, 0, 255))
        for i in range(self._ring_start, mid + 1):
            self.np[i] = c1
        for i in range(mid + 1, self._ring_end + 1):
            self.np[i] = (0, 0, 0)
        self.np.write()
        await asyncio.sleep_ms(150)
        for i in range(self._ring_start, mid + 1):
            self.np[i] = (0, 0, 0)
        for i in range(mid + 1, self._ring_end + 1):
            self.np[i] = c2
        self.np.write()
        await asyncio.sleep_ms(150)

    async def _pattern_pulse(self, color):
        for step in range(5):
            c = self._dim(color, step / 4)
            self._fill_ring(c)
            self.np.write()
            await asyncio.sleep_ms(80)
        for step in range(5, -1, -1):
            c = self._dim(color, step / 4)
            self._fill_ring(c)
            self.np.write()
            await asyncio.sleep_ms(80)

    @staticmethod
    def _hsv_to_rgb(h, s, v):
        h = h % 360
        region = h // 60
        f = h / 60 - region
        p = v * (1 - s)
        q = v * (1 - f * s)
        t = v * (1 - (1 - f) * s)
        table = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
        r, g, b = table[int(region)]
        return int(r * 255), int(g * 255), int(b * 255)

    async def _pattern_gyrophare(self):
        c1 = self._dim((255, 0, 0))
        c2 = self._dim((0, 0, 255))
        s = self._ring_start
        r = self._ring_size
        half = r // 2
        span = max(2, r // 8)
        for step in range(r):
            self._clear()
            for i in range(span):
                self.np[s + (step + i) % r] = c1
                self.np[s + (step + half + i) % r] = c2
            self.np.write()
            await asyncio.sleep_ms(80)

    async def _pattern_rainbow(self, alert):
        s = self._ring_start
        r = self._ring_size
        self._clear()
        for i in range(r):
            hue = (i * 360 // r + self._rainbow_offset) % 360
            rgb = self._hsv_to_rgb(hue, 1.0, 0.5)
            self.np[s + i] = self._dim(rgb)
        self.np.write()
        self._rainbow_offset = (self._rainbow_offset + 2) % 360
        await asyncio.sleep_ms(10)

    async def _pattern_comet(self):
        color = PATTERN_COLORS["comet"]
        s = self._ring_start
        r = self._ring_size
        tail = max(2, r // 2)
        for step in range(r * 2):
            self._clear()
            for t in range(tail):
                pos = s + (step - t) % r
                c = self._dim(color, 1.0 - (t / tail))
                self.np[pos] = c
            self.np.write()
            await asyncio.sleep_ms(60)

    async def _pattern_wave(self):
        c = PATTERN_COLORS["wave"]
        s = self._ring_start
        r = self._ring_size
        self._clear()
        for i in range(r):
            angle = ((i / r * 360) + self._wave_offset) % 360
            b = 0.2 + 0.8 * max(0, ((angle + 270) % 360) / 180 - 1)
            self.np[s + i] = self._dim(c, b)
        self.np.write()
        self._wave_offset = (self._wave_offset + 10) % 360
        await asyncio.sleep_ms(50)

    async def _pattern_theater(self):
        c = self._dim(PATTERN_COLORS["theater"])
        s = self._ring_start
        r = self._ring_size
        for step in range(r * 2):
            self._clear()
            for i in range(r):
                if (i + step) % 4 < 2:
                    self.np[s + i] = c
            self.np.write()
            await asyncio.sleep_ms(80)

    async def _pattern_strobe(self, alert):
        c = self._dim(PATTERN_COLORS["strobe"])
        self._fill_ring(c)
        self.np.write()
        await asyncio.sleep_ms(30)
        self._clear()
        self.np.write()
        await asyncio.sleep_ms(30)

    async def _pattern_solid(self, color):
        self._fill_ring(self._dim(color))
        self.np.write()
        await asyncio.sleep_ms(200)
