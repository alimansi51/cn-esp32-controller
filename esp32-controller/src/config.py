# config.py - all settings in one place
# Change TEAM_NUMBER and WIFI_PASSWORD before flashing.

TEAM_NUMBER = "NN"                      # e.g. "07" -> network name CN-Team07
SSID = "CN-Team" + TEAM_NUMBER
WIFI_PASSWORD = "change-me-123"         # WPA2 needs at least 8 characters

HTTP_PORT = 80

# Pins
LED_PIN = 2        # built-in LED
TOUCH_PIN = 4      # jumper wire goes here

# MAC allow-list (Week 3). Lowercase, colon-separated.
# Add each team member's phone MAC here once you know it.
ALLOWED_MACS = [
    # "aa:bb:cc:dd:ee:ff",  # Ali's phone
]
