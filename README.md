# Kage CTF — Red Team Lab pack

A RONIN66-style capture-the-flag (red-team) lab. Three lab "classes" (Tanto / Katana /
Shogun), flags behind real privilege boundaries, salted-hash scoring, badges, and a
leaderboard.

It **runs on** the VMs and the deliberately-misconfigured `kage.lab` directory built by
the sibling **kage-security-simrange** lab — that repo is the Defender (blue-team)
range; this one is the offensive CTF layer on top. They're kept separate on purpose.

## Prerequisite
Build the **kage-security-simrange** lab first and run its `11-Populate-AD.ps1` — the
CTF flags sit behind the AD misconfigs that script plants (weak shared password,
`svc-sql` SPN, `svc-backup` AS-REP, `helpdesk01` in Account Operators). This repo adds
no VMs of its own; it seeds flags and scores onto that running range.
Assumed layout: both repos side by side under `D:\ClaudeRepos\KageSecurity\`.

> **LAB ONLY.** Everything here runs on the isolated `KageLab-NAT` network. The pack
> authors no exploits or malware — only intentional *misconfigurations* (the same
> class `11-Populate-AD.ps1` already seeds) plus flag/scoring plumbing. Every
> objective is solved with published MITRE ATT&CK technique run from the lab's own
> Kali box. Never seed a production directory.

## Files
| File | Purpose |
|---|---|
| `KAGE-CTF-DESIGN.md` | The catalogue: classes, labs, flags, points, badges, intended paths, scoring. Start here. |
| `BUILD-GUIDE.md` | Full step-by-step: per-host misconfig config, seeding, scoring, an operator walkthrough, example output, reset & troubleshooting. |
| `ctf-labs.psd1` | Committed metadata only (hosts, points, plant paths, ATT&CK refs, hints). **No secrets.** |
| `Seed-CtfFlags.ps1` | Run on each target VM; generates fresh flag tokens, plants them behind ACLs, writes hashes. |
| `seed-ctf-flags.sh` | Bash fallback for `KL-LNX01` when `pwsh` isn't installed. |
| `Submit-Flag.ps1` | CLI: validate a flag, update the leaderboard, award badges. `-Show` prints the board. |
| `Kage-CTF-Panel.ps1` | **Web GUI** — localhost scoreboard + flag-submit, same server model/theme as the simrange panel. |
| `ctf-panel.html` | The panel page (token baked in at launch). Matches the simrange panel look. |

## Web scoreboard
```powershell
.\Kage-CTF-Panel.ps1          # opens http://127.0.0.1:8098/?token=...
```
Localhost-only, token-gated (same model as the simrange `KageLab-Panel.ps1`). Serves a
flag-submit box + live leaderboard + a labs grid with per-flag ATT&CK technique, hints
and captured/open state. Flags are validated **server-side** against the salted hashes in
`ctf-flags.local.json` — plaintext never reaches the browser. See `ctf-panel-preview.png`
for how it looks. The CLI `Submit-Flag.ps1` still works; both read the same JSON.

## Quick start
```powershell
# 1. In the simrange repo: build the base lab (scripts 01-30) and run 11-Populate-AD.ps1.
# 2. From THIS repo, on each target (KL-SRV01, KL-DC01, and KL-LNX01 via pwsh or the .sh):
.\Seed-CtfFlags.ps1
# 3. Consolidate each host's ctf-flags.local.json onto your scoring host, then checkpoint
#    with the simrange's host script (sibling repo):
..\..\kage-security-simrange\scripts\90-Lab-Checkpoint.ps1 -Action Checkpoint -Name 02-ctf-seeded
# 4. Operate from KL-ATK01. Submit:
.\Submit-Flag.ps1 -Operator <handle> -Flag 'KAGE{...}'
.\Submit-Flag.ps1 -Show
```

## Reset a solved box
```powershell
..\..\kage-security-simrange\scripts\90-Lab-Checkpoint.ps1 -Action Revert -Name 02-ctf-seeded -Only KL-SRV01
```

## What's git-ignored
`ctf-flags.local.json` (flag hashes + salt) and `ctf-scores.local.json` (leaderboard)
follow the repo's existing `*.local.json` rule — they never get committed.

See `KAGE-CTF-DESIGN.md §4` for the planned simrange-panel / members-area leaderboard hook.
