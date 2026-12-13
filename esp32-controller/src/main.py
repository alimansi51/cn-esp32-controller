# main.py - runs automatically when the ESP32 boots
#
# Week 1 goal: start a WPA2 access point and serve a hello page at
# http://192.168.4.1/ using a TCP server built on the socket module.
#
# Later weeks will add: /api/status, /api/led, /api/clients,
# the touch counter, and MAC-based access control.

import network
import socket
import time

import config


# ---------------------------------------------------------------------------
# Network and link layer: Wi-Fi access point (WPA2) + DHCP
# ---------------------------------------------------------------------------
def start_access_point():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(
        essid=config.SSID,
        password=config.WIFI_PASSWORD,
        authmode=network.AUTH_WPA2_PSK,
    )
    # Wait until the interface is up
    while not ap.active():
        time.sleep(0.1)
    # The ESP32 runs its own DHCP server; its own IP is 192.168.4.1
    print("Access point up:", config.SSID, ap.ifconfig())
    return ap


# ---------------------------------------------------------------------------
# Application layer helpers
# ---------------------------------------------------------------------------
STATUS_TEXT = {
    200: "OK",
    400: "Bad Request",
    403: "Forbidden",
    404: "Not Found",
}


def send_response(conn, status, body, content_type="text/html"):
    if isinstance(body, str):
        body = body.encode()
    header = (
        "HTTP/1.1 {} {}\r\n"
        "Content-Type: {}\r\n"
        "Content-Length: {}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(status, STATUS_TEXT.get(status, ""), content_type, len(body))
    conn.sendall(header.encode())
    conn.sendall(body)


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def parse_request_line(raw):
    """Return (method, path) from the first line of an HTTP request."""
    first_line = raw.split(b"\r\n", 1)[0].decode()
    parts = first_line.split(" ")
    if len(parts) < 2:
        return None, None
    return parts[0], parts[1]


# ---------------------------------------------------------------------------
# Transport layer: TCP server on port 80
# ---------------------------------------------------------------------------
def handle_client(conn, addr):
    conn.settimeout(3)  # a client that stops sending must not block us
    raw = conn.recv(1024)
    if not raw:
        return
    method, path = parse_request_line(raw)
    status = 404

    if method == "GET" and path == "/":
        send_response(conn, 200, read_file("www/index.html"))
        status = 200
    else:
        send_response(conn, 404, "Not Found", "text/plain")

    # Monitoring line (ALLOW/DENY and MAC will be added in Week 3)
    print("{} {} {} {}".format(addr[0], method, path, status))


def run_server():
    addr = socket.getaddrinfo("0.0.0.0", config.HTTP_PORT)[0][-1]
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(addr)
    server.listen(5)
    print("TCP server listening on port", config.HTTP_PORT)

    while True:
        conn, client_addr = server.accept()
        try:
            handle_client(conn, client_addr)
        except Exception as e:
            # A client that disconnects mid-request must not stop the server
            print("Client error:", client_addr[0], e)
        finally:
            conn.close()


start_access_point()
run_server()
