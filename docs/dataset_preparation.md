# Dataset Preparation

This document describes the completed local preparation of the Curated RGB road-damage
dataset. No model weights were downloaded and no training was started.

## Source and download record

- Publisher page: `https://data.mendeley.com/datasets/s3k75x9zf4/2`
- Direct file endpoint used: `https://data.mendeley.com/public-files/datasets/s3k75x9zf4/files/bc81b07a-e503-4785-a1c4-c14675dbacc6/file_downloaded`
- Original archive: `Road Damage Annotated Data.zip`
- Verified archive size: `80,015,452` bytes
- Verified SHA-256: `327b3240808d094d9e4f57711f2256ce9367f451d7b2726257ab14d5590515bd`
- License: `CC BY 4.0`

The original ZIP is preserved at:

```text
data/raw/curated_rgb/Road Damage Annotated Data.zip
```

The extracted source is preserved unchanged at:

```text
data/raw/curated_rgb/extracted/Data Y12 Final/
```

## What the archive contains

The actual extracted source contains `train` and `valid` directories. Each directory has
matching `images` and `labels` folders. The source `data.yaml` lists these classes in this
order:

```text
0: Crack
1: Pothole
2: Surface Erosion
```

Therefore, the actual source Pothole class ID is `1`. The preparation script reads this ID
from the source YAML; it does not assume that Pothole is class `0`.

The YAML contains a `test` path, but no test image directory or test images were present in
the extracted archive. This project does not invent an official test split.

## Processed one-class dataset

The processed dataset is at:

```text
data/processed/curated_rgb_pothole/
├── images/
│   ├── train/
│   └── val/
├── labels/
│   ├── train/
│   └── val/
└── preparation_manifest.json
```

The publisher's `train` and `valid` split is preserved as the project's `train` and `val`
split. The conversion is deterministic and checks for duplicate image stems and duplicate
image content across the two splits before writing output.

Only source class ID `1` (`Pothole`) is retained and it is remapped to output class ID `0`
(`pothole`). Images without a Pothole annotation are retained as negative examples with an
empty label file. This keeps the source images available without mixing Crack or Surface
Erosion boxes into the one-class task.

The preparation manifest records the observed counts:

- Train: `914` images, `277` images containing Pothole boxes, `637` negative images, `768`
  Pothole instances.
- Validation: `161` images, `51` images containing Pothole boxes, `110` negative images,
  `159` Pothole instances.
- Official test images found: `0`.

## PowerShell commands

Run these commands from the project folder. Use the project virtual environment, not the
system Python installation.

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'
$Source = 'data\raw\curated_rgb\extracted\Data Y12 Final'
$Output = 'data\processed\curated_rgb_pothole'

& $Python scripts\prepare_dataset.py convert-yolo `
  --source-root $Source `
  --output-root $Output `
  --class-name Pothole

& $Python scripts\prepare_dataset.py validate `
  --root $Output `
  --class-count 1 `
  --allow-missing-labels-for test `
  --allow-missing-splits test `
  --json-report outputs\reports\curated_rgb_pothole_validation.json

& $Python -m pytest -q
```

The conversion command refuses to overwrite a non-empty output folder. This protects the
processed data from accidental replacement. The validator checks image readability, matching
labels, orphan labels, class IDs, normalized boxes, duplicate stems, and duplicate image
content across splits.

## Attribution

The dataset is distributed under `CC BY 4.0`. Academic use should credit the dataset
authors and the Mendeley Data record, provide the license link, and state that this project
filtered the source classes to retain only `Pothole` and remapped that source class from ID
`1` to project ID `0`. `CC BY 4.0` requires attribution but does not impose ShareAlike.

Suggested attribution note:

> Road damage images and annotations from the Curated RGB Dataset, Mendeley Data record
> `10.17632/s3k75x9zf4.2`, licensed under CC BY 4.0. This project retained the Pothole class
> and remapped its source class ID 1 to project class ID 0.
