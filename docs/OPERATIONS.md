# Operations Runbook: Ubuntu Syslog Teams Monitor

Applies to collector-wide deployment of `v0.3.0-rc.2`. Per-device `source_health` is disabled. Read-only checks unless clearly labeled otherwise.

## Daily health checks

```bash
systemctl is-active rsyslog azuremonitoragent
systemctl is-active syslog-monitor.timer syslog-summary.timer
systemctl list-timers --all | grep -E 'syslog-(monitor|summary)'
sudo journalctl -u syslog-monitor.service --since '1 hour ago' --no-pager
sudo journalctl -u syslog-summary.service --since '1 day ago' --no-pager
df -hT / /data
df -i / /data
sudo du -sh /data/rsyslog-queue
```

Check Teams for state-change cards and one scheduled summary at 08:00 Asia/Hong_Kong. The monitor intentionally suppresses unchanged states; silence is not proof of health. Verify recent journal entries and timer next trigger.

## Check persisted state

```bash
sudo stat -c '%y %s %n' /var/lib/syslog-teams-monitor/state.json
sudo python3 -c 'import json; p="/var/lib/syslog-teams-monitor/state.json"; print(json.load(open(p)).get("levels", {}))'
```

A state-file timestamp older than expected can indicate a failed or unscheduled run. `UNKNOWN` means measurement unavailable, not necessarily healthy. Avoid exposing `teams.env`.

## Safe diagnostic commands

```bash
sudo systemctl status syslog-monitor.timer syslog-summary.timer --no-pager
sudo systemctl status syslog-monitor.service syslog-summary.service --no-pager
sudo journalctl -u syslog-monitor.service -n 100 --no-pager
sudo journalctl -u syslog-summary.service -n 100 --no-pager
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
sudo python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null
sudo stat -c '%U:%G %a %n' /etc/syslog-teams-monitor/teams.env
```

## Alerts and interpretation

- `disk:OS` / `disk:SyslogData`: used capacity, warning 80%, critical 90% in the example configuration.
- `inode:*`: inode use, warning 80%, critical 90%.
- `memory`: used percentage, warning 85%, critical 95%.
- `cpu_load`: 1-minute Linux load divided by CPU cores; **not actual CPU utilization**.
- `service:rsyslog`, `service:azuremonitoragent`: systemd `is-active` result; service active does not prove log delivery to Sentinel.
- `queue`: size of `/data/rsyslog-queue` on disk; `0.00 GiB` can mean a few MiB. It is **not** queue depth.
- `queue_growth`: change in measured directory size per hour, can fluctuate with spool activity.
- `forecast:*`: short-window free-space extrapolation; may be misleading around hourly log rotation. Corroborate with `df`, `du`, and longer trends.
- `source:*`: intentionally absent when per-device checks are disabled.

## No Teams notification?

1. Confirm the timer and service ran successfully; inspect journal.
2. Confirm state levels actually changed. No alert for unchanged `OK` is expected.
3. Check Workflow run history and the Teams destination. Do not paste or log the webhook URL.
4. If needed, use `--test-teams` once; avoid repeated manual summary starts.
5. Inspect config syntax and the `teams.env` file's owner/mode (`root:root 600`) without printing its contents.

## Summary not delivered at 08:00 HKT?

```bash
systemctl list-timers --all | grep syslog-summary
sudo journalctl -u syslog-summary.service --since 'today 07:55' --no-pager
sudo systemctl cat syslog-summary.timer
```

The timer uses `OnCalendar=*-*-* 08:00:00 Asia/Hong_Kong` and `Persistent=true`. A missed run can catch up after activation. Use `sudo systemctl start syslog-summary.service` only for an intentional, one-off manual test; every start can post another card.

## Safe stop / restart of monitor scheduling

To pause **only the monitoring schedules** (does not affect rsyslog or AMA):

```bash
sudo systemctl disable --now syslog-monitor.timer syslog-summary.timer
```

To resume after validation:

```bash
sudo systemctl enable --now syslog-monitor.timer
sudo systemctl enable --now syslog-summary.timer
```

Do not modify the rsyslog service, AMA, DCRs or archives as part of monitor troubleshooting. For upgrade, back up `/etc/syslog-teams-monitor/`, `/var/lib/syslog-teams-monitor/`, installed Python modules and systemd units before running an installer.

## Controlled alert testing (not yet validated)

Use an isolated test VM or mock fixtures. Do **not** stop production rsyslog/AMA, fill `/data`, change production thresholds, or manipulate real syslog archives to provoke alerts. Validate WARNING -> CRITICAL -> OK recovery and webhook failures in a separate test environment before promoting the prerelease.
