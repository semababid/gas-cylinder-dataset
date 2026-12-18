# Labelling guideline: gas_cylinder

The model should warn before a pressurised container reaches the incinerator, where it can explode. A false alarm only costs someone a look at the screen. So if the rules leave you in doubt, label it.

## What counts

There is one class, `gas_cylinder` (id 0): a portable metal or composite container built to hold gas under pressure.

| Label | Do not label |
|---|---|
| Tall industrial bottles (oxygen, acetylene, argon) | Pipes, tubes and rollers |
| Propane, butane and camping gas bottles | Oil drums, barrels, paint cans, buckets |
| Fire extinguishers | Boilers and fixed storage tanks |
| Empty, rusty, dented or burnt cylinders | Loose valves, caps, hoses and regulators |
| | Pictures of cylinders on signs or vehicles |

You can't see whether a cylinder is empty, so treat every one as full.

**Cylinder or pipe?** Look for a rounded shoulder, a valve or collar, a foot ring, or a welded seam around the middle. One of these is enough. A plain tube with open or flat ends is a pipe.

## How to draw the box

1. One box per cylinder, also when they touch or stand in a cage. Don't draw one box around a group.
2. Draw tight around the visible part, within about 2 pixels.
3. Include the valve, the collar and a screwed-on cap. Leave out hoses, regulators, trolleys, chains and shadows.
4. Boxes are always upright. If a cylinder lies diagonally, the corners of its box stay empty, which is fine.

## Difficult cases

| Case | Rule |
|---|---|
| Partly hidden | Label the visible part only. Do not guess the hidden part. |
| Mostly hidden | Label it if you can still tell it is a cylinder from what you see. Otherwise skip it. |
| Split in two by a strap or bar | One box over both parts. |
| Broken or cut open | Label it if a shoulder, valve or collar is still visible. If only an open tube is left, skip it. |
| Cut off by the image edge | Label it and end the box at the edge. |
| Far away or small | Label it if its shortest side is at least 10 pixels and you recognise it without its surroundings. |
| Blurred | Same test: if you recognise the shape, label it. |
| Dense group | Label every cylinder that you can separate from its neighbours. |
| Still not sure | Write down the file name and ask. Then add the answer to this page. |

## Images without a cylinder

Zoom in and look over the whole image before you mark it as "no cylinder". That creates an empty label file. If the file is missing, nobody has checked the image yet.

## Before handing over

Go through all images a second time, if possible on another day. Then run `python validate_dataset.py dataset`. Fix all errors and look at every warning.
