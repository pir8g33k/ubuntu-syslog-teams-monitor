# Ubuntu Syslog Collector Monitor for Microsoft Teams

A lightweight, configuration-driven Python 3 health monitor for Ubuntu syslog collectors. It checks collector health and sends notifications to Microsoft Teams through a Teams Workflow webhook. It **does not replace rsyslog, Azure Monitor Agent (AMA), or Microsoft Sentinel ingestion validation**.

> **Latest release:** `v0.3.0-rc.2` (prerelease). Ubuntu deployment and Teams Workflow delivery have been demonstrated. Full production acceptance is still pending the checks below.

## Capabilities

- System health: Linux 1-minute load divided by CPU cores (not CPU utilization), memory, disk capacity, inode usage, and short-window disk-full forecasts.
- Service status: rsyslog and Azure Monitor Agent, with service-check timeouts.
- Queue directory: disk usage and growth of a configured rsyslog queue directory. This is **not** authoritative in-memory or disk-assisted rsyslog queue depth.
- Optional per-device source health: incremental checks of local log archives; this does **not** confirm Sentinel ingestion.
- Teams Workflow notifications, application connectivity tests, state persistence, and daily health summary.
- systemd service/timer scheduling for periodic checks and the daily summary.

## Project layout

| Location | Purpose |
|---|---|
| `src/` | Python monitoring application |
| `config/` | Example configuration; review before deployment |
| `scripts/` | Installation and supporting scripts |
| `systemd/` | Service and timer definitions |
| `tests/` | Automated tests |
| `docs/` | Installation, operations, security and troubleshooting guides |
| `release/` | Version-specific release notes |
| `CHANGELOG.md` | Change history |

Customer-specific deployment evidence belongs in a restricted local folder and must not be committed to this public repository. The local `clients/` directory is ignored by Git, but `.gitignore` is not a security boundary.

## Quick start

1. Review [deployment documentation](docs/DEPLOYMENT.md) and the installation scripts before running them on an existing syslog collector.
2. Review the example configuration in `config/` and adapt filesystem paths, thresholds, service checks, and optional source-health settings.
3. Configure a Teams Workflow trigger and store its URL in a root-readable-only environment file. Never commit or print the URL.
4. Install and enable the monitoring service and timers using the documented deployment procedure.
5. Run an application-level Teams test, check the delivered card, and inspect systemd timer status and service logs.
6. Validate normal, warning, critical, recovery and failed-delivery behavior in a controlled test before production acceptance.

**Important:** Do not copy sample settings blindly onto a production collector. In particular, check the actual `/data` mount, archive paths, rsyslog queue directory and whether AMA is expected to run.

## Example production monitoring configuration

A verified deployment used the following queue-monitoring section in `/etc/syslog-teams-monitor/config.json`:

```json
"queue": {
  "enabled": true,
  "path": "/data/rsyslog-queue",
  "size_gib": [5, 10],
  "growth_gib_per_hour": [1, 3]
}
```

These values are **example warning/critical monitoring thresholds**, not rsyslog capacity limits. A queue of approximately 2.4 MiB displays as `0.00 GiB` when rounded to two decimal places.

Configuration and secret paths may differ by installation; confirm the paths used by your deployed application rather than assuming the examples are universal.

## Operational checks

On the collector:

```bash
systemctl list-timers --all | grep -E 'syslog-(monitor|summary)'
systemctl status syslog-monitor.timer syslog-summary.timer --no-pager
sudo journalctl -u syslog-monitor.service -n 50 --no-pager
timedatectl status
sudo du -sh /data/rsyslog-queue
```

The timer list establishes scheduling, **not** successful alert delivery. Check Teams cards and service logs separately. Queue disk usage does not prove end-to-end forwarding to Sentinel.

## Validation status for v0.3.0-rc.2

**Demonstrated in an Ubuntu 24.04.4 LTS deployment:**

- Nine automated tests and Ubuntu GitHub Actions checks reported passing.
- Monitor application and five-minute systemd timer executed.
- Teams Workflow connectivity and application-generated Adaptive Card delivery succeeded.
- Manually triggered daily health summary arrived in Teams.
- Queue path and filesystem usage were checked; secret file had `600 root:root` permissions.

**Still outstanding:**

- Confirm naturally scheduled 08:00 HKT daily summary delivery.
- Validate WARNING, CRITICAL and RECOVERY transitions and Teams delivery failures.
- Resolve `System clock synchronized: no` where observed.
- Confirm revocation of the old exposed Workflow webhook.
- Complete sustained production monitoring and acceptance.

These results describe one tested deployment and do not guarantee identical behavior elsewhere.

## Known limitations

- CPU metric is Linux load per core, not actual CPU utilization.
- Rotation monitoring may report `UNKNOWN` and is not yet production-validated.
- Queue-directory size is not authoritative rsyslog queue depth.
- Source-health checks local archives, not Microsoft Sentinel ingestion.
- Daily summary is a point-in-time snapshot, not a rolling 24-hour report.

## Documentation

- [Deployment guide](docs/DEPLOYMENT.md)
- [Teams Workflow security](docs/TEAMS-WORKFLOWS-SECURITY.md)
- [Queue troubleshooting](docs/QUEUE-TROUBLESHOOTING.md)
- [v0.3.0-rc.2 release notes](release/RELEASE_NOTES_v0.3.0-rc.2.md)
- [Changelog](CHANGELOG.md)

Other deployment and operations guides may be present under `docs/`; verify their filenames in the checked-out version.

## Security

Keep Workflow URLs, credentials, real customer identifiers, and production configuration out of the public repository. Use least-privilege access, review Workflow owners and connections, and rotate any exposed webhook. Never treat `.gitignore` as encryption or access control.

## Release status

`v0.3.0-rc.2` remains a **prerelease**. The release tag identifies its original code snapshot; subsequent documentation updates do not change the tagged code.

## License

See [LICENSE](LICENSE).
