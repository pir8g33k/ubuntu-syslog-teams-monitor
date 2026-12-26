# Queue Monitoring Troubleshooting

## Purpose
The collector health monitor reports filesystem-based rsyslog queue usage and its growth rate. It does **not** measure rsyslog in-memory queue depth or prove Azure Monitor Agent / Microsoft Sentinel forwarding.

## Symptoms
A Teams summary can report:

```text
queue: OK - 0.00 GiB
queue_growth: OK - 0.00 GiB/h
```

These values are rounded to two decimal places. A small nonzero queue can display as `0.00 GiB`. For example, 2.4 MiB is approximately 0.00234 GiB, which rounds to 0.00 GiB. `0.00 GiB/h` likewise does not prove exactly zero bytes of growth.

## Read-only diagnostic sequence

### 1. Locate the deployed configuration

```bash
sudo find /etc /usr/local/lib/syslog-teams-monitor -type f -name config.json -print 2>/dev/null
```

Do not assume the JSON configuration is next to the executable. In one observed deployment it was under `/etc/syslog-teams-monitor/config.json`.

### 2. Check queue settings

```bash
sudo grep -n -i -A 8 -B 3 'queue' /etc/syslog-teams-monitor/config.json
```

Confirm `enabled`, `path`, `size_gib` and `growth_gib_per_hour`. Threshold arrays are warning/critical thresholds, **not rsyslog capacity limits**. Adapt the configuration path to the actual `find` result.

### 3. Measure actual on-disk queue use

Replace the path below with the configured path:

```bash
sudo du -sh /data/rsyslog-queue
sudo find /data/rsyslog-queue -type f | wc -l
sudo stat -c '%a %U:%G %n' /data/rsyslog-queue
```

`du` reports disk blocks used; it may differ slightly from a monitor that sums file sizes. File count alone does not indicate queued message count. Disk-assisted queues may keep small checkpoint files even when caught up.

### 4. Check services and recent errors

```bash
systemctl is-active rsyslog azuremonitoragent
sudo journalctl -u rsyslog -n 50 --no-pager
sudo journalctl -u azuremonitoragent -n 50 --no-pager
```

Review output for confidential content before sharing. Do not restart rsyslog or AMA merely because the displayed queue rounds to zero.

## Interpretation

| Finding | Meaning | Action |
|---|---|---|
| Small nonzero `du`, Teams `0.00 GiB` | Likely rounding | No change solely for display |
| Queue path differs from monitor config | Monitor may measure wrong location | Investigate configuration and change under control |
| Queue grows steadily | Possible downstream delay or high input rate | Inspect rsyslog/AMA errors and disk headroom |
| Queue files absent | May be normal for memory-first operation, or wrong path | Validate rsyslog actual queue configuration |
| `queue_growth: 0.00 GiB/h` | Growth below display precision or zero | Compare repeated measurements over time |

## When to change settings
Only adjust queue thresholds or presentation after confirming the correct path, actual storage use and expected operating pattern. For more readable small queues, consider displaying MiB below 1 GiB in a future code release, with tests. Do not claim this enhancement is already implemented.

## Validation checklist
- [ ] Active config path identified
- [ ] Queue monitoring enabled
- [ ] Queue path matches actual rsyslog queue directory
- [ ] Thresholds understood as alert thresholds
- [ ] Actual disk usage and file count measured
- [ ] Rounding explained
- [ ] No unneeded rsyslog/AMA changes made
- [ ] End-to-end ingestion checked separately when required
