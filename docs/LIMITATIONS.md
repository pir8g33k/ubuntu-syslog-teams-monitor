# Known limitations

- Not byte-identical to earlier v2 code; original sources unavailable.
- CPU check uses one-minute load / cores, not true CPU utilization.
- Rotation check reports UNKNOWN until a reliable last-run adapter is implemented.
- Queue directory size is not rsyslog queue depth; use impstats for authoritative metrics.
- Device matching uses regex over newly appended complete lines; a shared archive requires unique patterns.
- When scan backlog exceeds the configured cap, source status becomes UNKNOWN instead of false CRITICAL.
- If an archive is silent from the beginning, no last-seen baseline exists, so status stays UNKNOWN.
- Source-health checks do not prove Sentinel ingestion or source network connectivity.
- Teams Workflows payload acceptance depends on the actual workflow configuration.
- Daily summary is a snapshot, not a 24-hour aggregation.
- Production deployment and Teams delivery are untested.

- Source timestamps represent local observation time, not original device event time.
- Teams delivery is not durable: a process crash or repeated webhook failure can still lose notifications; delivery retries require operational validation.
- Source scanning reports UNKNOWN while catching up; tune the cap to exceed sustained log growth.
