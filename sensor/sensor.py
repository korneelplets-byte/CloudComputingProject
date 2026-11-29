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
# kunnen demonstreren. Zet op 0 voor enkel geldige waarden.
FOUT_KANS = float(os.getenv("FOUT_KANS", 0.05))

# naam: (startwaarde, min, max, max. verandering per meting, foute waarde)
METINGEN = {
    "temperatuur": (21.0, 18.0, 25.9, 0.3, 30.0),
    "luchtvochtigheid": (50.0, 35.0, 74.9, 1.5, 85.0),
    "co2": (600, 400, 1199, 40, 1500),
}

waarden = {naam: start for naam, (start, *_) in METINGEN.items()}


def volgende_meting():
    # Random walk: elke waarde verandert een beetje t.o.v. de vorige meting,
    # zodat de grafieken op een echte sensor lijken.
    meting = {}
    for naam, (_, minimum, maximum, stap, fout) in METINGEN.items():
        waarde = waarden[naam] + random.uniform(-stap, stap)
        waarden[naam] = min(max(waarde, minimum), maximum)
        meting[naam] = fout if random.random() < FOUT_KANS else waarden[naam]
    meting["temperatuur"] = round(meting["temperatuur"], 1)
    meting["luchtvochtigheid"] = round(meting["luchtvochtigheid"], 1)
    meting["co2"] = int(meting["co2"])
    return meting


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"Verbinding geweigerd door broker: {reason_code}")
    else:
        print(f"Verbonden met MQTT broker {BROKER}:{PORT}")


def on_disconnect(client, userdata, flags, reason_code, properties):
    print(f"Verbinding met broker verbroken ({reason_code}), opnieuw proberen...")


def stop(signum, frame):
    client.loop_stop()
    client.disconnect()
    sys.exit(0)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.reconnect_delay_set(min_delay=1, max_delay=30)

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

# Eén verbinding die open blijft; loop_start() herverbindt automatisch.
while True:
    try:
        client.connect(BROKER, PORT, keepalive=60)
        break
    except OSError as e:
        print(f"Wachten op MQTT broker ({BROKER}:{PORT})... Fout: {e}")
        time.sleep(2)
client.loop_start()

while True:
    bericht = json.dumps(volgende_meting())
    if client.is_connected():
        client.publish(TOPIC, bericht, qos=1)
        print(f"Verzonden naar '{TOPIC}': {bericht}")
    time.sleep(INTERVAL)
