from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from numbers import Real
from pathlib import Path
import sys
from time import perf_counter

import torch
import ultralytics.utils as ultralytics_utils
from ultralytics import YOLO
from ultralytics.utils import torch_utils as ultralytics_torch_utils
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.infer import load_dataset_names, validate_model_class_mapping
from scripts.prepare_dataset import validate_dataset


DEFAULT_MODEL_PATH = PROJECT_ROOT / 'models' / 'pretrained' / 'yolo11n.pt'
DEFAULT_DATASET_PATH = PROJECT_ROOT / 'configs' / 'dataset.yaml'
DEFAULT_OUTPUT_DIRECTORY = PROJECT_ROOT / 'outputs' / 'evaluation' / 'phase5_validation'


@dataclass(frozen=True)
class EvaluationConfig:
    model_path: str
    dataset_yaml: str
    split: str
    output_directory: str
    device: str = 'cpu'
    batch: int = 2
    image_size: int = 512
    workers: int = 0
    cache: bool = False
    amp: bool = False
    torch_threads: int = 4
    torch_interop_threads: int = 1
    plots: bool = True


def build_evaluation_config(
    model_path: Path = DEFAULT_MODEL_PATH,
    dataset_yaml: Path = DEFAULT_DATASET_PATH,
    split: str = 'val',
    output_directory: Path = DEFAULT_OUTPUT_DIRECTORY,
    device: str = 'cpu',
    batch: int = 2,
    image_size: int = 512,
    workers: int = 0,
    torch_threads: int = 4,
    plots: bool = True,
) -> EvaluationConfig:
    if split != 'val':
        raise ValueError('Phase 5 evaluation is restricted to the validation split')
    if device != 'cpu':
        raise ValueError('this project only supports device=cpu')
    if batch != 2:
        raise ValueError('the project evaluation configuration requires batch=2')
    if image_size != 512:
        raise ValueError('the project evaluation configuration requires imgsz=512')
    if workers != 0:
        raise ValueError('the project evaluation configuration requires workers=0')
    if torch_threads <= 0:
        raise ValueError('torch_threads must be positive')

    return EvaluationConfig(
        model_path=model_path.as_posix(),
        dataset_yaml=dataset_yaml.as_posix(),
        split=split,
        output_directory=output_directory.as_posix(),
        device=device,
        batch=batch,
        image_size=image_size,
        workers=workers,
        torch_threads=torch_threads,
        plots=plots,
    )


def write_evaluation_summary(
    summary: dict[str, object],
    output_directory: Path,
) -> Path:
    output_directory.mkdir(parents=True, exist_ok=True)
    summary_path = output_directory / 'evaluation_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary_path


def _load_dataset_root(dataset_yaml: Path) -> Path:
    try:
        config = yaml.safe_load(dataset_yaml.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f'cannot read dataset YAML {dataset_yaml}: {exc}') from exc
    if not isinstance(config, dict):
        raise ValueError(f'dataset YAML is not a mapping: {dataset_yaml}')
    if 'download' in config:
        raise ValueError('automatic dataset downloads are not allowed in this project')

    root = Path(str(config.get('path', '.')))
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    return root.resolve()


def _numeric_metrics(results: object) -> dict[str, float]:
    result_values = getattr(results, 'results_dict', {})
    metrics: dict[str, float] = {}
    if not isinstance(result_values, dict):
        return metrics
    for key, value in result_values.items():
        if isinstance(value, Real):
            metrics[str(key)] = float(value)
    return metrics


def _validate_inputs(config: EvaluationConfig) -> tuple[Path, dict[int, str], dict[str, object]]:
    model_path = Path(config.model_path).resolve()
    dataset_yaml = Path(config.dataset_yaml).resolve()
    output_directory = Path(config.output_directory).resolve()

    if not model_path.is_file():
        raise FileNotFoundError(f'model checkpoint does not exist: {model_path}')
    if not dataset_yaml.is_file():
        raise FileNotFoundError(f'dataset YAML does not exist: {dataset_yaml}')
    if output_directory.exists():
        raise FileExistsError(
            f'evaluation output directory already exists: {output_directory}. Choose a new directory.'
        )

    dataset_names = load_dataset_names(dataset_yaml)
    dataset_root = _load_dataset_root(dataset_yaml)
    dataset_report = validate_dataset(
        dataset_root,
        class_count=len(dataset_names),
        allow_missing_label_splits={'test'},
        allow_missing_splits={'test'},
    )
    if not dataset_report.ok:
        preview = '; '.join(dataset_report.errors[:5])
        raise ValueError(f'dataset validation failed: {preview}')
    if dataset_report.split_images.get(config.split, 0) == 0:
        raise ValueError(f'evaluation split contains no images: {config.split}')

    return model_path, dataset_names, dataset_report.to_dict()


def evaluate_model(config: EvaluationConfig) -> Path:
    model_path, dataset_names, dataset_report = _validate_inputs(config)
    if torch.cuda.is_available():
        raise RuntimeError('CUDA is available, but this project requires CPU-only evaluation')

    torch.set_num_threads(config.torch_threads)
    torch.set_num_interop_threads(config.torch_interop_threads)
    ultralytics_utils.NUM_THREADS = config.torch_threads
    ultralytics_torch_utils.NUM_THREADS = config.torch_threads

    dataset_yaml = Path(config.dataset_yaml).resolve()
    output_directory = Path(config.output_directory).resolve()
    model = YOLO(str(model_path))
    validate_model_class_mapping(model.names, dataset_names)

    started_at = perf_counter()
    results = model.val(
        data=str(dataset_yaml),
        split=config.split,
        device=config.device,
        imgsz=config.image_size,
        batch=config.batch,
        workers=config.workers,
        cache=config.cache,
        amp=config.amp,
        plots=config.plots,
        project=str(output_directory.parent),
        name=output_directory.name,
        exist_ok=False,
        verbose=True,
    )
    duration_seconds = perf_counter() - started_at

    actual_output_directory = Path(results.save_dir).resolve()
    if actual_output_directory != output_directory:
        raise RuntimeError(
            f'Ultralytics wrote evaluation output to {actual_output_directory}, '
            f'expected {output_directory}'
        )

    summary = {
        'model': model_path.as_posix(),
        'dataset_yaml': dataset_yaml.as_posix(),
        'split': config.split,
        'device': config.device,
        'torch_threads': config.torch_threads,
        'torch_interop_threads': config.torch_interop_threads,
        'imgsz': config.image_size,
        'batch': config.batch,
        'workers': config.workers,
        'cache': config.cache,
        'amp': config.amp,
        'plots': config.plots,
        'cuda_available': torch.cuda.is_available(),
        'model_device': str(next(model.model.parameters()).device),
        'class_names': dataset_names,
        'dataset_validation': dataset_report,
        'duration_seconds': round(duration_seconds, 3),
        'metrics': _numeric_metrics(results),
    }
    return write_evaluation_summary(summary, actual_output_directory)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Run CPU-only YOLO validation evaluation on the project val split.'
    )
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument('--split', choices=('val',), default='val')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT_DIRECTORY)
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--batch', type=int, default=2)
    parser.add_argument('--imgsz', type=int, default=512)
    parser.add_argument('--workers', type=int, default=0)
    parser.add_argument('--torch-threads', type=int, default=4)
    parser.add_argument('--no-plots', action='store_true')
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    try:
        config = build_evaluation_config(
            model_path=arguments.model,
            dataset_yaml=arguments.data,
            split=arguments.split,
            output_directory=arguments.output_dir,
            device=arguments.device,
            batch=arguments.batch,
            image_size=arguments.imgsz,
            workers=arguments.workers,
            torch_threads=arguments.torch_threads,
            plots=not arguments.no_plots,
        )
        summary_path = evaluate_model(config)
        print(f'Evaluation completed. Summary: {summary_path}')
        return 0
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
