"""Production providers for the trained damage, restoration, enhancement, and recognition models."""
import json
from pathlib import Path

import cv2
import numpy as np

from ..interfaces import DamageResult, Image, Mask, RecognitionResult
from ..registry import load_labels


class RealDamageDetector:
    def __init__(self, weights_dir: Path):
        model_path = weights_dir / "best_unet_damage_model_v4.h5"
        if not model_path.is_file():
            raise FileNotFoundError(
                f"Damage-segmentation model not found at {model_path}. "
                "Train it with `python run.py train-unet`."
            )

        from tensorflow.keras.models import load_model

        self.model = load_model(model_path, compile=False)

    def detect(self, image: Image) -> DamageResult:
        h, w = image.shape[:2]
        resized = cv2.resize(image, (224, 224), interpolation=cv2.INTER_AREA)
        batch = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)
        prediction = np.asarray(self.model.predict(batch, verbose=0))
        if prediction.ndim != 4 or prediction.shape[0] != 1 or prediction.shape[-1] != 1:
            raise ValueError(
                "Damage-segmentation model must return one (H, W, 1) mask per image."
            )
        probabilities = prediction[0, :, :, 0]
        if (
            not np.isfinite(probabilities).all()
            or np.any(probabilities < 0)
            or np.any(probabilities > 1)
        ):
            raise ValueError("Damage-segmentation model returned invalid mask probabilities.")
        probabilities = cv2.resize(probabilities, (w, h), interpolation=cv2.INTER_LINEAR)
        mask = (probabilities >= 0.5).astype(np.uint8) * 255
        return DamageResult(mask=mask)


class RealRestorer:
    def __init__(self, _weights_dir: Path):
        from simple_lama_inpainting import SimpleLama

        self.model = SimpleLama()

    def restore(self, image: Image, mask: Mask) -> Image:
        from PIL import Image as PILImage

        restored = self.model(PILImage.fromarray(image), PILImage.fromarray(mask, mode="L"))
        result = np.asarray(restored.convert("RGB"), dtype=np.uint8)
        h, w = image.shape[:2]
        if result.ndim != 3 or result.shape[2] != 3 or result.shape[0] < h or result.shape[1] < w:
            raise ValueError(
                f"LaMa returned image shape {result.shape}; expected at least ({h}, {w}, 3)."
            )
        # SimpleLama pads inputs up to a multiple of 8 at the bottom/right edges.
        return result[:h, :w]


class RealEnhancer:
    def __init__(self, weights_dir: Path):
        import torch
        from py_real_esrgan.model import RealESRGAN

        weights_path = weights_dir / "RealESRGAN_x4plus.pth"
        if not weights_path.is_file():
            raise FileNotFoundError(
                f"ESRGAN weights not found at {weights_path}. "
                "Place the RealESRGAN_x4plus.pth checkpoint in the AI weights directory."
            )

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = RealESRGAN(self.device, scale=4)
        self.model.load_weights(weights_path, download=False)

    def enhance(self, image: Image) -> Image:
        from PIL import Image as PILImage

        enhanced = self.model.predict(PILImage.fromarray(image))
        result = np.asarray(enhanced.convert("RGB"), dtype=np.uint8)
        if result.ndim != 3 or result.shape[2] != 3:
            raise ValueError("ESRGAN must return an RGB image.")

        h, w = result.shape[:2]
        if h < image.shape[0] or w < image.shape[1]:
            raise ValueError("ESRGAN returned an image smaller than its input.")
        traditional = cv2.resize(image, (w, h), interpolation=cv2.INTER_LANCZOS4)
        return cv2.addWeighted(result, 0.7, traditional, 0.3, 0)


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
