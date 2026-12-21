# ESP32 Controller: CN-TeamNN

CSEN B403 Introduction to Communication Networks, Winter 2026.

An ESP32 runs its own WPA2 Wi-Fi network and a TCP/HTTP server written on top of
MicroPython's `socket` module. Team phones connect to it and open a dashboard at
`http://192.168.4.1/` to switch the built-in LED on and off and to see how many times
the touch pin has been touched. Only phones on the MAC allow-list are let in.

## Team

| Member | GitHub | Main responsibility |
|--------|--------|---------------------|
| Ali Hassan |  |  |
|khaled azzam  |  |  |
|  |  |  |

## Repository structure

```
src/
  main.py        runs on boot: starts Wi-Fi, then the server
  wifi.py        access point (WPA2) - ESP32 only
  server.py      TCP server loop, HTTP parsing, routing (also runs on a laptop)
  config.py      team number, Wi-Fi password, pins, MAC allow-list
  access.py      MAC lookup, access control and client monitoring
  www/
    index.html   dashboard served to the phones
tests/
  curl_tests.sh  the TA's demo requests + latency measurement
docs/
  metrics.md     raw performance measurements
```

## Setup

1. **Flash MicroPython 1.29.0 or newer** on the ESP32 (Thonny: *Tools → Options →
   Interpreter → MicroPython (ESP32) → Install or update MicroPython*).
   Check the version in the REPL: `import os; os.uname()`.
2. **Edit `src/config.py`**: set `TEAM_NUMBER` and `WIFI_PASSWORD`, and add the
   team phones' MAC addresses to `ALLOWED_MACS`.
3. **Upload the files** in `src/` to the board's root, keeping the `www/` folder
   (Thonny: right-click → *Upload to /*), or with mpremote:
   ```
   cd src
   mpremote cp config.py main.py wifi.py server.py access.py :
   mpremote mkdir :www
   mpremote cp www/index.html :www/index.html
   ```
4. **Reset the board.** The serial console prints the access point's details.
5. **On each phone**, turn off the private/random Wi-Fi address for this network
   (iPhone: *Private Wi-Fi Address → Off*; Android: *Use device MAC*), join
   `CN-TeamNN`, and open `http://192.168.4.1/`.
6. **From the laptop**, join the same network and run `sh tests/curl_tests.sh`.

## Run the server on a laptop (no board needed)

`server.py` runs under normal Python, so the HTTP/TCP part can be tested before flashing:

Without an ESP32 WLAN interface or simulated station
data, MAC addresses cannot be resolved, so HTTP
requests will receive a 403 Forbidden response.

```
cd src
python server.py            # listens on http://localhost:8080
curl -i http://localhost:8080/
curl -i http://localhost:8080/nothing-here
```

## API

| Request | Reply |
|---------|-------|
| `GET /api/status` | `200`, `{"led": "on"\|"off", "touches": n}` |
| `POST /api/led` with `{"state": "on"\|"off"}` | `200`, `{"led": "on"\|"off"}` |
| `GET /api/clients` | `200`, list of `{"mac", "ip", "allowed"}` |

Status codes: `200` OK · `400` body is not JSON or unknown state · `403` client not
allowed · `404` any other path or method.

## Design decisions

### Wi-Fi and WPA2
_TODO_

### IP and DHCP
_TODO_

### TCP and the server loop
_TODO: how clients are accepted, timeouts, what happens when a client disconnects mid-request, how several clients are served._

### HTTP and the JSON API
_TODO_

## MAC-based access control

### How it works

The ESP32 uses MicroPython 1.29.0 and
WLAN.status("stations") to retrieve connected devices
and their MAC and IP addresses.

For each HTTP request, the server identifies the
client's MAC address using its source IP address
and checks it against ALLOWED_MACS in config.py.

Authorized devices can access the application.
Unauthorized devices or clients with unknown MAC
addresses receive HTTP 403 Forbidden.

Normal web requests receive an HTML error page
displaying the client's MAC address, while API
requests receive a JSON error response.

Denied requests are logged using the DENY label.

The GET /api/clients endpoint returns the MAC
address, IP address, and authorization status
of connected devices to authorized clients.

### Adding the TA's phone during the demo

1. Connect the TA's phone to the ESP32 Wi-Fi.
2. Open the dashboard and obtain the MAC address
   from the 403 Forbidden page.
3. Open config.py on the ESP32 using Thonny.
4. Add the MAC address to ALLOWED_MACS.
5. Save the file and perform a soft reset using Ctrl+D.
6. Reconnect if necessary and refresh the dashboard.
7. Verify that access is granted.

### Limitations

1. MAC addresses can be spoofed, so MAC filtering
   is not a strong authentication mechanism.
2. Phones using randomized MAC addresses may require
   updates to the allow-list.
3. MAC lookup depends on the ESP32 WLAN interface
   and supported MicroPython firmware.
4. The allow-list must be updated manually.
5. This mechanism controls HTTP access, not whether
   a device can connect to the Wi-Fi network.
6. Devices without a discoverable IP-to-MAC mapping
   are denied access.
## Performance

### Latency
_TODO: averages for 1 m vs far end of the room, and a comparison. Raw data in `docs/metrics.md`._

### Touch delay
_TODO: average delay vs the polling interval. Raw data in `docs/metrics.md`._
