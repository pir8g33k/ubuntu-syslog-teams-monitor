# Ubuntu Syslog Collector Monitor for Microsoft Teams

A lightweight, configuration-driven **Python 3** monitoring solution for Ubuntu syslog collectors used with FortiGate, WatchGuard, VMware and Microsoft Sentinel. Sends state-change and recovery alerts to Microsoft Teams **Workflows** and a daily health snapshot at **08:00 Asia/Hong_Kong**.

> **Status:** GitHub-ready reference implementation. Tested locally for syntax and unit-level behavior, not deployed or validated against a production Ubuntu collector or Teams tenant. Configure actual paths before enabling optional checks.

## Features

- OS and syslog data disk alerts: 80% warning, 90% critical by default.
- Inode, CPU, and memory checks.
- rsyslog and optional AMA service state checks.
- Approximate time-to-full forecast from net free-space decline.
- Optional persistent queue-directory size and growth alerts.
- Optional systemd logrotate service execution check.
- Optional archive-file freshness check (proxy for syslog activity, not network packet proof).
- Teams Workflows Adaptive Cards on status changes and recovery, without five-minute repeat spam.
- Daily Teams health summary, 08:00 HKT.
- systemd timers, dry-run, safe test mode, install and rollback scripts.
- No third-party Python dependencies. No automatic restart or log deletion.

## Repository structure

```text
syslog-teams-monitor/
  src/monitor.py                 # Checks, state, Teams cards, daily summary
  config/config.example.json     # Configurable thresholds and paths
  systemd/                       # Five-minute and daily service/timer units
  scripts/install.sh             # Installs but does not enable timers
  scripts/uninstall.sh           # Stops timers; preserves secrets and state
  docs/DEPLOYMENT.md             # Full deployment, validation and rollback
  tests/test_monitor.py          # Local tests
  .github/workflows/ci.yml       # GitHub Actions syntax/tests
  .gitignore
  LICENSE
```

## Quick start

```bash
sudo bash scripts/install.sh
sudo nano /etc/syslog-teams-monitor/config.json
sudo nano /etc/syslog-teams-monitor/teams.env
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
```

**Do not enable timers until you have read [the deployment guide](docs/DEPLOYMENT.md), confirmed paths and tested Teams delivery.**

## Monitoring architecture

Device → rsyslog collector → local archives and/or AMA → DCR → Sentinel.

This tool monitors the **Ubuntu collector**, not the whole end-to-end ingestion pipeline. DCR filtering does not necessarily reduce local archive storage. An independent Azure Monitor heartbeat or availability alert is recommended.

## Known limitations

- Archive freshness does not prove individual firewall log arrival.
- Queue directory size is not authoritative queue depth; use rsyslog `impstats` where available.
- The CPU check is an instantaneous sample, not a sustained-load average.
- Log rotation check requires a systemd service; custom cron rotation needs an adapter.
- The daily summary is a snapshot, not a 24-hour aggregate.
- Teams webhook URL must be configured securely and the Workflows trigger must accept the chosen authentication mechanism.

## Contributing and license

Contributions and issues welcome. MIT licensed. Avoid including tenant secrets or customer-specific identifiers in issues.
