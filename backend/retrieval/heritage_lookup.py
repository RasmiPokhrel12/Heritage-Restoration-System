import sqlite3
import sys
import json
import os

DB_PATH = 'heritage.db'
MODEL_PATH = 'models/best_model.h5'
CLASS_NAMES_PATH = 'models/class_names.json'
IMG_SIZE = 224


def lookup(class_key, db_path=DB_PATH):
    """Returns a dict of heritage info for a class name, or None if not found."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute('SELECT * FROM Heritage WHERE class_key = ?', (class_key,)).fetchone()
    if row is None:
        conn.close()
        return None
    info = dict(row)
    tour = conn.execute('SELECT tour_path FROM VirtualTour WHERE heritage_id = ?',
                        (info['heritage_id'],)).fetchone()
    info['tour_path'] = tour['tour_path'] if tour else None
    info['has_virtual_tour'] = tour is not None
    conn.close()
    return info


def print_info(info, confidence=None):
    print("=" * 60)
    print(f"  {info['name']}  [{info['category']}]")
    if confidence is not None:
        print(f"  Recognition confidence: {confidence:.1f}%")
    print("=" * 60)
    print(f"Location: {info['location']}\n")
    print(f"Description:\n  {info['description']}\n")
    print(f"Cultural significance:\n  {info['cultural_significance']}\n")
    if info['has_virtual_tour']:
        print(f"Virtual tour: available ({info['tour_path']})")
    else:
        print("Virtual tour: not available (artifacts have no tour)")
    print("=" * 60)


def recognize_image(image_path):
    """Runs the ResNet50 recognition model; returns (class_name, confidence_percent)."""
    import numpy as np
    from tensorflow.keras.models import load_model
    from tensorflow.keras.applications.resnet50 import preprocess_input
    from PIL import Image

    with open(CLASS_NAMES_PATH) as f:
        class_names = json.load(f)

    model = load_model(MODEL_PATH)
    img = Image.open(image_path).convert('RGB').resize((IMG_SIZE, IMG_SIZE), Image.Resampling.LANCZOS)
    arr = preprocess_input(np.expand_dims(np.array(img, dtype=np.float32), axis=0))
    probs = model.predict(arr, verbose=0)[0]
    idx = int(np.argmax(probs))
    return class_names[idx], float(probs[idx]) * 100


def main():
    if not os.path.exists(DB_PATH):
        print(f"{DB_PATH} not found. Run build_heritage_db.py first.")
        return
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python heritage_lookup.py Nyatapola          (by class name)")
        print("  python heritage_lookup.py path\\to\\image.jpg   (recognize, then look up)")
        return

    arg = sys.argv[1]
    confidence = None
    if os.path.isfile(arg):
        class_key, confidence = recognize_image(arg)
        print(f"Recognized as: {class_key}")
    else:
        class_key = arg

    info = lookup(class_key)
    if info is None:
        print(f"No heritage record found for '{class_key}'.")
        return
    print_info(info, confidence)


if __name__ == '__main__':
    main()