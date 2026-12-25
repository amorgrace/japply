#!/bin/bash
# Start the backend and the website together. Ctrl+C stops both.
set -e
cd "$(dirname "$0")/.."

node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 20 || (a === 20 && b >= 9) ? 0 : 1)' 2>/dev/null || {
  echo "Japply needs Node 20.9 or newer. Get it from https://nodejs.org and run this again."
  exit 1
}
for port in 8000 3000; do
  if lsof -ti "tcp:$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Something is already running on port $port. Stop it with Ctrl+C in its own window, then run this again."
    exit 1
  fi
done

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
echo "Building the website, please wait..."
(cd web && npm install --silent --no-audit --no-fund && npm run build --silent >/dev/null)

# Links in emails use this computer's Wi-Fi address, so they also open on a phone at home.
ip=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo localhost)
export WEBSITE_URL="http://$ip:3000"

trap 'kill $(jobs -p) 2>/dev/null' EXIT
trap 'exit 0' INT TERM
.venv/bin/uvicorn japply.main:app &
(cd web && exec ./node_modules/.bin/next start) &
sleep 4
echo
echo "On this computer:           http://localhost:3000"
[ "$ip" = localhost ] || echo "On a phone, same Wi-Fi:     $WEBSITE_URL"
echo "Second design: add /journey to either address."
echo "Press Ctrl+C to stop."
wait
