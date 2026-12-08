from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pothole_system.severity.calculator import (
    ImageSeveritySummary,
    SeverityCalculator,
    SeverityConfig,
)

DEFAULT_CONFIG_PATH = PROJECT_ROOT / 'configs' / 'severity.yaml'
DEFAULT_DETECTIONS_PATH = (
    PROJECT_ROOT
    / 'outputs'
    / 'inference'
    / 'phase5_validation_samples_20261113_verified'
    / 'detections.json'
)


def resolve_image_path(image_str: str, project_root: Path = PROJECT_ROOT) -> Path | None:
    path = Path(image_str)
    if path.is_file():
        return path.resolve()
    candidate = (project_root / path).resolve()
    if candidate.is_file():
        return candidate
    return None


def get_image_dimensions(
    image_str: str,
    default_size: tuple[int, int] | None = None,
    project_root: Path = PROJECT_ROOT,
) -> tuple[int, int]:
    resolved = resolve_image_path(image_str, project_root)
    if resolved is not None:
        try:
            with Image.open(resolved) as img:
                return img.size
        except Exception as exc:
            if default_size is not None:
                return default_size
            raise ValueError(f'failed to read dimensions from {resolved}: {exc}') from exc

    if default_size is not None:
        return default_size
    raise FileNotFoundError(f'image file not found to determine dimensions: {image_str}')


def run_severity_assessment(
    detections_json: Path,
    config_yaml: Path = DEFAULT_CONFIG_PATH,
    output_dir: Path | None = None,
    default_image_size: tuple[int, int] | None = None,
    overwrite: bool = False,
) -> tuple[Path, Path]:
    if not detections_json.is_file():
        raise FileNotFoundError(f'detections JSON does not exist: {detections_json}')

    config = SeverityConfig.from_yaml(config_yaml)
    calculator = SeverityCalculator(config)

    raw_data = json.loads(detections_json.read_text(encoding='utf-8'))
    results_list = raw_data.get('results', [])
    if not isinstance(results_list, list):
        raise ValueError(f'detections JSON must contain a "results" list: {detections_json}')

    if output_dir is None:
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        output_dir = PROJECT_ROOT / 'outputs' / 'severity' / f'run_{timestamp}'

    output_dir = output_dir.resolve()
    if output_dir.exists() and not overwrite:
        raise FileExistsError(
            f'severity output directory already exists: {output_dir}. Choose a new directory.'
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    image_summaries: list[ImageSeveritySummary] = []
    total_valid = 0
    total_rejected = 0
    category_counts = {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0}
    indicator_counts = {'NO_DETECTIONS': 0, 'LOW': 0, 'MEDIUM': 0, 'HIGH': 0}
    images_with_det = 0
    images_without_det = 0

    for item in results_list:
        if not isinstance(item, dict):
            continue
        image_str = str(item.get('image', 'unknown'))
        raw_dets = item.get('detections', [])
        if not isinstance(raw_dets, list):
            raw_dets = []

        w, h = get_image_dimensions(image_str, default_size=default_image_size)
        summary = calculator.assess_image(
            image_id=image_str,
            image_width=w,
            image_height=h,
            raw_detections=raw_dets,
        )
        image_summaries.append(summary)

        total_valid += summary.valid_detections
        total_rejected += len(summary.rejected_detections)
        category_counts['LOW'] += summary.low_count
        category_counts['MEDIUM'] += summary.medium_count
        category_counts['HIGH'] += summary.high_count

        indicator = summary.visual_maintenance_indicator
        indicator_counts[indicator] = indicator_counts.get(indicator, 0) + 1

        if summary.valid_detections > 0:
            images_with_det += 1
        else:
            images_without_det += 1

    # Detailed results payload
    detailed_payload = {
        'assessment_type': config.assessment_type,
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_detections_json': detections_json.as_posix(),
        'config_yaml': config_yaml.as_posix(),
        'config_parameters': {
            'reference_area_ratio': config.reference_area_ratio,
            'score_scale_max': config.score_scale_max,
            'low_upper_bound': config.low_upper_bound,
            'medium_upper_bound': config.medium_upper_bound,
        },
        'limitations': {
            'depth_measured': False,
            'volume_measured': False,
            'physical_dimensions_measured': False,
            'engineering_approved': False,
            'statement': (
                'Visual severity is a 2D bounding-box area heuristic only. '
                'It does not measure true pothole depth, physical volume, or structural road distress.'
            ),
        },
        'total_images_processed': len(image_summaries),
        'results': [s.to_dict() for s in image_summaries],
    }

    # Summary payload
    summary_payload = {
        'assessment_type': config.assessment_type,
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_detections_json': detections_json.as_posix(),
        'total_images': len(image_summaries),
        'images_with_detections': images_with_det,
        'images_without_detections': images_without_det,
        'total_valid_detections': total_valid,
        'total_rejected_detections': total_rejected,
        'counts_by_category': category_counts,
        'counts_by_maintenance_indicator': indicator_counts,
        'config_parameters': {
            'reference_area_ratio': config.reference_area_ratio,
            'score_scale_max': config.score_scale_max,
            'low_upper_bound': config.low_upper_bound,
            'medium_upper_bound': config.medium_upper_bound,
        },
        'limitations': {
            'depth_measured': False,
            'volume_measured': False,
            'physical_dimensions_measured': False,
            'engineering_approved': False,
            'statement': (
                'Visual severity is a 2D bounding-box area heuristic only. '
                'It does not measure true pothole depth, physical volume, or structural road distress.'
            ),
        },
    }

    results_file = output_dir / 'severity_results.json'
    summary_file = output_dir / 'severity_summary.json'

    results_file.write_text(json.dumps(detailed_payload, indent=2), encoding='utf-8')
    summary_file.write_text(json.dumps(summary_payload, indent=2), encoding='utf-8')

    return results_file, summary_file


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Assess visual severity heuristic (LOW/MEDIUM/HIGH) from pothole detection results.'
    )
    parser.add_argument(
        '--detections-json',
        type=Path,
        default=DEFAULT_DETECTIONS_PATH,
        help='path to input detections JSON file',
    )
    parser.add_argument(
        '--config',
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help='path to severity config YAML',
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=None,
        help='directory to save severity results and summary JSONs',
    )
    parser.add_argument(
        '--default-image-size',
        type=str,
        default=None,
        help='fallback image dimensions formatted as WIDTHxHEIGHT (e.g. 640x640)',
    )
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='allow overwriting existing output directory',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    default_size: tuple[int, int] | None = None
    if args.default_image_size:
        try:
            parts = args.default_image_size.lower().split('x')
            default_size = (int(parts[0]), int(parts[1]))
        except Exception:
            print(
                f'ERROR: invalid --default-image-size format: {args.default_image_size}. Expected WIDTHxHEIGHT (e.g. 640x640)',
                file=sys.stderr,
            )
            return 2

    try:
        results_path, summary_path = run_severity_assessment(
            detections_json=args.detections_json,
            config_yaml=args.config,
            output_dir=args.output_dir,
            default_image_size=default_size,
            overwrite=args.overwrite,
        )
        print('Severity Assessment Completed.')
        print(f'Detailed Results: {results_path}')
        print(f'Summary Report:   {summary_path}')
        return 0
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
