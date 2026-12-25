# Complete Ubuntu deployment guide

## 0. Scope and safety

This software is **read-only** against the syslog collection pipeline. It never stops, restarts, reconfigures, truncates or deletes rsyslog, Azure Monitor Agent (AMA), logrotate or firewall logs. It checks local health, posts Teams Workflows Adaptive Cards, and stores its own small JSON state. Installation adds only a Python script, its configuration, and systemd units.

**Not a substitute for external monitoring:** A completely offline collector cannot send its own Teams alert. Configure an independent Azure Monitor VM availability/heartbeat alert. Queue directory growth is not authoritative rsyslog queue depth; memory-only queues require `impstats`. File modification time is an archive-activity proxy, not a packet-level or per-device ingestion guarantee. CPU uses a short instantaneous sample. The daily report is a current snapshot, not a 24-hour statistical aggregation.

## 1. Prerequisites

- Ubuntu with Python 3.9+ and `zoneinfo` timezone data.
- `sudo`, systemd, and outbound HTTPS access to the Teams Workflows endpoint.
- A Teams channel and permission to create a Workflows incoming-webhook flow.
- Approved change window, customer retention policy, and actual mount/queue/archive paths.

## 2. Discover the current environment (no changes)

```bash
hostnamectl
df -hT
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
findmnt -T /data
df -i
systemctl is-active rsyslog
systemctl is-active azuremonitoragent
sudo grep -RniE 'omfile|dynaFile|workDirectory|queue.filename|queue.type' /etc/rsyslog.conf /etc/rsyslog.d/
systemctl list-timers --all | grep -i logrotate
sudo grep -RniE 'hourly|daily|rotate|postrotate' /etc/logrotate.conf /etc/logrotate.d/
sudo find /data/syslog -type f -mmin -60 -printf '%TY-%Tm-%Td %TH:%TM %s %p\n' 2>/dev/null | head -50
```

Confirm whether AMA is intentionally stopped. In that case leave `services.azuremonitoragent=false` until forwarding is expected to resume. Confirm the real data filesystem: `/data` is only a placeholder. Do not enable archive freshness for a quiet HA standby.

## 3. Create the Teams Workflows destination

1. In Teams, open **Workflows** and select **Send webhook alerts to a channel** (or an equivalent chat template).
2. Select the monitoring channel and create the flow. Add a co-owner to avoid orphaning the workflow.
3. Copy its HTTPS webhook URL. This project sends a standard Adaptive Card attachment payload. The flow must allow the chosen URL-based webhook authentication. If your organization requires an Entra bearer token, use an approved authenticated relay or adapt the client; do not weaken your tenant policy.
4. Do not commit the URL, paste it into public issues, or share it in screenshots. Connector-based legacy Teams webhooks were retired; use Workflows.

## 4. Install files (timers remain disabled)

From the extracted repository directory:

```bash
sudo bash scripts/install.sh
sudo nano /etc/syslog-teams-monitor/config.json
sudo nano /etc/syslog-teams-monitor/teams.env
sudo chmod 600 /etc/syslog-teams-monitor/config.json /etc/syslog-teams-monitor/teams.env
```

Set the env file to:

```ini
TEAMS_WORKFLOW_URL='https://YOUR-TEAMS-WORKFLOWS-URL'
```

The main script is `/usr/local/lib/syslog-teams-monitor/monitor.py`. Config is `/etc/syslog-teams-monitor/config.json`. State is `/var/lib/syslog-teams-monitor/state.json`.

## 5. Configure parameters

The example JSON includes:

- `disks`: OS `/` and actual syslog data mount.
- `require_mount`: alert if a dedicated data mount disappears.
- `thresholds.disk`: `[80,90]` warning and critical percentages.
- `thresholds.inode`, `memory`, `cpu`: their corresponding thresholds.
- `thresholds.forecast_hours`: `[24,6]`, warning and critical time-to-full.
- `services`: enable rsyslog; AMA only when expected to run.
- `queue.enabled`: set true only after confirming actual persistent queue directory and baseline. `size_gib` and `growth_gib_per_hour` are warning/critical pairs.
- `rotation.enabled`: set true only if the actual rotation job is a systemd service; `unit` and `max_age_hours` must match its schedule. For daily rotation start with 26 hours; for hourly use around 2 hours. Custom cron-based rotation is not checked by this module.
- `traffic_files`: archive freshness checks, with `[warning_minutes,critical_minutes]`. Enable only for files expected to update continuously.
- `daily_summary.enabled`: enables the 08:00 HKT daily summary. `send_time` is documentation; change the systemd `OnCalendar` expression to reschedule.

**Example values are not verified production values.** JSON does not accept comments. Validate before use.

## 6. Dry-run and Teams test

```bash
python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null
python3 -m py_compile /usr/local/lib/syslog-teams-monitor/monitor.py
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --mode summary --dry-run
```

Dry-run sends no Teams message and does not update state. Inspect all paths and enabled checks. For a **deliberate Teams test only**:

```bash
sudo bash -c 'set -a; . /etc/syslog-teams-monitor/teams.env; set +a; /usr/local/lib/syslog-teams-monitor/monitor.py --test-alert'
```

Confirm the test card appears in Teams and the Workflows run history succeeds. Do not simulate faults by filling disks or stopping production services. Use a staging VM or a temporary test configuration and separate state file for threshold tests.

## 7. Activate timers

```bash
sudo systemctl daemon-reload
systemd-analyze calendar '*-*-* 08:00:00 Asia/Hong_Kong'
sudo systemctl enable --now syslog-monitor.timer
sudo systemctl enable --now syslog-summary.timer
systemctl list-timers --all | grep -E 'syslog-monitor|syslog-summary'
sudo journalctl -u syslog-monitor.service -n 60 --no-pager
sudo journalctl -u syslog-summary.service -n 60 --no-pager
```

The monitor runs roughly every five minutes. The daily summary is scheduled for 08:00 Hong Kong time. With `Persistent=true`, a missed scheduled summary may run after boot; daily deduplication prevents another send for the same Hong Kong date.

## 8. Validate in production safely

- [ ] OS and data mount paths match `findmnt` and `df`.
- [ ] No unexpected service alarms (especially intentionally stopped AMA).
- [ ] One test Adaptive Card reaches the intended Teams channel.
- [ ] On a staging configuration, a warning transition sends one alert, repeated checks do not spam, and recovery sends one card.
- [ ] After one trend window, queue-growth and disk forecast readings appear when applicable.
- [ ] Rotation checks match the actual scheduled job, without false alerts.
- [ ] Archive freshness reflects real active archives, not a quiet standby or renamed rotated file.
- [ ] Daily report arrives at 08:00 HKT, or is manually tested once with `sudo systemctl start syslog-summary.service` after verifying configuration.
- [ ] Confirm original FortiGate, WatchGuard, VMware, rsyslog and Sentinel collection is unaffected.
- [ ] Observe for 24 hours and tune noisy thresholds.

## 9. Troubleshooting

| Symptom | Check | Action |
|---|---|---|
| No Teams card | `journalctl -u syslog-monitor.service`; Power Automate run history | Check webhook URL, authentication, outbound HTTPS and flow owner |
| False data-disk alarm | `findmnt -T /data`; JSON mount path | Correct mount and `require_mount` |
| AMA critical but intentionally stopped | JSON `services.azuremonitoragent` | Set false until AMA is approved to run |
| Queue warning despite no backlog | Queue config and `impstats` | Treat directory growth as a proxy; tune threshold |
| Rotation overdue | `systemctl list-timers`; `journalctl -u logrotate.service` | Confirm correct service and schedule |
| Archive stale | `stat` active archive; rsyslog config | Verify current filename and expected source activity |
| Daily summary not delivered | `systemctl list-timers`; `journalctl -u syslog-summary.service` | Verify schedule, config and Teams flow |
| Forecast missing | Wait `trend_hours` and observe positive net consumption | No finite forecast if usage stable/decreasing |

## 10. Rollback

```bash
sudo systemctl disable --now syslog-monitor.timer syslog-summary.timer
sudo systemctl stop syslog-monitor.service syslog-summary.service
```

This disables only the monitoring automation. It does **not** stop rsyslog, AMA, or the collector. To remove installed units while preserving config and state:

```bash
sudo bash scripts/uninstall.sh
```

## 11. Security and operational notes

- Store `teams.env` outside Git with mode `0600`; rotate the URL if exposed.
- A successful HTTP response means the workflow accepted the request, not necessarily that Teams displayed it; verify delivery.
- Add a Workflows co-owner.
- Do not publish customer device names, IP addresses, webhook URLs, or raw security logs in a public repository.
- Monitor the host externally so outages do not silently disable its own alerting.
