# Ubuntu Syslog Teams Monitor (reconstructed candidate v0.2.0)

Linux-only Python 3 reference implementation for Ubuntu syslog collectors. Covers disk and inode usage, memory, load-per-core proxy, rsyslog and optional AMA service state, optional queue-directory usage and growth, archive freshness, disk growth forecast, per-device archive inactivity, Teams Workflows state-change/recovery cards, and daily 08:00 HKT snapshot.

**Not byte-for-byte identical to prior v2.** Reconstructed from chat requirements because the original source was unavailable. Do not overwrite the GitHub repository or publish a release until diff and Ubuntu/Teams validation are complete.

See [deployment](docs/DEPLOYMENT.md), [migration](docs/MIGRATION.md), and [limitations](docs/LIMITATIONS.md).
