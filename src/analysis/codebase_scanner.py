"""Report repository disk usage and compare it with the previous scan."""

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


SNAPSHOT_NAME = "codebase_size_snapshot.json"
EXCLUDED_DIRECTORIES = {".git", "__pycache__"}


def scan_codebase(root, snapshot_path=None):
    """Return file sizes in bytes, excluding Git metadata and the scan snapshot."""
    root = Path(root).resolve()
    snapshot = Path(snapshot_path).resolve() if snapshot_path else None
    files = {}

    def raise_walk_error(error):
        raise error

    for directory, directory_names, file_names in os.walk(root, onerror=raise_walk_error):
        directory_names[:] = sorted(
            name for name in directory_names if name not in EXCLUDED_DIRECTORIES
        )
        for name in file_names:
            path = Path(directory, name)
            if path.relative_to(root).parts[0] == ".git":
                continue
            if snapshot is not None and path.resolve() == snapshot:
                continue
            relative_path = path.relative_to(root).as_posix()
            files[relative_path] = path.lstat().st_size

    return files


def compare_scans(current, previous):
    """Compare path-to-size maps and return added, removed, and resized files."""
    current_paths = set(current)
    previous_paths = set(previous)
    return {
        "added": {path: current[path] for path in sorted(current_paths - previous_paths)},
        "removed": {path: previous[path] for path in sorted(previous_paths - current_paths)},
        "resized": {
            path: (previous[path], current[path])
            for path in sorted(current_paths & previous_paths)
            if current[path] != previous[path]
        },
    }


def _format_bytes(size):
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(value) < 1024 or unit == "TiB":
            return f"{value:,.2f} {unit}"
        value /= 1024


def _top_level_sizes(files):
    totals = {}
    for path, size in files.items():
        parts = Path(path).parts
        directory = parts[0] if len(parts) > 1 else "(root)"
        totals[directory] = totals.get(directory, 0) + size
    return totals


def _load_snapshot(snapshot_path):
    try:
        with snapshot_path.open(encoding="utf-8") as snapshot_file:
            data = json.load(snapshot_file)
    except FileNotFoundError:
        return None

    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("files"), dict)
        or not isinstance(data.get("scanned_at"), str)
    ):
        raise ValueError(f"Unsupported or invalid scan snapshot: {snapshot_path}")
    if any(
        not isinstance(path, str)
        or not isinstance(size, int)
        or size < 0
        for path, size in data["files"].items()
    ):
        raise ValueError(f"Snapshot contains invalid file sizes: {snapshot_path}")
    return data


def _save_snapshot(snapshot_path, files):
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": 1,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "files": files,
    }
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=snapshot_path.parent, delete=False
        ) as snapshot_file:
            temporary_path = Path(snapshot_file.name)
            json.dump(data, snapshot_file, indent=2, sort_keys=True)
            snapshot_file.write("\n")
        temporary_path.replace(snapshot_path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def _print_report(files, previous):
    total = sum(files.values())
    print(f"Codebase size: {_format_bytes(total)} across {len(files):,} files")

    if previous is None:
        print("No previous scan found; this run establishes the baseline.")
    else:
        old_files = previous["files"]
        old_total = sum(old_files.values())
        delta = total - old_total
        sign = "+" if delta > 0 else ""
        print(f"Previous scan: {_format_bytes(old_total)} ({previous['scanned_at']})")
        print(f"Total change: {sign}{_format_bytes(delta)}")

        changes = compare_scans(files, old_files)
        change_count = sum(len(changes[kind]) for kind in changes)
        if not change_count:
            print("File changes: none")
        else:
            print(
                "File changes: "
                f"{len(changes['added'])} added, "
                f"{len(changes['removed'])} removed, "
                f"{len(changes['resized'])} resized"
            )
            for path, size in changes["added"].items():
                print(f"  + {_format_bytes(size)}  {path}")
            for path, size in changes["removed"].items():
                print(f"  - {_format_bytes(size)}  {path}")
            for path, (old_size, new_size) in changes["resized"].items():
                difference = new_size - old_size
                sign = "+" if difference > 0 else ""
                print(f"  ~ {sign}{_format_bytes(difference)}  {path}")

    print("Largest top-level directories:")
    directory_sizes = sorted(
        _top_level_sizes(files).items(), key=lambda item: (-item[1], item[0])
    )
    for directory, size in directory_sizes[:15]:
        print(f"  {_format_bytes(size):>12}  {directory}/")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Measure repository file sizes and compare them with the last scan."
    )
    default_root = Path(__file__).resolve().parents[2]
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="directory to scan (default: repository root)",
    )
    parser.add_argument(
        "--snapshot",
        type=Path,
        help="snapshot JSON path (default: <root>/data/performance/"
        f"{SNAPSHOT_NAME})",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"scan root is not a directory: {root}")
    snapshot_path = (
        args.snapshot.resolve()
        if args.snapshot
        else root / "data" / "performance" / SNAPSHOT_NAME
    )

    try:
        previous = _load_snapshot(snapshot_path)
        files = scan_codebase(root, snapshot_path)
        _print_report(files, previous)
        _save_snapshot(snapshot_path, files)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))

    print(f"Snapshot saved to: {snapshot_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
