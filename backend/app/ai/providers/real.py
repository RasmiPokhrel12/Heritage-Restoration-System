"""
>>> THIS IS THE FILE YOUR FRIEND EDITS. <<<

Implement the four classes below using the trained models, then set AI_PROVIDER=real in backend/.env
(or switch one component at a time with AI_RESTORER=real, AI_RECOGNIZER=real, ...).

Rules (full details in docs/AI_INTEGRATION.md):
  * Inputs/outputs are RGB uint8 numpy arrays; masks are (H, W) uint8 with 255 = damaged.
  * Load weights ONCE in __init__ (not per request). Put weight files in backend/weights/.
  * Recognizer labels must be exactly the strings in app/ai/labels.json.
  * Keep heavy imports (torch, tensorflow) INSIDE the classes so the mock mode never needs them.

The bodies below are skeletons - the comments show where typical code goes. They have not been run against
real weights.
"""
from pathlib import Path

from ..interfaces import DamageResult, Image, Mask, RecognitionResult
from ..registry import load_labels


class RealDamageDetector:
    def __init__(self, weights_dir: Path):
        # TODO: load the damage-segmentation model (U-Net, classical pipeline, ...).
        # import torch
        # self.model = torch.load(weights_dir / "damage_unet.pt", map_location="cpu").eval()
        raise NotImplementedError("RealDamageDetector is not implemented yet")

    def detect(self, image: Image) -> DamageResult:
        # TODO: preprocess -> forward pass -> threshold -> (H, W) uint8 mask with 255 = damaged
        raise NotImplementedError


class RealRestorer:
    def __init__(self, weights_dir: Path):
        # TODO: load LaMa (e.g. big-lama checkpoint) once.
        raise NotImplementedError("RealRestorer is not implemented yet")

    def restore(self, image: Image, mask: Mask) -> Image:
        # TODO: run LaMa with (image, mask) and return an RGB uint8 array of the SAME size as `image`.
        raise NotImplementedError


class RealEnhancer:
    def __init__(self, weights_dir: Path):
        # TODO: load ESRGAN / Real-ESRGAN weights once.
        raise NotImplementedError("RealEnhancer is not implemented yet")

    def enhance(self, image: Image) -> Image:
        # TODO: run super-resolution and return an RGB uint8 array (usually 2x or 4x larger).
        raise NotImplementedError


class RealRecognizer:
    def __init__(self, weights_dir: Path):
        self.labels = load_labels()   # index i of the model output <-> self.labels[i]
        # TODO: load the trained CNN classifier once.
        raise NotImplementedError("RealRecognizer is not implemented yet")

    def recognize(self, image: Image) -> RecognitionResult:
        # TODO: preprocess (resize/normalize exactly as in training) -> softmax -> pick top-k
        # probs = ...
        # top = probs.argsort()[::-1][:3]
        # return RecognitionResult(label=self.labels[top[0]], confidence=float(probs[top[0]]),
        #                          top_k=[(self.labels[i], float(probs[i])) for i in top])
        raise NotImplementedError


def build_damage_detector(weights_dir: Path) -> RealDamageDetector: return RealDamageDetector(weights_dir)
def build_restorer(weights_dir: Path) -> RealRestorer: return RealRestorer(weights_dir)
def build_enhancer(weights_dir: Path) -> RealEnhancer: return RealEnhancer(weights_dir)
def build_recognizer(weights_dir: Path) -> RealRecognizer: return RealRecognizer(weights_dir)
