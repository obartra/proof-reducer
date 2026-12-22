"""Independent source check for a deletion certificate. No Lean verdict here."""
import hashlib
import json
from pathlib import Path
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_source(original, output, claim):
    if digest(original) != claim["original_sha256"]:
        raise ValueError("original hash mismatch")
    start = 0
    kept = bytearray()
    for left, right in claim["deleted_bytes"]:
        if type(left) is not int or type(right) is not int or not start <= left < right <= len(original):
            raise ValueError("invalid deletion interval")
        kept.extend(original[start:left])
        start = right
    kept.extend(original[start:])
    if kept != output:
        raise ValueError("output differs from the specified deletions")
    if digest(output) != claim["output_sha256"]:
        raise ValueError("output hash mismatch")


def sources(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("expected a source directory")
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("symlink in source snapshot")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path
        elif not path.is_dir():
            raise ValueError("unexpected source entry")
    return result


def verify_patch_output(original, applied, files):
    before, after = sources(original), sources(applied)
    if not files or set(before) != set(after) or set(before) != set(files):
        raise ValueError("patch file inventory mismatch")
    for name, row in files.items():
        if row["deleted_bytes"] and not name.endswith(".lean"):
            raise ValueError("non-Lean file changed")
        verify_source(before[name].read_bytes(), after[name].read_bytes(), row)


if __name__ == "__main__":
    try:
        source, output, manifest = map(Path, sys.argv[1:])
        verify_patch_output(source, output, json.loads(manifest.read_text())["files"])
    except (ValueError, KeyError, OSError, TypeError) as exc:
        sys.exit(f"FAIL: deletion check: {exc}")
    print("PASS: deletions only")
