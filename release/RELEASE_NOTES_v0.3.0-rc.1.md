# v0.3.0-rc.1 - Consolidated Ubuntu Syslog Teams Monitor (Release Candidate)

## Summary
Consolidated reference implementation for Ubuntu syslog collector health monitoring, Microsoft Teams Workflows notifications, daily health snapshots and optional per-device source-health checks.

## Included capabilities
- OS and syslog data disk usage, inode usage, memory and Linux load-per-core monitoring.
- rsyslog and optional Azure Monitor Agent service checks.
- Optional persistent queue-directory size/growth and archive-file freshness monitoring.
- Disk free-space trend and estimated time-to-full.
- Optional per-device archive activity checks for FortiGate, WatchGuard, VMware ESXi and vCenter using unique regex patterns.
- Warning, critical and recovery state-change Teams Adaptive Cards; daily summary scheduled at 08:00 Asia/Hong_Kong.
- JSON configuration, systemd timers, installer/rollback scripts, tests, and deployment notes.

## Configuration and migration
- Existing installed configuration and Teams secrets must be backed up and preserved.
- Verify `/data` mount, archive paths, source patterns, queue path, and AMA expected state before enabling checks.
- `source_health.enabled` defaults to false until verified; per-device monitoring reads local archives, not Sentinel ingestion.
- See `docs/MIGRATION.md` and `docs/LIMITATIONS.md` in the reconstructed package.

## Validation status and limitations
- Reconstructed package passed five local Python unit tests, Python compilation, JSON parsing and shell syntax checks.
- No production Ubuntu deployment or Teams Workflows delivery test was completed.
- This is not byte-identical to the original v2 implementation. Original v2 documentation and logic were substantially longer.
- CPU check uses Linux load per core rather than actual CPU utilization.
- Rotation check reports UNKNOWN pending a reliable execution-time adapter.
- Queue directory size is not authoritative rsyslog queue depth.
- A daily summary is a snapshot, not a rolling 24-hour report.

**Publication gate:** Do not mark as stable or publish a final release until GitHub Actions, feature-parity review and Ubuntu/Teams testing are complete. Consider a prerelease (`--prerelease`) if publishing now.
