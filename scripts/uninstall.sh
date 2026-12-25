#!/usr/bin/env bash
set -euo pipefail
systemctl disable --now syslog-monitor.timer syslog-summary.timer || true
rm -f /etc/systemd/system/syslog-monitor.service /etc/systemd/system/syslog-monitor.timer /etc/systemd/system/syslog-summary.service /etc/systemd/system/syslog-summary.timer
systemctl daemon-reload
printf 'Timers removed; application, configuration, secrets and state retained.\n'
