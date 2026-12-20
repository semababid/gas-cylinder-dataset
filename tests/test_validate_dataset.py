"""Each test breaks a small valid dataset in one way and checks that it is caught."""

import random
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_dataset import main, validate  # noqa: E402


def noise(path, seed):
    data = random.Random(seed).randbytes(16 * 12 * 3)
    Image.frombytes("RGB", (16, 12), data).resize((640, 480)).save(path)


@pytest.fixture
def root(tmp_path):
    for kind in ("images", "labels"):
        for split in ("train", "val"):
            (tmp_path / kind / split).mkdir(parents=True)
    (tmp_path / "dataset.yaml").write_text(
        "train: images/train\nval: images/val\nnames:\n  0: gas_cylinder\n")
    for seed, (name, label) in enumerate({
        "train/a": "0 0.5 0.5 0.2 0.4\n", "train/neg": "", "val/b": "0 0.1 0.5 0.2 0.4\n",
    }.items()):
        noise(tmp_path / "images" / f"{name}.jpg", seed)
        (tmp_path / "labels" / f"{name}.txt").write_text(label)
    return tmp_path


def test_clean_dataset_passes_and_is_counted(root):
    report = validate(root)
    assert report.errors == [] and report.warnings == []
    assert report.stats["train"] == {"images": 2, "positive": 1, "negative": 1, "boxes": 1}
    assert report.stats["val"] == {"images": 1, "positive": 1, "boxes": 1}


@pytest.mark.parametrize("label, message", [
    ("0 1.2 0.5 0.2 0.4", "outside [0, 1]"),
    ("0 0.5 0.5 -0.2 0.4", "outside [0, 1]"),
    ("0 0.5 0.5 0 0.4", "must be positive"),
    ("0 0.95 0.5 0.2 0.4", "reaches outside"),
    ("0 0.5 0.5 0.2", "expected 5 values"),
    ("0 nan 0.5 0.2 0.4", "NaN"),
    ("cyl 0.5 0.5 0.2 0.4", "not a number"),
    ("3 0.5 0.5 0.2 0.4", "class id 3"),
    ("0 0.5 0.5 0.2 0.4\n0 0.5 0.5 0.2 0.4", "exact duplicate"),
])
def test_bad_label_is_an_error(root, label, message):
    (root / "labels/train/a.txt").write_text(label)
    assert any(message in e for e in validate(root).errors)


@pytest.mark.parametrize("label, message", [
    ("0 0.5 0.5 0.005 0.4", "tiny box"),
    ("0 0.5 0.5 0.2 0.4\n0 0.501 0.5 0.2 0.4", "labelled twice"),
    ("0 0.5 0.5 0.2 0.4\n0 0.528 0.5 0.2 0.4", "labelled twice"),  # 75% overlap
    ("0 0.5 0.5 1 1", "almost the whole image"),
])
def test_suspicious_label_is_a_warning(root, label, message):
    (root / "labels/train/a.txt").write_text(label)
    report = validate(root)
    assert report.errors == []
    assert any(message in w for w in report.warnings)


def test_missing_label_and_orphan_label(root):
    (root / "labels/train/a.txt").rename(root / "labels/train/zzz.txt")
    errors = validate(root).errors
    assert any("no label file" in e for e in errors)
    assert any("no matching image" in e for e in errors)


def test_label_in_wrong_encoding_does_not_stop_the_run(root):
    (root / "labels/train/a.txt").write_text("0 0.5 0.5 0.2 0.4\n", encoding="utf-16")
    report = validate(root)
    assert any("a.txt: not a UTF-8 text file" in e for e in report.errors)
    assert report.stats["val"]["boxes"] == 1


def test_images_are_counted_without_label_folder(root):
    for path in (root / "labels/train").iterdir():
        path.unlink()
    (root / "labels/train").rmdir()
    report = validate(root)
    assert any("labels/train: folder is missing" in e for e in report.errors)
    assert report.stats["train"] == {"images": 2, "unlabelled": 2}


@pytest.mark.parametrize("text, message", [
    ("train: images/trian\nval: images/val\nnames: [gas_cylinder]", "train should be images/train"),
    ("train: images/train\nnames: [gas_cylinder]", "val should be images/val"),
    ("train: images/train\nval: images/val\nnames: gas_cylinder", "no class names"),
    ("- gas_cylinder", "has no keys"),
])
def test_bad_yaml_is_an_error(root, text, message):
    (root / "dataset.yaml").write_text(text)
    assert any(message in e for e in validate(root).errors)


def test_truncated_image_is_corrupt(root):
    path = root / "images/train/a.jpg"
    path.write_bytes(path.read_bytes()[:3000])
    assert any("corrupt" in e for e in validate(root).errors)


def test_huge_image_does_not_stop_the_run(root, monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    assert any("corrupt or unreadable" in e for e in validate(root).errors)


def test_folder_named_like_a_label_does_not_stop_the_run(root):
    (root / "labels/train/a.txt").unlink()
    (root / "labels/train/a.txt").mkdir()
    report = validate(root)
    assert any("a.jpg: no label file" in e for e in report.errors)
    assert "labels/train/a.txt: folder is not checked" in report.warnings


def test_skipped_files_are_listed(root):
    noise(root / "images/train/c.tif", 5)
    for folder in ("images/train/more", "images/test"):
        (root / folder).mkdir()
    (root / "images/train/.DS_Store").write_bytes(b"")
    report = validate(root)
    assert report.errors == []
    assert sorted(report.warnings) == [
        "images/test: folder is not checked",
        "images/train/c.tif: file type is not checked",
        "images/train/more: folder is not checked",
    ]


def test_same_image_in_train_and_val(root):
    (root / "images/val/b.jpg").write_bytes((root / "images/train/a.jpg").read_bytes())
    assert any("train AND val" in e for e in validate(root).errors)


def test_resaved_copy_is_found(root):
    with Image.open(root / "images/train/a.jpg") as img:
        img.resize((500, 375)).save(root / "images/val/b.jpg", quality=60)
    assert any("look almost the same" in w for w in validate(root).warnings)


def test_missing_yaml_and_folder(root):
    (root / "dataset.yaml").unlink()
    (root / "labels/val/b.txt").unlink()
    (root / "labels/val").rmdir()
    errors = validate(root).errors
    assert any("dataset.yaml" in e for e in errors)
    assert any("labels/val: folder is missing" in e for e in errors)


@pytest.mark.parametrize("label, args, code, result", [
    ("0 0.5 0.5 0.2 0.4", [], 0, "PASSED"),
    ("0 0.5 0.5 0 0.4", [], 1, "FAILED"),
    ("0 0.5 0.5 0.005 0.4", [], 0, "PASSED"),
    ("0 0.5 0.5 0.005 0.4", ["--strict"], 1, "FAILED"),
])
def test_exit_code_matches_the_result(root, monkeypatch, capsys, label, args, code, result):
    (root / "labels/train/a.txt").write_text(label)
    monkeypatch.setattr(sys, "argv", ["validate_dataset.py", str(root), *args])
    assert main() == code
    assert f"RESULT: {result}" in capsys.readouterr().out
