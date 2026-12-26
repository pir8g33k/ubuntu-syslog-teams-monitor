# Ubuntu Syslog Collector Monitor for Microsoft Teams

A lightweight, configuration-driven **Python 3** monitoring solution for Ubuntu syslog collectors receiving FortiGate, WatchGuard, VMware ESXi, vCenter, and other syslog sources. Sends state-change and recovery alerts to **Microsoft Teams Workflows**, plus a daily health snapshot scheduled at **08:00 Asia/Hong_Kong**.

> **Release:** [v0.3.0-rc.1 (prerelease)](https://github.com/pir8g33k/ubuntu-syslog-teams-monitor/releases/tag/v0.3.0-rc.1). This is a reconstructed reference implementation, **not** a production-validated or byte-identical copy of the original v2. Validate paths, behavior, and Teams delivery before enabling timers.

## Features

### Collector health

- OS and syslog data disk alerts: **80% warning, 90% critical** by default.
- Inode and memory thresholds; Linux **one-minute load per core** as a CPU-pressure proxy (not actual CPU utilization).
- rsyslog and optional Azure Monitor Agent (AMA) service-state checks.
- Approximate disk time-to-full forecast from recent free-space decline.
- Optional persistent queue-directory size and growth checks (not authoritative rsyslog queue depth).
- Optional archive-file freshness checks.
- Log rotation configuration; **current reconstructed rotation check reports UNKNOWN**, pending a reliable last-run adapter.

### Per-device source health

- Optional monitoring of individual **FortiGate, WatchGuard, VMware ESXi, vCenter**, or other identifiable sources from local syslog archives.
- Per-device warning/critical inactivity thresholds, recovery detection, and persistent last-seen state.
- Incremental scanning of complete appended lines, including file truncation/rotation handling.
- A bounded scan cap reports **UNKNOWN** if the backlog cannot be safely inspected, rather than falsely declaring a device silent.
- Device matching requires a unique regex pattern in the relevant archive. A device with no observed baseline remains UNKNOWN.

**Scope:** Source-health monitoring proves only matching activity in local archive files. It does **not** prove end-to-end delivery to Microsoft Sentinel, nor does shared-file freshness prove that every device is sending.

### Notifications and automation

- Microsoft Teams Workflows Adaptive Cards for state changes and recovery, without repeat alerts every five minutes.
- Daily Teams health **snapshot** at 08:00 HKT (not a rolling 24-hour aggregate).
- systemd timers, dry-run and Teams test mode, installation and rollback scripts.
- Python standard library only; no automatic restart of rsyslog or AMA and no log deletion.

## Repository structure

```text
ubuntu-syslog-teams-monitor/
├── src/
│   ├── monitor.py                 # Collector checks, state, Teams cards and summary
│   └── source_health.py           # Per-device archive activity checks
├── config/
│   └── config.example.json        # Thresholds, archive paths and source definitions
├── systemd/                      # Five-minute and daily service/timer units
├── scripts/
│   ├── install.sh                 # Installs without enabling timers
│   └── uninstall.sh               # Removes timers; retains configuration and state
├── docs/
│   ├── DEPLOYMENT.md              # Installation and verification
│   ├── MIGRATION.md               # Migration considerations
│   └── LIMITATIONS.md             # Known constraints
├── tests/
│   ├── test_monitor.py
│   └── test_source_health.py
├── .github/workflows/ci.yml       # Ubuntu CI checks
├── release/                       # Release notes
├── CHANGELOG.md
├── README.md
├── LICENSE
└── publish-v0.2.0.ps1            # Historical helper; do not rerun for current RC
```

## Monitoring architecture

```text
FortiGate / WatchGuard / ESXi / vCenter / other syslog sources
                         |
                         v
                Ubuntu rsyslog collector
                  /               \
          Local archives        AMA -> DCR -> Microsoft Sentinel
                  |
          Source-health monitor
                  |
          Microsoft Teams Workflows
```

Collector checks and source-health checks run locally. DCR filtering does not necessarily reduce local archive storage. Use an independent Azure Monitor heartbeat/availability alert and Sentinel ingestion queries to verify end-to-end delivery.

## Quick start (Ubuntu)

### 1. Install, without enabling timers

```bash
sudo bash scripts/install.sh
```

### 2. Configure your environment

```bash
sudo nano /etc/syslog-teams-monitor/config.json
sudo nano /etc/syslog-teams-monitor/teams.env
sudo chmod 600 /etc/syslog-teams-monitor/teams.env
```

Set `TEAMS_WORKFLOW_URL='https://your-workflow-trigger'` in `teams.env`. **Never commit webhook URLs or customer identifiers.** Verify `/data` is the correct mount, archive paths and patterns are accurate, and AMA is expected to be active before enabling its service check.

### 3. Validate JSON and run a safe preview

```bash
python3 -m json.tool /etc/syslog-teams-monitor/config.json >/dev/null
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
```

Dry-run should not send notifications or persist monitoring state. To send an intentional Teams test after the workflow has been configured:

```bash
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --test-teams
```

### 4. Enable only after review

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now syslog-monitor.timer syslog-summary.timer
systemctl list-timers --all | grep syslog
sudo journalctl -u syslog-monitor.service -n 50 --no-pager
```

The five-minute schedule is managed by `syslog-monitor.timer`. The 08:00 HKT schedule is managed by `syslog-summary.timer`; the JSON `send_time` is informational, not the scheduler.

> **Before enabling:** Read [DEPLOYMENT.md](docs/DEPLOYMENT.md), [MIGRATION.md](docs/MIGRATION.md), and [LIMITATIONS.md](docs/LIMITATIONS.md). Verify Teams payload acceptance and archive access. Optional source checks are disabled by default.

## Example per-device configuration

Merge and adapt the following within `config.json` (illustrative paths and identifiers only):

```json
"source_health": {
  "enabled": false,
  "max_bytes_per_file_per_run": 4194304,
  "files": {
    "fortigate": "/data/syslog/fortigate/fgt-raw.log",
    "watchguard": "/data/syslog/watchguard/watchguard.log",
    "esxi": "/data/syslog/vmware/esxi.log",
    "vcenter": "/data/syslog/vmware/vcenter.log"
  },
  "devices": {
    "example-esxi": {
      "enabled": false,
      "file": "esxi",
      "pattern": "\\bexample-esxi\\b",
      "silence_minutes": [120, 360]
    }
  }
}
```

Start with one verified source and establish its normal event frequency. Quiet hosts and HA standby devices may need longer thresholds to avoid false alerts.

## Testing and release status

GitHub Actions runs Python compilation, JSON parsing, shell syntax, and unit tests on Ubuntu. The reconstructed candidate passed **five local unit tests**, but CI passing does not establish original-v2 feature parity, production operation, or Teams delivery.

The published version is **v0.3.0-rc.1**, a prerelease. Historical `v0.1.0` and `v0.2.0` tags both refer to the original baseline commit; do not move or force-update them. See [CHANGELOG.md](CHANGELOG.md) and [release notes](release/RELEASE_NOTES_v0.3.0-rc.1.md).

## Known limitations

- Per-device monitoring inspects local archives only, not Sentinel ingestion or network delivery.
- Queue-directory size is not authoritative queue depth; prefer rsyslog `impstats` when available.
- CPU check uses Linux load per core, not actual CPU utilization.
- Rotation check is not yet a verified last-success monitor and currently reports UNKNOWN.
- Daily summary is a point-in-time snapshot, not a 24-hour report.
- Teams Workflows trigger/authentication and Adaptive Card acceptance require live testing.
- Archive scan caps and source-specific inactivity thresholds require tuning for high-volume or quiet sources.
- Reconstructed implementation has not been production validated; compare behavior with the original baseline before promotion.

## Contributing and license

Contributions and issues are welcome. MIT licensed. Avoid publishing customer-specific identifiers, archive contents, webhook URLs or other tenant secrets.
