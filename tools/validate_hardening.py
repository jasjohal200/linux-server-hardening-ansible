#!/usr/bin/env python3
"""Offline checks that the hardening role still contains its controls.

Standard library only, so it runs without Ansible installed. It complements,
and does not replace, `ansible-playbook --syntax-check` and check mode
against a real host.
"""

import re
import sys
from pathlib import Path

REQUIRED_SSHD = {
    "PermitRootLogin": "no",
    "PasswordAuthentication": "no",
    "PubkeyAuthentication": "yes",
    "X11Forwarding": "no",
    "AllowTcpForwarding": "no",
}


def _read(root, relative):
    path = root / relative
    return path.read_text(encoding="utf-8") if path.is_file() else None


def validate_repo(root):
    """Return a list of problems; empty means the checks pass."""
    root = Path(root)
    errors = []

    site = _read(root, "site.yml")
    tasks = _read(root, "roles/linux_hardening/tasks/main.yml")
    handlers = _read(root, "roles/linux_hardening/handlers/main.yml")
    template = _read(root, "roles/linux_hardening/templates/sshd-hardening.conf.j2")
    inventory = _read(root, "inventory.ini.example")

    for name, text in [
        ("site.yml", site),
        ("roles/linux_hardening/tasks/main.yml", tasks),
        ("roles/linux_hardening/handlers/main.yml", handlers),
        ("roles/linux_hardening/templates/sshd-hardening.conf.j2", template),
        ("inventory.ini.example", inventory),
    ]:
        if text is None:
            errors.append(f"missing required file: {name}")
    if errors:
        return errors

    if "linux_hardening" not in site:
        errors.append("site.yml: does not apply the linux_hardening role")
    if "hosts: linux" not in site:
        errors.append("site.yml: expected to target the linux group")

    settings = {}
    for line in template.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            parts = line.split()
            if len(parts) == 2:
                settings[parts[0]] = parts[1]
    for key, expected in REQUIRED_SSHD.items():
        if settings.get(key) != expected:
            errors.append(f"sshd template: {key} must be {expected}")
    tries = settings.get("MaxAuthTries", "")
    if not tries.isdigit() or not 1 <= int(tries) <= 3:
        errors.append("sshd template: MaxAuthTries must be between 1 and 3")

    for needle, label in [
        ("fail2ban", "fail2ban install/service"),
        ("unattended-upgrades", "unattended upgrades"),
        ("sshd -t", "sshd config validation before install"),
        ("notify: Restart SSH", "SSH restart handler notification"),
        ("ansible_facts.os_family", "per-OS-family package handling"),
    ]:
        if needle not in tasks:
            errors.append(f"tasks/main.yml: missing {label}")
    if "name: Restart SSH" not in handlers:
        errors.append("handlers/main.yml: missing 'Restart SSH' handler")

    # The example inventory must never point at a real host by default.
    hosts = re.findall(r"ansible_host=(\S+)", inventory)
    if not hosts or any(not h.startswith("192.0.2.") for h in hosts):
        errors.append(
            "inventory.ini.example: hosts must use the 192.0.2.0/24 "
            "documentation range"
        )

    for yaml_path in sorted(root.rglob("*.yml")):
        if ".git" in yaml_path.parts:
            continue
        if "\t" in yaml_path.read_text(encoding="utf-8"):
            errors.append(f"{yaml_path.relative_to(root)}: tab characters in YAML")

    return errors


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    root = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    errors = validate_repo(root)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        print(f"{len(errors)} problem(s) found")
        return 1
    print("PASS: hardening controls are present and consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
