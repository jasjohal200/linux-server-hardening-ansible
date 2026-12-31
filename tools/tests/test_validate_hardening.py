import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_hardening import validate_repo  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
COPIED = [
    "site.yml",
    "inventory.ini.example",
    "roles/linux_hardening/tasks/main.yml",
    "roles/linux_hardening/handlers/main.yml",
    "roles/linux_hardening/templates/sshd-hardening.conf.j2",
]


class ValidateHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for relative in COPIED:
            dest = self.root / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / relative, dest)

    def tearDown(self):
        self.tmp.cleanup()

    def test_real_role_passes(self):
        self.assertEqual(validate_repo(self.root), [])
        self.assertEqual(validate_repo(REPO_ROOT), [])

    def test_password_auth_reenabled_is_flagged(self):
        path = self.root / "roles/linux_hardening/templates/sshd-hardening.conf.j2"
        path.write_text(path.read_text().replace(
            "PasswordAuthentication no", "PasswordAuthentication yes"))
        errors = validate_repo(self.root)
        self.assertTrue(any("PasswordAuthentication" in e for e in errors), errors)

    def test_real_inventory_host_is_flagged(self):
        path = self.root / "inventory.ini.example"
        path.write_text(path.read_text().replace("192.0.2.10", "203.0.113.10"))
        errors = validate_repo(self.root)
        self.assertTrue(any("documentation range" in e for e in errors), errors)

    def test_missing_handler_is_flagged(self):
        (self.root / "roles/linux_hardening/handlers/main.yml").write_text("---\n")
        errors = validate_repo(self.root)
        self.assertTrue(any("Restart SSH" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
