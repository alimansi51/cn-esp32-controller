# main.py - runs automatically when the ESP32 boots

import config
import server
import wifi

wifi.start_access_point()
server.run(config.HTTP_PORT)
