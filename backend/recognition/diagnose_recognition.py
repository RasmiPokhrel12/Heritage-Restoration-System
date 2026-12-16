"""
Finds out WHY recognition goes wrong.

  python run.py diagnose-recognition                  -> per-class accuracy + most confused pairs (test set)
  python run.py diagnose-recognition "path\\img.jpg"   -> top-5 predictions for one image
"""
import os
import sys
import json
import numpy as np
from collections import Counter
from tensorflow.keras.models import load_model

MODEL_PATH = 'models/best_model.h5'
CLASS_NAMES_PATH = 'models/class_names.json'
TEST_ROOT = 'dataset/final_combined/test'


def load():
    with open(CLASS_NAMES_PATH) as f:
        class_names = json.load(f)
    return load_model(MODEL_PATH), class_names


def diagnose_image(model, class_names, path):
    import cv2
    from tensorflow.keras.applications.resnet50 import preprocess_input
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, (224, 224), interpolation=cv2.INTER_AREA)
    probs = model.predict(preprocess_input(np.expand_dims(img.astype(np.float32), 0)), verbose=0)[0]
    print(f"\nTop-5 predictions for {os.path.basename(path)}:")
    for i in np.argsort(probs)[::-1][:5]:
        print(f"  {class_names[i]:<18}{probs[i] * 100:6.2f}%")


def diagnose_test_set(model, class_names):
    y_true, y_pred = [], []
    for ci, cname in enumerate(class_names):
        d = os.path.join(TEST_ROOT, cname)
        if not os.path.isdir(d):
            continue
        files = [f for f in os.listdir(d) if f.endswith('.npy')]
        for i in range(0, len(files), 32):
            batch = np.array([np.load(os.path.join(d, f)) for f in files[i:i + 32]], dtype=np.float32)
            y_pred += list(np.argmax(model.predict(batch, verbose=0), axis=1))
            y_true += [ci] * len(batch)
    y_true, y_pred = np.array(y_true), np.array(y_pred)

    print(f"\nOverall test accuracy: {np.mean(y_true == y_pred) * 100:.2f}%  ({len(y_true)} images)\n")
    print(f"{'Class':<18}{'Images':<9}{'Accuracy'}")
    print("-" * 36)
    for ci, cname in enumerate(class_names):
        m = y_true == ci
        if m.sum():
            print(f"{cname:<18}{m.sum():<9}{np.mean(y_pred[m] == ci) * 100:6.1f}%")

    wrong = Counter((class_names[t], class_names[p]) for t, p in zip(y_true, y_pred) if t != p)
    print("\nMost common mistakes (true -> predicted):")
    for (t, p), n in wrong.most_common(8):
        print(f"  {t:<18}-> {p:<18}{n}x")


if __name__ == '__main__':
    model, names = load()
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        diagnose_image(model, names, sys.argv[1])
    else:
        diagnose_test_set(model, names)