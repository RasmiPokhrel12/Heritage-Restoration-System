import os
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras import backend as K

# ---- Config ----
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
OUTPUT_ROOT = 'dataset/mask_diagnostic_results'
UNET_MODEL_PATH = 'best_unet_damage_model_v4.h5'
IMG_SIZE = 224
MASK_THRESHOLD = 0.5
IOU_FLAG_THRESHOLD = 0.3  # flag any sample scoring below this for inspection
MAX_FLAGGED_TO_SAVE = 15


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
                    pairs.append((damaged_path, mask_path, class_name, fname))
    return pairs


USE_CLAHE = True  # set True when testing v4 (CLAHE-trained), False when testing v3

_clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

def apply_clahe(img_rgb):
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    l_eq = _clahe.apply(l)
    lab_eq = cv2.merge([l_eq, a, b])
    return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2RGB)


def predict_mask_raw(unet_model, damaged_bgr):
    """Predicts mask WITHOUT the safety cap/erosion post-processing,
    so we see the model's raw output for diagnostic purposes."""
    h, w = damaged_bgr.shape[:2]
    rgb = cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB)
    if USE_CLAHE:
        rgb = apply_clahe(rgb)
    resized = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE))
    input_batch = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

    pred = unet_model.predict(input_batch, verbose=0)[0, :, :, 0]
    pred_binary = (pred > MASK_THRESHOLD).astype(np.uint8) * 255
    pred_full = cv2.resize(pred_binary, (w, h), interpolation=cv2.INTER_NEAREST)
    return pred_full


def main():
    print("Loading U-Net damage detection model...")
    unet_model = load_model(
        UNET_MODEL_PATH,
        custom_objects={'bce_dice_loss': bce_dice_loss, 'iou_metric': iou_metric, 'dice_coef': dice_coef}
    )
    print("Model loaded.\n")

    print("Scanning ALL synthetic damage samples for missed/poor detections...")
    all_pairs = gather_all_pairs()
    print(f"Total samples to scan: {len(all_pairs)}\n")

    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    flagged = []
    all_ious = []

    for i, (damaged_path, mask_path, class_name, fname) in enumerate(all_pairs):
        damaged_bgr = load_image_unicode_safe(damaged_path, color=True)
        gt_mask = load_image_unicode_safe(mask_path, color=False)
        if damaged_bgr is None or gt_mask is None:
            continue

        pred_mask = predict_mask_raw(unet_model, damaged_bgr)

        gt_bin = gt_mask > 127
        pred_bin = pred_mask > 127
        intersection = np.logical_and(gt_bin, pred_bin).sum()
        union = np.logical_or(gt_bin, pred_bin).sum()
        iou = intersection / union if union > 0 else 1.0
        all_ious.append(iou)

        if iou < IOU_FLAG_THRESHOLD:
            flagged.append((damaged_path, mask_path, class_name, fname, iou, damaged_bgr, gt_mask, pred_mask))

        if (i + 1) % 500 == 0:
            print(f"  Scanned {i + 1}/{len(all_pairs)}...")

    print(f"\nScan complete. Total samples: {len(all_ious)}")
    print(f"Mean IoU across ALL samples: {np.mean(all_ious):.4f}")
    print(f"Samples flagged (IoU < {IOU_FLAG_THRESHOLD}): {len(flagged)} "
          f"({len(flagged) / len(all_ious) * 100:.2f}% of dataset)\n")

    flagged.sort(key=lambda x: x[4])  # worst first

    print(f"{'Class':<20}{'Filename':<35}{'IoU':<8}")
    print("-" * 63)
    for damaged_path, mask_path, class_name, fname, iou, damaged_bgr, gt_mask, pred_mask in flagged[:MAX_FLAGGED_TO_SAVE]:
        print(f"{class_name:<20}{fname:<35}{iou:<8.3f}")

        gt_bgr = cv2.cvtColor(gt_mask, cv2.COLOR_GRAY2BGR)
        pred_bgr = cv2.cvtColor(pred_mask, cv2.COLOR_GRAY2BGR)
        comparison = np.hstack([damaged_bgr, gt_bgr, pred_bgr])
        safe_name = fname.replace('/', '_').replace('\\', '_')
        out_path = os.path.join(OUTPUT_ROOT, f"missed_{iou:.3f}_{class_name}_{safe_name}")
        save_image_unicode_safe(out_path, comparison)

    print(f"\nWorst-case comparisons (damaged | ground truth | predicted) saved to: {OUTPUT_ROOT}/")


if __name__ == '__main__':
    main()