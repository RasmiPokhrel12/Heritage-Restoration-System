import os
import random
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras import backend as K
from PIL import Image
import torch
from simple_lama_inpainting import SimpleLama
from py_real_esrgan.model import RealESRGAN
from skimage.metrics import peak_signal_noise_ratio as psnr
from skimage.metrics import structural_similarity as ssim

# ---- Config ----
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
CLEAN_ROOTS = ['dataset/split/Artifacts/train', 'dataset/split/Monuments/train']
OUTPUT_ROOT = 'dataset/full_pipeline_results'
UNET_MODEL_PATH = 'models/best_unet_damage_model_v3.h5'
IMG_SIZE = 224
NUM_SAMPLES = 10
MASK_THRESHOLD = 0.5
ESRGAN_SCALE = 4


# ---- U-Net custom objects ----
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
    h, w = damaged_bgr.shape[:2]
    rgb = cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE))
    input_batch = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

    pred = unet_model.predict(input_batch, verbose=0)[0, :, :, 0]
    pred_binary = (pred > MASK_THRESHOLD).astype(np.uint8) * 255
    pred_full = cv2.resize(pred_binary, (w, h), interpolation=cv2.INTER_NEAREST)

    coverage = np.count_nonzero(pred_full) / (h * w)
    if coverage > max_coverage_ratio:
        contours, _ = cv2.findContours(pred_full, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        max_component_area = 0.05 * h * w
        safe_mask = np.zeros_like(pred_full)
        for cnt in contours:
            if cv2.contourArea(cnt) <= max_component_area:
                cv2.drawContours(safe_mask, [cnt], -1, 255, thickness=cv2.FILLED)
        pred_full = safe_mask

    erosion_kernel = np.ones((3, 3), np.uint8)
    pred_full = cv2.erode(pred_full, erosion_kernel, iterations=1)
    return pred_full


def main():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    print("Loading U-Net damage detection model...")
    unet_model = load_model(
        UNET_MODEL_PATH,
        custom_objects={'bce_dice_loss': bce_dice_loss, 'iou_metric': iou_metric, 'dice_coef': dice_coef}
    )

    print("Loading pre-trained LaMa inpainting model...")
    simple_lama = SimpleLama()

    print("Loading pre-trained Real-ESRGAN model (may download weights on first run)...")
    esrgan_model = RealESRGAN(device, scale=ESRGAN_SCALE)
    esrgan_model.load_weights(f'weights/RealESRGAN_x{ESRGAN_SCALE}.pth', download=True)
    print("All models loaded.\n")

    print("Collecting samples with traceable clean originals...")
    all_pairs = gather_samples()
    samples = random.sample(all_pairs, min(NUM_SAMPLES, len(all_pairs)))
    print(f"Evaluating on {len(samples)} samples.\n")

    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    lama_psnr, lama_ssim = [], []
    final_psnr, final_ssim = [], []

    print(f"{'Class':<20}{'LaMa PSNR':<12}{'LaMa SSIM':<12}{'+ESRGAN PSNR':<14}{'+ESRGAN SSIM':<12}")
    print("-" * 70)

    for idx, (damaged_path, clean_path, class_name) in enumerate(samples):
        damaged_bgr = load_image_unicode_safe(damaged_path, color=True)
        clean_bgr = load_image_unicode_safe(clean_path, color=True)
        if damaged_bgr is None or clean_bgr is None:
            continue
        clean_bgr = cv2.resize(clean_bgr, (damaged_bgr.shape[1], damaged_bgr.shape[0]))
        h, w = clean_bgr.shape[:2]

        # Step 1: U-Net damage mask
        pred_mask = predict_mask(unet_model, damaged_bgr)

        # Step 2: LaMa restoration
        damaged_rgb_pil = Image.fromarray(cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB))
        mask_pil = Image.fromarray(pred_mask)
        restored_pil = simple_lama(damaged_rgb_pil, mask_pil)
        restored_bgr = cv2.cvtColor(np.array(restored_pil), cv2.COLOR_RGB2BGR)
        restored_bgr = cv2.resize(restored_bgr, (w, h))

        # Evaluate LaMa-only (before ESRGAN)
        clean_gray = cv2.cvtColor(clean_bgr, cv2.COLOR_BGR2GRAY)
        restored_gray = cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2GRAY)
        p1 = psnr(clean_gray, restored_gray, data_range=255)
        s1 = ssim(clean_gray, restored_gray, data_range=255)
        lama_psnr.append(p1)
        lama_ssim.append(s1)

        # Step 3: ESRGAN enhancement - APPLIED ONLY TO THE RESTORED PATCH,
        # not the whole image. Whole-image ESRGAN was tested and found to
        # reduce fidelity (PSNR -6 dB, SSIM -0.086 on average) since it
        # regenerates perfectly good, undamaged pixels unnecessarily.
        # Restricting it to the mask region lets it sharpen just the
        # newly-reconstructed content, while everywhere else stays
        # pixel-identical to LaMa's output.
        dilated_mask = cv2.dilate(pred_mask, np.ones((15, 15), np.uint8), iterations=1)

        restored_rgb_pil = Image.fromarray(cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2RGB))
        enhanced_pil = esrgan_model.predict(restored_rgb_pil)
        enhanced_full = cv2.cvtColor(np.array(enhanced_pil), cv2.COLOR_RGB2BGR)
        enhanced_full = cv2.resize(enhanced_full, (w, h), interpolation=cv2.INTER_AREA)

        mask_3ch = cv2.cvtColor(dilated_mask, cv2.COLOR_GRAY2BGR).astype(np.float32) / 255.0
        enhanced_bgr = (enhanced_full.astype(np.float32) * mask_3ch +
                         restored_bgr.astype(np.float32) * (1 - mask_3ch)).astype(np.uint8)

        enhanced_gray = cv2.cvtColor(enhanced_bgr, cv2.COLOR_BGR2GRAY)
        p2 = psnr(clean_gray, enhanced_gray, data_range=255)
        s2 = ssim(clean_gray, enhanced_gray, data_range=255)
        final_psnr.append(p2)
        final_ssim.append(s2)

        print(f"{class_name:<20}{p1:<12.2f}{s1:<12.4f}{p2:<14.2f}{s2:<12.4f}")

        if idx < 10:
            comparison = np.hstack([damaged_bgr, restored_bgr, enhanced_bgr, clean_bgr])
            out_path = os.path.join(OUTPUT_ROOT, f"pipeline_{idx}_{class_name}.jpg")
            save_image_unicode_safe(out_path, comparison)

    print("\n" + "=" * 70)
    print("BEFORE ESRGAN (LaMa restoration only):")
    print(f"  PSNR: {np.mean(lama_psnr):.2f} dB (median {np.median(lama_psnr):.2f})")
    print(f"  SSIM: {np.mean(lama_ssim):.4f} (median {np.median(lama_ssim):.4f})")
    print("\nAFTER ESRGAN (full pipeline):")
    print(f"  PSNR: {np.mean(final_psnr):.2f} dB (median {np.median(final_psnr):.2f})")
    print(f"  SSIM: {np.mean(final_ssim):.4f} (median {np.median(final_ssim):.4f})")
    print("\nIMPROVEMENT:")
    print(f"  PSNR change: {np.mean(final_psnr) - np.mean(lama_psnr):+.2f} dB")
    print(f"  SSIM change: {np.mean(final_ssim) - np.mean(lama_ssim):+.4f}")
    print("=" * 70)
    print(f"\nComparisons (damaged | LaMa restored | +ESRGAN enhanced | true original) saved to: {OUTPUT_ROOT}/")


if __name__ == '__main__':
    main()
