# Gas cylinder dataset

A small YOLO dataset for finding gas cylinders in scrap, waste and other cluttered places. It has 25 photos from Wikimedia Commons (20 train, 5 val) and one class, `gas_cylinder`. Some photos have no cylinder in them, for example a trailer full of round steel bars that a model could easily mistake for one.

The labelling rules are in `LABELING_GUIDELINE.md`, and `validate_dataset.py` checks the files.

## Files

| Path | What it is |
|---|---|
| `dataset/` | images, YOLO labels and `dataset.yaml` |
| `LABELING_GUIDELINE.md` | what counts as a cylinder and how to draw the boxes |
| `validate_dataset.py` | checks the dataset and prints a summary |
| `sources.csv` | author, licence and link for every image |
| `tests/` | tests for the validator |
| `tools/` | image download, labelling page, conversion to YOLO, box preview |

## Run the check

You need Python 3.10 or newer.

```bash
pip install -r requirements.txt
python validate_dataset.py dataset
```

The exit code is 1 if there are errors and 0 if not. Add `--strict` to make warnings fail too.

For the tests, install pytest and run `python -m pytest`.

## Results

TODO after labelling: summary table, and what the remaining warnings are.

## Limits

25 images are enough to try out the rules and the script, but too few to train a reliable model. With 5 validation images, any score would mostly be luck.

These are public photos, not footage from a waste bunker, so light, dust and camera angle will be different there. I count fire extinguishers as cylinders, but only one photo is mainly about them.

## Image licences

Every image keeps its original licence (public domain, CC0, CC BY or CC BY-SA). I used the 1280 px versions from Wikimedia Commons. Authors and source pages are in `sources.csv`.
