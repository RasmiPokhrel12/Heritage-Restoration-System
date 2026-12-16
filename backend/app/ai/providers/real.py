"""Production AI providers.

The recognition provider is implemented; damage detection, restoration, and enhancement remain
placeholders. See docs/AI_INTEGRATION.md for the model contract and training workflow.
"""
import json
from pathlib import Path

import numpy as np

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
        model_path = weights_dir / "heritage_resnet50.keras"
        class_names_path = weights_dir / "class_names.json"
        if not model_path.is_file():
            raise FileNotFoundError(
                f"Recognition model not found at {model_path}. "
                "Train it with `python run.py train-recognition`."
            )
        if not class_names_path.is_file():
            raise FileNotFoundError(
                f"Training label metadata not found at {class_names_path}. "
                "Retrain with `python run.py train-recognition`."
            )

        trained_labels = json.loads(class_names_path.read_text(encoding="utf-8"))
        if trained_labels != self.labels:
            raise ValueError(
                "Recognition model labels do not match app/ai/labels.json. "
                "Update the training dataset labels and retrain before enabling this recognizer."
            )

        from PIL import Image as PILImage
        from tensorflow.keras.applications.resnet50 import preprocess_input
        from tensorflow.keras.models import load_model

        self.PILImage = PILImage
        self.resample_filter = PILImage.Resampling.LANCZOS
        self.preprocess_input = preprocess_input
        self.model = load_model(model_path, compile=False)
        if self.model.output_shape[-1] != len(self.labels):
            raise ValueError(
                f"Recognition model has {self.model.output_shape[-1]} outputs, "
                f"but app/ai/labels.json has {len(self.labels)} labels."
            )

    def recognize(self, image: Image) -> RecognitionResult:
        resized = np.asarray(
            self.PILImage.fromarray(image).resize((224, 224), self.resample_filter)
        )
        batch = self.preprocess_input(
            np.expand_dims(resized.astype(np.float32), axis=0)
        )
        probabilities = np.asarray(self.model.predict(batch, verbose=0))[0]
        if probabilities.shape != (len(self.labels),) or not np.isfinite(probabilities).all():
            raise ValueError("Recognition model returned invalid class probabilities.")

        top_indices = np.argsort(probabilities)[::-1][: min(3, len(self.labels))]
        top_k = [(self.labels[i], float(probabilities[i])) for i in top_indices]
        return RecognitionResult(
            label=top_k[0][0],
            confidence=top_k[0][1],
            top_k=top_k,
        )


def build_damage_detector(weights_dir: Path) -> RealDamageDetector: return RealDamageDetector(weights_dir)
def build_restorer(weights_dir: Path) -> RealRestorer: return RealRestorer(weights_dir)
def build_enhancer(weights_dir: Path) -> RealEnhancer: return RealEnhancer(weights_dir)
def build_recognizer(weights_dir: Path) -> RealRecognizer: return RealRecognizer(weights_dir)
