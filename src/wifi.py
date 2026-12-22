# wifi.py - Network and link layer (ESP32 only)
#
# Starts the WPA2 access point. The ESP32's built-in DHCP server then
# gives each phone an address in 192.168.4.x; the board itself is 192.168.4.1.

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
