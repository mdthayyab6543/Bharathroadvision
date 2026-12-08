from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import sys
import xml.etree.ElementTree as ET

from PIL import Image, UnidentifiedImageError
import yaml


IMAGE_EXTENSIONS = {'.bmp', '.jpeg', '.jpg', '.png', '.tif', '.tiff', '.webp'}
SPLITS = ('train', 'val', 'test')


@dataclass
class DatasetValidationReport:
    root: str
    split_images: dict[str, int] = field(default_factory=dict)
    split_labels: dict[str, int] = field(default_factory=dict)
    missing_labels: list[str] = field(default_factory=list)
    orphan_labels: list[str] = field(default_factory=list)
    invalid_images: list[str] = field(default_factory=list)
    invalid_labels: list[str] = field(default_factory=list)
    duplicate_stems: list[str] = field(default_factory=list)
    duplicate_hashes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result['ok'] = self.ok
        return result


def _image_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        path
        for path in directory.rglob('*')
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def _label_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(path for path in directory.rglob('*.txt') if path.is_file())


def _relative_key(path: Path, directory: Path) -> str:
    return path.relative_to(directory).with_suffix('').as_posix().lower()


def _display_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_image(path: Path) -> str | None:
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            width, height = image.size
            if width <= 0 or height <= 0:
                return f'image has invalid dimensions {width}x{height}'
    except (OSError, UnidentifiedImageError, ValueError) as exc:
        return f'image cannot be decoded: {exc}'
    return None


def _validate_label_file(path: Path, class_count: int) -> list[str]:
    errors: list[str] = []
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except (OSError, UnicodeError) as exc:
        return [f'cannot read label file: {exc}']

    for line_number, line in enumerate(lines, start=1):
        values = line.strip().split()
        if not values:
            continue
        if len(values) != 5:
            errors.append(f'line {line_number} must contain 5 values')
            continue

        try:
            class_id = int(values[0])
        except ValueError:
            errors.append(f'line {line_number} has a non-integer class id')
            continue

        if class_id < 0 or class_id >= class_count:
            errors.append(
                f'line {line_number} class id {class_id} is outside 0..{class_count - 1}'
            )

        try:
            box = [float(value) for value in values[1:]]
        except ValueError:
            errors.append(f'line {line_number} has a non-numeric bounding box')
            continue

        if not all(math.isfinite(value) for value in box):
            errors.append(f'line {line_number} contains a non-finite bounding box value')
            continue

        center_x, center_y, width, height = box
        if any(value < 0.0 or value > 1.0 for value in box):
            errors.append(f'line {line_number} bounding box values must be between 0 and 1')
        if width <= 0.0 or height <= 0.0:
            errors.append(f'line {line_number} width and height must be positive')
        if center_x - width / 2 < 0.0 or center_x + width / 2 > 1.0:
            errors.append(f'line {line_number} bounding box crosses the horizontal image boundary')
        if center_y - height / 2 < 0.0 or center_y + height / 2 > 1.0:
            errors.append(f'line {line_number} bounding box crosses the vertical image boundary')

    return errors


def validate_dataset(
    root: Path,
    class_count: int = 1,
    allow_missing_label_splits: set[str] | None = None,
    allow_missing_splits: set[str] | None = None,
) -> DatasetValidationReport:
    if class_count <= 0:
        raise ValueError('class_count must be positive')

    allowed_missing = allow_missing_label_splits or set()
    allowed_missing_splits = allow_missing_splits or set()
    report = DatasetValidationReport(root=root.as_posix())
    seen_stems: dict[str, str] = {}
    seen_hashes: dict[str, str] = {}

    for split in SPLITS:
        image_dir = root / 'images' / split
        label_dir = root / 'labels' / split
        images = _image_files(image_dir)
        labels = _label_files(label_dir)
        report.split_images[split] = len(images)
        report.split_labels[split] = len(labels)

        if not image_dir.exists():
            if split in allowed_missing_splits:
                report.warnings.append(f'{split}: image directory is absent; split is allowed to be absent')
            else:
                report.errors.append(f'{split}: missing image directory {image_dir}')
            continue

        image_keys: set[str] = set()
        for image_path in images:
            key = _relative_key(image_path, image_dir)
            image_keys.add(key)

            stem = image_path.stem.lower()
            previous_split = seen_stems.get(stem)
            if previous_split is not None:
                message = f'{stem} appears in both {previous_split} and {split}'
                report.duplicate_stems.append(message)
                report.errors.append(f'duplicate image stem: {message}')
            else:
                seen_stems[stem] = split

            image_error = _validate_image(image_path)
            if image_error:
                display = _display_path(image_path, root)
                report.invalid_images.append(display)
                report.errors.append(f'{display}: {image_error}')
            else:
                image_hash = _sha256(image_path)
                previous_image = seen_hashes.get(image_hash)
                if previous_image is not None and previous_image.split(':', 1)[0] != split:
                    message = f'{previous_image} and {_display_path(image_path, root)} have the same SHA-256'
                    report.duplicate_hashes.append(message)
                    report.errors.append(f'duplicate image content across splits: {message}')
                else:
                    seen_hashes[image_hash] = f'{split}:{_display_path(image_path, root)}'

            label_path = label_dir / image_path.relative_to(image_dir).with_suffix('.txt')
            if not label_path.exists():
                display = _display_path(image_path, root)
                report.missing_labels.append(display)
                if split not in allowed_missing:
                    report.errors.append(f'{display}: missing label file')
            else:
                label_errors = _validate_label_file(label_path, class_count)
                if label_errors:
                    display = _display_path(label_path, root)
                    report.invalid_labels.append(display)
                    for error in label_errors:
                        report.errors.append(f'{display}: {error}')

        if not label_dir.exists():
            if images and split in allowed_missing:
                report.warnings.append(f'{split}: label directory is absent; missing labels are allowed')
            elif images:
                report.errors.append(f'{split}: missing label directory {label_dir}')

        for label_path in labels:
            key = _relative_key(label_path, label_dir)
            if key not in image_keys:
                display = _display_path(label_path, root)
                report.orphan_labels.append(display)
                report.errors.append(f'{display}: label has no matching image')

    return report


def _find_split_directories(source_root: Path, split: str) -> list[Path]:
    candidates: list[Path] = []
    if source_root.is_dir() and source_root.name.lower() == split:
        candidates.append(source_root)
    if source_root.exists():
        candidates.extend(
            path
            for path in source_root.rglob('*')
            if path.is_dir() and path.name.lower() == split
        )

    unique: list[Path] = []
    seen: set[Path] = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            unique.append(path)
            seen.add(resolved)
    return unique


def _collect_source_files(source_root: Path, split: str) -> tuple[dict[str, Path], dict[str, Path]]:
    split_directories = _find_split_directories(source_root, split)
    if not split_directories:
        return {}, {}

    images: dict[str, Path] = {}
    xml_files: dict[str, Path] = {}
    for split_directory in split_directories:
        for path in split_directory.rglob('*'):
            if not path.is_file():
                continue
            stem = path.stem.lower()
            if path.suffix.lower() in IMAGE_EXTENSIONS:
                if stem in images:
                    raise ValueError(f'duplicate source image stem in {split}: {stem}')
                images[stem] = path
            elif path.suffix.lower() == '.xml':
                if stem in xml_files:
                    raise ValueError(f'duplicate source XML stem in {split}: {stem}')
                xml_files[stem] = path
    return images, xml_files


def _read_yolo_class_names(source_root: Path) -> list[str]:
    yaml_path = source_root / 'data.yaml'
    if not yaml_path.exists():
        raise FileNotFoundError(f'YOLO dataset YAML was not found: {yaml_path}')

    try:
        dataset_config = yaml.safe_load(yaml_path.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f'cannot read YOLO dataset YAML {yaml_path}: {exc}') from exc

    if not isinstance(dataset_config, dict):
        raise ValueError(f'{yaml_path}: expected a YAML mapping')

    names = dataset_config.get('names')
    if isinstance(names, list):
        class_names = [str(name).strip() for name in names]
    elif isinstance(names, dict):
        try:
            indexed_names = sorted((int(index), str(name).strip()) for index, name in names.items())
        except (TypeError, ValueError) as exc:
            raise ValueError(f'{yaml_path}: class names mapping has invalid IDs') from exc
        expected_ids = list(range(len(indexed_names)))
        actual_ids = [index for index, _ in indexed_names]
        if actual_ids != expected_ids:
            raise ValueError(f'{yaml_path}: class IDs must be consecutive starting at 0')
        class_names = [name for _, name in indexed_names]
    else:
        raise ValueError(f'{yaml_path}: names must be a list or mapping')

    if not class_names or any(not name for name in class_names):
        raise ValueError(f'{yaml_path}: class names must not be empty')
    return class_names


def _find_class_id(class_names: list[str], class_name: str) -> int:
    matches = [
        index
        for index, name in enumerate(class_names)
        if name.casefold() == class_name.strip().casefold()
    ]
    if not matches:
        available = ', '.join(f'{index}:{name}' for index, name in enumerate(class_names))
        raise ValueError(f'class {class_name!r} was not found; available classes are {available}')
    if len(matches) > 1:
        raise ValueError(f'class name {class_name!r} appears more than once in the dataset YAML')
    return matches[0]


def _collect_yolo_source_files(
    source_root: Path,
    split: str,
) -> tuple[Path, Path, dict[str, Path], dict[str, Path]]:
    split_root = source_root / split
    image_directory = split_root / 'images'
    label_directory = split_root / 'labels'
    if not image_directory.exists():
        raise FileNotFoundError(f'{split}: image directory does not exist: {image_directory}')
    if not label_directory.exists():
        raise FileNotFoundError(f'{split}: label directory does not exist: {label_directory}')

    images: dict[str, Path] = {}
    for image_path in _image_files(image_directory):
        key = _relative_key(image_path, image_directory)
        if key in images:
            raise ValueError(f'duplicate source image path in {split}: {key}')
        images[key] = image_path

    labels: dict[str, Path] = {}
    for label_path in _label_files(label_directory):
        key = _relative_key(label_path, label_directory)
        if key in labels:
            raise ValueError(f'duplicate source label path in {split}: {key}')
        labels[key] = label_path

    missing_labels = sorted(set(images) - set(labels))
    orphan_labels = sorted(set(labels) - set(images))
    if missing_labels:
        raise FileNotFoundError(f'{split}: missing labels for {missing_labels[:5]}')
    if orphan_labels:
        raise ValueError(f'{split}: orphan labels found: {orphan_labels[:5]}')
    if not images:
        raise FileNotFoundError(f'{split}: no images were found under {image_directory}')
    return image_directory, label_directory, images, labels


def _read_yolo_rows(label_path: Path, class_count: int) -> list[tuple[int, list[float]]]:
    errors = _validate_label_file(label_path, class_count)
    if errors:
        joined_errors = '; '.join(errors)
        raise ValueError(f'{label_path}: {joined_errors}')

    rows: list[tuple[int, list[float]]] = []
    for line in label_path.read_text(encoding='utf-8').splitlines():
        values = line.strip().split()
        if not values:
            continue
        rows.append((int(values[0]), [float(value) for value in values[1:]]))
    return rows


def _ensure_no_cross_split_overlap(split_images: dict[str, dict[str, Path]]) -> None:
    seen_stems: dict[str, str] = {}
    seen_hashes: dict[str, str] = {}
    for split, images in split_images.items():
        for image_path in images.values():
            stem = image_path.stem.casefold()
            if stem in seen_stems:
                raise ValueError(
                    f'image stem {stem!r} appears in both {seen_stems[stem]} and {split}'
                )
            seen_stems[stem] = split

            image_hash = _sha256(image_path)
            if image_hash in seen_hashes:
                raise ValueError(
                    f'image content is duplicated between {seen_hashes[image_hash]} and {split}'
                )
            seen_hashes[image_hash] = split


def _copy_yolo_split(
    items: dict[str, Path],
    image_directory: Path,
    labels: dict[str, Path],
    output_root: Path,
    split: str,
    selected_class_id: int,
    class_count: int,
    include_negative_images: bool,
) -> dict[str, int]:
    output_image_directory = output_root / 'images' / split
    output_label_directory = output_root / 'labels' / split
    output_image_directory.mkdir(parents=True, exist_ok=True)
    output_label_directory.mkdir(parents=True, exist_ok=True)

    stats = {
        'images': 0,
        'images_with_selected_class': 0,
        'negative_images': 0,
        'selected_instances': 0,
    }
    for key, source_image in sorted(items.items()):
        source_label = labels[key]
        rows = _read_yolo_rows(source_label, class_count)
        selected_rows = [box for class_id, box in rows if class_id == selected_class_id]
        if not selected_rows and not include_negative_images:
            continue

        relative_image_path = source_image.relative_to(image_directory)
        output_image = output_image_directory / relative_image_path
        output_label = output_label_directory / relative_image_path.with_suffix('.txt')
        output_image.parent.mkdir(parents=True, exist_ok=True)
        output_label.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_image, output_image)
        formatted_rows = [
            '0 ' + ' '.join(f'{value:.8f}' for value in box)
            for box in selected_rows
        ]
        output_label.write_text(
            '\n'.join(formatted_rows) + ('\n' if formatted_rows else ''),
            encoding='utf-8',
        )

        stats['images'] += 1
        stats['selected_instances'] += len(selected_rows)
        if selected_rows:
            stats['images_with_selected_class'] += 1
        else:
            stats['negative_images'] += 1
    return stats


def convert_yolo_dataset(
    source_root: Path,
    output_root: Path,
    class_name: str = 'Pothole',
    include_negative_images: bool = True,
) -> dict[str, object]:
    if not source_root.exists():
        raise FileNotFoundError(f'source dataset directory does not exist: {source_root}')
    if output_root.exists() and any(output_root.iterdir()):
        raise FileExistsError(
            f'output directory is not empty: {output_root}. Choose a new directory or remove it manually.'
        )
    if source_root.resolve() == output_root.resolve():
        raise ValueError('source and output directories must be different')

    class_names = _read_yolo_class_names(source_root)
    selected_class_id = _find_class_id(class_names, class_name)
    train_image_directory, _, train_images, train_labels = _collect_yolo_source_files(source_root, 'train')
    valid_image_directory, _, valid_images, valid_labels = _collect_yolo_source_files(source_root, 'valid')
    _ensure_no_cross_split_overlap({'train': train_images, 'valid': valid_images})

    test_image_directory = source_root / 'test' / 'images'
    test_images = _image_files(test_image_directory)
    if test_images:
        raise ValueError(
            f'official test images were found at {test_image_directory}; this command does not create or omit a test split silently'
        )

    output_root.mkdir(parents=True, exist_ok=True)
    train_stats = _copy_yolo_split(
        train_images,
        train_image_directory,
        train_labels,
        output_root,
        'train',
        selected_class_id,
        len(class_names),
        include_negative_images,
    )
    valid_stats = _copy_yolo_split(
        valid_images,
        valid_image_directory,
        valid_labels,
        output_root,
        'val',
        selected_class_id,
        len(class_names),
        include_negative_images,
    )

    manifest: dict[str, object] = {
        'source_root': source_root.as_posix(),
        'source_splits': {'train': 'train', 'validation': 'valid'},
        'source_class_names': class_names,
        'selected_class_name': class_names[selected_class_id],
        'source_class_id': selected_class_id,
        'output_class_id': 0,
        'include_negative_images': include_negative_images,
        'official_test_images_found': len(test_images),
        'train': train_stats,
        'validation': valid_stats,
    }
    (output_root / 'preparation_manifest.json').write_text(
        json.dumps(manifest, indent=2),
        encoding='utf-8',
    )
    return manifest


def _xml_to_yolo(xml_path: Path, image_path: Path, class_name: str) -> list[str]:
    try:
        root = ET.parse(xml_path).getroot()
    except (ET.ParseError, OSError) as exc:
        raise ValueError(f'cannot parse {xml_path}: {exc}') from exc

    size = root.find('size')
    width_text = size.findtext('width') if size is not None else None
    height_text = size.findtext('height') if size is not None else None
    try:
        image_width = float(width_text) if width_text else 0.0
        image_height = float(height_text) if height_text else 0.0
    except ValueError as exc:
        raise ValueError(f'{xml_path}: invalid image size') from exc

    if image_width <= 0 or image_height <= 0:
        try:
            with Image.open(image_path) as image:
                image_width, image_height = image.size
        except (OSError, UnidentifiedImageError) as exc:
            raise ValueError(f'{image_path}: cannot read image size: {exc}') from exc

    rows: list[str] = []
    for object_node in root.findall('.//object'):
        object_name = (object_node.findtext('name') or '').strip()
        if object_name.casefold() != class_name.casefold():
            continue
        box = object_node.find('bndbox')
        if box is None:
            raise ValueError(f'{xml_path}: object {class_name} has no bndbox')
        try:
            xmin = float(box.findtext('xmin') or '')
            ymin = float(box.findtext('ymin') or '')
            xmax = float(box.findtext('xmax') or '')
            ymax = float(box.findtext('ymax') or '')
        except ValueError as exc:
            raise ValueError(f'{xml_path}: invalid bndbox values') from exc

        if not all(math.isfinite(value) for value in (xmin, ymin, xmax, ymax)):
            raise ValueError(f'{xml_path}: bndbox contains a non-finite value')
        if xmin < 0 or ymin < 0 or xmax > image_width or ymax > image_height:
            raise ValueError(f'{xml_path}: bndbox is outside image bounds')
        if xmax <= xmin or ymax <= ymin:
            raise ValueError(f'{xml_path}: bndbox has non-positive size')

        center_x = ((xmin + xmax) / 2) / image_width
        center_y = ((ymin + ymax) / 2) / image_height
        box_width = (xmax - xmin) / image_width
        box_height = (ymax - ymin) / image_height
        rows.append(f'0 {center_x:.8f} {center_y:.8f} {box_width:.8f} {box_height:.8f}')
    return rows


def _split_training_images(
    images: dict[str, Path],
    val_fraction: float,
    seed: int,
) -> tuple[list[tuple[str, Path]], list[tuple[str, Path]]]:
    items = sorted(images.items())
    if not items:
        return [], []
    if not 0.0 < val_fraction < 1.0:
        raise ValueError('val_fraction must be greater than 0 and less than 1')
    if len(items) == 1:
        return items, []

    random_generator = random.Random(seed)
    random_generator.shuffle(items)
    validation_count = max(1, int(round(len(items) * val_fraction)))
    validation_count = min(validation_count, len(items) - 1)
    return items[validation_count:], items[:validation_count]


def _copy_split(
    items: list[tuple[str, Path]],
    source_xml: dict[str, Path],
    output_root: Path,
    split: str,
    class_name: str,
    require_xml: bool,
) -> None:
    image_directory = output_root / 'images' / split
    label_directory = output_root / 'labels' / split
    image_directory.mkdir(parents=True, exist_ok=True)
    label_directory.mkdir(parents=True, exist_ok=True)

    for stem, source_image in items:
        output_image = image_directory / source_image.name
        if output_image.exists():
            raise FileExistsError(f'output image already exists: {output_image}')
        shutil.copy2(source_image, output_image)

        xml_path = source_xml.get(stem)
        if xml_path is None:
            if require_xml:
                raise FileNotFoundError(f'missing XML annotation for {source_image}')
            continue

        rows = _xml_to_yolo(xml_path, source_image, class_name)
        label_path = label_directory / f'{source_image.stem}.txt'
        label_path.write_text('\n'.join(rows) + ('\n' if rows else ''), encoding='utf-8')


def convert_voc_dataset(
    source_root: Path,
    output_root: Path,
    val_fraction: float = 0.2,
    seed: int = 42,
    class_name: str = 'D40',
) -> None:
    if not source_root.exists():
        raise FileNotFoundError(f'source dataset directory does not exist: {source_root}')
    if output_root.exists() and any(output_root.iterdir()):
        raise FileExistsError(
            f'output directory is not empty: {output_root}. Choose a new directory or remove it manually.'
        )

    train_images, train_xml = _collect_source_files(source_root, 'train')
    val_images, val_xml = _collect_source_files(source_root, 'val')
    test_images, test_xml = _collect_source_files(source_root, 'test')
    if not train_images:
        raise FileNotFoundError('no training images were found under the source dataset directory')
    if not test_images:
        raise FileNotFoundError('no test images were found under the source dataset directory')

    output_root.mkdir(parents=True, exist_ok=True)
    if val_images:
        train_items = sorted(train_images.items())
        validation_items = sorted(val_images.items())
        validation_xml = val_xml
    else:
        train_items, validation_items = _split_training_images(train_images, val_fraction, seed)
        validation_xml = train_xml

    _copy_split(train_items, train_xml, output_root, 'train', class_name, require_xml=True)
    _copy_split(validation_items, validation_xml, output_root, 'val', class_name, require_xml=True)
    _copy_split(list(sorted(test_images.items())), test_xml, output_root, 'test', class_name, require_xml=False)


def _print_report(report: DatasetValidationReport) -> None:
    print(f'Dataset root: {report.root}')
    for split in SPLITS:
        print(
            f'{split}: {report.split_images.get(split, 0)} images, '
            f'{report.split_labels.get(split, 0)} label files'
        )
    if report.missing_labels:
        print(f'Missing labels: {len(report.missing_labels)}')
    if report.orphan_labels:
        print(f'Orphan labels: {len(report.orphan_labels)}')
    if report.warnings:
        print('Warnings:')
        for warning in report.warnings:
            print(f'- {warning}')
    if report.errors:
        print('Errors:')
        for error in report.errors:
            print(f'- {error}')
        print('DATASET VALIDATION: FAIL')
    else:
        print('DATASET VALIDATION: PASS')


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Prepare and validate the local pothole object-detection dataset.'
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    validate_parser = subparsers.add_parser(
        'validate',
        help='validate images and YOLO label files under images/ and labels/',
    )
    validate_parser.add_argument('--root', type=Path, required=True)
    validate_parser.add_argument('--class-count', type=int, default=1)
    validate_parser.add_argument(
        '--allow-missing-labels-for',
        nargs='*',
        default=['test'],
        choices=SPLITS,
        help='splits where missing labels are allowed',
    )
    validate_parser.add_argument(
        '--allow-missing-splits',
        nargs='*',
        default=[],
        choices=SPLITS,
        help='splits whose image and label directories may be absent',
    )
    validate_parser.add_argument('--json-report', type=Path)

    convert_parser = subparsers.add_parser(
        'convert-voc',
        help='convert Pascal VOC XML annotations to a one-class YOLO dataset',
    )
    convert_parser.add_argument('--source-root', type=Path, required=True)
    convert_parser.add_argument('--output-root', type=Path, required=True)
    convert_parser.add_argument('--val-fraction', type=float, default=0.2)
    convert_parser.add_argument('--seed', type=int, default=42)
    convert_parser.add_argument('--class-name', default='D40')

    convert_yolo_parser = subparsers.add_parser(
        'convert-yolo',
        help='filter a YOLO dataset to one class and preserve its train/validation split',
    )
    convert_yolo_parser.add_argument('--source-root', type=Path, required=True)
    convert_yolo_parser.add_argument('--output-root', type=Path, required=True)
    convert_yolo_parser.add_argument('--class-name', default='Pothole')
    convert_yolo_parser.add_argument(
        '--exclude-negative-images',
        action='store_true',
        help='omit images whose labels contain no selected-class objects',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    try:
        if arguments.command == 'validate':
            report = validate_dataset(
                arguments.root,
                class_count=arguments.class_count,
                allow_missing_label_splits=set(arguments.allow_missing_labels_for),
                allow_missing_splits=set(arguments.allow_missing_splits),
            )
            _print_report(report)
            if arguments.json_report:
                arguments.json_report.parent.mkdir(parents=True, exist_ok=True)
                arguments.json_report.write_text(
                    json.dumps(report.to_dict(), indent=2),
                    encoding='utf-8',
                )
            return 0 if report.ok else 1

        if arguments.command == 'convert-voc':
            convert_voc_dataset(
                source_root=arguments.source_root,
                output_root=arguments.output_root,
                val_fraction=arguments.val_fraction,
                seed=arguments.seed,
                class_name=arguments.class_name,
            )
            print(f'VOC to YOLO conversion complete: {arguments.output_root}')
            return 0

        if arguments.command == 'convert-yolo':
            manifest = convert_yolo_dataset(
                source_root=arguments.source_root,
                output_root=arguments.output_root,
                class_name=arguments.class_name,
                include_negative_images=not arguments.exclude_negative_images,
            )
            print(f'YOLO one-class preparation complete: {arguments.output_root}')
            print(json.dumps(manifest, indent=2))
            return 0

        raise ValueError(f'unsupported command: {arguments.command}')
    except Exception as exc:
        print(f'ERROR: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
