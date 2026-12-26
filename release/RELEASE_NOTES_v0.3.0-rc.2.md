# v0.3.0-rc.2 - Ubuntu Syslog Teams Monitor Hardening

## Summary

Hardening update to the consolidated Ubuntu Syslog Teams Monitor. Subsequent deployment validation has demonstrated the monitor and Teams Workflow integration on Ubuntu 24.04.4 LTS; this does not change the code associated with the release tag.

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
- Ubuntu 24.04.4 LTS monitoring deployment and five-minute timer execution were demonstrated.
- Teams Workflow connectivity, application-generated test card, and manually triggered daily summary delivery were demonstrated.
- Queue monitoring was checked against `/data/rsyslog-queue`: approximately 2.4 MiB in four files, displayed as `0.00 GiB` after rounding. Monitoring thresholds were 5/10 GiB size and 1/3 GiB/h growth.
- The deployed Teams secret file was confirmed as `600 root:root`.

### Outstanding validation

- Naturally scheduled 08:00 HKT daily summary delivery.
- WARNING, CRITICAL and RECOVERY transition tests.
- Teams Workflow failure-handling test.
- System clock synchronization (`System clock synchronized: no` was observed).
- Revocation of the previously exposed webhook URL.
- Sustained production acceptance testing.

## Known limitations

- CPU monitoring uses Linux load per core rather than actual CPU utilization.
- Rotation monitoring still reports UNKNOWN.
- Queue-directory size is not authoritative rsyslog queue depth.
- Per-device source health monitors local archives, not Sentinel ingestion.
- Daily summary is a snapshot rather than a rolling 24-hour report.

## Release status

**Prerelease only.** Ubuntu deployment and Teams Workflow delivery have been demonstrated, but full production validation remains required.
