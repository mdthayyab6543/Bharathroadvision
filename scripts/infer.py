from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from time import perf_counter
from typing import Sequence

import cv2
import torch
import ultralytics.utils as ultralytics_utils
from ultralytics import YOLO
from ultralytics.utils import torch_utils as ultralytics_torch_utils
import yaml


IMAGE_EXTENSIONS = {'.bmp', '.jpeg', '.jpg', '.png', '.tif', '.tiff', '.webp'}
DEFAULT_MODEL_PATH = Path('models/pretrained/yolo11n.pt')
DEFAULT_DATASET_PATH = Path('configs/dataset.yaml')
DEFAULT_OUTPUT_DIRECTORY = Path('outputs/inference')
DEFAULT_TORCH_THREADS = 4


def _normalize_names(names: object) -> dict[int, str]:
    if isinstance(names, list):
        return {index: str(name).strip() for index, name in enumerate(names)}
    if isinstance(names, dict):
        try:
            return {int(index): str(name).strip() for index, name in names.items()}
        except (TypeError, ValueError) as exc:
            raise ValueError('class names mapping contains an invalid class ID') from exc
    raise ValueError('class names must be a list or mapping')


def load_dataset_names(dataset_yaml: Path) -> dict[int, str]:
    try:
        config = yaml.safe_load(dataset_yaml.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f'cannot read dataset YAML {dataset_yaml}: {exc}') from exc
    if not isinstance(config, dict):
        raise ValueError(f'dataset YAML is not a mapping: {dataset_yaml}')

    names = _normalize_names(config.get('names'))
    if names != {0: 'pothole'}:
        raise ValueError(f'this inference script requires dataset names {{0: pothole}}, found {names}')
    return names


def validate_model_class_mapping(model_names: object, dataset_names: dict[int, str]) -> None:
    normalized_model_names = _normalize_names(model_names)
    if normalized_model_names != dataset_names:
        preview = dict(list(normalized_model_names.items())[:5])
        raise ValueError(
            'model class mapping does not match the one-class pothole dataset. '
            f'Expected {dataset_names}, found {preview} '
            f'with {len(normalized_model_names)} total classes. '
            'The downloaded yolo11n.pt checkpoint is COCO-pretrained; it must not be '
            'interpreted as a pothole detector before fine-tuning.'
        )


def resolve_input_images(input_path: Path) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() not in IMAGE_EXTENSIONS:
            raise ValueError(f'unsupported image extension: {input_path.suffix}')
        return [input_path]
    if not input_path.is_dir():
        raise FileNotFoundError(f'input path does not exist: {input_path}')

    images = sorted(
        (
            path
            for path in input_path.rglob('*')
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ),
        key=lambda path: path.as_posix().casefold(),
    )
    if not images:
        raise FileNotFoundError(f'no supported images were found under: {input_path}')
    return images


def format_detection(
    class_id: int,
    class_name: str,
    confidence: float,
    box_xyxy: Sequence[float],
) -> dict[str, object]:
    if len(box_xyxy) != 4:
        raise ValueError('a bounding box must contain four coordinates')
    if not 0.0 <= confidence <= 1.0 or not math.isfinite(confidence):
        raise ValueError('confidence must be a finite value between 0 and 1')
    coordinates = [float(value) for value in box_xyxy]
    if not all(math.isfinite(value) for value in coordinates):
        raise ValueError('bounding-box coordinates must be finite')
    return {
        'class_id': int(class_id),
        'class_name': class_name,
        'confidence': round(float(confidence), 6),
        'bbox_xyxy': [round(value, 3) for value in coordinates],
    }


def format_image_result(
    image_path: Path,
    annotated_output: Path,
    inference_time_ms: float,
    detections: list[dict[str, object]],
) -> dict[str, object]:
    if inference_time_ms < 0.0 or not math.isfinite(inference_time_ms):
        raise ValueError('inference time must be a finite non-negative value')
    return {
        'image': image_path.as_posix(),
        'annotated_output': annotated_output.as_posix(),
        'inference_time_ms': round(float(inference_time_ms), 3),
        'detections': detections,
    }


def write_results_json(payload: dict[str, object], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')


def save_annotated_image(annotated_image: object, output_path: Path) -> None:
    if not hasattr(annotated_image, 'shape'):
        raise TypeError('annotated image must be an image array')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(output_path), annotated_image):
        raise OSError(f'OpenCV could not write annotated image: {output_path}')


def _output_filename(image_path: Path, input_path: Path) -> str:
    if input_path.is_dir():
        relative_path = image_path.relative_to(input_path)
    else:
        relative_path = Path(image_path.name)
    flattened_stem = '__'.join(relative_path.with_suffix('').parts)
    return f'{flattened_stem}.jpg'


def run_inference(
    model_path: Path = DEFAULT_MODEL_PATH,
    input_path: Path = Path('data/processed/curated_rgb_pothole/images/val'),
    dataset_yaml: Path = DEFAULT_DATASET_PATH,
    output_directory: Path = DEFAULT_OUTPUT_DIRECTORY,
    results_json: Path | None = None,
    confidence: float = 0.25,
    image_size: int = 512,
    limit: int | None = None,
    torch_threads: int = DEFAULT_TORCH_THREADS,
) -> dict[str, object]:
    if not model_path.is_file():
        raise FileNotFoundError(f'model checkpoint does not exist: {model_path}')
    if confidence < 0.0 or confidence > 1.0:
        raise ValueError('confidence must be between 0 and 1')
    if image_size <= 0:
        raise ValueError('image size must be positive')
    if limit is not None and limit <= 0:
        raise ValueError('limit must be positive when provided')
    if torch_threads <= 0:
        raise ValueError('torch thread count must be positive')
    if torch.cuda.is_available():
        raise RuntimeError('CUDA is available, but this project requires CPU-only inference')

    torch.set_num_threads(torch_threads)
    torch.set_num_interop_threads(1)
    ultralytics_utils.NUM_THREADS = torch_threads
    ultralytics_torch_utils.NUM_THREADS = torch_threads
    dataset_names = load_dataset_names(dataset_yaml)
    images = resolve_input_images(input_path)
    selected_images = images[:limit] if limit is not None else images
    model = YOLO(str(model_path))
    validate_model_class_mapping(model.names, dataset_names)

    if results_json is None:
        results_json = output_directory / 'detections.json'

    image_results: list[dict[str, object]] = []
    for image_path in selected_images:
        started_at = perf_counter()
        predictions = model.predict(
            source=str(image_path),
            device='cpu',
            imgsz=image_size,
            conf=confidence,
            verbose=False,
            save=False,
        )
        elapsed_ms = (perf_counter() - started_at) * 1000.0
        if len(predictions) != 1:
            raise RuntimeError(f'expected one prediction result for {image_path}, received {len(predictions)}')

        prediction = predictions[0]
        detections: list[dict[str, object]] = []
        if prediction.boxes is not None:
            class_ids = prediction.boxes.cls.detach().cpu().tolist()
            confidences = prediction.boxes.conf.detach().cpu().tolist()
            boxes = prediction.boxes.xyxy.detach().cpu().tolist()
            for class_id, detection_confidence, box in zip(class_ids, confidences, boxes, strict=True):
                normalized_class_id = int(class_id)
                if normalized_class_id not in dataset_names:
                    raise ValueError(f'model returned unexpected class ID: {normalized_class_id}')
                detections.append(
                    format_detection(
                        normalized_class_id,
                        dataset_names[normalized_class_id],
                        float(detection_confidence),
                        box,
                    )
                )

        annotated_output = output_directory / _output_filename(image_path, input_path)
        save_annotated_image(prediction.plot(), annotated_output)
        image_results.append(
            format_image_result(image_path, annotated_output, elapsed_ms, detections)
        )

    payload: dict[str, object] = {
        'model': model_path.as_posix(),
        'dataset_yaml': dataset_yaml.as_posix(),
        'device': 'cpu',
        'torch_threads': torch_threads,
        'confidence_threshold': confidence,
        'image_size': image_size,
        'images_processed': len(image_results),
        'class_names': dataset_names,
        'results': image_results,
    }
    write_results_json(payload, results_json)
    return payload


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Run CPU-only YOLO inference with the project pothole class mapping.'
    )
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument(
        '--input',
        type=Path,
        default=Path('data/processed/curated_rgb_pothole/images/val'),
        help='one image or a directory containing images',
    )
    parser.add_argument('--dataset', type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT_DIRECTORY)
    parser.add_argument('--results-json', type=Path)
    parser.add_argument('--conf', type=float, default=0.25)
    parser.add_argument('--imgsz', type=int, default=512)
    parser.add_argument('--limit', type=int, help='process only the first N sorted images')
    parser.add_argument('--torch-threads', type=int, default=DEFAULT_TORCH_THREADS)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    try:
        payload = run_inference(
            model_path=arguments.model,
            input_path=arguments.input,
            dataset_yaml=arguments.dataset,
            output_directory=arguments.output_dir,
            results_json=arguments.results_json,
            confidence=arguments.conf,
            image_size=arguments.imgsz,
            limit=arguments.limit,
            torch_threads=arguments.torch_threads,
        )
        print(f"Processed {payload['images_processed']} image(s) on CPU.")
        print(f'Results JSON: {arguments.results_json or arguments.output_dir / "detections.json"}')
        return 0
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
