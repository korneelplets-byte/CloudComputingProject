#!/usr/bin/env bash
# Installeert en start het volledige project op een verse Debian/Ubuntu VM.
# Installeert zo nodig git en Docker, haalt de repo op en start alle containers.
#
# Als root (of met sudo) op de VM:
#   wget -qO- https://raw.githubusercontent.com/korneelplets-byte/CloudComputingProject/main/install.sh | bash
#
# Opnieuw uitvoeren is veilig: het haalt dan de laatste versie op en herstart.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/korneelplets-byte/CloudComputingProject.git}"
DIR="${DIR:-/opt/CloudComputingProject}"

stap() { echo; echo "==> $*"; }

if [ "$(id -u)" -ne 0 ]; then
    if [ -f "$0" ] && command -v sudo >/dev/null; then
        exec sudo bash "$0" "$@"
    fi
    echo "Voer dit script uit als root, bv.: su -   en daarna opnieuw." >&2
    exit 1
fi

stap "Basispakketten installeren (git, curl)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ca-certificates curl git >/dev/null

if ! docker compose version >/dev/null 2>&1; then
    stap "Docker installeren"
    curl -fsSL https://get.docker.com | sh
fi

stap "Docker starten"
if [ -d /run/systemd/system ]; then
    # enable: Docker (en dus de containers) start ook na een herstart van de VM
    systemctl enable --now docker
elif ! docker info >/dev/null 2>&1; then
    # Zonder systemd (bv. in een container): dockerd zelf starten
    dockerd >/var/log/dockerd.log 2>&1 &
    for _ in $(seq 1 30); do docker info >/dev/null 2>&1 && break; sleep 1; done
fi

if [ -d "$DIR/.git" ]; then
    stap "Laatste versie ophalen in $DIR"
    git -C "$DIR" pull --ff-only
else
    stap "Project ophalen naar $DIR"
    git clone "$REPO_URL" "$DIR"
fi

stap "Containers starten (eerste keer ~1-2 min: images downloaden)"
cd "$DIR"
docker compose up -d

stap "Wachten tot het dashboard bereikbaar is"
for _ in $(seq 1 60); do
    if curl -sf -o /dev/null http://127.0.0.1:1881/dashboard/ruimte1; then
        break
    fi
    sleep 5
done
docker compose ps

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
IP=${IP:-127.0.0.1}
cat <<INFO

Klaar! Open in een browser:
  Dashboard:  http://$IP:1881/dashboard
  Node-RED:   http://$IP:1881
  InfluxDB:   http://$IP:8086   (gebruiker: admin, wachtwoord: pdp-wachtwoord)
INFO
