# ESP32 Controller: CN-Team15

CSEN B403 Introduction to Communication Networks, Winter 2026.

An ESP32 runs its own WPA2 Wi-Fi network and a TCP/HTTP server written on top of
MicroPython's `socket` module. Team phones connect to it and open a dashboard at
`http://192.168.4.1/` to switch the built-in LED on and off and to see how many times
the touch pin has been touched. Only phones on the MAC allow-list are let in.

## Team

| Member | GitHub | Main responsibility |
|--------|--------|---------------------|
| Ali Hassan | alimansi51 | Network & transport layer: WPA2 access point and DHCP (`wifi.py`); TCP server loop, HTTP parsing, routing, 400/404, disconnect and timeout handling, request logging (`server.py`); latency measurement |
| Abdelrahman Nasr Kandeel | 3ankab06 | Application layer & hardware: LED on GPIO 2, touch counter on GPIO 4, `GET /api/status`, `POST /api/led` with 400 validation (`api.py`); dashboard HTML/CSS/JS (`www/index.html`); touch-delay measurement |
| Khaled Azzam | khaledemadazzam-lab | Access control & monitoring: MAC lookup from the client IP, allow-list check, 403 page and JSON 403, DENY logging, `GET /api/clients` (`access.py`, `server.py`); access-control section and limitations |

## Repository structure

```
src/
  main.py        runs on boot: starts Wi-Fi, then the server
  wifi.py        access point (WPA2) - ESP32 only
  server.py      TCP server loop, HTTP parsing, routing (also runs on a laptop)
  config.py      team number, Wi-Fi password, pins, MAC allow-list
  access.py      MAC lookup, access control and client monitoring
  api.py         LED, touch counter, /api/status and /api/led
  www/
    index.html   dashboard served to the phones
tests/
  curl_tests.sh  the TA's demo requests + latency measurement
  test_access.py access-control test with simulated stations (laptop)
docs/
  metrics.md     raw performance measurements
  test-log.md    board test log: 2 phones + laptop, disconnects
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
   mpremote cp config.py main.py wifi.py server.py access.py api.py :
   mpremote mkdir :www
   mpremote cp www/index.html :www/index.html
   ```
4. **Reset the board.** The serial console prints the access point's details.
5. **On each phone**, turn off the random Wi-Fi address for this network
   (iPhone: *Private Wi-Fi Address → Off* or *Fixed*; Android: *Use device MAC*), join
   `CN-Team15`, and open `http://192.168.4.1/`.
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
`src/wifi.py` puts the ESP32's radio in **access-point mode** (`network.AP_IF`), so the
board creates its own network `CN-Team15` and needs no university Wi-Fi or internet.
The network is protected with **WPA2-PSK** (`network.AUTH_WPA2_PSK`): every device must
know the shared password from `config.py`, and the traffic over the air is encrypted.
WPA2 requires a password of 8 to 63 characters. After activating the interface, the
code waits until `ap.active()` reports that the radio is up before the server starts,
so the link layer is ready before the transport layer begins accepting connections.

### IP and DHCP
The access point gives itself the fixed address **192.168.4.1** (netmask
255.255.255.0) and runs MicroPython's built-in **DHCP server**. When a phone joins, it
automatically receives an address in 192.168.4.x and learns 192.168.4.1 as its gateway.
We use DHCP instead of static addresses so that any phone, including the TA's, can join
without manual configuration. In our board test the laptop and two phones received
192.168.4.2, .3 and .4 (`docs/test-log.md`). The dashboard is always at the fixed
address `http://192.168.4.1/`. The network has no DNS and no route to the internet,
which is why phones warn "no internet"; mobile data must be off so the phone sends
requests over Wi-Fi.

### TCP and the server loop
`src/server.py` is built directly on MicroPython's `socket` module:
`socket(AF_INET, SOCK_STREAM)` (IPv4 + TCP), `bind` to `0.0.0.0:80`, `listen(5)` (up to
five pending connections wait in the backlog), then an endless loop around `accept()`.

- **One request per connection.** Each accepted connection is read, answered and
  closed (`Connection: close`). This keeps the server simple and stateless.
- **Several clients.** Requests are handled one after another. Each takes only a few
  milliseconds, so two phones polling every 400 ms and a laptop running curl are all
  served without noticeable delay; connections that arrive meanwhile wait in the
  listen backlog. We chose this over threads because a single loop has no shared-state
  races and MicroPython's thread support on the ESP32 is limited. Tested with two
  phones and a laptop at the same time: all requests interleaved and answered `200`.
- **Clients that disconnect or stall.** Every client socket gets a 2-second timeout
  (`CLIENT_TIMEOUT`). A client that closes the connection early (`recv()` returns no
  data) or stops sending (timeout) raises an exception that is caught around each
  client; the socket is closed in a `finally` block and the loop returns to `accept()`,
  so one bad client never stops the server. On the board we saw this with the TA's
  `nc` test ("client disconnected before finishing the request") and with phone
  browsers that open an extra "preconnect" TCP connection and never send on it
  (`ETIMEDOUT`): both were dropped and the server kept serving.
- **Room for background work.** The listening socket has a 50 ms timeout
  (`ACCEPT_TIMEOUT`), so `accept()` gives up regularly when nobody connects. Each loop
  iteration first runs the functions in `PERIODIC`, which is how the touch pin is read
  continuously even when no phone is sending requests.

### HTTP and the JSON API
The server parses HTTP itself. It reads until the blank line that ends the headers
(TCP is a byte stream, so a request can arrive in several pieces), splits the request
line into method and path, stores the headers in a dictionary with lowercase keys, and
then reads exactly `Content-Length` bytes of body. Requests larger than 2 KB or with a
malformed request line get **400**.

Requests are routed through a table `ROUTES` that maps `(method, path)` to a handler
function; each handler returns `(status, body, content_type)`. Any method/path pair not
in the table gets **404** with a JSON error body. Before routing, the access check
answers **403** for devices that are not on the allow-list (see below).

- `GET /api/status` returns `{"led": "on"|"off", "touches": n}`.
- `POST /api/led` parses the body as JSON. If it is not valid JSON, not a JSON object,
  or `state` is not `"on"`/`"off"`, the reply is **400** with an error message;
  otherwise the LED on GPIO 2 is switched and the new state is returned with **200**.
- `GET /api/clients` returns the connected devices with `mac`, `ip` and `allowed`.

All API replies use `Content-Type: application/json`. The dashboard (`src/www/index.html`,
HTML/CSS/JS served by the ESP32) **polls** `/api/status` every 400 ms and
`/api/clients` every 2 s with `fetch(..., {cache: "no-store"})`. Polling keeps every
phone in sync, including changes made from another phone or with curl, and fits our
one-request-per-connection server; 400 ms is well inside the required 2 seconds for
a touch to appear. The touch pin (GPIO 4) is read on every loop iteration: a touch is
counted once when the reading moves more than 30% away from the baseline measured at
boot, and the next touch only counts after the reading has come back within 15%.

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
Round-trip time of `GET /api/status` measured on the phone with the dashboard's timer
(`performance.now()` before and after `fetch()`), 10 runs at each position. Raw values
in `docs/metrics.md`.

| Position | Runs | Average | Min / max |
|---|---|---|---|
| Phone 1 m from the ESP32 | 10 | **48.4 ms** | 38 / 54 ms |
| Phone at far end of the room | 10 | **49.6 ms** | 43 / 57 ms |

The round-trip time is almost the same at both positions: only about 1 ms higher at
the far end of the room, which is within the normal variation between runs. Most of the
time is spent on the ESP32 itself (accepting the TCP connection, parsing the request,
building the JSON reply) and on the TCP handshake, not on the radio distance, which is
small inside one room. Both averages are far below the dashboard's 400 ms polling
interval, so the dashboard stays responsive anywhere in the room.

### Touch delay
We filmed the board and the phone together at 30 fps (1 frame = 33 ms) and touched the
GPIO 4 pin 10 times. Raw values in `docs/metrics.md`.

In all our videos the counter went up only after the fingertip left the pin, never
while the finger was still resting on it. The capacitance change that crosses the 30%
threshold happens when the skin makes or breaks contact with the bare metal, so we
measured from the frame where the fingertip leaves the pin to the first frame where the
new count appears on the phone. Reading accuracy is about ±1–2 frames (±33–67 ms).

| Touches | Average | Min / max |
|---|---|---|
| 10 | **213 ms** | 33 / 400 ms |

**Comparison with the polling interval.** The dashboard polls `/api/status` every
400 ms, and one request takes about 50 ms (see Latency). The board detects the touch
within one loop iteration (at most ~50 ms when idle), so the phone shows it at the next
poll: the expected delay is between about 0 and 450 ms, about 250 ms on average. Our
measured values (33–400 ms, average 213 ms) fall in this range and spread over it
as expected, because each touch happens at a random point in the polling cycle. The two
33 ms values are below one request's round-trip time and show the ±1–2 frame reading
error. Every touch appeared well within the required 2 seconds. A shorter polling
interval would lower the delay at the cost of more requests to the ESP32.
