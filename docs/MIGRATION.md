# Migration notes

The original GitHub commit `3c17c79` is the known user-reported baseline containing staged source-health files, but `src/monitor.py` did not yet reference that module. This reconstruction is a **new implementation**, not a verified patch against that commit.

- Preserve your original Git branch and state; use a new branch for comparison.
- The installed layout remains `/usr/local/lib/syslog-teams-monitor/` and `/etc/syslog-teams-monitor/`.
- Copy values from your existing JSON rather than replacing verified customer paths with examples.
- `source_health.enabled` defaults to false; device identifiers must be unique in each archive.
- Only tag `v0.2.0` after diff review, Linux tests and Teams validation.

## Current release line
The existing v0.2.0 tag is historical. Do not recreate or move it. The published v0.3.0-rc.1 is a prerelease; apply rc.2 hardening on a feature branch and validate before tagging.
