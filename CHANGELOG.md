# Changelog

All notable changes to **ubuntu-syslog-teams-monitor** are documented here.
The project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) conventions and uses [Semantic Versioning](https://semver.org/) for published releases.

> **Release-history note:** The initial monitoring engine, advanced checks, daily Teams summary, and repository consolidation were developed as separate iterations before formal GitHub releases. They are grouped under the proposed **v0.1.0 baseline** rather than presented as separate historical Git tags. Release labels and dates below are proposed until the corresponding commits are tagged and GitHub releases are published. Local unit tests do not constitute production validation.

## [Unreleased]

### Planned
- Validate source-specific matching against representative FortiGate, WatchGuard, VMware ESXi, and vCenter messages.
- Evaluate rsyslog `impstats` for authoritative queue depth and message-processing statistics.
- Add optional end-to-end Microsoft Sentinel source-ingestion validation.
- Improve sustained CPU/load anomaly detection and external host-availability monitoring.

## [0.2.0] - Proposed: Per-device source-health monitoring

### Added
- Optional `src/source_health.py` module for individual device-health checks from local syslog archives.
- Configurable archive aliases and unique device-matching patterns, including multiple devices sharing an archive.
- Per-device warning and critical inactivity thresholds.
- Incremental reads of newly appended archive data, with persistent offsets and file rotation/truncation detection.
- `source:*` status integration with existing Teams state-change alerts, recovery notifications, and daily summaries.
- Unit tests for initial baseline, new arrivals, inactivity, recovery, and rotation.

### Configuration and migration
- Add the `source_health` object to `config/config.example.json` and the deployed `/etc/syslog-teams-monitor/config.json`.
- Copy `src/source_health.py` to the installed application directory and integrate the module call and state persistence into `src/monitor.py`.
- Preserve existing disk, service, queue, rotation, and summary settings; do **not** replace the entire JSON configuration.
- Keep `source_health.enabled=false` until real archive paths and unique identifiers have been verified.
- Back up the deployed configuration and state, stop only the monitoring timer, install the update, run unit tests and a dry run, then restart the timer.

### Known limitations
- Local archive observations do not prove delivery to Microsoft Sentinel.
- Large files can exceed the configured bounded scan window; incomplete scanning is reported as a warning.
- Rotation between monitoring polls can hide messages. Quiet HA standby devices require source-specific thresholds.
- Production collector and Teams notification behavior remain to be validated.

## [0.1.0] - Proposed: Consolidated initial GitHub baseline

### Core monitoring (original iteration)
- Python 3 collector monitoring with JSON configuration.
- OS and syslog data filesystem utilization checks, defaulting to 80% warning and 90% critical.
- rsyslog and optional Azure Monitor Agent (AMA) service-state monitoring.
- CPU and memory checks.
- Microsoft Teams Workflows Adaptive Card notifications, alert state tracking, and recovery messages.

### Advanced server monitoring (subsequent iteration)
- Inode utilization monitoring.
- Approximate disk time-to-full forecasts using net available-space decline.
- Optional persistent queue-directory size and growth checks.
- Optional systemd logrotate execution checks.
- Optional local archive-file freshness checks.
- Five-minute systemd monitoring timer.

### Daily reporting (subsequent iteration)
- Daily Microsoft Teams health snapshot at 08:00 Asia/Hong_Kong.
- Daily-summary scheduling and duplicate-send prevention.
- Configurable enablement of daily reports.

### GitHub consolidation (subsequent iteration)
- Unified `src/monitor.py` monitoring and summary engine.
- `config/config.example.json`, systemd service/timer units, and installation/rollback scripts.
- `README.md`, `docs/DEPLOYMENT.md`, unit tests, and GitHub Actions CI checks.
- Secret webhook URL stored outside the repository in a root-restricted environment file.

### Migration from pre-repository packages
- Previous script path: `/usr/local/bin/syslog_monitor.py`.
- Unified script path: `/usr/local/lib/syslog-teams-monitor/monitor.py`.
- Previous config path: `/etc/syslog-monitor/config.json`.
- Unified config path: `/etc/syslog-teams-monitor/config.json`.
- Previous state directory: `/var/lib/syslog-monitor/`.
- Unified state directory: `/var/lib/syslog-teams-monitor/`.
- Back up existing config/state and disable old monitoring timers before enabling unified timers, to avoid duplicate notifications.
- Migrate settings into the new schema instead of overwriting the unified JSON with an older config.

### Known limitations
- Queue-directory size is not authoritative rsyslog queue depth; memory-only queues are not represented.
- Archive freshness does not establish per-device log arrival or successful Sentinel ingestion.
- CPU is a short sample, not a sustained-load average.
- Log rotation monitoring targets a configured systemd service; custom cron rotation requires separate handling.
- The daily summary is a point-in-time snapshot, not a 24-hour statistical aggregate.
- A collector that is offline cannot send its own alerts; independent availability monitoring is recommended.
- This is a reference implementation and requires production-specific validation.

---

## Release process

1. Create an annotated tag for the **actual current baseline commit** (`v0.1.0`) before merging per-device source health.
2. Publish a GitHub release for that tag with the v0.1.0 section above.
3. Merge the source-health update through a pull request after CI and manual review.
4. Validate configuration migration, dry-run output, Teams test delivery, and recovery behavior.
5. Tag and publish `v0.2.0` only when the updated code is merged and validated.

Do not create historical tags for earlier iterations unless those exact code states exist as commits.
