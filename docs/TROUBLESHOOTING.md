# Troubleshooting

Common problems with the Linux hardening role, and what to check first.
Adapted for the Jas Johal portfolio version.

## I can no longer log in after applying the role

The role disables password authentication and root login. If your SSH key
was not working before the run, you are locked out of new sessions.

1. Do not close any session that is still connected.
2. Check from that session: `sudo sshd -T | grep -i passwordauthentication`
   and confirm your public key is in `~/.ssh/authorized_keys` with
   permissions `700` on `~/.ssh` and `600` on the key file.
3. If you have no live session, use the cloud console, serial console or
   rescue mode to fix `authorized_keys`, or temporarily remove
   `/etc/ssh/sshd_config.d/99-clinic-hardening.conf` and restart SSH.
4. Before the next run, prove key login works in a second terminal while
   the first stays open.

## Check mode shows changes every run (not idempotent)

Something is drifting the host back, or a package/service task cannot reach
its desired state. Read the `--check --diff` output task by task. Common
causes: another config management tool rewriting the SSH drop-in, fail2ban
failing to start (so it is restarted each run), or unattended-upgrades being
masked by another unit. Fix the cause; do not ignore the diff.

## SSH did not restart after a config change

The handler only runs when the template task reports a change, and only at
the end of the play. If the play failed earlier, handlers may not run.
Check with:

```bash
sudo sshd -t && echo config-ok
sudo systemctl status ssh    # Ubuntu/Debian
sudo systemctl status sshd   # RHEL family
sudo journalctl -u ssh -u sshd --since "10 minutes ago"
```

Also confirm the drop-in is actually included: `sudo sshd -T` prints the
effective settings, which is the ground truth.

## `sshd -t` validation fails during the play

The template task validates before installing, so a bad config should never
land. A failure usually means the host's main `sshd_config` or another
drop-in is already invalid, or a required host key is missing. Run
`sudo sshd -t` on the host and fix the file it names first.

## fail2ban fails to install or start

- Debian family: `sudo apt update` and check for held packages or a broken
  repository before blaming the role.
- RHEL family: fail2ban normally comes from EPEL. If the package is not
  found, enable EPEL or your approved internal repository first.
- Service errors: `sudo systemctl status fail2ban` and
  `sudo journalctl -u fail2ban --since "10 minutes ago"`. A missing log
  path in a jail is a common startup failure.

## Unattended upgrades task is skipped

That is expected on RHEL-family hosts; the task only runs on Debian family
and only when `enable_unattended_upgrades` is true. Check the variable in
`roles/linux_hardening/defaults/main.yml` or your group vars if it is
skipped on Ubuntu.

## Validator fails locally

```bash
python3 tools/validate_hardening.py
```

Each `FAIL:` line names the missing control, for example password
authentication re-enabled in the template, the restart handler renamed, or
a real IP address committed into `inventory.ini.example`. Restore the
control, or update the validator and its tests in the same change if the
baseline is deliberately changing.

## Ansible cannot connect at all

Separate connectivity from the role: test plain SSH first
(`ssh -v user@host`), then `ansible -i inventory.ini linux -m ping`.
Timeouts point at network/security groups; `Permission denied` points at
the user, key or the hardening settings above; Python interpreter errors
usually mean `ansible_python_interpreter` in the inventory is wrong for
that host.
