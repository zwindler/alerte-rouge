import time

MAX_ALERTS = 100

SEVERITY_PATTERNS = {
    "critical": "flash_red",
    "warning": "rotate_orange",
    "info": "rotate_blue",
}


class AlertEngine:
    def __init__(self, maxlen=MAX_ALERTS):
        self._alerts = []
        self._maxlen = maxlen

    @property
    def count(self):
        return len(self._alerts)

    def push(self, alert):
        if isinstance(alert, str):
            alert = {"title": alert, "severity": "critical", "pattern": "flash_red"}
        alert.setdefault("severity", "critical")
        alert.setdefault("pattern", SEVERITY_PATTERNS.get(alert["severity"], "flash_red"))
        alert.setdefault("title", "Alert")
        alert["_pushed_at"] = time.time()
        self._alerts.append(alert)
        if len(self._alerts) > self._maxlen:
            self._alerts.pop(0)

    def ack(self, alert_id=None):
        if alert_id is not None:
            before = len(self._alerts)
            self._alerts = [a for a in self._alerts if a.get("id") != alert_id]
            return len(self._alerts) != before
        if self._alerts:
            self._alerts.pop()
            return True
        return False

    def current(self):
        while self._alerts:
            alert = self._alerts[-1]
            duration = alert.get("duration")
            if duration and time.time() - alert.get("_pushed_at", 0) >= duration:
                self._alerts.pop()
                continue
            return alert
        return None
