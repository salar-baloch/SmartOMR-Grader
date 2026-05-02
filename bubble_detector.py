import cv2
import numpy as np

class NoBubblesFoundError(Exception):
    pass

def _suppress_left_text_region(thresh: np.ndarray, ratio: float=0.24) -> np.ndarray:
    h, w = thresh.shape[:2]
    cut = int(w * ratio)
    masked = thresh.copy()
    masked[:, :max(0, cut)] = 0
    return masked

def _build_calibration(row_centers: np.ndarray, col_centers: np.ndarray, image_shape: tuple[int, int]) -> dict:
    h, w = image_shape[:2]
    return {'version': 1, 'row_center_ratios': [float(y) / float(max(1, h - 1)) for y in row_centers], 'col_center_ratios': [float(x) / float(max(1, w - 1)) for x in col_centers]}

def _centers_from_calibration(calibration: dict | None, image_shape: tuple[int, int], num_questions: int, num_options: int) -> tuple[np.ndarray, np.ndarray] | None:
    if not calibration or calibration.get('version') != 1:
        return None
    row_ratios = calibration.get('row_center_ratios')
    col_ratios = calibration.get('col_center_ratios')
    if not isinstance(row_ratios, list) or not isinstance(col_ratios, list):
        return None
    if len(row_ratios) != num_questions or len(col_ratios) != num_options:
        return None
    h, w = image_shape[:2]
    row_centers = np.array([float(r) * float(max(1, h - 1)) for r in row_ratios], dtype=np.float32)
    col_centers = np.array([float(r) * float(max(1, w - 1)) for r in col_ratios], dtype=np.float32)
    return (row_centers, col_centers)

def _cluster_1d(values: np.ndarray, k: int, iterations: int=10) -> np.ndarray:
    if len(values) < k or k <= 0:
        raise ValueError('Not enough values to cluster.')
    values = np.asarray(values, dtype=np.float32)
    quantiles = np.linspace(0, 100, k + 2)[1:-1]
    centers = np.percentile(values, quantiles).astype(np.float32)
    for _ in range(iterations):
        distances = np.abs(values[:, None] - centers[None, :])
        labels = np.argmin(distances, axis=1)
        new_centers = centers.copy()
        for i in range(k):
            cluster_vals = values[labels == i]
            if len(cluster_vals) > 0:
                new_centers[i] = float(np.mean(cluster_vals))
        if np.allclose(new_centers, centers, atol=0.25):
            centers = new_centers
            break
        centers = new_centers
    return np.sort(centers)

def _extract_bubble_centers(thresh: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    xs, ys, rs = ([], [], [])
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 140 or area > 12000:
            continue
        perimeter = cv2.arcLength(contour, closed=True)
        if perimeter <= 0:
            continue
        circularity = 4 * np.pi * area / perimeter ** 2
        if circularity < 0.55:
            continue
        (cx, cy), radius = cv2.minEnclosingCircle(contour)
        if radius < 8 or radius > 80:
            continue
        xs.append(float(cx))
        ys.append(float(cy))
        rs.append(float(radius))
    if not xs:
        return (np.array([]), np.array([]), np.array([]))
    return (np.array(xs), np.array(ys), np.array(rs))

def _derive_column_centers(xs: np.ndarray, ys: np.ndarray, rs: np.ndarray, row_centers: np.ndarray, num_options: int) -> np.ndarray:
    if len(xs) < num_options:
        raise NoBubblesFoundError('Insufficient x-centers for option columns.')
    if len(row_centers) > 1:
        row_gap = float(np.median(np.diff(np.sort(row_centers))))
    else:
        row_gap = 40.0
    row_tol = max(20.0, 0.42 * row_gap)
    pooled_x: list[float] = []
    for ry in row_centers:
        idx = np.where(np.abs(ys - ry) <= row_tol)[0]
        if len(idx) == 0:
            continue
        row_data = [(float(xs[i]), float(rs[i])) for i in idx]
        row_data.sort(key=lambda t: t[1], reverse=True)
        row_data = row_data[:max(num_options * 2, num_options)]
        row_data.sort(key=lambda t: t[0])
        if len(row_data) >= num_options:
            row_data = row_data[-num_options:]
        pooled_x.extend([x for x, _r in row_data])
    if len(pooled_x) >= num_options:
        return _cluster_1d(np.array(pooled_x, dtype=np.float32), num_options)
    return _cluster_1d(xs, num_options)

def _score_fill_at_point(thresh: np.ndarray, warped_bgr: np.ndarray | None, cx: int, cy: int, radius: int) -> float:
    mask = np.zeros(thresh.shape, dtype=np.uint8)
    cv2.circle(mask, (cx, cy), radius, 255, thickness=cv2.FILLED)
    isolated = cv2.bitwise_and(thresh, thresh, mask=mask)
    binary_count = float(np.sum(isolated) / 255.0)
    if warped_bgr is None:
        return binary_count
    hsv = cv2.cvtColor(warped_bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    sat_mean = float(cv2.mean(sat, mask=mask)[0])
    val_mean = float(cv2.mean(val, mask=mask)[0])
    darkness = 255.0 - val_mean
    dark_mask = np.zeros_like(mask)
    dark_mask[(val < 115) & (mask > 0)] = 255
    dark_count = float(np.sum(dark_mask) / 255.0)
    return 1.0 * binary_count + 1.4 * dark_count + 0.9 * darkness + 0.6 * sat_mean

def detect_bubbles_by_center_grid(thresh: np.ndarray, num_questions: int, num_options: int, warped_bgr: np.ndarray | None=None, calibration: dict | None=None) -> tuple[list[list[int]], dict | None]:
    h, w = thresh.shape[:2]
    cal_centers = _centers_from_calibration(calibration, thresh.shape, num_questions, num_options)
    if cal_centers is not None:
        row_centers, col_centers = cal_centers
        median_r = 10.0
        out_calibration = _build_calibration(row_centers, col_centers, thresh.shape)
    else:
        xs, ys, rs = _extract_bubble_centers(thresh)
        if len(xs) < max(num_questions, num_options):
            raise NoBubblesFoundError('Insufficient bubble center candidates.')
        x_min_option_zone = int(w * 0.18)
        right_mask = xs >= x_min_option_zone
        if np.sum(right_mask) >= num_options:
            xs_use = xs[right_mask]
            ys_use = ys[right_mask]
            rs_use = rs[right_mask]
        else:
            xs_use, ys_use, rs_use = (xs, ys, rs)
        row_centers = _cluster_1d(ys_use, num_questions)
        col_centers = _derive_column_centers(xs_use, ys_use, rs_use, row_centers, num_options)
        median_r = float(np.median(rs_use)) if len(rs_use) > 0 else 10.0
        out_calibration = _build_calibration(row_centers, col_centers, thresh.shape)
    if len(col_centers) > 1:
        dx = float(np.median(np.diff(col_centers)))
    else:
        dx = max(20.0, w / max(2, num_options + 1))
    if len(row_centers) > 1:
        dy = float(np.median(np.diff(row_centers)))
    else:
        dy = max(20.0, h / max(2, num_questions + 1))
    sample_r = max(4, int(min(median_r * 0.48, dx * 0.18, dy * 0.18)))
    results: list[list[int]] = []
    for q in range(num_questions):
        cy = int(row_centers[q])
        scores = []
        for opt in range(num_options):
            cx = int(col_centers[opt])
            scores.append(_score_fill_at_point(thresh, warped_bgr, cx, cy, sample_r))
        max_score = max(scores) if scores else 0.0
        if max_score < 10.0:
            results.append([])
            continue
        mean_score = float(np.mean(scores))
        std_score = float(np.std(scores))
        strong_threshold = max(0.88 * max_score, mean_score + 1.0 * std_score, 10.0)
        filled = [i for i, s in enumerate(scores) if s >= strong_threshold]
        if not filled:
            filled = [int(np.argmax(scores))]
        elif len(filled) > 2:
            filled = [int(np.argmax(scores))]
        results.append(filled)
    return (results, out_calibration)

def find_bubble_contours(thresh: np.ndarray, min_area: int=80, max_area: int=8000, circularity_threshold: float=0.5) -> list:
    contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    bubble_contours = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area or area > max_area:
            continue
        perimeter = cv2.arcLength(contour, closed=True)
        if perimeter == 0:
            continue
        circularity = 4 * np.pi * area / perimeter ** 2
        if circularity >= circularity_threshold:
            bubble_contours.append(contour)
    if not bubble_contours:
        raise NoBubblesFoundError('No bubble-shaped contours detected. Check that the sheet is well-lit and the threshold image is clean.')
    bubble_contours.sort(key=lambda c: (cv2.boundingRect(c)[1] // 20, cv2.boundingRect(c)[0]))
    return bubble_contours

def group_bubbles_into_questions(bubble_contours: list, num_options: int) -> list[list]:
    grouped = []
    for i in range(0, len(bubble_contours), num_options):
        row = bubble_contours[i:i + num_options]
        row.sort(key=lambda c: cv2.boundingRect(c)[0])
        grouped.append(row)
    return grouped

def group_bubbles_into_questions_by_rows(bubble_contours: list, num_questions: int, num_options: int) -> list[list]:
    if not bubble_contours:
        return [[] for _ in range(num_questions)]
    centers = []
    for c in bubble_contours:
        x, y, w, h = cv2.boundingRect(c)
        centers.append((c, x + w / 2.0, y + h / 2.0, cv2.contourArea(c)))
    ys = [row[2] for row in centers]
    y_min, y_max = (min(ys), max(ys))
    y_span = max(1.0, y_max - y_min)
    grouped: list[list] = [[] for _ in range(num_questions)]
    for c, cx, cy, area in centers:
        rel = (cy - y_min) / y_span
        idx = int(round(rel * (num_questions - 1)))
        idx = max(0, min(num_questions - 1, idx))
        grouped[idx].append((c, cx, area))
    rows: list[list] = []
    for row_candidates in grouped:
        if not row_candidates:
            rows.append([])
            continue
        row_candidates.sort(key=lambda item: item[2], reverse=True)
        row_candidates = row_candidates[:max(num_options, num_options * 2)]
        row_candidates.sort(key=lambda item: item[1])
        row_contours = [item[0] for item in row_candidates[:num_options]]
        rows.append(row_contours)
    return rows

def count_filled_pixels(thresh: np.ndarray, contour: np.ndarray) -> int:
    mask = np.zeros(thresh.shape, dtype=np.uint8)
    (cx, cy), radius = cv2.minEnclosingCircle(contour)
    core_r = max(2, int(radius * 0.55))
    cv2.circle(mask, (int(cx), int(cy)), core_r, 255, thickness=cv2.FILLED)
    isolated = cv2.bitwise_and(thresh, thresh, mask=mask)
    return int(np.sum(isolated) // 255)

def detect_filled_bubbles_in_row(thresh: np.ndarray, row_contours: list, fill_ratio_threshold: float=0.45) -> list[int]:
    if not row_contours:
        return []
    pixel_counts = [count_filled_pixels(thresh, c) for c in row_contours]
    max_count = max(pixel_counts)
    if max_count < 20:
        return []
    mean_count = float(np.mean(pixel_counts))
    std_count = float(np.std(pixel_counts))
    dynamic_floor = mean_count + max(4.0, 0.8 * std_count)
    filled_indices = []
    for idx, count in enumerate(pixel_counts):
        if count >= max(fill_ratio_threshold * max_count, dynamic_floor):
            filled_indices.append(idx)
    if len(filled_indices) == len(row_contours):
        return [int(np.argmax(pixel_counts))]
    return filled_indices

def detect_bubbles_by_grid(thresh: np.ndarray, num_questions: int, num_options: int, grid_bbox: tuple, warped_bgr: np.ndarray | None=None) -> list[list[int]]:
    x0, y0, grid_w, grid_h = grid_bbox
    cell_w = max(1.0, grid_w / float(num_options))
    cell_h = max(1.0, grid_h / float(num_questions))
    results = []
    for q in range(num_questions):
        scores = []
        for opt in range(num_options):
            cx = int(x0 + (opt + 0.5) * cell_w)
            cy = int(y0 + (q + 0.5) * cell_h)
            radius = max(3, int(min(cell_w, cell_h) * 0.22))
            scores.append(_score_fill_at_point(thresh, warped_bgr, cx, cy, radius))
        max_score = max(scores) if scores else 0.0
        if max_score < 10.0:
            results.append([])
            continue
        mean_score = float(np.mean(scores))
        std_score = float(np.std(scores))
        strong_threshold = max(0.9 * max_score, mean_score + 1.0 * std_score, 10.0)
        filled = [i for i, s in enumerate(scores) if s >= strong_threshold]
        if not filled:
            filled = [int(np.argmax(scores))]
        elif len(filled) > 2:
            filled = [int(np.argmax(scores))]
        results.append(filled)
    return results

def estimate_grid_bbox(thresh: np.ndarray) -> tuple[int, int, int, int]:
    h, w = thresh.shape[:2]
    binary = (thresh > 0).astype(np.uint8)
    row_energy = binary.sum(axis=1)
    col_energy = binary.sum(axis=0)
    row_thresh = max(5, int(0.08 * np.max(row_energy))) if row_energy.size else 5
    col_thresh = max(5, int(0.08 * np.max(col_energy))) if col_energy.size else 5
    row_idx = np.where(row_energy >= row_thresh)[0]
    col_idx = np.where(col_energy >= col_thresh)[0]
    if len(row_idx) == 0 or len(col_idx) == 0:
        margin_x = int(w * 0.1)
        margin_y = int(h * 0.1)
        return (margin_x, margin_y, max(1, w - 2 * margin_x), max(1, h - 2 * margin_y))
    pad_x = int(w * 0.02)
    pad_y = int(h * 0.02)
    x0 = max(0, int(col_idx.min()) - pad_x)
    x1 = min(w - 1, int(col_idx.max()) + pad_x)
    y0 = max(0, int(row_idx.min()) - pad_y)
    y1 = min(h - 1, int(row_idx.max()) + pad_y)
    x0 = max(x0, int(w * 0.18))
    return (x0, y0, max(1, x1 - x0 + 1), max(1, y1 - y0 + 1))

def analyse_bubbles(thresh: np.ndarray, num_questions: int, num_options: int, warped_bgr: np.ndarray | None=None, calibration: dict | None=None, return_calibration: bool=False) -> list[list[int]] | tuple[list[list[int]], dict | None]:
    working_thresh = _suppress_left_text_region(thresh, ratio=0.24)
    detected_calibration = None
    try:
        results, detected_calibration = detect_bubbles_by_center_grid(working_thresh, num_questions, num_options, warped_bgr=warped_bgr, calibration=calibration)
    except NoBubblesFoundError:
        grid_bbox = estimate_grid_bbox(working_thresh)
        results = detect_bubbles_by_grid(working_thresh, num_questions, num_options, grid_bbox, warped_bgr=warped_bgr)
    if return_calibration:
        return (results, detected_calibration)
    return results
