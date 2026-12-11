import cv2
import numpy as np
import os
import random

# ---- Config ----
# NOTE: Sourcing ONLY from the train split, since synthetic damage generation
# is a training-phase-only technique (per project methodology) and must not
# touch val/test images, to avoid data leakage into future LaMa evaluation.
SOURCE_ROOTS = ['dataset/split/Artifacts/train', 'dataset/split/Monuments/train']
OUTPUT_ROOT = 'dataset/synthetic_damage'
DAMAGE_TYPES_PER_IMAGE = (1, 3)  # randomly apply 1 to 3 damage types per image


def add_crack(img, mask):
    """Draws a random jagged crack line across the image."""
    h, w = img.shape[:2]
    x, y = random.randint(0, w - 1), random.randint(0, h - 1)
    thickness = random.randint(1, 3)
    color = (random.randint(10, 40),) * 3  # dark crack color

    points = [(x, y)]
    num_segments = random.randint(4, 8)
    for _ in range(num_segments):
        x += random.randint(-30, 30)
        y += random.randint(-30, 30)
        x = np.clip(x, 0, w - 1)
        y = np.clip(y, 0, h - 1)
        points.append((x, y))

    for i in range(len(points) - 1):
        cv2.line(img, points[i], points[i + 1], color, thickness)
        cv2.line(mask, points[i], points[i + 1], 255, thickness + 2)  # slightly thicker mask for coverage

    return img, mask


def add_scratch(img, mask):
    """Draws a thin, lighter scratch line."""
    h, w = img.shape[:2]
    x1, y1 = random.randint(0, w - 1), random.randint(0, h - 1)
    length = random.randint(30, 100)
    angle = random.uniform(0, 2 * np.pi)
    x2 = int(np.clip(x1 + length * np.cos(angle), 0, w - 1))
    y2 = int(np.clip(y1 + length * np.sin(angle), 0, h - 1))
    color = (random.randint(180, 230),) * 3  # light scratch color
    thickness = 1

    cv2.line(img, (x1, y1), (x2, y2), color, thickness)
    cv2.line(mask, (x1, y1), (x2, y2), 255, thickness + 2)

    return img, mask


def add_missing_region(img, mask):
    """Simulates a missing/broken chunk using an irregular filled polygon."""
    h, w = img.shape[:2]
    cx, cy = random.randint(w // 4, 3 * w // 4), random.randint(h // 4, 3 * h // 4)
    radius = random.randint(15, 40)

    num_points = random.randint(6, 10)
    angles = sorted(random.uniform(0, 2 * np.pi) for _ in range(num_points))
    points = []
    for a in angles:
        r = radius * random.uniform(0.6, 1.0)
        px = int(np.clip(cx + r * np.cos(a), 0, w - 1))
        py = int(np.clip(cy + r * np.sin(a), 0, h - 1))
        points.append([px, py])

    pts = np.array([points], dtype=np.int32)
    fill_color = (random.randint(20, 60),) * 3  # dark "missing" fill

    cv2.fillPoly(img, pts, fill_color)
    cv2.fillPoly(mask, pts, 255)

    return img, mask


def add_erosion_patch(img, mask):
    """Simulates surface erosion using localized noise + blur."""
    h, w = img.shape[:2]
    pw, ph = random.randint(25, 60), random.randint(25, 60)
    x = random.randint(0, max(1, w - pw))
    y = random.randint(0, max(1, h - ph))

    patch = img[y:y + ph, x:x + pw].copy()
    noise = np.random.normal(0, 20, patch.shape).astype(np.int16)
    noisy_patch = np.clip(patch.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    noisy_patch = cv2.GaussianBlur(noisy_patch, (5, 5), 0)

    img[y:y + ph, x:x + pw] = noisy_patch
    mask[y:y + ph, x:x + pw] = 255

    return img, mask


DAMAGE_FUNCTIONS = [add_crack, add_scratch, add_missing_region, add_erosion_patch]


def generate_synthetic_damage(img_path, out_img_path, out_mask_path):
    img_array = np.fromfile(img_path, dtype=np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if img is None:
        return False

    h, w = img.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)

    num_damages = random.randint(*DAMAGE_TYPES_PER_IMAGE)
    chosen_funcs = random.choices(DAMAGE_FUNCTIONS, k=num_damages)

    for func in chosen_funcs:
        img, mask = func(img, mask)

    # Save damaged image and mask (Unicode-safe)
    ext = os.path.splitext(out_img_path)[1]
    success1, encoded_img = cv2.imencode(ext, img)
    success2, encoded_mask = cv2.imencode('.png', mask)

    if success1:
        encoded_img.tofile(out_img_path)
    if success2:
        encoded_mask.tofile(out_mask_path)

    return success1 and success2


def process_category(source_root):
    # source_root is like 'dataset/split/Artifacts/train' -> we want 'Artifacts'
    category_name = os.path.basename(os.path.dirname(source_root))
    total_created = 0
    total_skipped = 0

    for class_name in os.listdir(source_root):
        class_path = os.path.join(source_root, class_name)
        if not os.path.isdir(class_path):
            continue

        damaged_out_dir = os.path.join(OUTPUT_ROOT, category_name, class_name, 'damaged')
        mask_out_dir = os.path.join(OUTPUT_ROOT, category_name, class_name, 'mask')
        os.makedirs(damaged_out_dir, exist_ok=True)
        os.makedirs(mask_out_dir, exist_ok=True)

        files = [f for f in os.listdir(class_path) if os.path.isfile(os.path.join(class_path, f))]

        for filename in files:
            src_path = os.path.join(class_path, filename)
            name_only, ext = os.path.splitext(filename)

            out_img_path = os.path.join(damaged_out_dir, f"{name_only}_damaged{ext}")
            out_mask_path = os.path.join(mask_out_dir, f"{name_only}_mask.png")

            success = generate_synthetic_damage(src_path, out_img_path, out_mask_path)
            if success:
                total_created += 1
            else:
                total_skipped += 1

        print(f"  {class_name}: done")

    print(f"{category_name}: {total_created} damaged images created, {total_skipped} skipped\n")


print("Generating synthetic damage...\n")
for root in SOURCE_ROOTS:
    process_category(root)

print("Synthetic damage generation complete.")
print(f"Output saved under: {OUTPUT_ROOT}/<Category>/<Class>/damaged/ and /mask/")