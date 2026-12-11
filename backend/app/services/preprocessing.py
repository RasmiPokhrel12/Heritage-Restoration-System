"""Sec 4.1.1 preprocessing: resize, mild denoise, contrast enhancement. Output is RGB uint8.
(Pixel normalisation to [0,1] is model-specific, so each model does it internally.)"""
import cv2
import numpy as np


def preprocess(image: np.ndarray, max_side: int) -> np.ndarray:
    h, w = image.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    image = cv2.bilateralFilter(image, d=5, sigmaColor=25, sigmaSpace=25)            # noise reduction, edge-preserving
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))                       # gentle contrast enhancement
    lab[..., 0] = clahe.apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def cap_size(image: np.ndarray, max_side: int) -> np.ndarray:
    h, w = image.shape[:2]
    scale = max_side / max(h, w)
    if scale >= 1:
        return image
    return cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
