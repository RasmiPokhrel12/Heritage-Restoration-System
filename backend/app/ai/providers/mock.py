"""Classical-OpenCV stand-ins so the full application works end-to-end BEFORE the real models are ready.
They are intentionally simple and are flagged as "demo" in the UI."""
import hashlib

import cv2
import numpy as np

from ..interfaces import DamageResult, Image, Mask, RecognitionResult
from ..registry import load_labels


class MockDamageDetector:
    """Canny edges -> morphological close -> thin dark/bright crack-like structures become the mask."""
    def detect(self, image: Image) -> DamageResult:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        # Black-hat finds thin dark lines (cracks) on a lighter surface.
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        blackhat = cv2.morphologyEx(blur, cv2.MORPH_BLACKHAT, kernel)
        _, thr = cv2.threshold(blackhat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        edges = cv2.Canny(blur, 80, 200)
        mask = cv2.bitwise_and(thr, cv2.dilate(edges, np.ones((3, 3), np.uint8)))
        mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=1)
        # Keep the mask conservative: never mark more than 15% of the picture.
        if mask.mean() / 255 > 0.15:
            mask = np.zeros_like(mask)
        return DamageResult(mask=mask)


class MockRestorer:
    def restore(self, image: Image, mask: Mask) -> Image:
        bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        out = cv2.inpaint(bgr, mask, 3, cv2.INPAINT_TELEA)
        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)


class MockEnhancer:
    def enhance(self, image: Image) -> Image:
        h, w = image.shape[:2]
        up = cv2.resize(image, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        soft = cv2.GaussianBlur(up, (0, 0), 1.2)
        return cv2.addWeighted(up, 1.5, soft, -0.5, 0)   # unsharp mask


class MockRecognizer:
    """Returns a deterministic pseudo-prediction (same image -> same answer). NOT real recognition."""
    def __init__(self) -> None:
        self.labels = load_labels()

    def recognize(self, image: Image) -> RecognitionResult:
        digest = hashlib.sha256(image[::16, ::16].tobytes()).digest()
        order = sorted(range(len(self.labels)), key=lambda i: digest[i % len(digest)] * 31 + i)
        top = order[:3]
        probs = [0.62 + digest[0] / 255 * 0.3, 0.0, 0.0]
        rest = 1 - probs[0]
        probs[1], probs[2] = rest * 0.65, rest * 0.35
        top_k = [(self.labels[i], round(p, 4)) for i, p in zip(top, probs)]
        return RecognitionResult(label=top_k[0][0], confidence=top_k[0][1], top_k=top_k)


def build_damage_detector() -> MockDamageDetector: return MockDamageDetector()
def build_restorer() -> MockRestorer: return MockRestorer()
def build_enhancer() -> MockEnhancer: return MockEnhancer()
def build_recognizer() -> MockRecognizer: return MockRecognizer()
