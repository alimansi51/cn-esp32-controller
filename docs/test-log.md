# Board test log, Dec 18 2026

**Setup:** ESP32 running `CN-Team01` (MicroPython 1.29.0).
Laptop = 192.168.4.2, phone 1 = 192.168.4.3, phone 2 = 192.168.4.4.

**Tests:** page and 404 from the laptop (curl), a client disconnecting
mid-request, then two phones and the laptop reloading at the same time.

```
MPY: soft reboot
Access point up: CN-Team01 ('192.168.4.1', '255.255.255.0', '192.168.4.1', '0.0.0.0')
TCP server listening on port 80
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.2 - GET /nothing-here 404
ALLOW 192.168.4.2 - GET / 200
Client error: 192.168.4.2 client disconnected before finishing the request
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.3 - GET /favicon.ico 404
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.4 - GET /favicon.ico 404
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
Client error: 192.168.4.4 [Errno 116] ETIMEDOUT
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.2 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
ALLOW 192.168.4.4 - GET / 200
ALLOW 192.168.4.3 - GET / 200
Client error: 192.168.4.4 [Errno 116] ETIMEDOUT
ALLOW 192.168.4.3 - GET / 200
```

## Results

| Check | Result |
|---|---|
| DHCP | All three clients got addresses (.2, .3, .4) from the ESP32's DHCP server |
| Two phones + laptop at the same time | Requests from all three were served interleaved, all `200` |
| Unknown path | `/nothing-here` → `404` |
| Client disconnects mid-request | Logged `client disconnected before finishing the request`; next request served normally |
| `ETIMEDOUT` lines | Phone browsers open an extra "preconnect" TCP connection and never send a request on it. The server drops it after `CLIENT_TIMEOUT` and keeps serving. |
| `favicon.ico 404` | Browsers ask for a tab icon automatically; no icon exists, so `404` is correct |

The log line format is `ALLOW/DENY  IP  MAC  METHOD PATH  STATUS`. The MAC shows `-`
until access control is added.
