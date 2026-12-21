import json
import time
from machine import Pin, TouchPad

import config

# LED
led = Pin(config.LED_PIN, Pin.OUT)      # GPIO 2
led.value(0)

#  Touch
_pad = TouchPad(Pin(config.TOUCH_PIN))  # GPIO 4 + jumper wire

THRESHOLD = 0.30      # touch = reading moves >30% away from the baseline
RELEASE = 0.15        # must come back within 15% before the next touch counts
DEBOUNCE_MS = 50

touches = 0           # touches since boot
_touched = False
_last_change = 0


def _baseline():
    """Average of 20 readings at boot (do not touch the wire while booting)."""
    total = 0
    for _ in range(20):
        total += _pad.read()
        time.sleep_ms(20)
    return total // 20


_base = _baseline()
print("touch baseline:", _base)


def read_touch():
    """Runs every server loop iteration (server.PERIODIC).
    Counts ONE touch on the change not-touched -> touched.
    abs() makes it work whether the value drops (ESP32) or rises (S2/S3)."""
    global touches, _touched, _last_change
    value = _pad.read()
    deviation = abs(value - _base) / _base
    now = time.ticks_ms()
    if time.ticks_diff(now, _last_change) < DEBOUNCE_MS:
        return
    if not _touched and deviation > THRESHOLD:
        _touched = True
        touches += 1
        _last_change = now
        print("touch #", touches, "value", value)
    elif _touched and deviation < RELEASE:
        _touched = False
        _last_change = now


# API
JSON = "application/json"


def _led_text():
    return "on" if led.value() else "off"


def handle_status(request, client):
    """GET /api/status -> 200 {"led": "on"/"off", "touches": n}"""
    return 200, json.dumps({"led": _led_text(), "touches": touches}), JSON


def handle_led(request, client):
    """POST /api/led {"state": "on"/"off"} -> 200 {"led": ...} or 400"""
    try:
        data = json.loads(request["body"])
    except Exception:
        return 400, json.dumps({"error": "body is not valid JSON"}), JSON
    if not isinstance(data, dict):
        return 400, json.dumps({"error": "expected a JSON object"}), JSON
    state = data.get("state")
    if state == "on":
        led.value(1)
    elif state == "off":
        led.value(0)
    else:
        return 400, json.dumps({"error": "state must be 'on' or 'off'"}), JSON
    return 200, json.dumps({"led": _led_text()}), JSON


def register(server):
    """Called once from main.py."""
    server.ROUTES[("GET", "/api/status")] = handle_status
    server.ROUTES[("POST", "/api/led")] = handle_led
    server.PERIODIC.append(read_touch)