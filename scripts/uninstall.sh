#!/usr/bin/env bash
set -euo pipefail
if [ "$(id -u)" -ne 0 ]; then echo 'Run with sudo'; exit 1; fi
systemctl disable --now syslog-monitor.timer syslog-summary.timer || true
systemctl stop syslog-monitor.service syslog-summary.service || true
rm -f /etc/systemd/system/syslog-monitor.service /etc/systemd/system/syslog-monitor.timer
rm -f /etc/systemd/system/syslog-summary.service /etc/systemd/system/syslog-summary.timer
systemctl daemon-reload
echo 'Timers and units removed. Config, webhook, code and state intentionally retained for audit.'
