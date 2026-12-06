import hashlib
from pathlib import Path
import tempfile
import unittest

from backup_usb import RELATIVE_BACKUP, find_backup, preserve_backup
from cfg_check import PREFIX


class USBBackupTests(unittest.TestCase):
    def test_find_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            volume = Path(tmp)
            source = volume / RELATIVE_BACKUP
            source.parent.mkdir()
            payload = PREFIX + b"fixture"
            source.write_bytes(payload)
            self.assertEqual(find_backup(volume), source)
            dest = volume / "copy.cfg"
            self.assertEqual(preserve_backup(source, dest), hashlib.sha256(payload).hexdigest())
            self.assertEqual(dest.read_bytes(), payload)
            self.assertEqual(source.read_bytes(), payload)
            self.assertEqual(dest.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                preserve_backup(source, dest)

    def test_no_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(find_backup(tmp))

    def test_invalid_header_no_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp) / "bad.cfg", Path(tmp) / "copy.cfg"
            source.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                preserve_backup(source, dest)
            self.assertFalse(dest.exists())

    def test_reject_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            volume = Path(tmp)
            source = volume / RELATIVE_BACKUP
            source.parent.mkdir()
            target = volume / "target.cfg"
            target.write_bytes(PREFIX)
            source.symlink_to(target)
            with self.assertRaises(ValueError):
                find_backup(volume)

    def test_unmounted_volume(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                find_backup(Path(tmp) / "missing")


if __name__ == "__main__":
    unittest.main()
