# Teams Workflows Integration and Security Verification

This guide describes the monitor's actual installed configuration format and a safe validation procedure. **Do not commit real webhook URLs, tenant details, customer names or screenshots.**

## Configuration contract

The installed `monitor.py` reads `ROOT / "teams.env"` directly. In the standard installation where `ROOT` is the script directory, this is `/usr/local/lib/syslog-teams-monitor/teams.env`. Confirm `ROOT` in your installed version before writing. The required key is `TEAMS_WORKFLOW_URL=`. No systemd `EnvironmentFile` is required for this implementation. The application sends an Adaptive Card using HTTPS POST.

The repository documentation previously mentioned `/etc/syslog-teams-monitor/teams.env`; do not use that path unless the application has been explicitly configured to read it.

## Secure setup

1. Create a Teams Workflow using the **Send webhook alerts to a channel** template and choose an authorized destination. Add a backup co-owner. Prefer an authentication model permitted by your organization.
2. Copy the URL to an approved secret store. Treat the URL as a credential. Never put it on a command line, in Git or in logs.
3. On the collector, enter it without echoing:

```bash
read -r -s -p 'Teams Workflow URL: ' WEBHOOK_URL; echo
```

4. On a **new installation only**, after confirming the file does not exist and the installation directory is correct:

```bash
test ! -e /usr/local/lib/syslog-teams-monitor/teams.env || { echo 'File already exists; stop and review'; false; }
umask 077
printf 'TEAMS_WORKFLOW_URL=%s\n' "$WEBHOOK_URL" | sudo install -m 600 -o root -g root /dev/stdin /usr/local/lib/syslog-teams-monitor/teams.env
unset WEBHOOK_URL
sudo stat -c '%a %U:%G %n' /usr/local/lib/syslog-teams-monitor/teams.env
```

Expected permissions: `600 root:root`. For existing installations, update under change control without printing or overwriting other settings. Avoid `set -x`.

5. Test the actual application:

```bash
sudo /usr/local/lib/syslog-teams-monitor/monitor.py --test-teams
```

Confirm the new **Syslog Monitor Test** card arrives in the designated channel. A 2xx HTTP response alone proves only request acceptance, not delivery.

## Verification without exposing secrets

```bash
sudo stat -c '%a %U:%G %n' /usr/local/lib/syslog-teams-monitor/teams.env
systemctl list-timers --all | grep -E 'syslog-(monitor|summary)'
sudo journalctl -u syslog-monitor.service -n 30 --no-pager
sudo journalctl -u syslog-summary.service -n 30 --no-pager
```

Review journal output for secrets before sharing. Keep `teams.env` out of Git with `*.env` in `.gitignore`; inspect all reachable history and run a dedicated secret scanner. If an old webhook was exposed, revoke or disable its old Workflow and verify it cannot trigger messages. Do not assume generating a new URL revokes the old one.

## Security acceptance checklist

- [ ] Webhook URL stored in protected file; no copies in repository, shell history or logs.
- [ ] Workflow ownership, co-owners, connector permissions and authentication reviewed.
- [ ] Previously exposed URLs revoked and confirmed inactive.
- [ ] System clock reports synchronized (`timedatectl status`).
- [ ] Application directory and script root-owned, not writable by unprivileged users.
- [ ] Sudo access approved and audited; minimize unrestricted administration.
- [ ] Five-minute monitor and daily summary observed at their natural scheduled times.
- [ ] WARNING, CRITICAL, RECOVERY and delivery-failure paths validated without disrupting log collection.

**Scope:** This monitoring solution does not prove Microsoft Sentinel ingestion health or replace rsyslog/AMA monitoring and maintenance.
