# Ubuntu Syslog Teams Monitor: Collector-Wide Deployment Guide

> Release validated: `v0.3.0-rc.2` (prerelease). Example host: `vhkvprdsyslog01`, Ubuntu 24.04.4 LTS, Python 3.12.3, Asia/Hong_Kong. This guide documents a verified deployment sequence, not a guarantee for other hosts.

## Scope and safety

This deployment monitors **the collector as a whole**, not individual FortiGate, WatchGuard, VMware or Linux sources. It reads disk/inode usage, memory, Linux load, rsyslog and Azure Monitor Agent (AMA) service status, disk trends and rsyslog queue directory size. It does **not** configure rsyslog, restart AMA, alter Sentinel DCRs, or delete archives. The queue check measures directory size, not authoritative queue depth. Keep `source_health.enabled=false`.

Use a nonproduction collector first when possible. On an active collector, record service and mount states and do not enable timers until configuration, dry-run and Teams delivery are verified. Never commit a real Teams Workflow URL.

## 1. Establish a baseline (read-only)

```bash
cat /etc/os-release
python3 --version
timedatectl
systemctl is-active rsyslog azuremonitoragent
findmnt /
findmnt /data
df -hT
df -i
sudo ls -lah /data
sudo find /data -maxdepth 3 -type d -print
sudo du -h --max-depth=2 /data | sort -h | tail -25
```

**Observed on the example host:** `/` on ext4, `/data` on `/dev/sdb1` ext4 (~503 GB), rsyslog and AMA active. The server reported `System clock synchronized: no` despite NTP being active; investigate time synchronization separately, without changing the clock during deployment.

Observed archives: `/data/syslog/fortigate/fgt-raw.log`, `/data/syslog/watchguard/watchguard-raw.log`, `/data/syslog/vmware/vmware-raw.log`. The rsyslog queue directory is `/data/rsyslog-queue`, owned by `syslog:adm` with mode `700`. Do not assume these paths exist on other hosts.

## 2. Check for an existing installation (read-only)

```bash
sudo ls -ld /etc/syslog-teams-monitor /usr/local/lib/syslog-teams-monitor /var/lib/syslog-teams-monitor 2>&1
systemctl list-unit-files 'syslog-monitor*' 'syslog-summary*'
```

If present, back up configuration, state, secrets and systemd units before running the installer. Record current timer states. On the example host, these paths and units did not exist before installation.

## 3. Check out the release and run tests

```bash
git clone https://github.com/pir8g33k/ubuntu-syslog-teams-monitor.git
cd ubuntu-syslog-teams-monitor
git checkout v0.3.0-rc.2
git describe --tags --exact-match
python3 -m compileall -q src tests
python3 -m json.tool config/config.example.json >/dev/null
python3 -m unittest discover -s tests -v
```

Expected: exact tag and all nine tests pass. Detached HEAD is normal for a tag checkout. These tests do not prove live Teams delivery or alert transitions.

## 4. Create a local collector-wide configuration before installation

```bash
cp config/config.example.json /tmp/syslog-monitor-config.json
nano /tmp/syslog-monitor-config.json
```

Keep the example configuration in Git unchanged. Use this collector-wide configuration as a **reference**, adjusting paths, thresholds and expected service states for the target environment:

```json
{
  "timezone": "Asia/Hong_Kong",
  "disks": {"OS": "/", "SyslogData": "/data"},
  "require_mount": {"OS": false, "SyslogData": true},
  "thresholds": {
    "disk": [80, 90], "inode": [80, 90], "memory": [85, 95],
    "cpu": [85, 95], "forecast_hours": [24, 6]
  },
  "trend_hours": 1,
  "services": {"rsyslog": true, "azuremonitoragent": true},
  "queue": {
    "enabled": true, "path": "/data/rsyslog-queue",
    "size_gib": [5, 10], "growth_gib_per_hour": [1, 3]
  },
  "rotation": {"enabled": false},
  "traffic_files": {},
  "daily_summary": {"enabled": true, "send_time": "08:00"},
  "source_health": {"enabled": false}
}
```

Validate and dry-run from the repository checkout:

```bash
python3 -m json.tool /tmp/syslog-monitor-config.json >/dev/null
sudo python3 src/monitor.py --config /tmp/syslog-monitor-config.json --dry-run
```

The dry-run prints checks and a **notification preview**. It does not send to Teams or persist state. Use `sudo` to read a root/syslog-only queue directory. Do not interpret `0.00 GiB` as an empty queue: small sizes round down.

## 5. Install with timers disabled

```bash
sudo bash scripts/install.sh
sudo ls -l /usr/local/lib/syslog-teams-monitor/
systemctl is-enabled syslog-monitor.timer syslog-summary.timer
```

Expected: `monitor.py`, `source_health.py`; both timers `disabled`. Installation changes monitor files and systemd units, not rsyslog or AMA. If the application was already installed, review the installer and back up first.

Backup the installed example config and apply the verified local copy:

```bash
sudo cp -a /etc/syslog-teams-monitor/config.json /etc/syslog-teams-monitor/config.json.pre-custom
sudo install -o root -g root -m 600 /tmp/syslog-monitor-config.json /etc/syslog-teams-monitor/config.json
sudo python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
```

**Observed on the example host:** OS disk 34.2%, `/data` disk 1.1%, memory 17.3%, load/cores 15.9%, rsyslog and AMA active, queue OK; no per-device checks.

## 6. Configure and test Teams Workflow

Create a dedicated Teams Workflows webhook-triggered test workflow that accepts the monitor's Adaptive Card message payload. Do not paste the URL into tickets or logs.

```bash
sudo nano /etc/syslog-teams-monitor/teams.env
```

Set `TEAMS_WORKFLOW_URL='YOUR_TEST_WORKFLOW_TRIGGER_URL'`, save, then:

```bash
sudo chown root:root /etc/syslog-teams-monitor/teams.env
sudo chmod 600 /etc/syslog-teams-monitor/teams.env
sudo stat -c '%U:%G %a %n' /etc/syslog-teams-monitor/teams.env
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --test-teams
```

Expected: one **Syslog Monitor Test** card with host and HKT time. The example host received the test at 14:16 HKT on 26 Dec 2026. A successful command alone is not proof of display: inspect Teams.

## 7. Inspect systemd units before activation

```bash
sudo systemctl cat syslog-monitor.timer syslog-summary.timer
sudo systemctl cat syslog-monitor.service syslog-summary.service
```

Observed configuration: `syslog-monitor.timer` uses `OnBootSec=2min`, `OnUnitInactiveSec=5min`; the summary uses `OnCalendar=*-*-* 08:00:00 Asia/Hong_Kong`. Both services are `Type=oneshot` and execute the installed monitor. `Persistent=true` on the daily timer can cause a catch-up run after downtime.

## 8. Enable five-minute checks first

```bash
sudo systemctl enable --now syslog-monitor.timer
systemctl list-timers --all | grep syslog-monitor
sudo journalctl -u syslog-monitor.service -n 30 --no-pager
systemctl is-active rsyslog azuremonitoragent
sudo stat -c '%y %s %n' /var/lib/syslog-teams-monitor/state.json
sudo python3 -c 'import json; print(json.load(open("/var/lib/syslog-teams-monitor/state.json")).get("levels", {}))'
```

Verify at least two successful runs, state-file updates and no repeated alerts for unchanged states. The example host ran successfully at 14:19 and 14:24 HKT. Teams showed initial `NEW -> OK` cards, including new forecast/queue-growth metrics on the second run. These are initialization messages, not incidents.

## 9. Enable and validate daily summary

```bash
sudo systemctl enable --now syslog-summary.timer
systemctl list-timers --all | grep syslog-summary
sudo journalctl -u syslog-summary.service -n 30 --no-pager
```

The example host showed its next calendar trigger at **27 Dec 2026, 08:00 HKT**. No journal entries before that first run is normal. To test a summary once, without changing the timer:

```bash
sudo systemctl start syslog-summary.service
sudo journalctl -u syslog-summary.service -n 30 --no-pager
```

The example host delivered **Daily Syslog Collector Health Summary** at 14:30 HKT on 26 Dec. Three manual starts produced three summaries; that was not a timer duplication. The first *naturally scheduled* 08:00 delivery was not yet evidenced at documentation time.

## 10. Acceptance and safe rollback

Acceptance: nine unit tests pass; JSON validates; dry-run shows expected checks; webhook test arrives; two scheduled five-minute runs succeed; state persists; Teams state changes and manual summary arrive; rsyslog/AMA stay active; no individual device scanning. Still outstanding: natural 08:00 delivery, controlled WARNING/CRITICAL/RECOVERY tests, long-window forecast and clock synchronization.

To stop **only the monitor's schedules**:

```bash
sudo systemctl disable --now syslog-monitor.timer syslog-summary.timer
```

This does not stop rsyslog or AMA. To remove a fresh installation, review `scripts/uninstall.sh` first; preserve secrets and state and restore backups as needed. Do not delete `/data/syslog` or `/data/rsyslog-queue`.
