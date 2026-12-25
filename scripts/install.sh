#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
install -d -m 700 /etc/syslog-teams-monitor /var/lib/syslog-teams-monitor
install -d -m 755 /usr/local/lib/syslog-teams-monitor
install -m 755 src/monitor.py /usr/local/lib/syslog-teams-monitor/monitor.py
install -m 644 src/source_health.py /usr/local/lib/syslog-teams-monitor/source_health.py
if [ ! -e /etc/syslog-teams-monitor/config.json ]; then
  install -m 600 config/config.example.json /etc/syslog-teams-monitor/config.json
fi
if [ ! -e /etc/syslog-teams-monitor/teams.env ]; then
  install -m 600 /dev/null /etc/syslog-teams-monitor/teams.env
fi
install -m 644 systemd/*.service systemd/*.timer /etc/systemd/system/
systemctl daemon-reload
printf 'Installed, but timers remain disabled. Validate config and dry-run before enabling.\n'
