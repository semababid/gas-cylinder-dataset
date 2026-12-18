"""Turn labels.json from the labelling page into YOLO .txt files.

Usage: python tools/labels_to_yolo.py ~/Downloads/labels.json
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def to_line(box: dict) -> str:
    """The page stores the top-left corner, YOLO wants the box centre."""
    x, y = box["x"] + box["w"] / 2, box["y"] + box["h"] / 2
    return f"0 {x:.6f} {y:.6f} {box['w']:.6f} {box['h']:.6f}"


def main() -> None:
    data = json.loads(Path(sys.argv[1]).expanduser().read_text(encoding="utf-8"))
    for name, entry in data.items():
        if not entry["boxes"] and not entry["negative"]:
            sys.exit(f"{name} has no boxes and is not marked as 'no cylinder'")
        target = (ROOT / "dataset" / "labels" / name).with_suffix(".txt")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(to_line(b) + "\n" for b in entry["boxes"]), encoding="utf-8")
    print(f"wrote {len(data)} label files")


if __name__ == "__main__":
    main()
