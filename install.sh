#!/usr/bin/env bash
set +x
set -Eeuo pipefail
umask 022
cd -- "$(dirname -- "$0")"
if (( EUID != 0 )); then
    echo "Запустите из каталога проекта командой sudo bash install.sh" >&2
    exit 1
fi
if [[ ! -d /run/systemd/system || ! -f /etc/os-release ]]; then
    echo "Нужна Ubuntu с запущенным systemd." >&2
    exit 1
fi
source /etc/os-release
if [[ "$ID" != ubuntu ]] || ! dpkg --compare-versions "$VERSION_ID" ge 24.04; then
    echo "Для этой установки нужна Ubuntu 24.04 или новее." >&2
    exit 1
fi

app=/opt/hoyolab-tracker

unit=hoyolab-tracker.service
echo "Устанавливаю Python и зависимости для Ubuntu…"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-venv ca-certificates
install -d -m 0755 "$app"
python3 -m venv "$app/venv"
python="$app/venv/bin/python"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R app pyproject.toml "$stage/"
"$python" -m pip install --disable-pip-version-check --quiet "$stage"
rm -rf -- "$stage"
trap - EXIT
"$python" -m pip check

"$python" -I -m app.admin --setup </dev/tty
install -D -m 0755 scripts/hoyoctl /usr/local/bin/hoyoctl
install -m 0644 alembic.ini "$app/"
install -d -m 0755 "$app/migrations/versions"
install -m 0644 migrations/env.py migrations/script.py.mako "$app/migrations/"
install -m 0644 migrations/versions/*.py "$app/migrations/versions/"
install -m 0644 "scripts/$unit" "/etc/systemd/system/$unit"
systemctl daemon-reload
systemctl enable "$unit"
systemctl restart "$unit"
sleep 3
if ! systemctl is-active --quiet "$unit"; then
    echo "Служба не запустилась. Посмотрите журнал командой sudo journalctl -u hoyolab-tracker -n 50" >&2
    exit 1
fi
echo "Служба запущена. Автозапуск включён. Откройте бота и отправьте /start."
echo "Напоминания о сбросе настраиваются командой /notify."
echo "Меню управления — sudo hoyoctl"
