# Phase 6: Pothole Severity Assessment

This document details the design, implementation, and evaluation of **Phase 6: Pothole Severity Assessment**, a prototype module that estimates the visual severity of detected road potholes.

## 1. What Severity Assessment Does

The severity assessment module provides a visual hazard indicator for potholes detected during computer vision inference. It acts as an intermediate scoring layer between raw 2D object detection (YOLO bounding boxes) and future road maintenance scheduling.

Each detected pothole is evaluated and categorized into one of three visual severity levels:
- **LOW**: Minor surface disruption or small potholes covering a minimal fraction of the image frame.
- **MEDIUM**: Moderate road defects with substantial visual area on the roadway.
- **HIGH**: Large road surface disruptions covering significant visual frame area, indicating immediate visual maintenance priority.

Additionally, each processed image receives an overall **Visual Maintenance Indicator**:
- If any detected pothole is `HIGH` $\rightarrow$ Image is marked `HIGH`.
- Else if any is `MEDIUM` $\rightarrow$ Image is marked `MEDIUM`.
- Else if any is `LOW` $\rightarrow$ Image is marked `LOW`.
- If no potholes are detected $\rightarrow$ Image is marked `NO_DETECTIONS`.

---

## 2. Mathematical Formulation

### 2.1 Bounding-Box Geometry

For each detected pothole with coordinates $[x_1, y_1, x_2, y_2]$ in an image of dimensions $W \times H$:
1. **Width (pixels)**:
   $$W_{\text{px}} = x_2 - x_1$$
2. **Height (pixels)**:
   $$H_{\text{px}} = y_2 - y_1$$
3. **Bounding-Box Area (pixels)**:
   $$A_{\text{px}} = W_{\text{px}} \times H_{\text{px}}$$

### 2.2 Normalized Area Ratio

To ensure that severity estimates remain independent of camera sensor resolutions (e.g. 720p vs 1080p vs 4K), coordinates are normalized relative to total image area:
$$\text{Normalized Area} = \frac{A_{\text{px}}}{W \times H}$$

Equivalently:
$$\text{Normalized Area} = \left(\frac{W_{\text{px}}}{W}\right) \times \left(\frac{H_{\text{px}}}{H}\right)$$

### 2.3 Visual Severity Score (0 to 100)

The visual score maps normalized bounding box area to a scale of 0 to 100 relative to a baseline reference ratio:
$$\text{Severity Score} = \min\left(100.0, \frac{\text{Normalized Area}}{\text{Reference Area Ratio}} \times 100.0\right)$$

In this prototype, the default reference ratio in `configs/severity.yaml` is set to $0.10$ (meaning a pothole covering 10% or more of the entire camera image reaches the maximum score of 100.0). Scores are rounded to two decimal places.

---

## 3. Provisional Demonstration Thresholds

The module categorizes severity based on provisional demonstration thresholds defined in [severity.yaml](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/configs/severity.yaml):

| Category | Score Range | Normalized Area ($\%$) | Interpretation |
|---|---|---|---|
| **LOW** | $\text{Score} < 25.0$ | $< 2.5\%$ of image frame | Small surface disturbance or distant pothole |
| **MEDIUM** | $25.0 \le \text{Score} < 60.0$ | $2.5\% \text{ to } < 6.0\%$ of image frame | Noticeable roadway defect |
| **HIGH** | $\text{Score} \ge 60.0$ | $\ge 6.0\%$ of image frame | Large hazard covering substantial road surface |

> **IMPORTANT DISCLAIMER**: These thresholds and reference ratios are **provisional demonstration assumptions**. They are designed for educational and algorithmic demonstration in this college mini-project. They are **not** certified civil engineering standards.

---

## 4. Separation of Confidence and Severity

Detection confidence ($\text{conf} \in [0.0, 1.0]$) represents **how confident YOLO is that an object is a pothole**. It does **not** represent severity:
- A tiny pothole can be detected with 99% confidence (High confidence, LOW severity).
- A giant road crater can be detected with 30% confidence in heavy fog or rain (Low confidence, HIGH severity).

The severity module records `confidence` separately for transparency and auditability, but never uses confidence to scale the physical severity score.

---

## 5. Input Validation and Defensive Guards

The module [calculator.py](file:///C:/Users/Mohammed_Thayyab/Desktop/craftmen/src/pothole_system/severity/calculator.py) implements strict input validation:
- **Image Dimensions**: Rejects non-positive, non-finite (NaN, $\infty$), or non-numeric widths and heights.
- **Bounding Boxes**: Rejects coordinates where $x_1 \ge x_2$, $y_1 \ge y_2$ (reversed or zero-area coordinates), negative coordinates ($< 0$), or out-of-frame coordinates ($> W$ or $> H$).
- **Numerical Safety**: Rejects NaN, $\infty$, and non-numeric inputs.
- **Graceful Failure**: Rejection of an invalid box does not crash batch processing; rejected entries are cleanly cataloged under `rejected_detections` with human-readable error reasons.

---

## 6. How to Run Batch Severity Assessment

From PowerShell in the project directory:

```powershell
Set-Location 'C:\Users\Mohammed_Thayyab\Desktop\CraftMen'
$Python = '.\.venv\Scripts\python.exe'

# Assess Phase 5 model detections
& $Python scripts\assess_severity.py `
  --detections-json outputs\inference\phase5_validation_samples_20261113_verified\detections.json `
  --config configs\severity.yaml `
  --output-dir outputs\severity\phase6_assessment_20261113_verified

# Run demonstration on ground-truth sample annotations
& $Python scripts\assess_severity.py `
  --detections-json outputs\inference\ground_truth_validation_samples.json `
  --config configs\severity.yaml `
  --output-dir outputs\severity\ground_truth_demonstration
```

---

## 7. Output Deliverables

Output files are saved in uniquely named folders under `outputs/severity/`:
- **`severity_results.json`**: Complete, image-by-image record containing dimensions, normalized coordinates, pixel areas, individual scores, categories, and any rejected detection logs.
- **`severity_summary.json`**: Aggregate statistics:
  - Total processed images.
  - Total valid vs. rejected detections.
  - Distribution breakdown (`LOW`, `MEDIUM`, `HIGH`).
  - Overall visual maintenance indicator breakdown (`NO_DETECTIONS`, `LOW`, `MEDIUM`, `HIGH`).
  - Configuration metadata and limitation statements.

---

## 8. Known Limitations

1. **2D Camera Perspective Distortion**:
   A pothole located close to the camera hood appears much larger in pixel area than an identical pothole 20 meters down the road due to perspective projection. 2D bounding boxes do not perform inverse perspective mapping (IPM).
2. **No Depth or Volumetric Measurement**:
   A flat patch of dark asphalt and a 15-centimeter-deep crater may share identical 2D bounding-box perimeters. Bounding boxes cannot measure depth.
3. **No Structural Road Condition Assessment**:
   The score measures visual defect coverage only, not structural sub-base deterioration or Pavement Condition Index (PCI).

---

## 9. Future Roadmap & Civil Engineering Integration

For future academic extensions and deployment (Phases 7–8):
- **Monocular Depth Estimation**: Integrating lightweight depth models (e.g. Depth-Anything-V2-Small) to infer actual crater depth.
- **Homography / Camera Calibration**: Using pitch angle and camera mounting height to map pixel coordinates to real-world ground coordinates (square meters).
- **Expert-Calibrated Engineering Thresholds**: Aligning severity categories with municipal road maintenance agency standards (e.g. IRC / FHWA pavement distress manuals).
