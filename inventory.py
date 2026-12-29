"""Read-only folder and ZIP inventory adapted from the Colab directory inspector."""

import argparse
import json
import stat
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

KNOWN = {
    "bmp",
    "csv",
    "dcm",
    "gz",
    "h5",
    "hdf5",
    "ipynb",
    "jpeg",
    "jpg",
    "json",
    "mat",
    "md",
    "mp4",
    "nii",
    "npy",
    "npz",
    "parquet",
    "png",
    "py",
    "tiff",
    "tif",
    "txt",
    "wav",
    "xlsx",
    "xml",
    "yaml",
    "yml",
    "zip",
}


def human_size(n):
    value = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{n} B" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024


def directory_entries(root):
    stack = [root]
    while stack:
        folder = stack.pop()
        for item in folder.iterdir():
            meta = item.lstat()
            key = item.relative_to(root).parts
            if stat.S_ISLNK(meta.st_mode) or item.is_junction():
                yield key, "skip", 0
            elif stat.S_ISDIR(meta.st_mode):
                yield key, "folder", 0
                stack.append(item)
            elif stat.S_ISREG(meta.st_mode):
                yield key, "file", meta.st_size
            else:
                yield key, "skip", 0


def zip_entries(path):
    with ZipFile(path) as archive:
        for item in archive.infolist():
            name = item.filename
            key = tuple(name.removesuffix("/").split("/"))
            if (
                "\\" in name
                or any(part in ("", ".", "..") for part in key)
                or ":" in key[0]
                or item.orig_filename != name
            ):
                raise ValueError("Ambiguous archive path")
            kind = (
                stat.S_IFMT(item.external_attr >> 16) if item.create_system == 3 else 0
            )
            if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                yield key, "skip", 0
            elif item.is_dir() or kind == stat.S_IFDIR:
                yield key, "folder", 0
            else:
                yield key, "file", item.file_size


def inventory(source):
    """Return public counts and a separate local index used by the optional tree."""
    path = Path(source)
    if path.is_symlink() or path.is_junction():
        raise ValueError("Choose a direct source")
    if path.is_dir():
        rows = directory_entries(path)
    elif path.is_file():
        rows = zip_entries(path)
    else:
        raise ValueError("Expected a folder or a ZIP")
    folders = set()
    files = {}
    skipped = 0
    for key, kind, size in rows:
        if kind == "skip":
            skipped += 1
            continue
        if len(key) > 128:
            raise ValueError("Excessive depth")
        for end in range(1, len(key)):
            folders.add(key[:end])
        if kind == "folder":
            folders.add(key)
        elif key in files:
            raise ValueError("Duplicate member")
        else:
            files[key] = size
    if folders.intersection(files):
        raise ValueError("File and directory conflict")
    counts = Counter()
    for key in files:
        ext = PurePosixPath(key[-1]).suffix.lower().lstrip(".")
        counts[ext if ext in KNOWN else ("other" if ext else "no_extension")] += 1
    summary = {
        "files": len(files),
        "folders": len(folders),
        "bytes": sum(files.values()),
        "skipped": skipped,
        "types": dict(sorted(counts.items())),
    }
    return summary, (folders, files)


def tree(index, depth=3, limit=10, show_hidden=False):
    """Return a bounded local preview. It can contain sensitive names."""
    if not 1 <= depth <= 128 or limit < 1:
        raise ValueError("Invalid display limits")
    folders, files = index
    children = {}
    for key in folders.union(files):
        if show_hidden or not key[-1].startswith("."):
            children.setdefault(key[:-1], []).append(key)

    def walk(parent):
        entries = sorted(
            children.get(parent, []),
            key=lambda k: (k not in folders, k[-1].casefold(), k[-1]),
        )
        pad = "  " * len(parent)
        for key in entries[:limit]:
            label = json.dumps(key[-1], ensure_ascii=True)
            if key in folders:
                yield f"{pad}{label}/"
                if len(key) < depth:
                    yield from walk(key)
            else:
                yield f"{pad}{label}  [{human_size(files[key])}]"
        if len(entries) > limit:
            yield f"{pad}... {len(entries) - limit} more"

    return list(walk(()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--tree", action="store_true", help="Show private names locally"
    )
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument(
        "--hidden", action="store_true", help="Include dot names in the tree"
    )
    args = parser.parse_args()
    try:
        summary, index = inventory(args.source)
        preview = tree(index, args.depth, args.limit, args.hidden) if args.tree else []
    except (OSError, ValueError, BadZipFile, NotImplementedError):
        parser.exit(
            1,
            "Cannot complete inventory. Check access, archive structure and display limits.\n",
        )
    print(json.dumps(summary, indent=2))
    for line in preview:
        print(line)


if __name__ == "__main__":
    main()
