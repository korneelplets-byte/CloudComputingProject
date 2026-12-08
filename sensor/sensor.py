"""Gesimuleerde sensor: publiceert elke INTERVAL seconden een meting via MQTT."""
import json
import os
import random
import signal
import sys
import time

import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "mosquitto")
PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "sensors/ruimte1")
INTERVAL = float(os.getenv("INTERVAL", 5))
# Kans dat een meting een foute waarde krijgt, om de controle in Node-RED te
# demonstreren. Zet op 0 voor enkel geldige waarden.
FOUT_KANS = float(os.getenv("FOUT_KANS", 0.05))

# naam: (startwaarde, min, max, max. verandering per meting, foute waarde, decimalen)
# min-max ligt binnen het bereik dat Node-RED als geldig aanvaardt, de foute
# waarde erbuiten.
METINGEN = {
    "temperatuur":      (21.0, 18.0, 25.9, 0.3, 30.0, 1),
    "luchtvochtigheid": (50.0, 35.0, 74.9, 1.5, 85.0, 1),
    "co2":              (600, 400, 1199, 40, 1500, 0),
}
waarden = {naam: instelling[0] for naam, instelling in METINGEN.items()}


def volgende_meting():
    # Random walk: elke waarde verandert een beetje t.o.v. de vorige meting,
    # zodat de grafieken op een echte sensor lijken.
    meting = {}
    for naam, (_, minimum, maximum, stap, fout, decimalen) in METINGEN.items():
        waarden[naam] = min(max(waarden[naam] + random.uniform(-stap, stap), minimum), maximum)
        waarde = fout if random.random() < FOUT_KANS else waarden[naam]
        meting[naam] = round(waarde, decimalen) if decimalen else round(waarde)
    return meting


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"Verbinding geweigerd door broker: {reason_code}")
    else:
        print(f"Verbonden met MQTT broker {BROKER}:{PORT}")


def on_connect_fail(client, userdata):
    print(f"Wachten op MQTT broker {BROKER}:{PORT}...")


def on_disconnect(client, userdata, flags, reason_code, properties):
    print(f"Verbinding met broker verbroken ({reason_code}), opnieuw proberen...")


def stop(signum, frame):
    client.disconnect()
    client.loop_stop()
    sys.exit(0)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_connect_fail = on_connect_fail
client.on_disconnect = on_disconnect
client.reconnect_delay_set(min_delay=1, max_delay=30)

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

# Eén verbinding die open blijft. De achtergrondthread van loop_start() maakt
# de verbinding en herverbindt vanzelf als de broker (nog) niet bereikbaar is.
client.connect_async(BROKER, PORT, keepalive=60)
client.loop_start()

while True:
    if client.is_connected():
        bericht = json.dumps(volgende_meting())
        client.publish(TOPIC, bericht, qos=1)
        print(f"Verzonden naar '{TOPIC}': {bericht}")
    time.sleep(INTERVAL)
