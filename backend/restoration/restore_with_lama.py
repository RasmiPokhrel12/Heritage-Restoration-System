import os
import re
import random
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras import backend as K
from PIL import Image
from simple_lama_inpainting import SimpleLama
from skimage.metrics import peak_signal_noise_ratio as psnr
from skimage.metrics import structural_similarity as ssim

# ---- Config ----
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
CLEAN_ROOTS = ['dataset/split/Artifacts/train', 'dataset/split/Monuments/train']
OUTPUT_ROOT = 'dataset/lama_restoration_results'
UNET_MODEL_PATH = 'best_unet_damage_model_v3.h5'
IMG_SIZE = 224
NUM_SAMPLES = 40
MASK_THRESHOLD = 0.5


# ---- U-Net custom objects (needed to load the model) ----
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


def find_clean_original(damaged_filename, category, class_name):
    """Traces a damaged image back to its original clean version in the train split."""
    name_only = damaged_filename.replace('_damaged', '').rsplit('.', 1)[0]
    for root in CLEAN_ROOTS:
        if category not in root:
            continue
        class_dir = os.path.join(root, class_name)
        if not os.path.isdir(class_dir):
            continue
        for ext in ['.jpg', '.jpeg', '.png', '.webp']:
            candidate = os.path.join(class_dir, name_only + ext)
            if os.path.exists(candidate):
                return candidate
    return None


def gather_samples():
    pairs = []
    for category in os.listdir(SYNTHETIC_ROOT):
        category_path = os.path.join(SYNTHETIC_ROOT, category)
        if not os.path.isdir(category_path):
            continue
        for class_name in os.listdir(category_path):
            damaged_dir = os.path.join(category_path, class_name, 'damaged')
            if not os.path.isdir(damaged_dir):
                continue
            for fname in os.listdir(damaged_dir):
                clean_path = find_clean_original(fname, category, class_name)
                if clean_path:
                    damaged_path = os.path.join(damaged_dir, fname)
                    pairs.append((damaged_path, clean_path, class_name))
    return pairs


def predict_mask(unet_model, damaged_bgr, max_coverage_ratio=0.35):
    """
    Predicts the damage mask using U-Net. Includes a safety check: if the
    predicted mask covers an unrealistically large portion of the image
    (our synthetic damage is typically <10% coverage), something likely
    went wrong with that specific prediction - in that case we keep only
    reasonably-sized connected components instead of blindly feeding a
    huge mask into LaMa (which would cause it to regenerate most of the
    photo from scratch, destroying the original content).
    """
    h, w = damaged_bgr.shape[:2]
    rgb = cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE))
    input_batch = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

    pred = unet_model.predict(input_batch, verbose=0)[0, :, :, 0]
    pred_binary = (pred > MASK_THRESHOLD).astype(np.uint8) * 255

    pred_full = cv2.resize(pred_binary, (w, h), interpolation=cv2.INTER_NEAREST)

    coverage = np.count_nonzero(pred_full) / (h * w)

    if coverage > max_coverage_ratio:
        # Safety fallback: keep only reasonably-sized components (matching
        # typical synthetic damage size), discard everything else.
        contours, _ = cv2.findContours(pred_full, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        max_component_area = 0.05 * h * w  # no single damage patch should be huge
        safe_mask = np.zeros_like(pred_full)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area <= max_component_area:
                cv2.drawContours(safe_mask, [cnt], -1, 255, thickness=cv2.FILLED)

        print(f"  [WARNING] Predicted mask covered {coverage*100:.1f}% of image "
              f"(unusually high) - applied safety filter, kept only reasonably-sized regions.")
        pred_full = safe_mask
        coverage = np.count_nonzero(pred_full) / (h * w)

    return pred_full, coverage


def main():
    print("Loading U-Net damage detection model...")
    unet_model = load_model(
        UNET_MODEL_PATH,
        custom_objects={
            'bce_dice_loss': bce_dice_loss,
            'iou_metric': iou_metric,
            'dice_coef': dice_coef
        }
    )

    print("Loading pre-trained LaMa inpainting model (may download weights on first run)...")
    simple_lama = SimpleLama()
    print("Models loaded.\n")

    print("Collecting samples with traceable clean originals...")
    all_pairs = gather_samples()
    print(f"Found {len(all_pairs)} (damaged, clean original) pairs.\n")

    samples = random.sample(all_pairs, min(NUM_SAMPLES, len(all_pairs)))
    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    psnr_scores = []
    ssim_scores = []
    sample_classes = []

    print(f"{'Class':<20}{'Coverage %':<12}{'PSNR (dB)':<14}{'SSIM':<10}")
    print("-" * 56)

    for idx, (damaged_path, clean_path, class_name) in enumerate(samples):
        damaged_bgr = load_image_unicode_safe(damaged_path, color=True)
        clean_bgr = load_image_unicode_safe(clean_path, color=True)

        if damaged_bgr is None or clean_bgr is None:
            continue

        # Resize clean to match damaged size (should already match, safety check)
        clean_bgr = cv2.resize(clean_bgr, (damaged_bgr.shape[1], damaged_bgr.shape[0]))

        # Step 1: Predict damage mask using our trained U-Net (with safety cap)
        pred_mask, coverage = predict_mask(unet_model, damaged_bgr)

        # Step 2: Restore using LaMa (expects RGB PIL images, mask=255 means "inpaint this")
        damaged_rgb_pil = Image.fromarray(cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB))
        mask_pil = Image.fromarray(pred_mask)

        restored_pil = simple_lama(damaged_rgb_pil, mask_pil)
        restored_bgr = cv2.cvtColor(np.array(restored_pil), cv2.COLOR_RGB2BGR)
        restored_bgr = cv2.resize(restored_bgr, (clean_bgr.shape[1], clean_bgr.shape[0]))

        # Step 3: Evaluate restoration quality against the TRUE original clean image
        clean_gray = cv2.cvtColor(clean_bgr, cv2.COLOR_BGR2GRAY)
        restored_gray = cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2GRAY)

        score_psnr = psnr(clean_gray, restored_gray, data_range=255)
        score_ssim = ssim(clean_gray, restored_gray, data_range=255)

        psnr_scores.append(score_psnr)
        ssim_scores.append(score_ssim)
        sample_classes.append(class_name)

        print(f"{class_name:<20}{coverage*100:<12.2f}{score_psnr:<14.2f}{score_ssim:<10.4f}")

        # Save side-by-side: damaged | predicted mask | restored | true original
        # (only for the first 10, to avoid generating too many large files)
        if idx < 10:
            mask_bgr = cv2.cvtColor(pred_mask, cv2.COLOR_GRAY2BGR)
            comparison = np.hstack([damaged_bgr, mask_bgr, restored_bgr, clean_bgr])
            out_path = os.path.join(OUTPUT_ROOT, f"restoration_{idx}_{class_name}.jpg")
            save_image_unicode_safe(out_path, comparison)

    print("\n" + "=" * 44)
    print(f"Average PSNR: {np.mean(psnr_scores):.2f} dB   (median: {np.median(psnr_scores):.2f} dB)")
    print(f"Average SSIM: {np.mean(ssim_scores):.4f}   (median: {np.median(ssim_scores):.4f})")
    print(f"Min PSNR: {np.min(psnr_scores):.2f} dB   |   Min SSIM: {np.min(ssim_scores):.4f}")
    print("=" * 44)

    # Breakdown by category (Monuments vs Artifacts) - checks whether restoration
    # quality is systematically related to structural complexity, rather than
    # hiding this pattern inside one blended average.
    monument_classes = {'BhaktapurDurbar', 'Boudhanath', 'ChanguNarayan', 'HanumanDhoka',
                         'Nyatapola', 'Pashupatinath', 'PatanDurbar', 'Swayambhunath'}
    artifact_classes = {'Inscription', 'PrayerWheel', 'Statue', 'TempleBell'}

    monument_psnr = [p for p, c in zip(psnr_scores, sample_classes) if c in monument_classes]
    artifact_psnr = [p for p, c in zip(psnr_scores, sample_classes) if c in artifact_classes]
    monument_ssim = [s for s, c in zip(ssim_scores, sample_classes) if c in monument_classes]
    artifact_ssim = [s for s, c in zip(ssim_scores, sample_classes) if c in artifact_classes]

    print("\nBreakdown by category:")
    if monument_psnr:
        print(f"  Monuments ({len(monument_psnr)} samples): "
              f"PSNR {np.mean(monument_psnr):.2f} dB, SSIM {np.mean(monument_ssim):.4f}")
    if artifact_psnr:
        print(f"  Artifacts ({len(artifact_psnr)} samples): "
              f"PSNR {np.mean(artifact_psnr):.2f} dB, SSIM {np.mean(artifact_ssim):.4f}")
    print("=" * 44)
    print(f"\nComparisons (damaged | mask | restored | true original) saved to: {OUTPUT_ROOT}/")


if __name__ == '__main__':
    main()