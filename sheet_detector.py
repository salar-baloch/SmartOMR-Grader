import cv2
import numpy as np
SHEET_WIDTH = 700
SHEET_HEIGHT = 900

class SheetNotFoundError(Exception):
    pass

def _extract_quad_from_contours(contours: list[np.ndarray], image_area: int, min_area_ratio: float=0.03) -> np.ndarray | None:
    for contour in contours[:20]:
        area = cv2.contourArea(contour)
        if area < image_area * min_area_ratio:
            continue
        perimeter = cv2.arcLength(contour, closed=True)
        if perimeter <= 0:
            continue
        for ratio in (0.015, 0.02, 0.03, 0.04):
            approx = cv2.approxPolyDP(contour, ratio * perimeter, closed=True)
            if len(approx) == 4 and cv2.isContourConvex(approx):
                return approx
    return None

def _fallback_rotated_box(contours: list[np.ndarray], image_area: int, min_area_ratio: float=0.02) -> np.ndarray | None:
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < image_area * min_area_ratio:
        return None
    rect = cv2.minAreaRect(largest)
    box = cv2.boxPoints(rect)
    return box.reshape(4, 1, 2).astype(np.float32)

def find_sheet_contour(edges: np.ndarray) -> np.ndarray:
    contours, _ = cv2.findContours(edges.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    image_area = edges.shape[0] * edges.shape[1]
    if contours:
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        quad = _extract_quad_from_contours(contours, image_area)
        if quad is not None:
            return quad
    kernel = np.ones((5, 5), dtype=np.uint8)
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)
    closed = cv2.dilate(closed, kernel, iterations=1)
    contours2, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours2:
        contours2 = sorted(contours2, key=cv2.contourArea, reverse=True)
        quad = _extract_quad_from_contours(contours2, image_area, min_area_ratio=0.02)
        if quad is not None:
            return quad
        box = _fallback_rotated_box(contours2, image_area)
        if box is not None:
            return box
    h, w = edges.shape[:2]
    return np.array([[[0, 0]], [[w - 1, 0]], [[w - 1, h - 1]], [[0, h - 1]]], dtype=np.float32)

def order_corners(pts: np.ndarray) -> np.ndarray:
    pts = pts.reshape(4, 2).astype(np.float32)
    sums = pts.sum(axis=1)
    diffs = np.diff(pts, axis=1).flatten()
    ordered = np.zeros((4, 2), dtype=np.float32)
    ordered[0] = pts[np.argmin(sums)]
    ordered[2] = pts[np.argmax(sums)]
    ordered[1] = pts[np.argmin(diffs)]
    ordered[3] = pts[np.argmax(diffs)]
    return ordered

def apply_perspective_transform(img: np.ndarray, corners: np.ndarray, width: int=SHEET_WIDTH, height: int=SHEET_HEIGHT) -> np.ndarray:
    src_pts = order_corners(corners)
    dst_pts = np.array([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(img, M, (width, height))
    return warped

def detect_and_rectify(img: np.ndarray, edges: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    corners = find_sheet_contour(edges)
    warped = apply_perspective_transform(img, corners)
    return (warped, corners)
