# Validation Record: Ubuntu Syslog Teams Monitor v0.3.0-rc.2

**Environment:** `vhkvprdsyslog01`, Ubuntu 24.04.4 LTS, Python 3.12.3, `Asia/Hong_Kong`. **Evidence date:** 26 Dec 2026 HKT. Source: operator terminal outputs and Teams screenshots. This is a historical snapshot, not a live health guarantee.

| Test | Evidence / result | Status |
|---|---|---|
| Exact release | `git describe --tags --exact-match` returned `v0.3.0-rc.2`, commit `f1571a9` | PASS |
| Python compilation | `python3 -m compileall -q src tests` no errors | PASS |
| Example JSON | `python3 -m json.tool config/config.example.json` no errors | PASS |
| Unit tests | 9 tests completed, `OK` | PASS |
| Baseline services | `rsyslog` and `azuremonitoragent` active | PASS at observation |
| Storage | `/data` ext4 mounted, ~503 GB total; `/` ext4 | PASS at observation |
| Queue path | `/data/rsyslog-queue`, `syslog:adm`, mode 700 | Confirmed |
| Local config | JSON parsed; `source_health.enabled=false` | PASS |
| Pre-install dry-run | OS disk 34.2%, `/data` 1.0%, services active, queue OK | PASS |
| Fresh install | Installer completed; monitor.py and source_health.py installed; timers initially disabled | PASS |
| Installed dry-run | OS disk 34.2%, `/data` 1.1%, memory 17.3%, load/cores 15.9%, services active | PASS |
| Teams test | `Syslog Monitor Test` card at 14:16 HKT | PASS |
| First automatic check | 14:19 service finished successfully, state file created | PASS |
| Second automatic check | 14:24:29 service finished successfully; state file updated | PASS |
| State-change cards | `NEW -> OK` initial checks at 14:19; new forecast/queue-growth checks at 14:24 | PASS |
| Daily timer schedule | Next trigger shown as 27 Dec 2026 08:00 HKT | PASS (scheduled) |
| Manual daily summary | 14:30 service runs succeeded; Teams summary cards received | PASS |
| Naturally scheduled daily summary | No evidence yet of 27 Dec 08:00 run | PENDING |
| WARNING/CRITICAL/RECOVERY | Not simulated | PENDING |
| Teams webhook failure / retry | Not operationally tested | PENDING |
| Long-window forecast | Only short-window estimates observed | PENDING |
| Clock sync | `System clock synchronized: no`, NTP service active | INVESTIGATE |

## Interpretation and caveats

- Three manual summary starts at 14:30 created repeated cards; **not** an automatic timer duplication.
- A 2.4 MiB queue directory displayed as `0.00 GiB` due to rounding.
- Early `forecast:*` values (about 103.6h / 173h and later changing) are not reliable long-term predictions because the sample window was short and log rotation is active.
- `source_health` is intentionally disabled: no individual device silence or end-to-end Sentinel ingestion assurance.
- Passing tests and successful service execution do not prove all future alerts will be delivered.

## Next acceptance gates

1. Observe the first naturally scheduled 08:00 HKT summary exactly once in Teams and verify journal.
2. Validate WARNING, CRITICAL and recovery state transitions on a **test VM** or with mocks.
3. Validate Teams outage/retry behavior and state persistence without exposing secrets.
4. Check clock synchronization and longer storage trends separately.
5. Keep `v0.3.0-rc.2` a prerelease until these are complete.
