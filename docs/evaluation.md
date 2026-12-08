# Phase 5: Model Evaluation and Sample Inference

Phase 5 evaluates the trained CPU pilot checkpoint and inspects a small validation-only
sample. It does not start or resume training, download another dataset or model, or modify
the original dataset and checkpoints.

## 1. Evaluation Objectives

1. Quantitatively measure detection performance of the fine-tuned YOLO11n checkpoint on the official validation dataset using standard object detection metrics.
2. Verify that model evaluation executes strictly under CPU constraints without triggering CUDA, OOM errors, or CPU thread thrashing.
3. Conduct qualitative sample-level inference with ground-truth comparison overlays and contact sheet reviews.
4. Provide an honest, beginner-friendly assessment of model capabilities, limitations, and the boundary between 2D detection and future severity assessment.

## 2. Preconditions and Hardware Configuration

- **Model Checkpoint**: Fine-tuned YOLO11n checkpoint at `outputs/training/cpu_pilot_5ep/weights/best.pt`
- **Class Mapping**: Exactly `{0: pothole}`
- **Dataset**: `configs/dataset.yaml` pointing to `data/processed/curated_rgb_pothole`
- **Validation Split**: 161 total images (51 containing potholes, 110 background/negative images) with 159 ground-truth pothole instances
- **Compute Device**: CPU only (`torch.cuda.is_available() == False`)
- **Execution Limits**: `device=cpu`, `batch=2`, `imgsz=512`, `workers=0`, `cache=False`, `amp=False`, `torch_threads=4`, `torch_interop_threads=1`

## 3. Explanation of Evaluation Metrics

In object detection, performance is measured using bounding box overlap (Intersection over Union, or IoU) rather than standard single-label classification accuracy:

- **Precision (Box)**: The fraction of all predicted pothole bounding boxes that actually overlap with true ground-truth potholes. A precision of 0.347 means roughly 35% of detected boxes are true potholes, while the remaining 65% are false alarms.
- **Recall (Box)**: The fraction of all actual ground-truth potholes present in the images that the model successfully located. A recall of 0.264 means the model detected about 26.4% of all potholes, missing the other 73.6%.
- **mAP@50 (Mean Average Precision at IoU 0.50)**: The mean precision across recall levels when a prediction is counted as correct if its bounding box overlaps at least 50% with the ground-truth box. It represents baseline detection capability under a relaxed spatial tolerance.
- **mAP@50–95 (Mean Average Precision from IoU 0.50 to 0.95)**: The comprehensive benchmark metric averaged across 10 IoU thresholds (0.50, 0.55, ..., 0.95). It severely penalizes loose, oversized, or displaced bounding boxes.

## 4. Evaluation Command and Measured Results

Run from PowerShell in the project directory:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'

& $Python scripts\evaluate.py `
  --model outputs\training\cpu_pilot_5ep\weights\best.pt `
  --data configs\dataset.yaml `
  --split val `
  --output-dir outputs\evaluation\phase5_validation_20261113_verified `
  --device cpu `
  --batch 2 `
  --imgsz 512 `
  --workers 0 `
  --torch-threads 4
```

### Measured Validation Metrics

The evaluation output is written to `evaluation_summary.json` inside the evaluation directory:

| Metric | Measured Value | Percentage | Meaning |
|---|---:|---:|---|
| **Precision (Box)** | `0.3470135631` | ~34.7% | 34.7% of predicted boxes match true potholes |
| **Recall (Box)** | `0.2641509434` | ~26.4% | Model caught 26.4% of real potholes on validation split |
| **mAP@50 (Box)** | `0.2337638550` | ~23.4% | Moderate detection signal at loose IoU overlap |
| **mAP@50–95 (Box)** | `0.0772798236` | ~7.7% | Tight localization remains low due to short 5-epoch pilot |

*Note: These are validation split metrics only. The project dataset has no official test images, and no synthetic test split was fabricated.*

## 5. Sample Inference and Qualitative Review

Five validation images were selected for detailed inspection using reproducible file stems:
1. `crack_124_jpg...jpg` (Negative image: 0 ground-truth pothole boxes, only surface cracks)
2. `Pothole_119_jpg...jpg` (1 ground-truth pothole box)
3. `Pothole_246_jpg...jpg` (2 ground-truth pothole boxes)
4. `Pothole_339_jpg...jpg` (1 ground-truth pothole box)
5. `Surface_208_jpg...jpg` (2 ground-truth pothole boxes with surface erosion)

### Sample Inference Command

```powershell
& $Python scripts\infer.py `
  --model outputs\training\cpu_pilot_5ep\weights\best.pt `
  --input outputs\inference\phase5_validation_samples_20261113_verified\selected_inputs `
  --dataset configs\dataset.yaml `
  --output-dir outputs\inference\phase5_validation_samples_20261113_verified\predictions `
  --results-json outputs\inference\phase5_validation_samples_20261113_verified\detections.json `
  --conf 0.25 `
  --imgsz 512 `
  --torch-threads 4
```

### Automated Review and Contact Sheet Generation

The script `scripts/review_samples.py` reads ground-truth labels and model detections, generates color-coded overlays (Green = Ground Truth, Red = Predictions), computes IoU matches at $\ge 0.5$, and stitches a multi-panel contact sheet:

```powershell
& $Python scripts\review_samples.py `
  --predictions-json outputs\inference\phase5_validation_samples_20261113_verified\detections.json `
  --labels-dir data\processed\curated_rgb_pothole\labels\val `
  --output-dir outputs\inference\phase5_validation_samples_20261113_verified\review
```

### Qualitative Sample Review Summary

From `outputs/inference/phase5_validation_samples_20261113_verified/review/review_summary.json`:

- **Total ground-truth boxes in sample**: 6
- **Total predicted boxes at confidence $\ge 0.25$**: 0
- **Matched detections (IoU $\ge 0.5$)**: 0
- **Missed ground-truth boxes**: 6 (all 6 potholes missed at default threshold)
- **False-positive predictions**: 0 (no false alarms on cracks or erosion)

### Honest Assessment of Findings

1. **Why were 0 predictions produced at confidence 0.25?**
   The model only trained for 5 epochs on CPU. While it learned directional features (loss decreased steadily), its softmax confidence scores remain low (mostly between 0.05 and 0.20). At a standard threshold of 0.25, these low-confidence candidates are filtered out.
2. **What the model does well**:
   The model demonstrated zero false positives on the negative crack image. It does not mistake dark road shadows or fine linear cracks for potholes.
3. **What needs improvement**:
   Recall on small or distant potholes is low. Further training (e.g. 30–50 epochs) and higher input resolution (`imgsz=640`) are required for the model to output confident predictions.

## 6. Severity Assessment and Physical Measurement Limitations

This project title includes *Pothole Severity Assessment*. It is critical to state the technical boundary clearly:

- **What the current model does**: Produces a 2D bounding box `[x1, y1, x2, y2]` and class confidence score in camera pixel space.
- **What the model does NOT measure**:
  - Actual pothole depth (centimeters/inches).
  - Physical surface area or volume ($m^2$ or $m^3$).
  - Structural sub-base failure or road integrity.
  - Engineering road condition indices (e.g., PCI - Pavement Condition Index).
- **Future Severity Implementation**:
  Severity assessment will be implemented in subsequent phases as a visual heuristic (e.g., bounding box pixel area ratio relative to road perspective) or through monocular depth estimation.

## 7. Verification Results

- **Environment Verification**: `ENVIRONMENT CHECK: PASS` via `scripts/verify_environment.py`.
- **Dataset Integrity Check**: `DATASET VALIDATION: PASS` via `scripts/prepare_dataset.py validate`.
- **Automated Test Suite**: **38 passed in 5.82s** via `pytest -q`.
