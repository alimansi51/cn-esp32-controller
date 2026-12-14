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
|  |  |  |
|  |  |  |

## Repository structure

```
src/
  main.py        runs on boot: starts Wi-Fi, then the server
  wifi.py        access point (WPA2) - ESP32 only
  server.py      TCP server loop, HTTP parsing, routing (also runs on a laptop)
  config.py      team number, Wi-Fi password, pins, MAC allow-list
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
   mpremote cp config.py main.py wifi.py server.py :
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
_TODO_

### Limitations
1. _TODO_
2. _TODO_
3. _TODO_

## Performance

### Latency
_TODO: averages for 1 m vs far end of the room, and a comparison. Raw data in `docs/metrics.md`._

### Touch delay
_TODO: average delay vs the polling interval. Raw data in `docs/metrics.md`._
