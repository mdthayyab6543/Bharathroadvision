from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.train import (
    build_training_config,
    resolve_run_directory,
    validate_dataset_config,
    write_training_config,
    write_training_summary,
)


class FakeTrainingResults:
    results_dict = {
        'train/box_loss': 1.25,
        'metrics/mAP50(B)': 0.42,
        'not_numeric': 'ignored',
    }


def test_build_training_config_uses_cpu_pilot_defaults(tmp_path: Path) -> None:
    config = build_training_config(
        model_path=tmp_path / 'yolo11n.pt',
        dataset_yaml=tmp_path / 'dataset.yaml',
        run_directory=tmp_path / 'run',
    )

    assert config.epochs == 5
    assert config.batch == 2
    assert config.image_size == 512
    assert config.workers == 0
    assert config.device == 'cpu'
    assert config.cache is False
    assert config.amp is False
    assert config.torch_threads == 4
    assert config.resume_checkpoint is None


def test_build_training_config_rejects_invalid_pilot_values(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='batch'):
        build_training_config(
            model_path=tmp_path / 'model.pt',
            dataset_yaml=tmp_path / 'dataset.yaml',
            run_directory=tmp_path / 'run',
            batch=1,
        )


def test_validate_dataset_config_accepts_project_yaml() -> None:
    names = validate_dataset_config(Path('configs/dataset.yaml'))

    assert names == {0: 'pothole'}


def test_write_training_config_round_trips_json(tmp_path: Path) -> None:
    run_directory = tmp_path / 'run'
    config = build_training_config(
        model_path=tmp_path / 'model.pt',
        dataset_yaml=tmp_path / 'dataset.yaml',
        run_directory=run_directory,
    )

    config_path = write_training_config(config, run_directory)
    saved_config = json.loads(config_path.read_text(encoding='utf-8'))

    assert saved_config['device'] == 'cpu'
    assert saved_config['epochs'] == 5
    assert saved_config['run_directory'] == run_directory.as_posix()


def test_write_training_summary_records_metrics_and_artifact_paths(tmp_path: Path) -> None:
    run_directory = tmp_path / 'run'
    config = build_training_config(
        model_path=tmp_path / 'model.pt',
        dataset_yaml=tmp_path / 'dataset.yaml',
        run_directory=run_directory,
    )

    summary_path = write_training_summary(FakeTrainingResults(), config, run_directory)
    summary = json.loads(summary_path.read_text(encoding='utf-8'))

    assert summary['device'] == 'cpu'
    assert summary['epochs_requested'] == 5
    assert summary['metrics'] == {
        'train/box_loss': 1.25,
        'metrics/mAP50(B)': 0.42,
    }
    assert summary['best_checkpoint'].endswith('weights/best.pt')
    assert summary['last_checkpoint'].endswith('weights/last.pt')


def test_resume_run_directory_uses_checkpoint_run_folder(tmp_path: Path) -> None:
    checkpoint = tmp_path / 'cpu_pilot_5ep' / 'weights' / 'last.pt'

    assert resolve_run_directory(None, checkpoint) == checkpoint.parent.parent
