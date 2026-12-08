# Cloud Computing – Sensor monitoring met Docker

Een Python-script simuleert een sensor in een ruimte (temperatuur, luchtvochtigheid en CO₂). De metingen gaan via MQTT naar Mosquitto. Node-RED controleert ze, toont ze op een dashboard en slaat ze op in InfluxDB. Grafana toont de meetgeschiedenis. Bij een foute sensorwaarde stuurt Node-RED een alarm-mail, die Mailpit opvangt.

```
python-sensor ──MQTT──► mosquitto ──MQTT──► node-red ──► dashboard              (live)
                                               │    └──► influxdb ──► grafana    (geschiedenis)
                                               └──SMTP──► mailpit                (alarm-mails)
```

| Container | Image | Rol |
|---|---|---|
| `python-sensor` | `python:3.12.16-slim` | Publiceert elke 5 s een meting op `sensors/ruimte1` |
| `mosquitto` | `eclipse-mosquitto` 2.1.4 | MQTT-broker |
| `node-red` | `ghcr.io/node-red/node-red:5.0.9` | Controle van de waarden, dashboard, opslag in InfluxDB |
| `influxdb` | `influxdb:2.7.12` | Tijdreeksdatabase met de meetgeschiedenis |
| `grafana` | `grafana/grafana:13.4.0` | Dashboard met de meetgeschiedenis uit InfluxDB *(extra)* |
| `mailpit` | `axllent/mailpit:v1.34.1` | Lokale mailserver met webmail voor de alarm-mails *(extra)* |

## Starten

Je hebt enkel Docker nodig (Docker Desktop op Windows/macOS, of Docker Engine met de compose-plugin op Linux).

```bash
git clone https://github.com/korneelplets-byte/CloudComputingProject.git
cd CloudComputingProject
docker compose up
```

Er is geen andere voorbereiding nodig. De instellingen staan in [.env](.env), dat mee in de repo zit. Je kan `-d` toevoegen om de containers op de achtergrond te laten draaien.

De eerste start duurt 1 à 2 minuten. Docker downloadt dan de images, en Node-RED installeert het dashboard en de e-mailnode. Daarvoor is een internetverbinding nodig.

## Openen

Open deze adressen in een browser op de machine waar het project draait.

| Wat | Adres | Login |
|---|---|---|
| Dashboard (live) | http://127.0.0.1:1881/dashboard | – |
| Node-RED (flows) | http://127.0.0.1:1881 | – |
| Grafana (geschiedenis) | http://127.0.0.1:3000/d/sensor-ruimte1 | – (aanpassen: `admin` / `pdp-wachtwoord`) |
| Mailpit (alarm-mails) | http://127.0.0.1:8025 | – |
| InfluxDB | http://127.0.0.1:8086 | `admin` / `pdp-wachtwoord` |

In InfluxDB staan de metingen onder **Data Explorer** → bucket `sensordata` → measurement `meting`.

## Hoe het werkt

- **Sensor** ([sensor/sensor.py](sensor/sensor.py)):
  - De waarden veranderen geleidelijk, zoals bij een echte sensor.
  - Ongeveer 5% van de metingen is bewust een foute waarde. Zo is de controle in Node-RED zichtbaar.
- **Node-RED** ([node-red-data/flows.json](node-red-data/flows.json)):
  ```
  mqtt in ──► Controle sensorwaarden ──► 3× gauge + grafiek      (dashboard)
                                    ├──► Naar InfluxDB ──► InfluxDB write ──► Controle opslag
                                    └──► Alarm-mail opstellen ──► Mailpit (SMTP)
  ```
  1. **Controle sensorwaarden** bevat één tabel met het geldige bereik per meetwaarde. Foute waarden komen niet op het dashboard en niet in InfluxDB; ze verschijnen als waarschuwing in de debug-zijbalk.
  2. Elke geldige waarde gaat naar een gauge en een grafiek op het dashboard.
  3. De geldige waarden van een meting worden samen via de HTTP-API in InfluxDB geschreven. De status onder **Controle opslag** toont of dat gelukt is.
  4. Een foute waarde geeft een alarm-mail naar het adres in `.env` (`ALARM_EMAIL`), hoogstens één per meetwaarde per 5 minuten.
- **Grafana** ([grafana/](grafana/)): de databron (InfluxDB) en het dashboard staan als bestanden in de repo en worden bij het opstarten automatisch ingeladen. Je kan het dashboard zonder login bekijken. Het toont per meetwaarde het gemiddelde en het verloop, met min, max en gemiddelde over de gekozen periode.
- **Mailpit** is een mailserver voor testen: hij ontvangt de mails van Node-RED via SMTP en toont ze in een webmail-pagina. Er gaat niets naar buiten. Wil je echte mails versturen, dan pas je enkel de SMTP-server in de node **Mailpit (SMTP)** aan.
- **Opstartvolgorde:** healthchecks zorgen ervoor dat elke container pas start als de diensten waarvan hij afhangt klaar zijn.

## Flow aanpassen (voor het team)

Node-RED werkt in een Docker-volume. De map `node-red-data/` in de repo is de bron, en Node-RED leest die alleen.

- **Na een `git pull` met een nieuwe flow** neemt Node-RED de nieuwe versie bij de volgende start vanzelf over (`docker compose up -d`).
- **Pas je de flow aan in de editor**, dan blijft die wijziging bewaard in het volume, maar ze komt niet vanzelf in Git. Kopieer de flow na een Deploy naar de repo en commit hem:
  ```bash
  docker compose cp node-red:/data/flows.json node-red-data/flows.json
  ```

## CI/CD

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) test bij elke push en pull request naar `main`:

1. Of `compose.yaml`, de JSON-bestanden en `sensor.py` geldig zijn.
2. Of de volledige stack op een schone machine werkt. Daarbij wordt enkel gecloned en `docker compose up -d` uitgevoerd, net als hierboven. De workflow controleert:
   - dat het dashboard bereikbaar is;
   - dat er metingen in InfluxDB staan;
   - dat Grafana die metingen kan lezen;
   - dat er een alarm-mail in Mailpit aankomt.

## Instellingen

Alle instellingen staan op één plek: [.env](.env). Docker Compose leest dat bestand automatisch in. Het bevat:
- de login voor InfluxDB en Grafana;
- het API-token;
- het adres voor de alarm-mails;
- de poortinstelling.

- De poorten zijn enkel bereikbaar op de machine zelf (`BIND_ADDRESS=127.0.0.1`). Zet dit op `0.0.0.0` om het dashboard ook vanaf een andere pc te openen.
- Een gewijzigd wachtwoord of token geldt pas na een nieuwe, lege InfluxDB en Grafana:
  ```bash
  docker compose down -v
  docker compose up
  ```
