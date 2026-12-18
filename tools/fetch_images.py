"""Download the images listed in sources.csv into dataset/images/{train,val}.

Files that already exist are skipped, so the script can be re-run safely.
"""

import csv
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    with open(ROOT / "sources.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        target = ROOT / "dataset" / "images" / row["split"] / row["filename"]
        (ROOT / "dataset" / "labels" / row["split"]).mkdir(parents=True, exist_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            continue
        request = urllib.request.Request(
            row["download_url"], headers={"User-Agent": "dataset-sourcing-script/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            target.write_bytes(response.read())
        print("saved", target.relative_to(ROOT))
        time.sleep(2)  # Wikimedia asks automated clients to go slowly


if __name__ == "__main__":
    main()
