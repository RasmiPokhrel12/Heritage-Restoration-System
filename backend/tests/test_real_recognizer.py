import json
import sys
import types

import numpy as np
import pytest

from app.ai.registry import load_labels
from app.ai.providers.real import RealRecognizer


def test_real_recognizer_loads_app_ready_model_and_returns_label_order(tmp_path, monkeypatch):
    labels = load_labels()
    (tmp_path / "heritage_resnet50.keras").write_bytes(b"test model")
    (tmp_path / "class_names.json").write_text(json.dumps(labels), encoding="utf-8")

    class Model:
        output_shape = (None, len(labels))

        def predict(self, batch, verbose=0):
            assert batch.shape == (1, 224, 224, 3)
            probabilities = np.zeros((1, len(labels)), dtype=np.float32)
            probabilities[0, 3] = 0.8
            probabilities[0, 1] = 0.2
            return probabilities

    keras_model_module = types.ModuleType("tensorflow.keras.models")
    keras_model_module.load_model = lambda path, compile=False: Model()
    resnet_module = types.ModuleType("tensorflow.keras.applications.resnet50")
    resnet_module.preprocess_input = lambda batch: batch
    for name in ("tensorflow", "tensorflow.keras", "tensorflow.keras.applications"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, "tensorflow.keras.models", keras_model_module)
    monkeypatch.setitem(sys.modules, "tensorflow.keras.applications.resnet50", resnet_module)

    result = RealRecognizer(tmp_path).recognize(np.zeros((32, 48, 3), dtype=np.uint8))

    assert result.label == labels[3]
    assert result.confidence == pytest.approx(0.8)
    assert result.top_k[0][0] == labels[3]


def test_real_recognizer_rejects_mismatched_training_labels(tmp_path):
    (tmp_path / "heritage_resnet50.keras").write_bytes(b"test model")
    (tmp_path / "class_names.json").write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="do not match"):
        RealRecognizer(tmp_path)
