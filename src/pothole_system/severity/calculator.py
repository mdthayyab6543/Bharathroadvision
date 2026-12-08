from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import math
from pathlib import Path
from typing import Any, Sequence

import yaml


class SeverityCategory(str, Enum):
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


class MaintenanceIndicator(str, Enum):
    NO_DETECTIONS = 'NO_DETECTIONS'
    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


@dataclass(frozen=True)
class SeverityConfig:
    reference_area_ratio: float = 0.10
    score_scale_max: float = 100.0
    low_upper_bound: float = 25.0
    medium_upper_bound: float = 60.0
    assessment_type: str = 'prototype_visual_heuristic'

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SeverityConfig:
        thresholds = data.get('thresholds', {})
        return cls(
            reference_area_ratio=float(data.get('reference_area_ratio', 0.10)),
            score_scale_max=float(data.get('score_scale_max', 100.0)),
            low_upper_bound=float(thresholds.get('low_upper_bound', 25.0)),
            medium_upper_bound=float(thresholds.get('medium_upper_bound', 60.0)),
            assessment_type=str(data.get('assessment_type', 'prototype_visual_heuristic')),
        )

    @classmethod
    def from_yaml(cls, yaml_path: Path) -> SeverityConfig:
        if not yaml_path.is_file():
            raise FileNotFoundError(f'severity config YAML not found: {yaml_path}')
        content = yaml.safe_load(yaml_path.read_text(encoding='utf-8'))
        if not isinstance(content, dict):
            raise ValueError(f'severity config must be a YAML mapping: {yaml_path}')
        return cls.from_dict(content)


@dataclass
class PotholeSeverity:
    detection_index: int
    class_id: int
    class_name: str
    confidence: float
    bbox_xyxy: list[float]
    bbox_width_px: float
    bbox_height_px: float
    bbox_area_px: float
    normalized_width: float
    normalized_height: float
    normalized_area: float
    severity_score: float
    severity_category: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ImageSeveritySummary:
    image_id: str
    image_width: int
    image_height: int
    total_detections: int
    valid_detections: int
    low_count: int
    medium_count: int
    high_count: int
    visual_maintenance_indicator: str
    detections: list[PotholeSeverity] = field(default_factory=list)
    rejected_detections: list[dict[str, Any]] = field(default_factory=list)
    disclaimer: str = (
        'PROTOTYPE VISUAL HEURISTIC ONLY. Does not measure true pothole depth, '
        'volume, or structural road distress. Not an engineering-approved maintenance decision.'
    )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data['detections'] = [d.to_dict() for d in self.detections]
        return data


class SeverityCalculator:
    '''Calculates 2D visual severity heuristic scores from bounding-box detections.'''

    def __init__(self, config: SeverityConfig | None = None) -> None:
        self.config = config or SeverityConfig()
        if self.config.reference_area_ratio <= 0.0 or not math.isfinite(self.config.reference_area_ratio):
            raise ValueError('reference_area_ratio must be a finite positive number')
        if self.config.low_upper_bound >= self.config.medium_upper_bound:
            raise ValueError('low_upper_bound must be strictly less than medium_upper_bound')

    @staticmethod
    def validate_image_dimensions(width: Any, height: Any) -> tuple[int, int]:
        if width is None or height is None:
            raise ValueError('image dimensions cannot be None')
        try:
            w_float = float(width)
            h_float = float(height)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'image dimensions must be numeric: width={width}, height={height}') from exc

        if not math.isfinite(w_float) or not math.isfinite(h_float):
            raise ValueError(f'image dimensions must be finite: width={width}, height={height}')
        if w_float <= 0.0 or h_float <= 0.0:
            raise ValueError(f'image dimensions must be strictly positive: width={width}, height={height}')

        return int(round(w_float)), int(round(h_float))

    @staticmethod
    def validate_bounding_box(bbox: Any, image_width: int, image_height: int) -> list[float]:
        if bbox is None:
            raise ValueError('bounding box cannot be None')
        if not isinstance(bbox, (list, tuple)):
            raise ValueError(f'bounding box must be a list or tuple, got {type(bbox).__name__}')
        if len(bbox) != 4:
            raise ValueError(f'bounding box must contain exactly 4 coordinates, got {len(bbox)}')

        coords: list[float] = []
        for i, val in enumerate(bbox):
            if val is None:
                raise ValueError(f'bounding box coordinate at index {i} is None')
            try:
                f_val = float(val)
            except (TypeError, ValueError) as exc:
                raise ValueError(f'bounding box coordinate at index {i} is not numeric: {val}') from exc
            if not math.isfinite(f_val):
                raise ValueError(f'bounding box coordinate at index {i} is not finite: {val}')
            coords.append(f_val)

        x1, y1, x2, y2 = coords
        if x1 < 0.0 or y1 < 0.0:
            raise ValueError(f'negative bounding-box coordinates not allowed: [{x1}, {y1}, {x2}, {y2}]')
        if x1 >= x2:
            raise ValueError(f'invalid or reversed horizontal coordinates: x1 ({x1}) >= x2 ({x2})')
        if y1 >= y2:
            raise ValueError(f'invalid or reversed vertical coordinates: y1 ({y1}) >= y2 ({y2})')
        if x2 > float(image_width) or y2 > float(image_height):
            raise ValueError(
                f'out-of-image coordinates: box [{x1}, {y1}, {x2}, {y2}] exceeds '
                f'image bounds ({image_width}x{image_height})'
            )

        return coords

    @staticmethod
    def validate_confidence(confidence: Any) -> float:
        if confidence is None:
            raise ValueError('confidence cannot be None')
        try:
            conf = float(confidence)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'confidence must be numeric: {confidence}') from exc
        if not math.isfinite(conf):
            raise ValueError(f'confidence must be finite: {confidence}')
        if not 0.0 <= conf <= 1.0:
            raise ValueError(f'confidence must be between 0.0 and 1.0, got: {confidence}')
        return conf

    def classify_severity(self, score: float) -> SeverityCategory:
        if score < self.config.low_upper_bound:
            return SeverityCategory.LOW
        if score < self.config.medium_upper_bound:
            return SeverityCategory.MEDIUM
        return SeverityCategory.HIGH

    def calculate_severity(
        self,
        bbox_xyxy: Sequence[float],
        confidence: float,
        image_width: int,
        image_height: int,
        class_id: int = 0,
        class_name: str = 'pothole',
        detection_index: int = 0,
    ) -> PotholeSeverity:
        valid_w, valid_h = self.validate_image_dimensions(image_width, image_height)
        coords = self.validate_bounding_box(bbox_xyxy, valid_w, valid_h)
        valid_conf = self.validate_confidence(confidence)

        x1, y1, x2, y2 = coords
        bbox_width_px = round(x2 - x1, 3)
        bbox_height_px = round(y2 - y1, 3)
        bbox_area_px = round(bbox_width_px * bbox_height_px, 3)

        img_area = float(valid_w * valid_h)
        normalized_width = round(bbox_width_px / float(valid_w), 6)
        normalized_height = round(bbox_height_px / float(valid_h), 6)
        normalized_area = round(bbox_area_px / img_area, 6)

        raw_score = (normalized_area / self.config.reference_area_ratio) * self.config.score_scale_max
        severity_score = round(min(self.config.score_scale_max, max(0.0, raw_score)), 2)
        category = self.classify_severity(severity_score)

        return PotholeSeverity(
            detection_index=detection_index,
            class_id=int(class_id),
            class_name=str(class_name),
            confidence=round(valid_conf, 6),
            bbox_xyxy=[round(c, 3) for c in coords],
            bbox_width_px=bbox_width_px,
            bbox_height_px=bbox_height_px,
            bbox_area_px=bbox_area_px,
            normalized_width=normalized_width,
            normalized_height=normalized_height,
            normalized_area=normalized_area,
            severity_score=severity_score,
            severity_category=category.value,
        )

    def assess_image(
        self,
        image_id: str,
        image_width: int,
        image_height: int,
        raw_detections: Sequence[dict[str, Any]],
    ) -> ImageSeveritySummary:
        valid_w, valid_h = self.validate_image_dimensions(image_width, image_height)

        valid_results: list[PotholeSeverity] = []
        rejected: list[dict[str, Any]] = []

        low_count = 0
        medium_count = 0
        high_count = 0

        for idx, det in enumerate(raw_detections):
            if not isinstance(det, dict):
                rejected.append({
                    'detection_index': idx,
                    'raw_detection': det,
                    'reason': f'detection entry must be a dictionary, got {type(det).__name__}',
                })
                continue

            bbox = det.get('bbox_xyxy') or det.get('box_xyxy') or det.get('bbox')
            confidence = det.get('confidence')
            class_id = det.get('class_id', 0)
            class_name = det.get('class_name', 'pothole')

            try:
                result = self.calculate_severity(
                    bbox_xyxy=bbox,
                    confidence=confidence,
                    image_width=valid_w,
                    image_height=valid_h,
                    class_id=class_id,
                    class_name=class_name,
                    detection_index=idx,
                )
                valid_results.append(result)
                if result.severity_category == SeverityCategory.LOW.value:
                    low_count += 1
                elif result.severity_category == SeverityCategory.MEDIUM.value:
                    medium_count += 1
                elif result.severity_category == SeverityCategory.HIGH.value:
                    high_count += 1
            except Exception as exc:
                rejected.append({
                    'detection_index': idx,
                    'raw_detection': det,
                    'reason': str(exc),
                })

        # Maintenance indicator selection: highest severity among valid detections
        if not valid_results:
            indicator = MaintenanceIndicator.NO_DETECTIONS.value
        elif high_count > 0:
            indicator = MaintenanceIndicator.HIGH.value
        elif medium_count > 0:
            indicator = MaintenanceIndicator.MEDIUM.value
        else:
            indicator = MaintenanceIndicator.LOW.value

        return ImageSeveritySummary(
            image_id=str(image_id),
            image_width=valid_w,
            image_height=valid_h,
            total_detections=len(raw_detections),
            valid_detections=len(valid_results),
            low_count=low_count,
            medium_count=medium_count,
            high_count=high_count,
            visual_maintenance_indicator=indicator,
            detections=valid_results,
            rejected_detections=rejected,
        )
