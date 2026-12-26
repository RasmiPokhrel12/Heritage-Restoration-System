import sys
import types

import numpy as np
import pytest
from PIL import Image

from app.ai.interfaces import DamageResult
from app.ai.providers.real import RealDamageDetector, RealEnhancer, RealRestorer


def _install_module(monkeypatch, name, **attributes):
    module = types.ModuleType(name)
    for key, value in attributes.items():
        setattr(module, key, value)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def test_real_damage_detector_loads_checkpoint_and_returns_source_size_mask(tmp_path, monkeypatch):
    weights = tmp_path / "best_unet_damage_model_v4.h5"
    weights.touch()

    class Model:
        def predict(self, batch, verbose=0):
            assert batch.shape == (1, 224, 224, 3)
            assert batch.dtype == np.float32
            result = np.zeros((1, 224, 224, 1), dtype=np.float32)
            result[:, 50:100, 50:100] = 0.9
            return result

    _install_module(
        monkeypatch, "tensorflow.keras.models",
        load_model=lambda path, compile=False: Model(),
    )
    _install_module(monkeypatch, "tensorflow.keras")
    _install_module(monkeypatch, "tensorflow")

    detector = RealDamageDetector(tmp_path)
    result = detector.detect(np.zeros((32, 48, 3), dtype=np.uint8))

    assert isinstance(result, DamageResult)
    assert result.mask.shape == (32, 48)
    assert set(np.unique(result.mask)).issubset({0, 255})
    assert result.mask.any()


def test_real_restorer_passes_rgb_image_and_mask_to_lama(monkeypatch, tmp_path):
    class Lama:
        def __call__(self, image, mask):
            assert image.mode == "RGB"
            assert mask.mode == "L"
            return image

    _install_module(monkeypatch, "simple_lama_inpainting", SimpleLama=Lama)

    image = np.zeros((32, 48, 3), dtype=np.uint8)
    result = RealRestorer(tmp_path).restore(image, np.zeros((32, 48), dtype=np.uint8))

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_real_restorer_crops_lama_modulo8_padding(monkeypatch, tmp_path):
    class PaddedLama:
        def __call__(self, image, mask):
            return Image.new("RGB", (40, 56))

    _install_module(monkeypatch, "simple_lama_inpainting", SimpleLama=PaddedLama)

    image = np.zeros((50, 35, 3), dtype=np.uint8)
    result = RealRestorer(tmp_path).restore(image, np.zeros((50, 35), dtype=np.uint8))

    assert result.shape == image.shape
    assert result.dtype == np.uint8


def test_real_enhancer_uses_esrgan_checkpoint_and_returns_upscaled_image(
    tmp_path, monkeypatch
):
    weights = tmp_path / "RealESRGAN_x4plus.pth"
    weights.touch()

    class Torch:
        class cuda:
            @staticmethod
            def is_available():
                return False

        @staticmethod
        def device(name):
            return name

    class ESRGAN:
        def __init__(self, device, scale):
            assert device == "cpu"
            assert scale == 4

        def load_weights(self, path, download):
            assert path == weights
            assert download is False

        def predict(self, image):
            return Image.new("RGB", (image.width * 4, image.height * 4), "white")

    _install_module(monkeypatch, "torch", cuda=Torch.cuda, device=Torch.device)
    _install_module(monkeypatch, "py_real_esrgan.model", RealESRGAN=ESRGAN)
    _install_module(monkeypatch, "py_real_esrgan")

    source = np.zeros((16, 20, 3), dtype=np.uint8)
    enhanced = RealEnhancer(tmp_path).enhance(source)

    assert enhanced.shape == (64, 80, 3)
    assert enhanced.dtype == np.uint8
    assert enhanced.mean() > 0


def test_real_damage_detector_reports_missing_checkpoint(tmp_path):
    with pytest.raises(FileNotFoundError, match="Damage-segmentation model not found"):
        RealDamageDetector(tmp_path)
