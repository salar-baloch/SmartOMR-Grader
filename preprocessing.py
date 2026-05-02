import cv2
import numpy as np

def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f'Could not load image from: {path}')
    return img

def to_grayscale(img: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

def apply_gaussian_blur(gray: np.ndarray, kernel_size: int=5) -> np.ndarray:
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)

def detect_edges(blurred: np.ndarray, low_threshold: int=50, high_threshold: int=150) -> np.ndarray:
    return cv2.Canny(blurred, low_threshold, high_threshold)

def adaptive_threshold(gray: np.ndarray) -> np.ndarray:
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, blockSize=11, C=2)

def preprocess_pipeline(img: np.ndarray) -> dict:
    gray = to_grayscale(img)
    blurred = apply_gaussian_blur(gray)
    edges = detect_edges(blurred)
    thresh = adaptive_threshold(gray)
    return {'original': img, 'gray': gray, 'blurred': blurred, 'edges': edges, 'thresh': thresh}
