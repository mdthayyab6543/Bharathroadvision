from __future__ import annotations

import importlib
import importlib.metadata
import sys
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REQUIRED_IMPORTS = {
    'torch': 'torch',
    'torchvision': 'torchvision',
    'ultralytics': 'ultralytics',
    'cv2': 'opencv-python',
    'numpy': 'numpy',
    'pandas': 'pandas',
    'PIL': 'Pillow',
    'yaml': 'PyYAML',
}


def main() -> int:
    errors: list[str] = []
    print(f'Project root: {PROJECT_ROOT}')
    print(f'Python executable: {sys.executable}')
    print(f'Python version: {sys.version.split()[0]}')

    if sys.version_info[:2] != (3, 12):
        errors.append(f'Expected Python 3.12, found {sys.version.split()[0]}')

    try:
        import torch

        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        print(f'PyTorch version: {torch.__version__}')
        print(f'PyTorch CUDA build: {torch.version.cuda}')
        print(f'CUDA available: {torch.cuda.is_available()}')
        print(f'PyTorch threads: {torch.get_num_threads()}')
        print(f'PyTorch inter-op threads: {torch.get_num_interop_threads()}')

        if not torch.__version__.endswith('+cpu'):
            errors.append(f'Expected a +cpu PyTorch build, found {torch.__version__}')
        if torch.version.cuda is not None:
            errors.append(f'Expected no CUDA build, found CUDA {torch.version.cuda}')
        if torch.cuda.is_available():
            errors.append('CUDA is available but CPU-only mode is required')
        if torch.get_num_threads() != 4:
            errors.append('PyTorch thread count is not 4')
        if torch.get_num_interop_threads() != 1:
            errors.append('PyTorch inter-op thread count is not 1')
    except Exception as exc:
        errors.append(f'PyTorch check failed: {exc}')

    for import_name, distribution_name in REQUIRED_IMPORTS.items():
        try:
            importlib.import_module(import_name)
            version = importlib.metadata.version(distribution_name)
            print(f'{distribution_name}: {version}')
        except Exception as exc:
            errors.append(f'{distribution_name} import failed: {exc}')

    runtime_path = PROJECT_ROOT / 'configs' / 'runtime.yaml'
    try:
        runtime = yaml.safe_load(runtime_path.read_text(encoding='utf-8'))
        if runtime['project']['device'] != 'cpu':
            errors.append('Runtime device must be cpu')
        if runtime['project']['allow_model_download'] is not False:
            errors.append('Model downloads must remain disabled')
        if runtime['project']['allow_dataset_download'] is not False:
            errors.append('Dataset downloads must remain disabled')
        if runtime['runtime']['torch_threads'] != 4:
            errors.append('Runtime torch_threads must be 4')
        if runtime['runtime']['workers'] != 0:
            errors.append('Runtime workers must be 0')
        if runtime['baseline']['training_enabled'] is not False:
            errors.append('Training must remain disabled')
    except Exception as exc:
        errors.append(f'Runtime configuration check failed: {exc}')

    raw_directory = PROJECT_ROOT / 'data' / 'raw'
    if not raw_directory.is_dir():
        errors.append(f'Raw data directory is missing: {raw_directory}')
    else:
        print(f'Raw data directory: {raw_directory}')

    pretrained_directory = PROJECT_ROOT / 'models' / 'pretrained'
    expected_model = pretrained_directory / 'yolo11n.pt'
    pretrained_entries = [
        entry for entry in pretrained_directory.iterdir() if not entry.name.startswith('.')
    ]
    unexpected_models = [entry.name for entry in pretrained_entries if entry.name != expected_model.name]
    if unexpected_models:
        errors.append(f'Unexpected pretrained model files: {", ".join(unexpected_models)}')
    if not expected_model.is_file():
        errors.append(f'Expected pretrained model is missing: {expected_model}')
    elif expected_model.stat().st_size != 5_613_764:
        errors.append(
            f'Unexpected yolo11n.pt size: {expected_model.stat().st_size} bytes'
        )

    if errors:
        print('ENVIRONMENT CHECK: FAIL')
        for error in errors:
            print(f'- {error}')
        return 1

    print('ENVIRONMENT CHECK: PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

