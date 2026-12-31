# Linux Server Hardening with Ansible

> **Project contributors:** Jas Johal (@jasjohal200) and Earlier Contributor (@earlier-contributor). **Original repository:** [earlier-contributor/coding-clinic-problem-2-ansible-hardening](https://github.com/earlier-contributor/coding-clinic-problem-2-ansible-hardening).

A small, reviewable Ansible role that applies a basic security baseline to
Ubuntu/Debian and RHEL-family Linux hosts. It is the kind of repeatable,
check-first change an IT operations or junior DevOps engineer rolls out to a
fleet instead of editing SSH settings by hand on each server.

> **Repository notes:** Earlier commit history is preserved in this repository.
> This portfolio copy includes this README, an offline
> Python validator with tests
> ([`tools/validate_hardening.py`](tools/validate_hardening.py)), CI coverage
> for that validator, and a [troubleshooting guide](docs/TROUBLESHOOTING.md).
> The Ansible role itself comes from the original repository.

## What it does

- Disables root SSH login and password authentication (key-based login only)
- Limits SSH authentication attempts (`MaxAuthTries 3`) and disables X11 and
  TCP forwarding
- Installs and enables **fail2ban** for brute-force protection
- Enables **unattended upgrades** on Debian-family hosts
- Writes SSH settings to a drop-in file
  (`/etc/ssh/sshd_config.d/99-clinic-hardening.conf`) and validates it with
  `sshd -t` before it is accepted
- Restarts SSH **only** when the config actually changes, via a handler
- Is idempotent: re-running it on a host that already matches the baseline
  reports no changes

## Architecture

```mermaid
flowchart LR
  Inventory[inventory.ini] --> Playbook[site.yml]
  Playbook --> Role[linux_hardening role]
  Role --> SSH[SSH drop-in config]
  Role --> Fail2ban[fail2ban service]
  Role --> Updates[unattended upgrades, Debian]
  SSH --> Handler[Restart SSH if config changed]
```

| Path | Purpose |
| --- | --- |
| `site.yml` | Entry point; applies the role to the `linux` group with privilege escalation |
| `inventory.ini.example` | Example inventory using a documentation-range IP; copy and edit locally |
| `roles/linux_hardening/defaults/` | Editable defaults (SSH service name, config path, toggles) |
| `roles/linux_hardening/tasks/` | Package, template and service tasks, split by OS family |
| `roles/linux_hardening/templates/` | The SSH hardening drop-in template |
| `roles/linux_hardening/handlers/` | Restarts SSH only on config change |
| `tools/validate_hardening.py` | Offline checks that the controls are still present (adapted) |
| `tests/test-structure.sh` | Original shell structure check |
| `DESIGN.md` | Original design notes, safety and rollout limits |

## Run it locally (no server needed)

These checks run anywhere with Python 3.12 and never touch a host:

```bash
python3 tools/validate_hardening.py
python3 -m unittest discover -s tools/tests -v
bash tests/test-structure.sh
```

The validator confirms the SSH controls, fail2ban and unattended-upgrades
tasks, the `sshd -t` validation step, the restart handler wiring, and that
the example inventory only uses the `192.0.2.0/24` documentation range, so
nobody runs the playbook against a real machine by accident.

## Preview or apply on a real host

Prerequisites: Ansible (`ansible-core`), a test host you can afford to lock
yourself out of, and a **working SSH key login** first, because this role
turns password authentication off.

```bash
cp inventory.ini.example inventory.ini   # edit host, user; keep inventory.ini out of git
ansible-playbook --syntax-check -i inventory.ini site.yml
ansible-playbook --check --diff -i inventory.ini site.yml   # preview, changes nothing
ansible-playbook -i inventory.ini site.yml                  # apply, on a test host first
```

Run check mode first and read the diff. Apply to one test host, confirm you
can still log in with your key in a second session, then roll out gradually.

## Skills demonstrated

- **IT operations / technical support:** SSH administration, service
  management, patching policy, safe change rollout with check mode and diffs
- **Junior DevOps:** Ansible roles, handlers, templates, idempotency,
  per-OS-family tasks, inventory management, CI syntax and structure checks
- **Security basics:** key-only SSH, brute-force protection, least-surprise
  defaults, config validation before restart

## Troubleshooting

See [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md): locked out after
applying, SSH not restarting, fail2ban not starting, package failures on
RHEL-family hosts, and validator failures.

## Notes and limits

- This is a baseline, not a complete hardening standard. Production use
  should add a staged rollout, a bastion/jump-host path, fail2ban jail
  tuning, and host-specific patch policy. See `DESIGN.md`.
- Never apply it to a host where you only have password access.
