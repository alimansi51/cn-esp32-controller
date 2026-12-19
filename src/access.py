import config


def format_mac(mac):
    return ":".join("%02X" % byte for byte in mac)


def is_allowed(mac):
    if mac is None:
        return False

    return mac.upper() in [
        address.upper()
        for address in config.ALLOWED_MACS
    ]


def get_clients():
    clients = []

    try:
        import network

        ap = network.WLAN(network.WLAN.IF_AP)
        stations = ap.status("stations")

        for station in stations:
            mac = format_mac(station[0])
            ip = station[1] if len(station) > 1 else None

            clients.append({
                "mac": mac,
                "ip": ip,
                "allowed": is_allowed(mac)
            })

    except (ImportError, OSError, ValueError):
        return []

    return clients


def get_mac(client_ip):
    for client in get_clients():
        if client["ip"] == client_ip:
            return client["mac"]

    return None