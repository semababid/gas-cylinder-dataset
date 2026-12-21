# Labelling guideline: gas_cylinder

The model should warn before a pressurised container reaches the incinerator, where it can explode. A false alarm only costs someone a look at the screen, so we also label damaged and half hidden cylinders.

## What counts

There is one class, `gas_cylinder` (id 0): a portable metal or composite container built to hold gas under pressure. You can't see whether it is empty, so treat every one as full.

| Label | Do not label |
|---|---|
| Industrial bottles, e.g. oxygen or argon | Pipes, bars and rollers |
| Propane, butane and camping gas bottles | Drums, paint cans and buckets |
| Fire extinguishers | Boilers and fixed storage tanks |
| Rusty, dented, burnt or broken cylinders | Loose valves, caps, hoses and regulators |

**Label it if you can see at least one of these:** a rounded shoulder, a valve or its cap, a collar, a foot ring, or a welded seam around the middle. If you see none of them, skip it and write down the file name so we can add the case here.

A foot ring can look like the open end of a pipe. In a cylinder, the closed base sits a little inside the ring.

## How to draw the box

1. Draw one box per cylinder, also when they touch or stand in a cage.
2. Keep it close to the visible part. A little background is fine. Redraw the box if it cuts off a valve, collar or foot ring, or if one side is off by more than about 15% of the box's width or height.
3. Include the valve, cap, collar and foot ring. Leave out hoses, regulators, trolleys and shadows.
4. Boxes are always upright, so a diagonal cylinder has empty corners in its box.

## Difficult cases

| Case | Rule |
|---|---|
| Partly hidden | Box the visible part. Don't guess the rest. |
| Split by a strap or another object | One box over both parts. |
| Cut off at the edge | End the box at the image edge. |
| Small or blurred | Label it if the shortest side is at least 10 pixels and you can see one of the features above. |
| Dense group | Label every cylinder you can tell apart from its neighbours. |
| Far rows where only overlapping collars are visible | Skip them and write down the file name. The model may learn to ignore cylinders we leave out, so list these images as a known limit. |

## Before handing over

Zoom in before you mark an image as having no cylinder. It then gets an empty label file, so a missing file means nobody has checked the image. Go through all images twice, then run `validate_dataset.py`. Fix all errors and look at every warning. The script only checks the numbers, so look at every box on its image as well.
