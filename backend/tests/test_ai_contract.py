"""These tests are for the AI teammate: they check that a provider obeys app/ai/interfaces.py.
Run `pytest tests/test_ai_contract.py` after filling in providers/real.py (set AI_PROVIDER=real)."""
import numpy as np
import pytest

from app.ai.interfaces import ModelContractError, ensure_image, ensure_mask, ensure_recognition, RecognitionResult
from app.ai.registry import build_models, load_labels
from app.config import get_settings


@pytest.fixture(scope="module")
def models():
    return build_models(get_settings())


@pytest.fixture()
def img():
    return (np.random.default_rng(0).random((256, 320, 3)) * 255).astype("uint8")


def test_components_follow_contract(models, img):
    det = models.damage_detector.detect(img)
    mask = ensure_mask(det.mask, img.shape[:2], "detector")
    out = ensure_image(models.restorer.restore(img, mask), "restorer")
    assert out.shape == img.shape
    big = ensure_image(models.enhancer.enhance(out), "enhancer")
    assert big.shape[0] >= out.shape[0]
    rec = ensure_recognition(models.recognizer.recognize(big), load_labels(), "recognizer")
    assert 0 <= rec.confidence <= 1


def test_contract_errors_are_clear():
    with pytest.raises(ModelContractError):
        ensure_image(np.zeros((4, 4, 3), dtype="float32"), "x")
    with pytest.raises(ModelContractError):
        ensure_recognition(RecognitionResult("unknown_label", 0.9), load_labels(), "x")
