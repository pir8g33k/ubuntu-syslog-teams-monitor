# Changelog

## Unreleased - reconstructed candidate

### Added
- Integrated per-device archive monitoring with source-specific silence thresholds, recovery state, rotation detection, and scan backlog safeguards.
- Ubuntu server checks, Teams state-change notifications, daily 08:00 HKT snapshot, systemd services/timers, installer, and tests.

### Changed
- Rebuilt source from conversation requirements; **not identical to the original v2 implementation**.

### Known gaps
- Rotation status adapter and true CPU utilization sampling require further implementation.
- No production Ubuntu or Teams Workflows validation.

## Historical milestones (descriptive, not Git tags)
- Initial OS, rsyslog, AMA and Teams monitoring.
- Advanced queue, disk forecast, inode, rotation and archive checks.
- Daily Teams health summary.
- Consolidated GitHub layout and documentation.
- Per-device source-health update committed in `3c17c79` but not integrated into `monitor.py` at that point.

## v0.3.0-rc.2 candidate (unreleased)
- Fail closed on missing or invalid configuration.
- Distinguish missing queue directories and service-check timeouts.
- Advance bounded source scans across multiple runs while reporting UNKNOWN during backlog.
- Persist scan progress when Teams delivery fails, without acknowledging undelivered alerts.
- Add regression tests for these scenarios.
