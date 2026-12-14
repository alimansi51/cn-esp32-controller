# server.py - Transport + application layer: TCP server and HTTP handling
#
# Runs on the ESP32 (MicroPython) AND on a laptop (normal Python), so the
# server can be developed and tested with curl before the board is connected.
#
#   Laptop:  cd src  ->  python server.py      (listens on port 8080)
#   ESP32:   main.py imports this and calls run(80)
#
# Handler interface (for teammates adding routes):
#   def my_handler(request, client):
#       return status, body, content_type
#   request = {"method", "path", "headers" (dict, lowercase keys), "body" (str)}
#   client  = {"ip", "port"}          (Person C adds "mac" and "allowed")
# Register it in ROUTES below with ("METHOD", "/path").

import socket
import sys

IS_MICROPYTHON = sys.implementation.name == "micropython"

MAX_REQUEST = 2048       # bytes; refuse anything bigger
CLIENT_TIMEOUT = 3       # seconds; a client that stops sending is dropped

STATUS_TEXT = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found"}


# ---------------------------------------------------------------------------
# HTTP parsing
# ---------------------------------------------------------------------------
class BadRequest(Exception):
    pass


def read_request(conn):
    """Read one HTTP request from the socket and return it as a dict."""
    data = b""
    # 1. Read until the end of the headers (blank line)
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(512)
        if not chunk:                       # client closed the connection
            raise OSError("client disconnected before finishing the request")
        data += chunk
        if len(data) > MAX_REQUEST:
            raise BadRequest("request too large")

    head, body = data.split(b"\r\n\r\n", 1)
    lines = head.decode().split("\r\n")

    parts = lines[0].split(" ")
    if len(parts) < 3:
        raise BadRequest("bad request line")
    method, path = parts[0], parts[1]

    headers = {}
    for line in lines[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()

    # 2. Read the rest of the body if Content-Length says there is more
    length = int(headers.get("content-length", "0") or 0)
    if length > MAX_REQUEST:
        raise BadRequest("body too large")
    while len(body) < length:
        chunk = conn.recv(512)
        if not chunk:
            raise OSError("client disconnected while sending the body")
        body += chunk

    return {
        "method": method,
        "path": path.split("?", 1)[0],
        "headers": headers,
        "body": body[:length].decode(),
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
    conn.sendall(header.encode() + body)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def handle_index(request, client):
    return 200, read_file("www/index.html"), "text/html"


ROUTES = {
    ("GET", "/"): handle_index,
    # Person B: ("GET", "/api/status"), ("POST", "/api/led")
    # Person C: ("GET", "/api/clients")
}


def dispatch(request, client):
    handler = ROUTES.get((request["method"], request["path"]))
    if handler is None:
        return 404, '{"error": "not found"}', "application/json"
    return handler(request, client)


# ---------------------------------------------------------------------------
# TCP server loop
# ---------------------------------------------------------------------------
def handle_client(conn, client_addr):
    client = {"ip": client_addr[0], "port": client_addr[1]}
    conn.settimeout(CLIENT_TIMEOUT)
    try:
        request = read_request(conn)
    except BadRequest:
        send_response(conn, 400, '{"error": "bad request"}', "application/json")
        print("{} - - 400".format(client["ip"]))
        return

    status, body, content_type = dispatch(request, client)
    send_response(conn, status, body, content_type)
    # Monitoring line (Person C adds ALLOW/DENY and the MAC)
    print("{} {} {} {}".format(client["ip"], request["method"], request["path"], status))


def run(port):
    addr = socket.getaddrinfo("0.0.0.0", port)[0][-1]
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(addr)
    server.listen(5)
    print("TCP server listening on port", port)

    while True:
        conn, client_addr = server.accept()
        try:
            handle_client(conn, client_addr)
        except Exception as e:
            # Timeouts, resets and half-sent requests land here.
            # The server just drops that client and keeps going.
            print("Client error:", client_addr[0], e)
        finally:
            conn.close()


if __name__ == "__main__" and not IS_MICROPYTHON:
    run(8080)
