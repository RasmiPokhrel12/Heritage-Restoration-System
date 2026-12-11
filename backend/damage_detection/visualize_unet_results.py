import os
import random
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras import backend as K

# ---- Config ----
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
OUTPUT_ROOT = 'dataset/unet_visual_results'
MODEL_PATH = 'best_unet_damage_model_v3.h5'
IMG_SIZE = 224
NUM_SAMPLES = 8


# ---- Custom objects needed to load the model (same as training script) ----
def dice_coef(y_true, y_pred, smooth=1e-6):
    y_true_f = K.flatten(y_true)
    y_pred_f = K.flatten(y_pred)
    intersection = K.sum(y_true_f * y_pred_f)
    return (2. * intersection + smooth) / (K.sum(y_true_f) + K.sum(y_pred_f) + smooth)


def dice_loss(y_true, y_pred):
    return 1 - dice_coef(y_true, y_pred)


def bce_dice_loss(y_true, y_pred):
    bce = tf.keras.losses.binary_crossentropy(y_true, y_pred)
    return K.mean(bce) + dice_loss(y_true, y_pred)


def iou_metric(y_true, y_pred, smooth=1e-6):
    y_pred_bin = K.cast(y_pred > 0.5, 'float32')
    intersection = K.sum(y_true * y_pred_bin)
    union = K.sum(y_true) + K.sum(y_pred_bin) - intersection
    return (intersection + smooth) / (union + smooth)


def load_image_unicode_safe(path, color=True):
    arr = np.fromfile(path, dtype=np.uint8)
    flag = cv2.IMREAD_COLOR if color else cv2.IMREAD_GRAYSCALE
    return cv2.imdecode(arr, flag)


def save_image_unicode_safe(path, img):
    ext = os.path.splitext(path)[1]
    success, encoded = cv2.imencode(ext, img)
    if success:
        encoded.tofile(path)
    return success


def gather_all_pairs():
    pairs = []
    for category in os.listdir(SYNTHETIC_ROOT):
        category_path = os.path.join(SYNTHETIC_ROOT, category)
        if not os.path.isdir(category_path):
            continue
        for class_name in os.listdir(category_path):
            damaged_dir = os.path.join(category_path, class_name, 'damaged')
            mask_dir = os.path.join(category_path, class_name, 'mask')
            if not os.path.isdir(damaged_dir):
                continue
            for fname in os.listdir(damaged_dir):
                damaged_path = os.path.join(damaged_dir, fname)
                name_only = fname.replace('_damaged', '').rsplit('.', 1)[0]
                mask_path = os.path.join(mask_dir, f"{name_only}_mask.png")
                if os.path.exists(mask_path):
                    pairs.append((damaged_path, mask_path, class_name))
    return pairs


def main():
    print("Loading trained U-Net model...")
    model = load_model(
        MODEL_PATH,
        custom_objects={
            'bce_dice_loss': bce_dice_loss,
            'iou_metric': iou_metric,
            'dice_coef': dice_coef
        }
    )
    print("Model loaded.\n")

    print("Collecting sample images...")
    all_pairs = gather_all_pairs()
    samples = random.sample(all_pairs, min(NUM_SAMPLES, len(all_pairs)))

    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    print(f"\n{'Class':<20}{'IoU':<10}{'Pred Severity %':<18}{'GT Severity %':<15}")
    print("-" * 63)

    for idx, (damaged_path, mask_path, class_name) in enumerate(samples):
        img_orig = load_image_unicode_safe(damaged_path, color=True)
        gt_mask_orig = load_image_unicode_safe(mask_path, color=False)

        h, w = img_orig.shape[:2]

        # Resize for model input
        img_rgb = cv2.cvtColor(img_orig, cv2.COLOR_BGR2RGB)
        img_resized = cv2.resize(img_rgb, (IMG_SIZE, IMG_SIZE))
        img_input = np.expand_dims(img_resized.astype(np.float32) / 255.0, axis=0)

        # Predict
        pred_mask = model.predict(img_input, verbose=0)[0, :, :, 0]
        pred_mask_binary = (pred_mask > 0.5).astype(np.uint8) * 255

        # Resize prediction back to original size for fair comparison/visuals
        pred_mask_full = cv2.resize(pred_mask_binary, (w, h), interpolation=cv2.INTER_NEAREST)

        # Metrics
        gt_bin = gt_mask_orig > 127
        pred_bin = pred_mask_full > 127
        intersection = np.logical_and(gt_bin, pred_bin).sum()
        union = np.logical_or(gt_bin, pred_bin).sum()
        iou = intersection / union if union > 0 else 1.0

        pred_severity = (np.count_nonzero(pred_mask_full) / (h * w)) * 100
        gt_severity = (np.count_nonzero(gt_mask_orig) / (h * w)) * 100

        print(f"{class_name:<20}{iou:<10.3f}{pred_severity:<18.2f}{gt_severity:<15.2f}")

        # Side-by-side visual: original | ground truth | predicted
        gt_bgr = cv2.cvtColor(gt_mask_orig, cv2.COLOR_GRAY2BGR)
        pred_bgr = cv2.cvtColor(pred_mask_full, cv2.COLOR_GRAY2BGR)
        comparison = np.hstack([img_orig, gt_bgr, pred_bgr])

        out_path = os.path.join(OUTPUT_ROOT, f"unet_result_{idx}_{class_name}.jpg")
        save_image_unicode_safe(out_path, comparison)

    print(f"\nComparison images saved to: {OUTPUT_ROOT}/")


if __name__ == '__main__':
    main()