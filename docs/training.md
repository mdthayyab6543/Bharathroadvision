# CPU Training Preparation

Phase 4 prepares a small YOLO11n pilot run. The training command is guarded by a required
`--confirm` flag, so opening the help or running the command without approval does not start
training.

## Verified inputs

- Model: `models/pretrained/yolo11n.pt`
- Dataset YAML: `configs/dataset.yaml`
- Train images: `914`
- Validation images: `161`
- Pothole instances: `768` train and `159` validation
- Class mapping: `{0: pothole}`
- Corrupt images: `0` found
- Missing or orphan labels: `0` found
- Invalid boxes or class IDs: `0` found
- Cross-split duplicate image content: `0` found

## Pilot settings

The prepared command uses conservative settings for the Intel i7-8665U and 16 GB RAM:

```text
device=cpu
workers=0
batch=2
imgsz=512
cache=False
amp=False
torch_threads=4
epochs=5
```

These settings are planning choices for a CPU feasibility test. They are not accuracy
settings and have not been benchmarked on this machine yet.

## Resource estimate

The five-epoch pilot processes roughly `457` batches per epoch at batch size `2`. A cautious
planning estimate is approximately `30 minutes to 2 hours`, including validation and disk
writes. Actual time depends on Windows background load and CPU temperature. Active Python
memory is expected to remain within several gigabytes with `cache=False`, but Windows and
other applications still need memory from the 16 GB total. Reserve roughly `0.5-2 GB` for
the run directory, checkpoints, plots, and logs.

These are estimates, not measured performance results.

## What the pilot can establish

The pilot can show whether the model trains end-to-end on CPU, whether the dataset and labels
are accepted, whether checkpoints are saved, and approximately how long this configuration
takes. It cannot establish reliable accuracy, mAP, production readiness, severity quality,
or generalization from only five epochs.

## Start command after approval

Run this command from PowerShell only after approving the pilot:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'

& $Python scripts\train.py `
  --model models\pretrained\yolo11n.pt `
  --data configs\dataset.yaml `
  --run-dir outputs\training\cpu_pilot_5ep `
  --epochs 5 `
  --batch 2 `
  --imgsz 512 `
  --workers 0 `
  --torch-threads 4 `
  --confirm
```

The script stores `training_config.json`, Ultralytics logs and `results.csv`, plots, and
checkpoints under `outputs/training/cpu_pilot_5ep/`. It also writes
`training_summary.json` after a successful run.

## Stop safely

Press `Ctrl+C` once in the PowerShell window. Ultralytics may finish the current operation
before stopping. Do not delete the run directory. If `weights/last.pt` exists, it can be used
to resume:

```powershell
& $Python scripts\train.py `
  --resume outputs\training\cpu_pilot_5ep\weights\last.pt `
  --run-dir outputs\training\cpu_pilot_5ep `
  --confirm
```

The original dataset and `models/pretrained/yolo11n.pt` are never modified by the training
script.

