"""Read-only aggregate comparison of ZIP metadata and a local folder."""

import argparse
import json
from pathlib import Path
from zipfile import BadZipFile

from inventory import inventory


def compare(archive, folder, *, unwrap=False):
    archive, folder = Path(archive), Path(folder)
    if not archive.is_file() or not folder.is_dir():
        raise ValueError("Expected a ZIP and a folder")
    if folder.resolve() in archive.resolve().parents:
        raise ValueError("Keep the ZIP outside the comparison folder")
    a, (dirs_a, files_a) = inventory(archive)
    b, (dirs_b, files_b) = inventory(folder)
    if unwrap:
        roots = {p[0] for p in dirs_a.union(files_a)}
        if len(roots) != 1 or not dirs_a or a["skipped"]:
            raise ValueError("Cannot identify one unambiguous wrapper folder")
        dirs_a = {p[1:] for p in dirs_a if len(p) > 1}
        files_a = {p[1:]: size for p, size in files_a.items()}

    common = files_a.keys() & files_b.keys()
    changed = sum(files_a[p] != files_b[p] for p in common)
    skipped = a["skipped"] + b["skipped"]
    differences = {
        "size_mismatch": changed,
        "files_only_in_zip": len(files_a.keys() - files_b.keys()),
        "files_only_in_folder": len(files_b.keys() - files_a.keys()),
        "directories_only_in_zip": len(dirs_a - dirs_b),
        "directories_only_in_folder": len(dirs_b - dirs_a),
    }
    status = "different" if any(differences.values()) else "match"
    return {
        "status": "incomplete" if skipped else status,
        "wrapper_removed": unwrap,
        "zip_files": a["files"],
        "folder_files": b["files"],
        "same_path_and_size": len(common) - changed,
        "folder_minus_zip_bytes": b["bytes"] - a["bytes"],
        "skipped": skipped,
        **differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("folder")
    parser.add_argument("--unwrap", action="store_true", help="Ignore one ZIP wrapper")
    args = parser.parse_args()
    try:
        report = compare(args.archive, args.folder, unwrap=args.unwrap)
    except (OSError, ValueError, BadZipFile, NotImplementedError):
        parser.exit(2, "Cannot compare inputs. Check the ZIP, folder and wrapper.\n")
    print(json.dumps(report, indent=2))
    return {"match": 0, "different": 1, "incomplete": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
