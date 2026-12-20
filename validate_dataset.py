"""Check a YOLO detection dataset and print a summary report.

Usage:
    python validate_dataset.py dataset
    python validate_dataset.py dataset --min-side 12 --strict

Expected layout:
    dataset/dataset.yaml
    dataset/images/{train,val}/*.jpg
    dataset/labels/{train,val}/*.txt

Every image needs a label file. An image without any cylinder has an EMPTY label
file. That way a forgotten image shows up as an error. Files and folders that the
script does not check are listed as warnings.

    ERROR    has to be fixed before training
    WARNING  may be fine, look at it

Exit code: 0 = no errors, 1 = errors found (or warnings, with --strict).
"""

from __future__ import annotations

import argparse
import hashlib
import math
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from PIL import Image

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = ("train", "val")
EPS = 1e-4  # rounding slack when checking that a box stays inside the image


@dataclass
class Box:
    line: int
    cls: int
    x: float
    y: float
    w: float
    h: float

    def corners(self) -> tuple[float, float, float, float]:
        return (self.x - self.w / 2, self.y - self.h / 2,
                self.x + self.w / 2, self.y + self.h / 2)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, Counter] = field(default_factory=dict)


def iou(a: Box, b: Box) -> float:
    """Overlap of two boxes: 0 = apart, 1 = identical."""
    ax1, ay1, ax2, ay2 = a.corners()
    bx1, by1, bx2, by2 = b.corners()
    inter = max(0.0, min(ax2, bx2) - max(ax1, bx1)) * max(0.0, min(ay2, by2) - max(ay1, by1))
    union = a.w * a.h + b.w * b.h - inter
    return inter / union if union > 0 else 0.0


def dhash(img: Image.Image) -> int:
    """64-bit image hash that stays almost the same after resizing or re-saving."""
    px = list(img.convert("L").resize((9, 8)).tobytes())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = bits << 1 | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits


def load_class_names(root: Path, report: Report) -> list[str]:
    """Check dataset.yaml and return the class names."""
    path = root / "dataset.yaml"
    if not path.is_file():
        report.errors.append("dataset.yaml: file is missing")
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        report.errors.append(f"dataset.yaml: cannot be read ({exc})")
        return []
    if not isinstance(data, dict):
        report.errors.append("dataset.yaml: has no keys such as train, val and names")
        return []
    for split in SPLITS:
        folder = data.get(split)
        if not isinstance(folder, str) or (root / folder).resolve() != (root / "images" / split).resolve():
            report.errors.append(f"dataset.yaml: {split} should be images/{split}, found {folder}")
    names = data.get("names")
    if isinstance(names, dict):
        names = list(names.values())
    if not names or not isinstance(names, list):
        report.errors.append("dataset.yaml: no class names defined")
        return []
    return names


def check_skipped(folder: Path, name: str, suffixes: set[str], report: Report) -> None:
    """List what is not checked in a folder. Hidden files such as .DS_Store are ignored."""
    for path in sorted(folder.iterdir()):
        if path.name.startswith("."):
            continue
        if path.is_dir():
            report.warnings.append(f"{name}/{path.name}: folder is not checked")
        elif path.suffix.lower() not in suffixes:
            report.warnings.append(f"{name}/{path.name}: file type is not checked")


def read_image(path: Path, name: str, report: Report) -> tuple[int, int, int] | None:
    """Load the full image, because Image.open only reads the header and misses cut-off files."""
    try:
        with Image.open(path) as img:
            img.load()
            return img.width, img.height, dhash(img)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        report.errors.append(f"{name}: image is corrupt or unreadable ({exc})")
        return None


def read_boxes(path: Path, name: str, n_classes: int, report: Report) -> list[Box]:
    """Parse one label file. Lines that cannot be used are reported and skipped."""
    boxes = []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        report.errors.append(f"{name}: not a UTF-8 text file")
        return []
    for no, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        where = f"{name}:{no}"
        if len(parts) != 5:
            report.errors.append(f"{where}: expected 5 values, found {len(parts)}")
            continue
        try:
            box = Box(no, int(parts[0]), *map(float, parts[1:]))
        except ValueError:
            report.errors.append(f"{where}: not a number, or class id is not an integer")
            continue
        values = (box.x, box.y, box.w, box.h)
        if not all(math.isfinite(v) for v in values):
            report.errors.append(f"{where}: value is NaN or infinite")
            continue
        if n_classes and not 0 <= box.cls < n_classes:
            report.errors.append(f"{where}: class id {box.cls} is not in dataset.yaml")
        if not all(0.0 <= v <= 1.0 for v in values):
            report.errors.append(f"{where}: coordinate outside [0, 1]: {values}")
            continue
        if box.w <= 0 or box.h <= 0:
            report.errors.append(f"{where}: width and height must be positive")
            continue
        x1, y1, x2, y2 = box.corners()
        if min(x1, y1) < -EPS or max(x2, y2) > 1 + EPS:
            report.errors.append(f"{where}: box reaches outside the image")
        boxes.append(box)
    return boxes


def check_boxes(boxes: list[Box], size: tuple[int, int], name: str,
                min_side: float, dup_iou: float, report: Report) -> None:
    """Checks on boxes that are valid but may still be labelling mistakes."""
    for i, box in enumerate(boxes):
        side = min(box.w * size[0], box.h * size[1])
        if side < min_side:
            report.warnings.append(f"{name}:{box.line}: tiny box, shortest side {side:.1f} px")
        if box.w * box.h > 0.95:
            report.warnings.append(f"{name}:{box.line}: box covers almost the whole image")
        for other in boxes[:i]:
            if box.cls != other.cls:
                continue
            if (box.x, box.y, box.w, box.h) == (other.x, other.y, other.w, other.h):
                report.errors.append(f"{name}:{box.line}: exact duplicate of line {other.line}")
            elif iou(box, other) >= dup_iou:
                report.warnings.append(
                    f"{name}:{box.line}: overlaps line {other.line} by {iou(box, other):.0%}, "
                    "same object labelled twice?")


def check_duplicate_images(seen: list[tuple[str, str, str, int]], max_distance: int,
                           report: Report) -> None:
    """Find repeated images. The same image in train and val makes the val score too good."""
    for i, (split_a, name_a, sha_a, hash_a) in enumerate(seen):
        for split_b, name_b, sha_b, hash_b in seen[i + 1:]:
            leak = split_a != split_b
            if sha_a == sha_b:
                (report.errors if leak else report.warnings).append(
                    f"{name_a} and {name_b}: identical files" + (" in train AND val" if leak else ""))
            elif (distance := (hash_a ^ hash_b).bit_count()) <= max_distance:
                report.warnings.append(
                    f"{name_a} and {name_b}: look almost the same (distance {distance})"
                    + (", in train AND val" if leak else ""))


def validate(root: Path, min_side: float = 10, dup_iou: float = 0.7,
             max_distance: int = 5) -> Report:
    report = Report()
    names = load_class_names(root, report)
    seen = []

    for kind in ("images", "labels"):
        for path in sorted((root / kind).glob("*")):
            if path.is_dir() and path.name not in SPLITS:
                report.warnings.append(f"{kind}/{path.name}: folder is not checked")

    for split in SPLITS:
        stats = report.stats[split] = Counter()
        image_dir, label_dir = root / "images" / split, root / "labels" / split
        for folder in (image_dir, label_dir):
            if not folder.is_dir():
                report.errors.append(f"{folder.relative_to(root)}: folder is missing")
                continue
            suffixes = IMAGE_SUFFIXES if folder == image_dir else {".txt"}
            check_skipped(folder, f"{folder.parent.name}/{split}", suffixes, report)
        if not image_dir.is_dir():
            continue

        images: dict[str, Path] = {}
        for path in sorted(image_dir.iterdir()):
            if path.name.startswith(".") or path.is_dir() or path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            if path.stem in images:
                report.errors.append(f"images/{split}/{path.name}: shares its label file with "
                                     f"{images[path.stem].name}")
            images[path.stem] = path
        labels = {p.stem: p for p in sorted(label_dir.glob("*.txt"))
                  if p.is_file() and not p.name.startswith(".")}

        for stem in sorted(labels.keys() - images.keys()):
            report.errors.append(f"labels/{split}/{stem}.txt: no matching image")

        for stem, path in images.items():
            stats["images"] += 1
            info = read_image(path, f"images/{split}/{path.name}", report)
            if info:
                sha = hashlib.sha256(path.read_bytes()).hexdigest()
                seen.append((split, f"{split}/{path.name}", sha, info[2]))
            if stem not in labels:
                stats["unlabelled"] += 1
                report.errors.append(f"images/{split}/{path.name}: no label file "
                                     "(use an empty .txt for a negative image)")
                continue
            name = f"labels/{split}/{stem}.txt"
            boxes = read_boxes(labels[stem], name, len(names), report)
            has_content = bool(labels[stem].read_bytes().strip())
            stats["positive" if has_content else "negative"] += 1
            stats["boxes"] += len(boxes)
            if info:
                check_boxes(boxes, info[:2], name, min_side, dup_iou, report)

        if not images:
            report.errors.append(f"images/{split}: contains no images")

    check_duplicate_images(seen, max_distance, report)
    return report


def print_report(report: Report, failed: bool) -> None:
    total = sum(report.stats.values(), Counter())
    rows = [("Images", "images"), ("  with cylinders", "positive"),
            ("  without (negative)", "negative"), ("  not labelled", "unlabelled"),
            ("Bounding boxes", "boxes")]
    print(f"{'DATASET SUMMARY':<24}{'train':>8}{'val':>8}{'total':>8}")
    print("-" * 48)
    for title, key in rows:
        counts = [report.stats.get(s, Counter())[key] for s in SPLITS]
        print(f"{title:<24}{counts[0]:>8}{counts[1]:>8}{total[key]:>8}")
    if total["images"]:
        shares = [report.stats[s]["images"] / total["images"] for s in SPLITS]
        print(f"{'Split':<24}{shares[0]:>8.0%}{shares[1]:>8.0%}")
    for title, items in (("ERRORS", report.errors), ("WARNINGS", report.warnings)):
        print(f"\n{title}: {len(items)}")
        for item in items:
            print(f"  - {item}")
    print("\nRESULT:", "FAILED" if failed else "PASSED")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a YOLO detection dataset.")
    parser.add_argument("root", type=Path, help="folder that contains dataset.yaml")
    parser.add_argument("--min-side", type=float, default=10,
                        help="warn when a box's shortest side is below this many pixels")
    parser.add_argument("--dup-iou", type=float, default=0.7,
                        help="warn when two boxes overlap at least this much")
    parser.add_argument("--strict", action="store_true", help="exit with 1 on warnings too")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error(f"{args.root} is not a folder")
    report = validate(args.root, args.min_side, args.dup_iou)
    failed = bool(report.errors or (args.strict and report.warnings))
    print_report(report, failed)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
