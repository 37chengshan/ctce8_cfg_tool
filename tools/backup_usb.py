"""Find and preserve a user-exported F450 USB configuration backup."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil

from cfg_check import inspect_file


RELATIVE_BACKUP = Path("e8_Config_Backup") / "ctce8_ZXHN_F450.cfg"


def find_backup(volume):
    volume = Path(volume)
    if not volume.is_dir():
        raise ValueError("USB volume is not mounted")
    folder = volume / RELATIVE_BACKUP.parent
    candidate = volume / RELATIVE_BACKUP
    if folder.is_symlink() or candidate.is_symlink():
        raise ValueError("Symbolic links are not supported")
    return candidate if candidate.is_file() else None


def preserve_backup(source, destination):
    source, destination = Path(source), Path(destination)
    if not inspect_file(source):
        raise ValueError("CTCE8 header mismatch")
    # Exclusive creation prevents overwriting an existing backup.
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as output, source.open("rb") as original:
            shutil.copyfileobj(original, output)
        digest = hashlib.sha256()
        with destination.open("rb") as copied:
            for block in iter(lambda: copied.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volume", type=Path, default=Path("/Volumes/DISK_IMG"))
    parser.add_argument("--copy-to", type=Path, help="Optional new local backup file")
    args = parser.parse_args()
    try:
        source = find_backup(args.volume)
        if source is None:
            print("No exported F450 CFG at the expected USB path.")
            print("Use the authorized gateway backup function before retrying.")
            return 1
        print("Expected backup file found.")
        if not inspect_file(source):
            print("CTCE8 first header does not match; source left unchanged.")
            return 1
        print("CTCE8 first header matches (not full integrity verification).")
        if args.copy_to:
            digest = preserve_backup(source, args.copy_to)
            print("Backup copied without overwriting an existing file.")
            print("SHA256:", digest)
    except (OSError, ValueError) as exc:
        print("Backup check could not complete:", type(exc).__name__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
