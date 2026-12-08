from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.evaluate import (
    _numeric_metrics,
    _validate_inputs,
    build_evaluation_config,
    write_evaluation_summary,
)
from scripts.review_samples import compute_iou


def test_build_evaluation_config_uses_cpu_validation_defaults(tmp_path: Path) -> None:
    config = build_evaluation_config(
        model_path=tmp_path / 'best.pt',
        dataset_yaml=tmp_path / 'dataset.yaml',
        output_directory=tmp_path / 'evaluation',
    )

    assert config.split == 'val'
    assert config.device == 'cpu'
    assert config.batch == 2
    assert config.image_size == 512
    assert config.workers == 0
    assert config.cache is False
    assert config.amp is False
    assert config.torch_threads == 4
    assert config.plots is True


def test_build_evaluation_config_rejects_non_validation_settings(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='validation split'):
        build_evaluation_config(
            model_path=tmp_path / 'best.pt',
            dataset_yaml=tmp_path / 'dataset.yaml',
            output_directory=tmp_path / 'evaluation',
            split='train',
        )

    with pytest.raises(ValueError, match='device=cpu'):
        build_evaluation_config(
            model_path=tmp_path / 'best.pt',
            dataset_yaml=tmp_path / 'dataset.yaml',
            output_directory=tmp_path / 'evaluation',
            device='cuda:0',
        )


def test_write_evaluation_summary_round_trips_json(tmp_path: Path) -> None:
    output_directory = tmp_path / 'evaluation'
    summary = {'device': 'cpu', 'split': 'val', 'metrics': {'metrics/mAP50(B)': 0.25}}

    summary_path = write_evaluation_summary(summary, output_directory)

    assert summary_path == output_directory / 'evaluation_summary.json'
    assert json.loads(summary_path.read_text(encoding='utf-8')) == summary


def test_validate_inputs_raises_on_missing_model(tmp_path: Path) -> None:
    config = build_evaluation_config(
        model_path=tmp_path / 'non_existent_model.pt',
        dataset_yaml=tmp_path / 'dataset.yaml',
        output_directory=tmp_path / 'eval_out',
    )
    with pytest.raises(FileNotFoundError, match='model checkpoint does not exist'):
        _validate_inputs(config)


def test_validate_inputs_raises_on_missing_dataset(tmp_path: Path) -> None:
    dummy_model = tmp_path / 'dummy.pt'
    dummy_model.write_text('model', encoding='utf-8')
    config = build_evaluation_config(
        model_path=dummy_model,
        dataset_yaml=tmp_path / 'non_existent_dataset.yaml',
        output_directory=tmp_path / 'eval_out',
    )
    with pytest.raises(FileNotFoundError, match='dataset YAML does not exist'):
        _validate_inputs(config)


def test_validate_inputs_raises_on_existing_output_directory(tmp_path: Path) -> None:
    dummy_model = tmp_path / 'dummy.pt'
    dummy_model.write_text('model', encoding='utf-8')
    dummy_dataset = tmp_path / 'dataset.yaml'
    dummy_dataset.write_text('names: [pothole]\n', encoding='utf-8')
    existing_output = tmp_path / 'existing_eval'
    existing_output.mkdir(parents=True)
    config = build_evaluation_config(
        model_path=dummy_model,
        dataset_yaml=dummy_dataset,
        output_directory=existing_output,
    )
    with pytest.raises(FileExistsError, match='evaluation output directory already exists'):
        _validate_inputs(config)


def test_numeric_metrics_extracts_real_values() -> None:
    class DummyResults:
        def __init__(self) -> None:
            self.results_dict = {
                'metrics/precision(B)': 0.347,
                'metrics/recall(B)': 0.264,
                'text_field': 'ignore_me',
            }

    metrics = _numeric_metrics(DummyResults())
    assert metrics == {
        'metrics/precision(B)': 0.347,
        'metrics/recall(B)': 0.264,
    }


def test_compute_iou_review_samples() -> None:
    box_a = [0.0, 0.0, 10.0, 10.0]
    box_b = [0.0, 0.0, 10.0, 10.0]
    assert compute_iou(box_a, box_b) == 1.0

    box_c = [20.0, 20.0, 30.0, 30.0]
    assert compute_iou(box_a, box_c) == 0.0

    box_d = [5.0, 0.0, 15.0, 10.0]
    assert abs(compute_iou(box_a, box_d) - (1.0 / 3.0)) < 1e-4

    with pytest.raises(ValueError, match='boxes must contain exactly four'):
        compute_iou([1.0, 2.0], [1.0, 2.0, 3.0, 4.0])

