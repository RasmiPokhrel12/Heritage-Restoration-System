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

# ---- Config ----
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
OUTPUT_ROOT = 'dataset/final_enhanced_outputs'
UNET_MODEL_PATH = 'best_unet_damage_model_v3.h5'
IMG_SIZE = 224
NUM_SAMPLES = 10
MASK_THRESHOLD = 0.5
ESRGAN_SCALE = 4
BLEND_ALPHA = 0.7  # temporarily raised to clearly evaluate the new RealESRGAN_x4plus checkpoint on its own merits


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


def gather_damaged_images():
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
                pairs.append((os.path.join(damaged_dir, fname), class_name))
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
        discarded_any = False
        for cnt in contours:
            if cv2.contourArea(cnt) <= max_component_area:
                cv2.drawContours(safe_mask, [cnt], -1, 255, thickness=cv2.FILLED)
            else:
                discarded_any = True
        if discarded_any:
            print(f"  [SAFETY FILTER TRIGGERED] Raw coverage was {coverage*100:.1f}%, "
                  f"discarded at least one large component (>5% of image) - "
                  f"this may be a false positive OR a legitimate large damage region.")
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

    print("Loading pre-trained Real-ESRGAN model (official RealESRGAN_x4plus checkpoint)...")
    esrgan_model = RealESRGAN(device, scale=ESRGAN_SCALE)
    weights_path = 'weights/RealESRGAN_x4plus.pth'
    if not os.path.exists(weights_path):
        os.makedirs('weights', exist_ok=True)
        print("Downloading official RealESRGAN_x4plus weights (67MB, one-time)...")
        import urllib.request
        url = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'
        urllib.request.urlretrieve(url, weights_path)
        print("Download complete.")
    esrgan_model.load_weights(weights_path, download=False)
    print("All models loaded.\n")

    all_images = gather_damaged_images()
    samples = random.sample(all_images, min(NUM_SAMPLES, len(all_images)))
    os.makedirs(OUTPUT_ROOT, exist_ok=True)

    print(f"Processing {len(samples)} images: Damage Detection -> Restoration -> Enhancement\n")
    print(f"{'Class':<20}{'Filename':<30}{'Coverage %':<12}{'Original Size':<16}{'Final Size':<16}")
    print("-" * 94)

    for idx, (damaged_path, class_name) in enumerate(samples):
        fname = os.path.basename(damaged_path)
        damaged_bgr = load_image_unicode_safe(damaged_path, color=True)
        if damaged_bgr is None:
            continue
        orig_h, orig_w = damaged_bgr.shape[:2]

        # Step 1: Damage Detection
        pred_mask = predict_mask(unet_model, damaged_bgr)
        coverage = np.count_nonzero(pred_mask) / (orig_h * orig_w) * 100

        if coverage < 0.1:
            print(f"  [WARNING] Near-zero damage detected ({coverage:.2f}%) for {fname} - "
                  f"restoration will likely be a no-op if this is a false negative.")

        # Step 2: Restoration (LaMa)
        damaged_rgb_pil = Image.fromarray(cv2.cvtColor(damaged_bgr, cv2.COLOR_BGR2RGB))
        mask_pil = Image.fromarray(pred_mask)
        restored_pil = simple_lama(damaged_rgb_pil, mask_pil)
        restored_bgr = cv2.cvtColor(np.array(restored_pil), cv2.COLOR_RGB2BGR)
        restored_bgr = cv2.resize(restored_bgr, (orig_w, orig_h))

        # Step 3: Enhancement (ESRGAN) - blended with a traditional upscale
        # to reduce the "painterly"/over-smoothed look that pure ESRGAN can
        # produce on already-reasonably-clean images. BLEND_ALPHA controls
        # the mix: 1.0 = pure ESRGAN (sharper but can look painterly),
        # 0.0 = pure traditional upscale (safer but less detail added).
        restored_rgb_pil = Image.fromarray(cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2RGB))
        enhanced_pil = esrgan_model.predict(restored_rgb_pil)
        enhanced_bgr = cv2.cvtColor(np.array(enhanced_pil), cv2.COLOR_RGB2BGR)
        final_h, final_w = enhanced_bgr.shape[:2]

        traditional_upscaled = cv2.resize(restored_bgr, (final_w, final_h), interpolation=cv2.INTER_LANCZOS4)

        blended_bgr = cv2.addWeighted(enhanced_bgr, BLEND_ALPHA, traditional_upscaled, 1 - BLEND_ALPHA, 0)
        enhanced_bgr = blended_bgr

        print(f"{class_name:<20}{fname:<30}{coverage:<12.2f}{f'{orig_w}x{orig_h}':<16}{f'{final_w}x{final_h}':<16}")

        # Save the genuine final deliverables
        save_image_unicode_safe(
            os.path.join(OUTPUT_ROOT, f"{idx}_{class_name}_0_predicted_mask.jpg"), pred_mask)
        save_image_unicode_safe(
            os.path.join(OUTPUT_ROOT, f"{idx}_{class_name}_1_damaged.jpg"), damaged_bgr)
        save_image_unicode_safe(
            os.path.join(OUTPUT_ROOT, f"{idx}_{class_name}_2_restored.jpg"), restored_bgr)
        save_image_unicode_safe(
            os.path.join(OUTPUT_ROOT, f"{idx}_{class_name}_3_final_enhanced.jpg"), enhanced_bgr)

    print(f"\nFinal outputs (damaged, restored, and enhanced versions) saved to: {OUTPUT_ROOT}/")
    print("Each image has 3 files: _1_damaged, _2_restored, _3_final_enhanced")
    print("Open _2_restored vs _3_final_enhanced side by side to see the genuine sharpness/resolution improvement.")


if __name__ == '__main__':
    main()