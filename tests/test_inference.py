from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from scripts.infer import (
    format_detection,
    format_image_result,
    resolve_input_images,
    run_inference,
    save_annotated_image,
    validate_model_class_mapping,
    write_results_json,
)


def test_format_detection_returns_stable_json_fields() -> None:
    detection = format_detection(
        class_id=0,
        class_name='pothole',
        confidence=0.87654321,
        box_xyxy=[10.12345, 20.98765, 100.55555, 120.44444],
    )

    assert detection == {
        'class_id': 0,
        'class_name': 'pothole',
        'confidence': 0.876543,
        'bbox_xyxy': [10.123, 20.988, 100.556, 120.444],
    }


def test_format_image_result_records_time_and_detections(tmp_path: Path) -> None:
    result = format_image_result(
        image_path=tmp_path / 'input.jpg',
        annotated_output=tmp_path / 'annotated.jpg',
        inference_time_ms=12.34567,
        detections=[{'class_id': 0, 'class_name': 'pothole'}],
    )

    assert result['image'].endswith('input.jpg')
    assert result['annotated_output'].endswith('annotated.jpg')
    assert result['inference_time_ms'] == 12.346
    assert result['detections'] == [{'class_id': 0, 'class_name': 'pothole'}]


def test_write_results_json_creates_parent_and_round_trips(tmp_path: Path) -> None:
    output_path = tmp_path / 'reports' / 'detections.json'
    payload = {'device': 'cpu', 'results': []}

    write_results_json(payload, output_path)

    assert json.loads(output_path.read_text(encoding='utf-8')) == payload


def test_save_annotated_image_writes_output(tmp_path: Path) -> None:
    output_path = tmp_path / 'annotated' / 'image.jpg'
    image = np.zeros((24, 32, 3), dtype=np.uint8)
    image[:, :, 1] = 128

    save_annotated_image(image, output_path)

    assert output_path.exists()
    with Image.open(output_path) as saved_image:
        assert saved_image.size == (32, 24)


def test_resolve_input_images_accepts_file_and_directory(tmp_path: Path) -> None:
    first_image = tmp_path / 'b.jpg'
    nested_image = tmp_path / 'nested' / 'a.png'
    first_image.parent.mkdir(parents=True, exist_ok=True)
    nested_image.parent.mkdir(parents=True, exist_ok=True)
    Image.new('RGB', (8, 8), (10, 20, 30)).save(first_image)
    Image.new('RGB', (8, 8), (30, 20, 10)).save(nested_image)
    (tmp_path / 'notes.txt').write_text('not an image', encoding='utf-8')

    assert resolve_input_images(first_image) == [first_image]
    assert resolve_input_images(tmp_path) == [first_image, nested_image]


def test_validate_model_class_mapping_rejects_coco_names() -> None:
    with pytest.raises(ValueError, match='does not match'):
        validate_model_class_mapping({0: 'person', 1: 'bicycle'}, {0: 'pothole'})


def test_run_inference_validates_inputs(tmp_path: Path) -> None:
    non_existent_model = tmp_path / 'missing.pt'
    with pytest.raises(FileNotFoundError, match='model checkpoint does not exist'):
        run_inference(model_path=non_existent_model, input_path=tmp_path)

    dummy_model = tmp_path / 'model.pt'
    dummy_model.write_text('content', encoding='utf-8')

    with pytest.raises(ValueError, match='confidence must be between 0 and 1'):
        run_inference(model_path=dummy_model, input_path=tmp_path, confidence=-0.1)

    with pytest.raises(ValueError, match='image size must be positive'):
        run_inference(model_path=dummy_model, input_path=tmp_path, image_size=0)

    with pytest.raises(ValueError, match='torch thread count must be positive'):
        run_inference(model_path=dummy_model, input_path=tmp_path, torch_threads=0)

