#!/bin/bash
# Put Japply online, or update it after a git pull.
# Asks for the settings the first time. To answer them again: start.sh --ask
set -e
cd "$(dirname "$0")/.."

[ "$(id -u)" = 0 ] || { echo "Run this with sudo in front."; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Run deploy/install.sh first."; exit 1; }

ask() { # ask NAME "Question" [default]
  local answer=
  while [ -z "$answer" ]; do
    read -r -p "$2${3:+ [$3]}: " answer
    answer=${answer:-$3}
  done
  printf -v "$1" %s "$answer"
}

if [ "$1" = --ask ] || ! grep -qs '^DOMAIN=' .env; then
  ask DOMAIN "Domain, like japply.com"
  DOMAIN=$(echo "$DOMAIN" | tr 'A-Z' 'a-z' | sed -E 's#^https?://##; s#/.*$##')
  ask ALERT_EMAIL "Your own email, for every change and warning"
  ask REPLY_TO "Where replies from subscribers go (they can see this address)" "$ALERT_EMAIL"
  echo
  echo "Mail service. Use port 2587 for Resend and 2525 for Brevo, because many servers block 587."
  ask SMTP_HOST "Mail server" smtp.resend.com
  case $SMTP_HOST in
    *resend*) port=2587 user=resend signups=40 ;;
    *brevo*) port=2525 user= signups=120 ;;
    *) port=587 user= signups=40 ;;
  esac
  ask SMTP_PORT "Port" "$port"
  ask SMTP_USER "User name" "$user"
  while [ -z "$SMTP_PASSWORD" ]; do
    read -r -s -p "Password or API key (it stays hidden while you paste): " SMTP_PASSWORD
    echo
  done
  ask MAIL_FROM "Address the emails come from" "alerts@$DOMAIN"
  ask SIGNUPS_PER_DAY "Most sign-ups to accept in a day (each one uses two emails)" "$signups"

  # Quoted, so a $ in a password is kept as it is.
  (
    umask 077
    for name in DOMAIN ALERT_EMAIL REPLY_TO SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASSWORD \
      MAIL_FROM SIGNUPS_PER_DAY; do
      echo "$name='${!name}'"
    done > .env
  )
fi
DOMAIN=$(sed -n "s/^DOMAIN=//p" .env | tr -d "'\"")

# Asking for a certificate before the domain points here fails, and too many failures get blocked.
here=$(curl -4 -fsS --max-time 10 https://api.ipify.org 2>/dev/null || true)
there=$(getent ahostsv4 "$DOMAIN" | awk 'NR == 1 {print $1}' || true)
if [ -n "$here" ] && [ "$here" != "$there" ]; then
  echo
  echo "$DOMAIN points to ${there:-nothing yet}, but this server is $here."
  echo "At your domain company, add an A record for $DOMAIN with the value $here."
  echo "It can take some minutes to work. Then run this again."
  read -r -p "Continue anyway? Type yes, or press Enter to stop: " answer
  [ "$answer" = yes ] || exit 1
fi

echo "Building and starting Japply. The first time takes some minutes..."
docker compose --progress quiet build
docker compose --progress quiet up -d --wait --remove-orphans
docker compose restart caddy >/dev/null 2>&1 # picks up a changed Caddyfile
docker image prune -f >/dev/null

echo "Sending you a test email..."
if ! curl -sS --fail-with-body --max-time 60 -X POST http://127.0.0.1:8000/test-email; then
  echo
  echo "The test email failed. Check the mail settings, then run: sudo bash deploy/start.sh --ask"
fi
echo

for _ in $(seq 30); do
  if curl -fsS --max-time 5 -o /dev/null "https://$DOMAIN" 2>/dev/null; then
    echo "Japply is online: https://$DOMAIN"
    exit
  fi
  sleep 2
done
echo "Japply is running, but https://$DOMAIN does not open yet. Caddy says:"
docker compose logs --tail 5 caddy
exit 1
