#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$(id -u)" -ne 0 ]; then echo 'Run with sudo'; exit 1; fi
install -d -m 700 /etc/syslog-teams-monitor
install -d -m 755 /usr/local/lib/syslog-teams-monitor
install -m 755 src/monitor.py /usr/local/lib/syslog-teams-monitor/monitor.py
if [ ! -f /etc/syslog-teams-monitor/config.json ]; then
  install -m 600 config/config.example.json /etc/syslog-teams-monitor/config.json
  echo 'Installed example config: EDIT PATHS BEFORE ENABLING TIMERS'
else
  echo 'Existing config preserved'
fi
if [ ! -f /etc/syslog-teams-monitor/teams.env ]; then
  install -m 600 /dev/null /etc/syslog-teams-monitor/teams.env
  echo 'Empty teams.env created; add TEAMS_WORKFLOW_URL securely'
fi
for name in syslog-monitor.service syslog-monitor.timer syslog-summary.service syslog-summary.timer; do
  install -m 644 "systemd/$name" "/etc/systemd/system/$name"
done
python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null
python3 -m py_compile /usr/local/lib/syslog-teams-monitor/monitor.py
systemctl daemon-reload
echo 'Installed but timers NOT enabled. Follow docs/DEPLOYMENT.md.'
