#!/bin/bash
set -e

echo "InfluxDB dashboard template importeren..."
influx apply --force yes -f /templates/dashboard.yml
echo "Dashboard geïmporteerd!"
