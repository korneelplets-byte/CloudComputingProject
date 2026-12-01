# Cloud Computing – Sensor monitoring met Docker

Een Python-script simuleert een sensor in een ruimte (temperatuur, luchtvochtigheid en CO₂). De metingen gaan via MQTT naar Mosquitto. Node-RED controleert ze, toont ze op een dashboard en slaat ze op in InfluxDB.

```
python-sensor ──MQTT──► mosquitto ──MQTT──► node-red ──► dashboard   (live)
                                                    └──► influxdb    (meetgeschiedenis)
```

| Container | Image | Rol |
|---|---|---|
| `python-sensor` | `python:3.12-slim` | Publiceert elke 5 s een meting op `sensors/ruimte1` |
| `mosquitto` | `eclipse-mosquitto:2` | MQTT-broker |
| `node-red` | `ghcr.io/node-red/node-red:5.0.9` | Controle van de waarden, dashboard, opslag in InfluxDB |
| `influxdb` | `influxdb:2.7.12` | Tijdreeksdatabase met de meetgeschiedenis |

## Starten op een verse VM (Debian/Ubuntu)

Voer als root uit:

```bash
wget -qO- https://raw.githubusercontent.com/korneelplets-byte/CloudComputingProject/main/install.sh | bash
```

Werk je met een gewone gebruiker die sudo-rechten heeft, zet dan `sudo` voor `bash`.

Het script doet het volgende:

1. Het installeert git en Docker als die nog ontbreken.
2. Het haalt dit project op naar `/opt/CloudComputingProject`.
3. Het start alle containers.
4. Het toont de adressen waarop je het project opent.

Een eerste start duurt een paar minuten, omdat de images gedownload worden. Na een herstart van de VM starten de containers vanzelf terug op.

## Starten als Docker al geïnstalleerd is

```bash
git clone https://github.com/korneelplets-byte/CloudComputingProject.git
cd CloudComputingProject
docker compose up -d
```

Een `.env`-bestand is niet nodig.

## Openen

Vervang `<ip>` door het IP-adres van de machine. Op dezelfde machine gebruik je `127.0.0.1`.

| Wat | Adres | Login |
|---|---|---|
| Dashboard | `http://<ip>:1881/dashboard` | – |
| Node-RED (flows) | `http://<ip>:1881` | – |
| InfluxDB | `http://<ip>:8086` | `admin` / `pdp-wachtwoord` |

In InfluxDB staan de metingen onder **Data Explorer** → bucket `sensordata` → measurement `meting`.

## Hoe het werkt

- **Sensor** ([sensor/sensor.py](sensor/sensor.py)):
  - De waarden veranderen geleidelijk, zoals bij een echte sensor.
  - Ongeveer 5% van de metingen is bewust een foute waarde. Zo is de controle in Node-RED zichtbaar.
- **Node-RED** ([node-red-data/flows.json](node-red-data/flows.json)) doet drie dingen:
  1. Waarden buiten het geldige bereik worden gemarkeerd als `foute sensorwaarde`.
  2. Elke geldige waarde gaat naar een gauge en een grafiek op het dashboard.
  3. Geldige metingen worden via de HTTP-API in InfluxDB geschreven. Foute waarden worden niet opgeslagen; ze verschijnen als waarschuwing in de debug-zijbalk.
- **Opstartvolgorde:** healthchecks zorgen ervoor dat Node-RED en de sensor pas starten als Mosquitto en InfluxDB klaar zijn.

## CI/CD

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) test bij elke push en pull request naar `main`:

1. Of `compose.yaml`, `flows.json` en `sensor.py` geldig zijn.
2. Of de volledige stack op een schone machine werkt. Daarbij wordt enkel gecloned en `docker compose up -d` uitgevoerd, net als hierboven. De workflow controleert dat het dashboard bereikbaar is en dat er metingen in InfluxDB staan.

## Instellingen (optioneel)

Wil je een eigen wachtwoord of token, of wil je de poorten enkel lokaal openzetten:

```bash
cp .env.example .env    # en pas de waarden aan
```

De InfluxDB-instellingen gelden enkel bij de allereerste start, wanneer het volume nog leeg is.
