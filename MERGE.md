# Per-device source health patch for pir8g33k/ubuntu-syslog-teams-monitor

## Merge
1. Copy `src/source_health.py` to repository `src/source_health.py`.
2. Copy `tests/test_source_health.py` to repository `tests/test_source_health.py`.
3. Add only the `source_health` object from `config/source_health.example.json` to the existing `config/config.example.json` (and deployed config). Do not replace the whole JSON file.
4. In `src/monitor.py`, add near the imports:

```python
from source_health import collect_source_health
```

5. In `main()`, immediately after `checks,metrics,history=collect(cfg,prev,now)` and **before** computing `statuses`, add:

```python
source_checks, source_state = collect_source_health(
    cfg.get('source_health', {}), prev.get('source_health', {}), now
)
checks.update(source_checks)
```

6. Replace the final normal-check state save with:

```python
save(args.state, {
    'statuses': statuses,
    'history': history,
    'source_health': source_state,
    'updated': now,
    'last_summary_date': prev.get('last_summary_date')
})
```

The existing alert and recovery logic automatically handles `source:*` checks. The daily summary already includes non-OK checks. Do not update source offsets in summary mode: only normal checks persist them.

## Configure safely
- `source_health.enabled` ships **false**. Verify real archive paths and per-device unique identifiers before enabling.
- The sample names and paths are placeholders. For FortiGate, use a unique `devid` or hostname value from a sanitized raw line, not a generic regex that matches multiple devices.
- Each `silence_minutes` pair is `[warning, critical]`. Tune quiet HA standby and VMware sources independently.
- The first run starts at EOF to avoid treating historical logs as current. Wait for fresh logs after baseline.
- High-volume files exceeding the bounded scan window produce a warning, not a false silence verdict.
- File rotation between polls may still hide messages. This is local archive observation, **not** proof of successful Sentinel ingestion or packet arrival.

## Test
```bash
python3 -m py_compile src/monitor.py src/source_health.py
python3 -m unittest discover -s tests -v
python3 -m json.tool config/config.example.json >/dev/null
```

On Ubuntu, stop only the monitor timer, install updated files, validate with `--dry-run`, and restart the timer:

```bash
sudo systemctl stop syslog-monitor.timer
sudo install -m 755 src/monitor.py /usr/local/lib/syslog-teams-monitor/monitor.py
sudo install -m 644 src/source_health.py /usr/local/lib/syslog-teams-monitor/source_health.py
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --dry-run
sudo systemctl start syslog-monitor.timer
```

Do not stop rsyslog or AMA or fill disks to test. Keep customer identifiers and webhook URLs out of the public repository.
