# server.py - Transport + application layer: TCP server, HTTP parsing, routing,
# access control and request logging. Runs on the ESP32 and on a laptop (port 8080).

import socket
import sys

import json
import access

IS_MICROPYTHON = sys.implementation.name == "micropython"

MAX_REQUEST = 2048      
CLIENT_TIMEOUT = 2       
ACCEPT_TIMEOUT = 0.05    

STATUS_TEXT = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found"}

PERIODIC = []


def run_periodic_tasks():
    for func in PERIODIC:
        try:
            func()
        except Exception as e:
            print("Periodic task error:", e)



class BadRequest(Exception):
    pass


def read_request(conn):
    """Read one HTTP request from the socket and return it as a dict."""
    data = b""
    
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(512)
        if not chunk:                      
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



def read_file(path):
    with open(path, "rb") as f:
        return f.read()


def handle_index(request, client):
    return 200, read_file("www/index.html"), "text/html"


def handle_clients(request, client):
    return 200, json.dumps(access.get_clients()), "application/json"


ROUTES = {
    ("GET", "/"): handle_index,
    ("GET", "/api/clients"): handle_clients,
}


def dispatch(request, client):
    handler = ROUTES.get((request["method"], request["path"]))

    if handler is None:
        return 404, '{"error": "not found"}', "application/json"

    return handler(request, client)


def log(decision, client, method, path, status):
    print("{} {} {} {} {} {}".format(
        decision, client["ip"], client.get("mac") or "-",
        method, path, status))


def handle_client(conn, client_addr):
    client = {
        "ip": client_addr[0],
        "port": client_addr[1],
        "mac": None
    }

    conn.settimeout(CLIENT_TIMEOUT)

    try:
        request = read_request(conn)

    except BadRequest:
        send_response(conn, 400, '{"error": "bad request"}',
                      "application/json")
        log("-", client, "-", "-", 400)
        return

    # MAC access control
    client["mac"] = access.get_mac(client["ip"])

    if not access.is_allowed(client["mac"]):

        log("DENY", client, request["method"],
            request["path"], 403)

        if request["path"].startswith("/api/"):
            body = json.dumps({
                "error": "Forbidden",
                "mac": client["mac"]
            })

            send_response(conn, 403, body, "application/json")

        else:
            mac = client["mac"] or "Unknown"

            body = """
            <html>
            <body>
                <h1>403 - Access Forbidden</h1>
                <p>Your device is not authorized.</p>
                <p>Your MAC address: {}</p>
            </body>
            </html>
            """.format(mac)

            send_response(conn, 403, body, "text/html")

        return

    # Process authorized requests
    status, body, content_type = dispatch(request, client)
    send_response(conn, status, body, content_type)
    log("ALLOW", client, request["method"],
        request["path"], status)


def run(port):
    addr = socket.getaddrinfo("0.0.0.0", port)[0][-1]
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(addr)
    server.listen(5)
    server.settimeout(ACCEPT_TIMEOUT)
    print("TCP server listening on port", port)

    while True:
        run_periodic_tasks()
        try:
            conn, client_addr = server.accept()
        except OSError:
            continue            

        try:
            handle_client(conn, client_addr)
        except Exception as e:
            print("Client error:", client_addr[0], e)
        finally:
            conn.close()

if __name__ == "__main__" and not IS_MICROPYTHON:
    run(8080)
