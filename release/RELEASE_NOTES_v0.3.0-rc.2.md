# v0.3.0-rc.2 - Ubuntu Syslog Teams Monitor Hardening

## Summary

Hardening update to the consolidated Ubuntu Syslog Teams Monitor.

## Improvements

- Added strict configuration validation.
- Improved missing rsyslog queue-directory handling.
- Added service-check timeout handling.
- Improved bounded incremental source-health scanning.
- Improved state persistence when Teams delivery fails.
- Added regression tests for the corrected behavior.

## Validation

- GitHub Actions passed on Ubuntu.
- Nine automated tests are included in the current suite.
- Production Ubuntu deployment and Teams Workflows delivery remain unverified.

## Known limitations

- CPU monitoring uses Linux load per core rather than actual CPU utilization.
- Rotation monitoring still reports UNKNOWN.
- Queue-directory size is not authoritative rsyslog queue depth.
- Per-device source health monitors local archives, not Sentinel ingestion.
- Daily summary is a snapshot rather than a rolling 24-hour report.

## Release status

Prerelease only. Production validation remains required.