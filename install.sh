#!/usr/bin/env bash
set +x
set -Eeuo pipefail
umask 022
cd -- "$(dirname -- "$0")"
if (( EUID != 0 )); then
    echo "Run sudo bash install.sh from the project directory." >&2
    exit 1
fi
if [[ ! -d /run/systemd/system || ! -f /etc/os-release ]]; then
    echo "Ubuntu with systemd running is required." >&2
    exit 1
fi
source /etc/os-release
if [[ "$ID" != ubuntu ]] || ! dpkg --compare-versions "$VERSION_ID" ge 24.04; then
    echo "This installer requires Ubuntu 24.04 or later." >&2
    exit 1
fi

app=/opt/hoyolab-tracker

unit=hoyolab-tracker.service
mode=${1:-install}
if [[ "$mode" == --update && ! -s /etc/hoyolab-tracker.env ]]; then
    echo "No systemd installation found. Run sudo bash install.sh first." >&2
    exit 1
fi
echo "Installing Python and dependencies on Ubuntu..."
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv ca-certificates git
install -d -m 0755 "$app"
install -d -m 0700 /etc/hoyolab-tracker
if [[ ! -e /etc/hoyolab-tracker/hoyolab.json ]]; then
    install -m 0600 /dev/null /etc/hoyolab-tracker/hoyolab.json
    printf '{}\n' > /etc/hoyolab-tracker/hoyolab.json
fi
python3 -m venv "$app/venv"
python="$app/venv/bin/python"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R app pyproject.toml "$stage/"
"$python" -m pip install --disable-pip-version-check --quiet "$stage"
rm -rf -- "$stage"
trap - EXIT
"$python" -m pip check

if [[ "$mode" != --update ]]; then
    "$python" -I -m app.admin --setup </dev/tty
fi
install -D -m 0755 scripts/hoyoctl /usr/local/bin/hoyoctl
install -m 0644 alembic.ini "$app/"
install -d -m 0755 "$app/migrations/versions"
install -m 0644 migrations/env.py migrations/script.py.mako "$app/migrations/"
install -m 0644 migrations/versions/*.py "$app/migrations/versions/"
install -m 0644 "scripts/$unit" "/etc/systemd/system/$unit"
systemctl daemon-reload
if [[ "$mode" == --update ]]; then
    systemctl try-restart "$unit"
    echo "Update installed. Startup settings preserved. Run sudo hoyoctl to reopen the menu."
    exit 0
fi
systemctl enable "$unit"
systemctl restart "$unit"
sleep 3
if ! systemctl is-active --quiet "$unit"; then
    echo "The service failed to start. Check the logs with sudo journalctl -u hoyolab-tracker -n 50" >&2
    exit 1
fi
echo "The service is running and will start at boot. Open the bot and send /start."
echo "Use /notify to set up daily reset reminders."
echo "Open the administration menu with sudo hoyoctl."
