"""Checks the step from the labelling page export to the YOLO .txt files."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import labels_to_yolo  # noqa: E402


def convert(tmp_path, monkeypatch, data):
    export = tmp_path / "labels.json"
    export.write_text(json.dumps(data))
    monkeypatch.setattr(labels_to_yolo, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["labels_to_yolo.py", str(export)])
    labels_to_yolo.main()
    return tmp_path / "dataset" / "labels"


def test_top_left_corner_becomes_box_centre(tmp_path, monkeypatch):
    box = {"x": 0.1, "y": 0.2, "w": 0.4, "h": 0.6}
    labels = convert(tmp_path, monkeypatch, {"train/a.jpg": {"boxes": [box], "negative": False}})
    assert (labels / "train/a.txt").read_text() == "0 0.300000 0.500000 0.400000 0.600000\n"


def test_negative_image_gets_an_empty_file(tmp_path, monkeypatch):
    labels = convert(tmp_path, monkeypatch, {"val/b.jpg": {"boxes": [], "negative": True}})
    assert (labels / "val/b.txt").read_text() == ""


def test_unlabelled_image_stops_the_conversion(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="has no boxes"):
        convert(tmp_path, monkeypatch, {"train/c.jpg": {"boxes": [], "negative": False}})
