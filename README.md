# Cloud Computing – Sensor monitoring met Docker

Een Python-script simuleert een sensor in een ruimte (temperatuur, luchtvochtigheid en CO₂). De metingen gaan via MQTT naar Mosquitto. Node-RED controleert ze, toont ze op een dashboard en slaat ze op in InfluxDB.

```
python-sensor ──MQTT──► mosquitto ──MQTT──► node-red ──► dashboard   (live)
                                                    └──► influxdb    (meetgeschiedenis)
```

| Container | Image | Rol |
|---|---|---|
| `python-sensor` | `python:3.12.16-slim` | Publiceert elke 5 s een meting op `sensors/ruimte1` |
| `mosquitto` | `eclipse-mosquitto` 2.1.4 | MQTT-broker |
| `node-red` | `ghcr.io/node-red/node-red:5.0.9` | Controle van de waarden, dashboard, opslag in InfluxDB |
| `influxdb` | `influxdb:2.7.12` | Tijdreeksdatabase met de meetgeschiedenis |

## Starten

Je hebt enkel Docker nodig (Docker Desktop op Windows/macOS, of Docker Engine met de compose-plugin op Linux).

```bash
git clone https://github.com/korneelplets-byte/CloudComputingProject.git
cd CloudComputingProject
docker compose up
```

Er is geen andere voorbereiding nodig. De instellingen staan in [.env](.env), dat mee in de repo zit. Je kan `-d` toevoegen om de containers op de achtergrond te laten draaien.

De eerste start duurt 1 à 2 minuten. Docker downloadt dan de images, en Node-RED installeert het dashboard. Daarvoor is een internetverbinding nodig.

## Openen

Open deze adressen in een browser op de machine waar het project draait.

| Wat | Adres | Login |
|---|---|---|
| Dashboard | http://127.0.0.1:1881/dashboard | – |
| Node-RED (flows) | http://127.0.0.1:1881 | – |
| InfluxDB | http://127.0.0.1:8086 | `admin` / `pdp-wachtwoord` |

In InfluxDB staan de metingen onder **Data Explorer** → bucket `sensordata` → measurement `meting`.

## Hoe het werkt

- **Sensor** ([sensor/sensor.py](sensor/sensor.py)):
  - De waarden veranderen geleidelijk, zoals bij een echte sensor.
  - Ongeveer 5% van de metingen is bewust een foute waarde. Zo is de controle in Node-RED zichtbaar.
- **Node-RED** ([node-red-data/flows.json](node-red-data/flows.json)):
  ```
  mqtt in ──► Controle sensorwaarden ──► 3× gauge + grafiek      (dashboard)
                                    └──► Naar InfluxDB ──► InfluxDB write ──► Controle opslag
  ```
  1. **Controle sensorwaarden** bevat één tabel met het geldige bereik per meetwaarde. Foute waarden gaan niet verder; ze verschijnen als waarschuwing in de debug-zijbalk.
  2. Elke geldige waarde gaat naar een gauge en een grafiek op het dashboard.
  3. De geldige waarden van een meting worden samen via de HTTP-API in InfluxDB geschreven. De status onder **Controle opslag** toont of dat gelukt is.
- **Opstartvolgorde:** healthchecks zorgen ervoor dat Node-RED en de sensor pas starten als Mosquitto en InfluxDB klaar zijn.

## Flow aanpassen (voor het team)

Node-RED werkt in een Docker-volume. De map `node-red-data/` in de repo is de bron, en Node-RED leest die alleen.

- **Na een `git pull` met een nieuwe flow** neemt Node-RED de nieuwe versie bij de volgende start vanzelf over (`docker compose up -d`).
- **Pas je de flow aan in de editor**, dan blijft die wijziging bewaard in het volume, maar ze komt niet vanzelf in Git. Kopieer de flow na een Deploy naar de repo en commit hem:
  ```bash
  docker compose cp node-red:/data/flows.json node-red-data/flows.json
  ```

## CI/CD

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) test bij elke push en pull request naar `main`:

1. Of `compose.yaml`, `flows.json` en `sensor.py` geldig zijn.
2. Of de volledige stack op een schone machine werkt. Daarbij wordt enkel gecloned en `docker compose up -d` uitgevoerd, net als hierboven. De workflow controleert dat het dashboard bereikbaar is en dat er metingen in InfluxDB staan.

## Instellingen

Alle instellingen staan op één plek: [.env](.env). Daarin zitten de login van InfluxDB, het API-token en de poortinstelling. Docker Compose leest dat bestand automatisch in.

- De poorten zijn enkel bereikbaar op de machine zelf (`BIND_ADDRESS=127.0.0.1`). Zet dit op `0.0.0.0` om het dashboard ook vanaf een andere pc te openen.
- Een gewijzigd wachtwoord of token geldt pas na een nieuwe, lege InfluxDB:
  ```bash
  docker compose down -v
  docker compose up
  ```
