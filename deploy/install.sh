#!/bin/bash
# Prepare a new Ubuntu server, then check which school pages it can read.
# Needs no domain or mail account. Safe to run again.
set -e
cd "$(dirname "$0")/.."

[ "$(id -u)" = 0 ] || { echo "Run this with sudo in front."; exit 1; }

if ! docker compose version >/dev/null 2>&1; then
  echo "Installing Docker, please wait..."
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq docker.io docker-compose-v2 docker-buildx >/dev/null
fi

# Building the website needs more memory than a small server has.
memory=$(awk '/MemTotal/ {print int($2 / 1024)}' /proc/meminfo)
if [ "$memory" -lt 3500 ] && [ -z "$(swapon --show)" ]; then
  echo "Adding 2 GB of swap..."
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile >/dev/null
  swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo "/swapfile none swap sw 0 0" >> /etc/fstab
fi

echo "Building the backend, please wait..."
docker compose --progress quiet build api
docker compose --progress quiet run --rm --no-deps api python scripts/check_pages.py
echo
echo "The server is ready. The lines above show which school pages it could not read."
