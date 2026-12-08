from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.assess_severity import run_severity_assessment
from src.pothole_system.severity import (
    MaintenanceIndicator,
    PotholeSeverity,
    SeverityCalculator,
    SeverityCategory,
    SeverityConfig,
)


@pytest.fixture
def calculator() -> SeverityCalculator:
    return SeverityCalculator()


def test_small_bounding_box_classified_as_low(calculator: SeverityCalculator) -> None:
    # 1000x1000 image, 100x100 box -> area = 10,000 -> norm_area = 0.01 (1%)
    # score = (0.01 / 0.10) * 100 = 10.0 -> LOW
    result = calculator.calculate_severity(
        bbox_xyxy=[100.0, 100.0, 200.0, 200.0],
        confidence=0.85,
        image_width=1000,
        image_height=1000,
    )
    assert result.bbox_width_px == 100.0
    assert result.bbox_height_px == 100.0
    assert result.bbox_area_px == 10000.0
    assert result.normalized_width == 0.1
    assert result.normalized_height == 0.1
    assert result.normalized_area == 0.01
    assert result.severity_score == 10.0
    assert result.severity_category == SeverityCategory.LOW.value


def test_medium_bounding_box_classified_as_medium(calculator: SeverityCalculator) -> None:
    # 1000x1000 image, 200x200 box -> area = 40,000 -> norm_area = 0.04 (4%)
    # score = (0.04 / 0.10) * 100 = 40.0 -> MEDIUM
    result = calculator.calculate_severity(
        bbox_xyxy=[100.0, 100.0, 300.0, 300.0],
        confidence=0.90,
        image_width=1000,
        image_height=1000,
    )
    assert result.bbox_area_px == 40000.0
    assert result.normalized_area == 0.04
    assert result.severity_score == 40.0
    assert result.severity_category == SeverityCategory.MEDIUM.value


def test_large_bounding_box_classified_as_high(calculator: SeverityCalculator) -> None:
    # 1000x1000 image, 300x300 box -> area = 90,000 -> norm_area = 0.09 (9%)
    # score = (0.09 / 0.10) * 100 = 90.0 -> HIGH
    result = calculator.calculate_severity(
        bbox_xyxy=[100.0, 100.0, 400.0, 400.0],
        confidence=0.95,
        image_width=1000,
        image_height=1000,
    )
    assert result.bbox_area_px == 90000.0
    assert result.normalized_area == 0.09
    assert result.severity_score == 90.0
    assert result.severity_category == SeverityCategory.HIGH.value


def test_severity_score_capped_at_100(calculator: SeverityCalculator) -> None:
    # 1000x1000 image, 500x500 box -> area = 250,000 -> norm_area = 0.25 (25%)
    # raw score = 250 -> capped at 100.0
    result = calculator.calculate_severity(
        bbox_xyxy=[0.0, 0.0, 500.0, 500.0],
        confidence=0.99,
        image_width=1000,
        image_height=1000,
    )
    assert result.severity_score == 100.0
    assert result.severity_category == SeverityCategory.HIGH.value


def test_severity_score_boundaries(calculator: SeverityCalculator) -> None:
    # Boundary exactly below 25.0
    assert calculator.classify_severity(24.99) == SeverityCategory.LOW
    # Boundary at exactly 25.0
    assert calculator.classify_severity(25.00) == SeverityCategory.MEDIUM
    # Boundary below 60.0
    assert calculator.classify_severity(59.99) == SeverityCategory.MEDIUM
    # Boundary at exactly 60.0
    assert calculator.classify_severity(60.00) == SeverityCategory.HIGH


def test_confidence_recorded_separately_from_severity(calculator: SeverityCalculator) -> None:
    # Low confidence but large box
    result_low_conf = calculator.calculate_severity(
        bbox_xyxy=[0.0, 0.0, 300.0, 300.0],
        confidence=0.25,
        image_width=1000,
        image_height=1000,
    )
    # High confidence but small box
    result_high_conf = calculator.calculate_severity(
        bbox_xyxy=[0.0, 0.0, 50.0, 50.0],
        confidence=0.99,
        image_width=1000,
        image_height=1000,
    )
    assert result_low_conf.confidence == 0.25
    assert result_low_conf.severity_category == SeverityCategory.HIGH.value
    assert result_high_conf.confidence == 0.99
    assert result_high_conf.severity_category == SeverityCategory.LOW.value


def test_empty_detections_returns_no_detections_indicator(calculator: SeverityCalculator) -> None:
    summary = calculator.assess_image(
        image_id='empty.jpg',
        image_width=640,
        image_height=640,
        raw_detections=[],
    )
    assert summary.total_detections == 0
    assert summary.valid_detections == 0
    assert summary.low_count == 0
    assert summary.medium_count == 0
    assert summary.high_count == 0
    assert summary.visual_maintenance_indicator == MaintenanceIndicator.NO_DETECTIONS.value
    assert summary.detections == []
    assert summary.rejected_detections == []


def test_multiple_detections_highest_severity_takes_precedence(calculator: SeverityCalculator) -> None:
    raw_dets = [
        {'bbox_xyxy': [10.0, 10.0, 50.0, 50.0], 'confidence': 0.8},   # Small -> LOW
        {'bbox_xyxy': [100.0, 100.0, 300.0, 300.0], 'confidence': 0.8}, # Medium -> MEDIUM
        {'bbox_xyxy': [200.0, 200.0, 500.0, 500.0], 'confidence': 0.8}, # Large -> HIGH
    ]
    summary = calculator.assess_image(
        image_id='multi.jpg',
        image_width=1000,
        image_height=1000,
        raw_detections=raw_dets,
    )
    assert summary.total_detections == 3
    assert summary.valid_detections == 3
    assert summary.low_count == 1
    assert summary.medium_count == 1
    assert summary.high_count == 1
    assert summary.visual_maintenance_indicator == MaintenanceIndicator.HIGH.value


def test_multiple_low_detections_gives_low_indicator(calculator: SeverityCalculator) -> None:
    raw_dets = [
        {'bbox_xyxy': [10.0, 10.0, 50.0, 50.0], 'confidence': 0.8},
        {'bbox_xyxy': [60.0, 60.0, 90.0, 90.0], 'confidence': 0.75},
    ]
    summary = calculator.assess_image(
        image_id='multi_low.jpg',
        image_width=1000,
        image_height=1000,
        raw_detections=raw_dets,
    )
    assert summary.low_count == 2
    assert summary.visual_maintenance_indicator == MaintenanceIndicator.LOW.value


def test_invalid_image_dimensions_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='dimensions must be strictly positive'):
        calculator.calculate_severity([0, 0, 10, 10], 0.8, image_width=0, image_height=500)

    with pytest.raises(ValueError, match='dimensions must be strictly positive'):
        calculator.calculate_severity([0, 0, 10, 10], 0.8, image_width=500, image_height=-20)

    with pytest.raises(ValueError, match='dimensions must be finite'):
        calculator.calculate_severity([0, 0, 10, 10], 0.8, image_width=float('nan'), image_height=500)

    with pytest.raises(ValueError, match='dimensions cannot be None'):
        calculator.calculate_severity([0, 0, 10, 10], 0.8, image_width=None, image_height=500)


def test_reversed_coordinates_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='reversed horizontal coordinates'):
        calculator.calculate_severity([200, 10, 100, 50], 0.8, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='reversed vertical coordinates'):
        calculator.calculate_severity([10, 200, 50, 100], 0.8, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='reversed horizontal coordinates'):
        calculator.calculate_severity([100, 10, 100, 50], 0.8, image_width=500, image_height=500)


def test_out_of_image_coordinates_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='exceeds image bounds'):
        calculator.calculate_severity([10, 10, 600, 100], 0.8, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='exceeds image bounds'):
        calculator.calculate_severity([10, 10, 100, 550], 0.8, image_width=500, image_height=500)


def test_negative_coordinates_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='negative bounding-box coordinates'):
        calculator.calculate_severity([-5, 10, 100, 100], 0.8, image_width=500, image_height=500)


def test_nan_and_inf_coordinates_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='not finite'):
        calculator.calculate_severity([float('nan'), 10, 100, 100], 0.8, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='not finite'):
        calculator.calculate_severity([0, 10, float('inf'), 100], 0.8, image_width=500, image_height=500)


def test_missing_and_invalid_confidence_rejected(calculator: SeverityCalculator) -> None:
    with pytest.raises(ValueError, match='confidence cannot be None'):
        calculator.calculate_severity([10, 10, 100, 100], None, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='confidence must be between 0.0 and 1.0'):
        calculator.calculate_severity([10, 10, 100, 100], 1.5, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='confidence must be between 0.0 and 1.0'):
        calculator.calculate_severity([10, 10, 100, 100], -0.1, image_width=500, image_height=500)

    with pytest.raises(ValueError, match='confidence must be finite'):
        calculator.calculate_severity([10, 10, 100, 100], float('nan'), image_width=500, image_height=500)


def test_mixed_valid_and_invalid_detections(calculator: SeverityCalculator) -> None:
    raw_dets = [
        {'bbox_xyxy': [10.0, 10.0, 50.0, 50.0], 'confidence': 0.9},    # Valid
        {'bbox_xyxy': [200.0, 10.0, 100.0, 50.0], 'confidence': 0.8},  # Reversed x
        'not_a_dict',                                                   # Non-dict
        {'bbox_xyxy': [10.0, 10.0, 600.0, 100.0], 'confidence': 0.8},  # Out of bounds
        {'bbox_xyxy': [20.0, 20.0, 80.0, 80.0], 'confidence': 0.85},   # Valid
    ]
    summary = calculator.assess_image(
        image_id='mixed.jpg',
        image_width=500,
        image_height=500,
        raw_detections=raw_dets,
    )
    assert summary.total_detections == 5
    assert summary.valid_detections == 2
    assert len(summary.rejected_detections) == 3
    assert summary.low_count == 2
    assert summary.visual_maintenance_indicator == MaintenanceIndicator.LOW.value


def test_reproducible_calculations(calculator: SeverityCalculator) -> None:
    res1 = calculator.calculate_severity([50, 50, 150, 150], 0.77, 640, 640)
    res2 = calculator.calculate_severity([50, 50, 150, 150], 0.77, 640, 640)
    assert res1.to_dict() == res2.to_dict()


def test_batch_assessment_and_json_generation(tmp_path: Path) -> None:
    input_json = tmp_path / 'mock_detections.json'
    mock_payload = {
        'model': 'best.pt',
        'confidence_threshold': 0.25,
        'results': [
            {
                'image': 'fake1.jpg',
                'detections': [
                    {'bbox_xyxy': [10.0, 10.0, 100.0, 100.0], 'confidence': 0.88},
                ],
            },
            {
                'image': 'fake2.jpg',
                'detections': [],
            },
        ],
    }
    input_json.write_text(json.dumps(mock_payload), encoding='utf-8')

    out_dir = tmp_path / 'severity_run'
    results_path, summary_path = run_severity_assessment(
        detections_json=input_json,
        output_dir=out_dir,
        default_image_size=(500, 500),
    )

    assert results_path.is_file()
    assert summary_path.is_file()

    results_data = json.loads(results_path.read_text(encoding='utf-8'))
    summary_data = json.loads(summary_path.read_text(encoding='utf-8'))

    assert results_data['assessment_type'] == 'prototype_visual_heuristic'
    assert len(results_data['results']) == 2
    assert summary_data['total_images'] == 2
    assert summary_data['images_with_detections'] == 1
    assert summary_data['images_without_detections'] == 1
    assert summary_data['total_valid_detections'] == 1
    assert summary_data['counts_by_maintenance_indicator']['MEDIUM'] == 1
    assert summary_data['counts_by_maintenance_indicator']['NO_DETECTIONS'] == 1
