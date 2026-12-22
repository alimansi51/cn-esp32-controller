# main.py - runs automatically when the ESP32 boots

import config
import server
import wifi
import api




wifi.start_access_point()
api.register(server)
server.run(config.HTTP_PORT)
