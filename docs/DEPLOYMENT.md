# Deployment on Ubuntu

1. Back up any existing installation and Git working tree. Review differences before replacing files.
2. From the repository root, run `sudo bash scripts/install.sh`. It does **not** enable timers.
3. Edit `/etc/syslog-teams-monitor/config.json`; verify `/data` mount, archive paths, rsyslog queue, logrotate mechanism, source patterns, and AMA operating state. All optional checks are disabled by default.
4. Set `/etc/syslog-teams-monitor/teams.env` to `TEAMS_WORKFLOW_URL='https://your-workflow-trigger'`; use `sudo chmod 600` and never commit it.
5. `python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null`
6. `sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run` (no state or notification changes).
7. With an approved Teams workflow, run `sudo /usr/local/lib/syslog-teams-monitor/monitor.py --test-teams`. This sends a test card but does not persist monitoring state.
8. `sudo systemctl enable --now syslog-monitor.timer syslog-summary.timer`
9. Check `systemctl list-timers --all | grep syslog` and `journalctl -u syslog-monitor.service -n 50 --no-pager`.

The daily schedule is controlled by `systemd/syslog-summary.timer`, not by `send_time` in JSON. To adjust the time, edit the timer, run `systemctl daemon-reload`, then restart the timer.

## Rollback
`sudo bash scripts/uninstall.sh` stops and removes monitoring timers only. Restore backed-up scripts and config if required. Never restart rsyslog or AMA solely to test this monitor.
