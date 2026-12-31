import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import install


SKILL = Path(__file__).resolve().parents[1] / "skills" / "travel-planner"
FILES = ("SKILL.md", "references/decisions.md", "references/templates.md")


def contents(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def snapshot(root):
    return {
        p.relative_to(root): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
        for p in root.rglob("*")
    }


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "repo" / "skills" / "travel-planner"
        self.target = self.root / "client" / "skills" / "travel-planner"
        self.backups = self.target.parent.parent / ".travel-planner-backups"
        shutil.copytree(SKILL, self.source)

    def apply(self, action):
        return install.apply(self.source, self.target, action)

    def make_release(self, version="1.2.0"):
        for name in FILES:
            path = self.source / name
            path.write_bytes(path.read_bytes() + f"\nRelease {version}\n".encode())
        files = {name: hashlib.sha256((self.source / name).read_bytes()).hexdigest()
                 for name in FILES}
        (self.source / "manifest.json").write_text(
            json.dumps({"version": version, "files": files}), encoding="utf-8"
        )

    def assert_read_only(self, action, expected):
        before = snapshot(self.root)
        self.assertEqual(self.apply(action), expected)
        self.assertEqual(snapshot(self.root), before)

    def assert_rejected(self, *actions):
        for action in actions:
            with self.subTest(action=action):
                before = snapshot(self.root)
                with self.assertRaises((ValueError, OSError)):
                    self.apply(action)
                self.assertEqual(snapshot(self.root), before)

    def assert_upgraded(self, previous):
        self.assertEqual(self.apply("update"), "updated")
        self.assertEqual(contents(self.target), contents(self.source))
        copies = [p for p in self.backups.iterdir() if p.is_dir()]
        self.assertEqual(len(copies), 1)
        self.assertEqual(contents(copies[0] / "previous"), previous)
        self.assert_read_only("check", "current")
        self.assert_read_only("update", "current")

    def test_install_and_repeat_without_writes(self):
        self.assert_read_only("check", "missing")
        self.assertEqual(self.apply("install"), "installed")
        self.assertEqual(contents(self.target), contents(self.source))
        self.assert_read_only("check", "current")
        self.assert_read_only("install", "current")
        self.assert_read_only("update", "current")

    def test_unknown_same_name_is_never_overwritten(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_bytes(b"Unrelated skill")
        self.assert_rejected("install", "check", "update")

    def test_migrate_exact_legacy_copy(self):
        shutil.copytree(self.source, self.target)
        (self.target / "manifest.json").unlink()
        previous = contents(self.target)
        hashes = {name: hashlib.sha256((self.target / name).read_bytes()).hexdigest()
                  for name in FILES}
        with mock.patch.object(install, "LEGACY", hashes):
            self.assertEqual(install.verify(self.target), "0.0.0")
            self.assert_read_only("check", "available")
            self.assert_upgraded(previous)

    def test_update_keeps_local_preferences_outside_skill(self):
        self.apply("install")
        pref = self.root / ".travel-planner" / "preferences.json"
        pref.parent.mkdir()
        pref.write_text(json.dumps({"platforms": {"携程": True, "小红书": False}}), encoding="utf-8")
        before = pref.read_bytes()
        self.make_release()
        self.assert_read_only("check", "available")
        self.assertEqual(self.apply("update"), "updated")
        self.assertEqual(pref.read_bytes(), before)
        self.assertNotIn("preferences.json", [p.name for p in self.target.rglob("*")])

    def test_modified_legacy_is_not_adopted(self):
        shutil.copytree(self.source, self.target)
        (self.target / "manifest.json").unlink()
        (self.target / "references/templates.md").write_bytes(b"Local changes")
        self.assert_rejected("install", "check", "update")

    def test_version_conflict_and_downgrade_do_not_overwrite(self):
        self.apply("install")
        for version in ("1.1.0", "1.0.0"):
            self.make_release(version)
            self.assert_rejected("check", "update")

    def test_unmanaged_files_are_preserved(self):
        self.apply("install")
        self.make_release()
        (self.target / "my-notes.md").write_bytes(b"local notes")
        self.assert_rejected("check", "update")

    def test_damaged_source_is_rejected_before_install_and_update(self):
        path = self.source / "references/decisions.md"
        original = path.read_bytes()
        path.write_bytes(b"Corrupt")
        self.assert_rejected("install")
        path.write_bytes(original)
        self.apply("install")
        self.make_release()
        path.unlink()
        self.assert_rejected("check", "update")

    def test_damaged_target_is_preserved(self):
        self.apply("install")
        self.make_release()
        (self.target / "references/templates.md").write_bytes(b"Local changes")
        self.assert_rejected("install", "check", "update")

    def test_invalid_manifest_is_rejected(self):
        self.apply("install")
        (self.target / "manifest.json").write_bytes(b"{invalid")
        self.assert_rejected("install", "check", "update")

    def test_update_backs_up_previous_release(self):
        self.apply("install")
        previous = contents(self.target)
        self.make_release()
        self.assert_read_only("check", "available")
        self.assert_upgraded(previous)

    def test_failed_verification_restores_previous_release(self):
        self.apply("install")
        previous = contents(self.target)
        self.make_release()
        expected = contents(self.source)
        verify = install.verify

        def fail_after_write(path):
            if path == self.target and contents(path) == expected:
                raise OSError("injected verification failure")
            return verify(path)

        with mock.patch.object(install, "verify", side_effect=fail_after_write):
            with self.assertRaisesRegex(OSError, "injected verification failure"):
                self.apply("update")
        self.assertEqual(contents(self.target), previous)
        self.assert_read_only("check", "available")


if __name__ == "__main__":
    unittest.main()
