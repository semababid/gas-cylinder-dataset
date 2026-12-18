"""Draw the YOLO boxes on the images, to review the labels by eye.

Usage: python tools/draw_boxes.py [dataset] [preview]

The validator only checks the numbers, so it won't notice a box in the wrong place.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    dataset = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dataset"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "preview"
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted((dataset / "images").glob("*/*.jpg")):
        label = dataset / "labels" / path.parent.name / f"{path.stem}.txt"
        if not label.is_file():
            print("no label file:", path.name)
            continue
        with Image.open(path) as img:
            img = img.convert("RGB")
        draw = ImageDraw.Draw(img)
        lines = [line for line in label.read_text(encoding="utf-8").splitlines() if line.strip()]
        for no, line in enumerate(lines, 1):
            _, x, y, w, h = map(float, line.split())
            x1, y1 = (x - w / 2) * img.width, (y - h / 2) * img.height
            x2, y2 = (x + w / 2) * img.width, (y + h / 2) * img.height
            draw.rectangle((x1, y1, x2, y2), outline="lime", width=3)
            draw.text((x1 + 5, y1 + 5), str(no), fill="yellow", stroke_width=2, stroke_fill="black")
        img.save(out / f"{path.parent.name}_{path.name}", quality=88)
        count += 1
    print(f"drew {count} images into {out}")


if __name__ == "__main__":
    main()
