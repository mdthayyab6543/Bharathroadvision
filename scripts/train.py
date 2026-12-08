from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys

import torch
from ultralytics import YOLO
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL_PATH = PROJECT_ROOT / 'models' / 'pretrained' / 'yolo11n.pt'
DEFAULT_DATASET_PATH = PROJECT_ROOT / 'configs' / 'dataset.yaml'
DEFAULT_RUN_DIRECTORY = PROJECT_ROOT / 'outputs' / 'training' / 'cpu_pilot_5ep'
EXPECTED_CLASS_NAMES = {0: 'pothole'}


@dataclass(frozen=True)
class TrainingConfig:
    model_path: str
    dataset_yaml: str
    run_directory: str
    epochs: int = 5
    batch: int = 2
    image_size: int = 512
    workers: int = 0
    device: str = 'cpu'
    cache: bool = False
    amp: bool = False
    torch_threads: int = 4
    torch_interop_threads: int = 1
    seed: int = 42
    save_period: int = 1
    patience: int = 5
    resume_checkpoint: str | None = None


def _normalize_names(names: object) -> dict[int, str]:
    if isinstance(names, list):
        return {index: str(name).strip() for index, name in enumerate(names)}
    if isinstance(names, dict):
        try:
            return {int(index): str(name).strip() for index, name in names.items()}
        except (TypeError, ValueError) as exc:
            raise ValueError('dataset class names contain an invalid class ID') from exc
    raise ValueError('dataset class names must be a list or mapping')


def validate_dataset_config(dataset_yaml: Path) -> dict[int, str]:
    if not dataset_yaml.is_file():
        raise FileNotFoundError(f'dataset YAML does not exist: {dataset_yaml}')
    try:
        config = yaml.safe_load(dataset_yaml.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f'cannot read dataset YAML {dataset_yaml}: {exc}') from exc
    if not isinstance(config, dict):
        raise ValueError(f'dataset YAML is not a mapping: {dataset_yaml}')

    names = _normalize_names(config.get('names'))
    if names != EXPECTED_CLASS_NAMES:
        raise ValueError(f'expected dataset classes {EXPECTED_CLASS_NAMES}, found {names}')
    if not config.get('train') or not config.get('val'):
        raise ValueError('dataset YAML must define both train and val paths')
    dataset_root_value = config.get('path', '.')
    dataset_root = Path(str(dataset_root_value))
    if not dataset_root.is_absolute():
        dataset_root = PROJECT_ROOT / dataset_root
    for split_name in ('train', 'val'):
        split_value = Path(str(config[split_name]))
        split_path = split_value if split_value.is_absolute() else dataset_root / split_value
        if not split_path.is_dir():
            raise FileNotFoundError(f'{split_name} image directory does not exist: {split_path}')
    if 'download' in config:
        raise ValueError('automatic dataset downloads are not allowed in this project')
    return names


def resolve_run_directory(
    run_directory: Path | None,
    resume_checkpoint: Path | None,
) -> Path:
    if run_directory is not None:
        return run_directory
    if resume_checkpoint is not None:
        if resume_checkpoint.parent.name.casefold() == 'weights':
            return resume_checkpoint.parent.parent
        return resume_checkpoint.parent
    return DEFAULT_RUN_DIRECTORY


def build_training_config(
    model_path: Path = DEFAULT_MODEL_PATH,
    dataset_yaml: Path = DEFAULT_DATASET_PATH,
    run_directory: Path = DEFAULT_RUN_DIRECTORY,
    epochs: int = 5,
    batch: int = 2,
    image_size: int = 512,
    workers: int = 0,
    torch_threads: int = 4,
    resume_checkpoint: Path | None = None,
) -> TrainingConfig:
    if epochs <= 0:
        raise ValueError('epochs must be positive')
    if batch != 2:
        raise ValueError('the Phase 4 pilot requires batch=2')
    if image_size != 512:
        raise ValueError('the Phase 4 pilot requires imgsz=512')
    if workers != 0:
        raise ValueError('the Phase 4 pilot requires workers=0')
    if torch_threads <= 0:
        raise ValueError('torch_threads must be positive')

    return TrainingConfig(
        model_path=model_path.as_posix(),
        dataset_yaml=dataset_yaml.as_posix(),
        run_directory=run_directory.as_posix(),
        epochs=epochs,
        batch=batch,
        image_size=image_size,
        workers=workers,
        torch_threads=torch_threads,
        resume_checkpoint=resume_checkpoint.as_posix() if resume_checkpoint else None,
    )


def write_training_config(config: TrainingConfig, run_directory: Path) -> Path:
    run_directory.mkdir(parents=True, exist_ok=True)
    config_path = run_directory / 'training_config.json'
    config_path.write_text(json.dumps(asdict(config), indent=2), encoding='utf-8')
    return config_path


def _json_safe_metrics(results: object) -> dict[str, float]:
    raw_metrics = getattr(results, 'results_dict', {}) or {}
    metrics: dict[str, float] = {}
    for key, value in raw_metrics.items():
        try:
            metrics[str(key)] = float(value)
        except (TypeError, ValueError):
            continue
    return metrics


def write_training_summary(results: object, config: TrainingConfig, run_directory: Path) -> Path:
    run_directory.mkdir(parents=True, exist_ok=True)
    summary = {
        'run_directory': run_directory.as_posix(),
        'model_path': config.model_path,
        'dataset_yaml': config.dataset_yaml,
        'device': config.device,
        'epochs_requested': config.epochs,
        'results_csv': (run_directory / 'results.csv').as_posix(),
        'best_checkpoint': (run_directory / 'weights' / 'best.pt').as_posix(),
        'last_checkpoint': (run_directory / 'weights' / 'last.pt').as_posix(),
        'metrics': _json_safe_metrics(results),
    }
    summary_path = run_directory / 'training_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary_path


def _validate_training_inputs(config: TrainingConfig) -> None:
    model_path = Path(config.resume_checkpoint or config.model_path)
    if not model_path.is_file():
        raise FileNotFoundError(f'model checkpoint does not exist: {model_path}')
    validate_dataset_config(Path(config.dataset_yaml))
    if config.resume_checkpoint and not Path(config.resume_checkpoint).is_file():
        raise FileNotFoundError(f'resume checkpoint does not exist: {config.resume_checkpoint}')
    if config.device != 'cpu':
        raise ValueError('this project only supports device=cpu')
    if config.workers != 0:
        raise ValueError('this project requires workers=0 on the target laptop')
    if config.batch != 2:
        raise ValueError('the Phase 4 pilot requires batch=2')
    if config.image_size != 512:
        raise ValueError('the Phase 4 pilot requires imgsz=512')
    if config.cache is not False or config.amp is not False:
        raise ValueError('the Phase 4 pilot requires cache=False and amp=False')


def train_model(config: TrainingConfig) -> Path:
    _validate_training_inputs(config)
    if torch.cuda.is_available():
        raise RuntimeError('CUDA is available, but CPU-only training is required')

    torch.set_num_threads(config.torch_threads)
    torch.set_num_interop_threads(config.torch_interop_threads)
    run_directory = Path(config.run_directory).resolve()
    if config.resume_checkpoint:
        run_directory.mkdir(parents=True, exist_ok=True)
    elif run_directory.exists() and any(run_directory.iterdir()):
        raise FileExistsError(
            f'run directory is not empty: {run_directory}. Choose a new run directory.'
        )
    run_directory.mkdir(parents=True, exist_ok=True)
    write_training_config(config, run_directory)

    model_source = config.resume_checkpoint or config.model_path
    model = YOLO(model_source)
    train_arguments = {
        'data': config.dataset_yaml,
        'epochs': config.epochs,
        'batch': config.batch,
        'imgsz': config.image_size,
        'device': config.device,
        'workers': config.workers,
        'cache': config.cache,
        'amp': config.amp,
        'project': str(run_directory.parent),
        'name': run_directory.name,
        'exist_ok': True,
        'save': True,
        'save_period': config.save_period,
        'patience': config.patience,
        'plots': True,
        'seed': config.seed,
        'deterministic': True,
        'verbose': True,
    }
    if config.resume_checkpoint:
        train_arguments['resume'] = True

    results = model.train(**train_arguments)
    return write_training_summary(results, config, run_directory)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Run the guarded CPU-only YOLO11n pilot training configuration.'
    )
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--epochs', type=int, default=5)
    parser.add_argument('--batch', type=int, default=2)
    parser.add_argument('--imgsz', type=int, default=512)
    parser.add_argument('--workers', type=int, default=0)
    parser.add_argument('--torch-threads', type=int, default=4)
    parser.add_argument('--confirm', action='store_true', help='required to start training')
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    run_directory = resolve_run_directory(arguments.run_dir, arguments.resume)
    config = build_training_config(
        model_path=arguments.model,
        dataset_yaml=arguments.data,
        run_directory=run_directory,
        epochs=arguments.epochs,
        batch=arguments.batch,
        image_size=arguments.imgsz,
        workers=arguments.workers,
        torch_threads=arguments.torch_threads,
        resume_checkpoint=arguments.resume,
    )
    if not arguments.confirm:
        print('Training was not started. Re-run the same command with --confirm after approval.')
        print(json.dumps(asdict(config), indent=2))
        return 0

    try:
        summary_path = train_model(config)
        print(f'Training completed. Summary: {summary_path}')
        return 0
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
