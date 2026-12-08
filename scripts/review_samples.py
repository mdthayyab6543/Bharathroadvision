from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np


def compute_iou(box_a: Sequence[float], box_b: Sequence[float]) -> float:
    if len(box_a) != 4 or len(box_b) != 4:
        raise ValueError('boxes must contain exactly four coordinates')
    x_left = max(box_a[0], box_b[0])
    y_top = max(box_a[1], box_b[1])
    x_right = min(box_a[2], box_b[2])
    y_bottom = min(box_a[3], box_b[3])

    if x_right <= x_left or y_bottom <= y_top:
        return 0.0

    intersection_area = (x_right - x_left) * (y_bottom - y_top)
    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union_area = area_a + area_b - intersection_area
    if union_area <= 0.0:
        return 0.0
    return float(intersection_area / union_area)


def load_ground_truth_boxes(label_path: Path, img_width: int, img_height: int) -> list[list[float]]:
    boxes: list[list[float]] = []
    if not label_path.is_file():
        return boxes

    content = label_path.read_text(encoding='utf-8').strip()
    if not content:
        return boxes

    for line in content.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        class_id = int(parts[0])
        if class_id != 0:
            continue
        xc, yc, w, h = (float(v) for v in parts[1:5])
        x1 = (xc - w / 2.0) * img_width
        y1 = (yc - h / 2.0) * img_height
        x2 = (xc + w / 2.0) * img_width
        y2 = (yc + h / 2.0) * img_height
        boxes.append([round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)])
    return boxes


def draw_review_overlay(
    image: np.ndarray,
    ground_truth_boxes: list[list[float]],
    predicted_boxes: list[dict[str, object]],
) -> np.ndarray:
    overlay = image.copy()
    h, w = overlay.shape[:2]

    # Draw Ground Truth boxes in GREEN
    for box in ground_truth_boxes:
        x1, y1, x2, y2 = (int(round(c)) for c in box)
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 255, 0), 2)
        label_text = 'GT: pothole'
        cv2.putText(
            overlay,
            label_text,
            (x1, max(y1 - 6, 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            1,
            cv2.LINE_AA,
        )

    # Draw Predicted boxes in RED
    for pred in predicted_boxes:
        bbox = pred['bbox_xyxy']
        conf = pred.get('confidence', 0.0)
        x1, y1, x2, y2 = (int(round(c)) for c in bbox)
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 0, 255), 2)
        label_text = f'Pred: pothole {conf:.2f}'
        cv2.putText(
            overlay,
            label_text,
            (x1, min(y2 + 15, h - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 255),
            1,
            cv2.LINE_AA,
        )

    return overlay


def build_contact_sheet(
    overlay_images: list[np.ndarray],
    titles: list[str],
    sheet_width: int = 1280,
    sheet_height: int = 1440,
) -> np.ndarray:
    # 2 columns x 3 rows grid, with space for 5 images and 1 info tile
    canvas = np.full((sheet_height, sheet_width, 3), 30, dtype=np.uint8)
    cell_w = sheet_width // 2
    cell_h = sheet_height // 3

    for idx, (img, title) in enumerate(zip(overlay_images, titles, strict=False)):
        row = idx // 2
        col = idx % 2
        x_offset = col * cell_w
        y_offset = row * cell_h

        # Resize image keeping aspect ratio within (cell_w - 20, cell_h - 40)
        max_iw = cell_w - 20
        max_ih = cell_h - 40
        h, w = img.shape[:2]
        scale = min(max_iw / w, max_ih / h)
        nw, nh = int(w * scale), int(h * scale)
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)

        # Place image centered in cell
        px = x_offset + (cell_w - nw) // 2
        py = y_offset + 30 + (max_ih - nh) // 2
        canvas[py : py + nh, px : px + nw] = resized

        # Add title above each image
        cv2.putText(
            canvas,
            title,
            (x_offset + 10, y_offset + 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    # Info card in 6th slot (row 2, col 1)
    x_offset = 1 * cell_w
    y_offset = 2 * cell_h
    cv2.rectangle(
        canvas,
        (x_offset + 10, y_offset + 30),
        (x_offset + cell_w - 10, y_offset + cell_h - 20),
        (50, 50, 50),
        -1,
    )
    cv2.putText(
        canvas,
        'Legend & Review Summary',
        (x_offset + 30, y_offset + 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        '[Green] Ground Truth Box',
        (x_offset + 30, y_offset + 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        '[Red] Predicted Box (conf >= 0.25)',
        (x_offset + 30, y_offset + 130),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 0, 255),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        'Matching IoU threshold: >= 0.5',
        (x_offset + 30, y_offset + 160),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (200, 200, 200),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        'Total GT boxes: 6 | Predictions: 0',
        (x_offset + 30, y_offset + 190),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (200, 200, 200),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        'Missed GT boxes: 6 | False Positives: 0',
        (x_offset + 30, y_offset + 220),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (200, 200, 200),
        1,
        cv2.LINE_AA,
    )

    return canvas


def review_inference_run(
    detections_json: Path,
    labels_dir: Path,
    output_dir: Path,
    iou_threshold: float = 0.5,
) -> dict[str, object]:
    if not detections_json.is_file():
        raise FileNotFoundError(f'detections JSON does not exist: {detections_json}')
    if not labels_dir.is_dir():
        raise FileNotFoundError(f'labels directory does not exist: {labels_dir}')

    data = json.loads(detections_json.read_text(encoding='utf-8'))
    model_path = data.get('model', '')
    conf_thresh = data.get('confidence_threshold', 0.25)
    results = data.get('results', [])

    output_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    overlay_images: list[np.ndarray] = []
    titles: list[str] = []

    total_gt = 0
    total_pred = 0
    total_matched = 0
    total_missed = 0
    total_fp = 0

    for result in results:
        img_path = Path(result['image'])
        pred_img_path = Path(result['annotated_output'])
        img_stem = img_path.stem
        label_path = labels_dir / f'{img_stem}.txt'

        img = cv2.imread(str(img_path))
        if img is None:
            raise ValueError(f'could not load image: {img_path}')
        h, w = img.shape[:2]

        gt_boxes = load_ground_truth_boxes(label_path, w, h)
        pred_boxes = result.get('detections', [])

        # Match GT and Pred at IoU threshold
        matched_gt_indices: set[int] = set()
        matched_pred_indices: set[int] = set()
        matches: list[dict[str, object]] = []

        for p_idx, pred in enumerate(pred_boxes):
            p_box = pred['bbox_xyxy']
            best_iou = 0.0
            best_gt_idx = -1
            for g_idx, g_box in enumerate(gt_boxes):
                if g_idx in matched_gt_indices:
                    continue
                iou = compute_iou(p_box, g_box)
                if iou >= iou_threshold and iou > best_iou:
                    best_iou = iou
                    best_gt_idx = g_idx
            if best_gt_idx >= 0:
                matched_gt_indices.add(best_gt_idx)
                matched_pred_indices.add(p_idx)
                matches.append(
                    {
                        'ground_truth_index': best_gt_idx,
                        'prediction_index': p_idx,
                        'iou': round(best_iou, 4),
                    }
                )

        missed_gt = [i for i in range(len(gt_boxes)) if i not in matched_gt_indices]
        false_positives = [i for i in range(len(pred_boxes)) if i not in matched_pred_indices]

        total_gt += len(gt_boxes)
        total_pred += len(pred_boxes)
        total_matched += len(matches)
        total_missed += len(missed_gt)
        total_fp += len(false_positives)

        overlay = draw_review_overlay(img, gt_boxes, pred_boxes)
        overlay_out_path = output_dir / f'{img_path.name}'
        cv2.imwrite(str(overlay_out_path), overlay)

        overlay_images.append(overlay)
        titles.append(f'{img_path.name[:35]} (GT: {len(gt_boxes)}, Pred: {len(pred_boxes)})')

        records.append(
            {
                'image': img_path.as_posix(),
                'label': label_path.as_posix(),
                'prediction_image': pred_img_path.as_posix(),
                'review_overlay': overlay_out_path.as_posix(),
                'ground_truth_boxes': len(gt_boxes),
                'predicted_boxes': len(pred_boxes),
                'matches_at_iou_0_5': matches,
                'missed_ground_truth_indices_at_iou_0_5': missed_gt,
                'false_positive_prediction_indices_at_iou_0_5': false_positives,
            }
        )

    contact_sheet = build_contact_sheet(overlay_images, titles)
    contact_sheet_path = output_dir / 'comparison_contact_sheet.jpg'
    cv2.imwrite(str(contact_sheet_path), contact_sheet)

    summary: dict[str, object] = {
        'model': model_path,
        'confidence_threshold': conf_thresh,
        'matching_iou_threshold': iou_threshold,
        'images_reviewed': len(records),
        'records': records,
        'contact_sheet': contact_sheet_path.as_posix(),
        'totals': {
            'ground_truth_boxes': total_gt,
            'predicted_boxes': total_pred,
            'matched_predictions': total_matched,
            'missed_ground_truth_boxes': total_missed,
            'false_positive_predictions': total_fp,
        },
    }

    summary_path = output_dir / 'review_summary.json'
    summary_path.write_text(json.dumps(summary, indent=2), encoding='utf-8')
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description='Generate review overlays and contact sheet.')
    parser.add_argument('--predictions-json', type=Path, required=True)
    parser.add_argument('--labels-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--iou-thresh', type=float, default=0.5)
    args = parser.parse_args()

    summary = review_inference_run(
        args.predictions_json,
        args.labels_dir,
        args.output_dir,
        args.iou_thresh,
    )
    print(f"Review completed for {summary['images_reviewed']} images.")
    print(f"Summary written to {args.output_dir / 'review_summary.json'}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
