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
| `tests/` | tests for the validator and the conversion to YOLO |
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

| | Train | Val | Total |
|---|---|---|---|
| Images | 20 | 5 | 25 |
| Images with cylinders | 16 | 4 | 20 |
| Images without cylinders | 4 | 1 | 5 |
| Boxes | 142 | 20 | 162 |

`validate_dataset.py` reports 0 errors and 0 warnings. The smallest box is about 20 pixels wide, so every box is above the 10 pixel minimum in the guideline.

The first version of the labels had 151 boxes and also passed without warnings. Looking at the boxes on the images still turned up mistakes: I redrew 31 boxes and added 11 missing ones in image 03. The script can't find errors like these because it never looks at the picture. After labelling I also changed the guideline, because its rule for tight boxes was too strict to follow by hand.

## Limits

25 images are enough to try out the rules and the script, but too few to train a reliable model. With 5 validation images, any score would mostly be luck, and none of them shows a fire extinguisher.

These are public photos, not footage from a waste bunker, so light, dust and camera angle will be different there. I count fire extinguishers as cylinders, but only one photo is mainly about them.

That photo, image 03, has 49 of the 162 boxes, so it counts for a lot in training. It also shows rows of propane cylinders far at the back where only overlapping collars are visible. I did not label those, and a model may learn to ignore cylinders like them.

Only image 02 shows cylinders next to a scrap pile, while most photos without a cylinder show heaps of scrap or rubbish. A model could learn that a heap means no cylinder.

The script finds identical and resized copies of an image, but not mirrored or cropped ones.

## Image licences

Every image keeps its original licence (public domain, CC0, CC BY or CC BY-SA). I used the 1280 px versions from Wikimedia Commons. Authors and source pages are in `sources.csv`.
