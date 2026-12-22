
import time
import network

import config


def start_access_point():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(
        essid=config.SSID,
        password=config.WIFI_PASSWORD,
        authmode=network.AUTH_WPA2_PSK,
    )
    while not ap.active():
        time.sleep(0.1)
    print("Access point up:", config.SSID, ap.ifconfig())
    return ap
