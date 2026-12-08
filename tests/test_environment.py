from __future__ import annotations

import importlib
from pathlib import Path
import sys

import pytest
import torch
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_python_version() -> None:
    assert sys.version_info[:2] == (3, 12)


def test_cpu_only_torch() -> None:
    assert torch.__version__.endswith('+cpu')
    assert torch.version.cuda is None
    assert not torch.cuda.is_available()


@pytest.mark.parametrize(
    'module_name',
    ('torchvision', 'ultralytics', 'cv2', 'numpy', 'pandas', 'PIL', 'yaml'),
)
def test_required_imports(module_name: str) -> None:
    importlib.import_module(module_name)


def test_runtime_limits() -> None:
    runtime = yaml.safe_load((PROJECT_ROOT / 'configs' / 'runtime.yaml').read_text(encoding='utf-8'))
    assert runtime['project']['device'] == 'cpu'
    assert runtime['project']['allow_model_download'] is False
    assert runtime['project']['allow_dataset_download'] is False
    assert runtime['runtime']['torch_threads'] == 4
    assert runtime['runtime']['workers'] == 0
    assert runtime['baseline']['training_enabled'] is False


def test_approved_model_artifact_is_present_without_additional_models() -> None:
    directory = PROJECT_ROOT / 'models' / 'pretrained'
    entries = [entry for entry in directory.iterdir() if not entry.name.startswith('.')]
    assert {entry.name for entry in entries} == {'yolo11n.pt'}
    assert (directory / 'yolo11n.pt').stat().st_size == 5_613_764
