"""
THE CONTRACT BETWEEN THE WEB APP AND THE AI MODELS
==================================================
The web app only talks to the four small interfaces below. Your friend's trained models just need to
satisfy them (see docs/AI_INTEGRATION.md). Nothing else in the backend needs to change.

Data conventions (important):
  * Image : numpy.ndarray, shape (H, W, 3), dtype uint8, RGB channel order (NOT BGR).
  * Mask  : numpy.ndarray, shape (H, W),    dtype uint8, 255 = damaged pixel, 0 = intact pixel.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import numpy as np

Image = np.ndarray
Mask = np.ndarray


@dataclass
class DamageResult:
    mask: Mask                     # (H, W) uint8, 255 = damaged
    # damage_ratio is computed by the pipeline from the mask; models don't need to set it.


@dataclass
class RecognitionResult:
    label: str                                     # must be one of app/ai/labels.json
    confidence: float                              # 0..1 (softmax probability)
    top_k: list[tuple[str, float]] = field(default_factory=list)   # [(label, prob), ...] best first


@runtime_checkable
class DamageDetector(Protocol):
    """Sec 4.1.2 - finds cracks / missing regions and returns a binary mask."""
    def detect(self, image: Image) -> DamageResult: ...


@runtime_checkable
class Restorer(Protocol):
    """Sec 4.1.3 - LaMa inpainting. Fills the masked area. Output has the SAME size as the input."""
    def restore(self, image: Image, mask: Mask) -> Image: ...


@runtime_checkable
class Enhancer(Protocol):
    """Sec 4.1.4 - ESRGAN super-resolution. Output may be larger (e.g. 2x or 4x) than the input."""
    def enhance(self, image: Image) -> Image: ...


@runtime_checkable
class Recognizer(Protocol):
    """Sec 4.1.5 - CNN classifier. Returns the artifact class label + probability."""
    def recognize(self, image: Image) -> RecognitionResult: ...


@dataclass
class AIModels:
    damage_detector: DamageDetector
    restorer: Restorer
    enhancer: Enhancer
    recognizer: Recognizer
    sources: dict[str, str]        # e.g. {"restorer": "mock", "recognizer": "real"}

    @property
    def is_demo(self) -> bool:
        return any(v == "mock" for v in self.sources.values())


class ModelContractError(RuntimeError):
    """Raised when a model returns something that breaks the contract above - the message tells you what to fix."""


def ensure_image(arr: object, who: str) -> Image:
    if not isinstance(arr, np.ndarray) or arr.ndim != 3 or arr.shape[2] != 3:
        raise ModelContractError(f"{who} must return an (H, W, 3) numpy array (RGB).")
    if arr.dtype != np.uint8:
        raise ModelContractError(f"{who} returned dtype {arr.dtype}; expected uint8 in range 0-255.")
    return arr


def ensure_mask(mask: object, shape: tuple[int, int], who: str) -> Mask:
    if not isinstance(mask, np.ndarray) or mask.ndim != 2:
        raise ModelContractError(f"{who} must return a 2-D (H, W) numpy mask.")
    if mask.shape != tuple(shape):
        raise ModelContractError(f"{who} mask shape {mask.shape} does not match image shape {tuple(shape)}.")
    return ((mask > 127).astype(np.uint8)) * 255


def ensure_recognition(res: object, valid_labels: list[str], who: str) -> RecognitionResult:
    if not isinstance(res, RecognitionResult):
        raise ModelContractError(f"{who} must return a RecognitionResult.")
    if res.label not in valid_labels:
        raise ModelContractError(
            f"{who} returned label '{res.label}' which is not in app/ai/labels.json. "
            "Labels must match exactly (and match Artifact.class_label in the database)."
        )
    res.confidence = float(max(0.0, min(1.0, res.confidence)))
    return res
