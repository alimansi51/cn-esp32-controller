import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import access
import config
import server


class FakeWLAN:
    IF_AP = 1

    def __init__(self, mode):
        pass

    def status(self, name):
        return [
            (bytes.fromhex("AABBCCDDEE01"), "192.168.4.2"),
            (bytes.fromhex("AABBCCDDEE02"), "192.168.4.3")
        ]


sys.modules["network"] = types.SimpleNamespace(WLAN=FakeWLAN)

config.ALLOWED_MACS = ["AA:BB:CC:DD:EE:01"]

assert access.get_mac("192.168.4.2") == "AA:BB:CC:DD:EE:01"
print("PASS: MAC lookup")

assert access.is_allowed("AA:BB:CC:DD:EE:01")
print("PASS: Authorized MAC")

assert not access.is_allowed("AA:BB:CC:DD:EE:02")
print("PASS: Unauthorized MAC")

assert access.get_mac("192.168.4.99") is None
print("PASS: Unknown MAC")

status, body, content_type = server.handle_clients({}, {})

assert status == 200
assert content_type == "application/json"

print("PASS: Client monitoring")
print(body)