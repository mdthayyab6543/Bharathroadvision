from __future__ import annotations

from pathlib import Path

from PIL import Image

from scripts.prepare_dataset import convert_voc_dataset, convert_yolo_dataset, validate_dataset


def _write_image(path: Path, color: tuple[int, int, int] = (40, 80, 120)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new('RGB', (100, 80), color).save(path)


def _write_label(path: Path, content: str = '0 0.5 0.5 0.4 0.4\n') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _make_valid_dataset(root: Path) -> None:
    colors = {'train': (40, 80, 120), 'val': (50, 90, 130), 'test': (60, 100, 140)}
    for split in ('train', 'val', 'test'):
        _write_image(root / 'images' / split / f'{split}_image.jpg', colors[split])
        (root / 'labels' / split).mkdir(parents=True, exist_ok=True)
    _write_label(root / 'labels' / 'train' / 'train_image.txt')
    _write_label(root / 'labels' / 'val' / 'val_image.txt')


def test_validate_dataset_accepts_valid_yolo_dataset(tmp_path: Path) -> None:
    dataset_root = tmp_path / 'dataset'
    _make_valid_dataset(dataset_root)

    report = validate_dataset(dataset_root, allow_missing_label_splits={'test'})

    assert report.ok
    assert report.split_images == {'train': 1, 'val': 1, 'test': 1}
    assert report.missing_labels == ['images/test/test_image.jpg']


def test_validate_dataset_rejects_invalid_class_and_box(tmp_path: Path) -> None:
    dataset_root = tmp_path / 'dataset'
    _make_valid_dataset(dataset_root)
    _write_label(
        dataset_root / 'labels' / 'train' / 'train_image.txt',
        '2 0.5 0.5 0.4 0.4\n0 1.2 0.5 0.4 0.4\n',
    )

    report = validate_dataset(dataset_root, class_count=1, allow_missing_label_splits={'test'})

    assert not report.ok
    assert 'labels/train/train_image.txt' in report.invalid_labels
    assert any('class id 2' in error for error in report.errors)
    assert any('between 0 and 1' in error for error in report.errors)


def test_validate_dataset_detects_missing_and_orphan_labels(tmp_path: Path) -> None:
    dataset_root = tmp_path / 'dataset'
    _make_valid_dataset(dataset_root)
    (dataset_root / 'labels' / 'val' / 'val_image.txt').unlink()
    _write_label(dataset_root / 'labels' / 'val' / 'orphan.txt')

    report = validate_dataset(dataset_root, allow_missing_label_splits={'test'})

    assert not report.ok
    assert 'images/val/val_image.jpg' in report.missing_labels
    assert 'labels/val/orphan.txt' in report.orphan_labels
    assert any('missing label file' in error for error in report.errors)
    assert any('label has no matching image' in error for error in report.errors)


def test_validate_dataset_detects_duplicate_image_content_across_splits(tmp_path: Path) -> None:
    dataset_root = tmp_path / 'dataset'
    _make_valid_dataset(dataset_root)
    duplicate_bytes = (dataset_root / 'images' / 'train' / 'train_image.jpg').read_bytes()
    (dataset_root / 'images' / 'val' / 'val_image.jpg').write_bytes(duplicate_bytes)

    report = validate_dataset(dataset_root, allow_missing_label_splits={'test'})

    assert not report.ok
    assert report.duplicate_hashes
    assert any('duplicate image content across splits' in error for error in report.errors)


def test_convert_voc_dataset_preserves_test_and_creates_validation_split(tmp_path: Path) -> None:
    source_root = tmp_path / 'source'
    for index in range(4):
        image_path = source_root / 'train' / 'images' / f'train_{index}.jpg'
        _write_image(image_path, (index, 80, 120))
        xml_path = source_root / 'train' / 'annotations' / 'xmls' / f'train_{index}.xml'
        xml_path.parent.mkdir(parents=True, exist_ok=True)
        xml_path.write_text(
            f'''<annotation>
  <size><width>100</width><height>80</height></size>
  <object><name>D40</name><bndbox><xmin>10</xmin><ymin>20</ymin><xmax>60</xmax><ymax>60</ymax></bndbox></object>
</annotation>''',
            encoding='utf-8',
        )
    _write_image(source_root / 'test' / 'images' / 'official_test.jpg', (10, 20, 30))

    output_root = tmp_path / 'processed'
    convert_voc_dataset(source_root, output_root, val_fraction=0.25, seed=42)

    report = validate_dataset(output_root, allow_missing_label_splits={'test'})

    assert report.ok
    assert report.split_images == {'train': 3, 'val': 1, 'test': 1}
    assert report.split_labels == {'train': 3, 'val': 1, 'test': 0}
    label_files = list((output_root / 'labels' / 'train').glob('*.txt'))
    assert label_files
    assert label_files[0].read_text(encoding='utf-8').startswith('0 ')


def test_convert_yolo_dataset_detects_class_id_and_preserves_official_splits(tmp_path: Path) -> None:
    source_root = tmp_path / 'source'
    (source_root / 'train' / 'images').mkdir(parents=True)
    (source_root / 'train' / 'labels').mkdir(parents=True)
    (source_root / 'valid' / 'images').mkdir(parents=True)
    (source_root / 'valid' / 'labels').mkdir(parents=True)
    (source_root / 'data.yaml').write_text(
        "names: ['Crack', 'Pothole', 'Surface Erosion']\n",
        encoding='utf-8',
    )

    _write_image(source_root / 'train' / 'images' / 'target.jpg', (10, 20, 30))
    _write_label(
        source_root / 'train' / 'labels' / 'target.txt',
        '0 0.2 0.2 0.1 0.1\n1 0.5 0.5 0.4 0.4\n2 0.8 0.8 0.1 0.1\n',
    )
    _write_image(source_root / 'train' / 'images' / 'negative.jpg', (20, 30, 40))
    _write_label(source_root / 'train' / 'labels' / 'negative.txt', '0 0.2 0.2 0.1 0.1\n')
    _write_image(source_root / 'valid' / 'images' / 'validation.jpg', (30, 40, 50))
    _write_label(source_root / 'valid' / 'labels' / 'validation.txt', '1 0.4 0.4 0.2 0.2\n')

    output_root = tmp_path / 'processed'
    manifest = convert_yolo_dataset(source_root, output_root)

    assert manifest['source_class_id'] == 1
    assert manifest['output_class_id'] == 0
    assert manifest['official_test_images_found'] == 0
    assert manifest['train']['images'] == 2
    assert manifest['train']['images_with_selected_class'] == 1
    assert manifest['train']['negative_images'] == 1
    assert manifest['validation']['images'] == 1
    assert manifest['validation']['selected_instances'] == 1

    target_label = output_root / 'labels' / 'train' / 'target.txt'
    negative_label = output_root / 'labels' / 'train' / 'negative.txt'
    assert target_label.read_text(encoding='utf-8').startswith('0 ')
    assert negative_label.read_text(encoding='utf-8') == ''
    assert not (output_root / 'images' / 'test').exists()

    report = validate_dataset(
        output_root,
        allow_missing_label_splits={'test'},
        allow_missing_splits={'test'},
    )
    assert report.ok
    assert report.split_images == {'train': 2, 'val': 1, 'test': 0}
    assert report.split_labels == {'train': 2, 'val': 1, 'test': 0}
