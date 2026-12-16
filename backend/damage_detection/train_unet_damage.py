import os
import random
from pathlib import Path
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras import layers, Model
from tensorflow.keras.utils import Sequence
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
from tensorflow.keras import backend as K

# ---------------- Config ----------------
SYNTHETIC_ROOT = 'dataset/synthetic_damage'
IMG_SIZE = 224          # matches original resolution - preserves thin crack/scratch detail
BATCH_SIZE = 4          # reduced from 8 since 224x224 uses ~3x more memory per image than 128x128
EPOCHS = 30
VAL_SPLIT = 0.15
SEED = 42
WEIGHTS_DIR = Path(__file__).resolve().parents[1] / 'weights'
BEST_MODEL_PATH = WEIGHTS_DIR / 'best_unet_damage_model_v4.h5'
FINAL_MODEL_PATH = WEIGHTS_DIR / 'unet_damage_final_v4.h5'


# ---------------- CLAHE preprocessing ----------------
# Applied to the L (lightness) channel only, in LAB color space, so we boost
# local contrast in dark/shadowed regions without distorting actual colors.
# This is meant to help the model detect damage that closely blends into
# naturally dark surroundings (e.g. shadowed wooden roof beams).
_clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

def apply_clahe(img_rgb):
    lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    l_eq = _clahe.apply(l)
    lab_eq = cv2.merge([l_eq, a, b])
    return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2RGB)

# ---------------- Data collection ----------------
import re

def gather_all_pairs():
    """Collects (damaged_image_path, mask_path, group_key) across all classes/categories.
    group_key identifies the ORIGINAL base photo, so that an image and its
    _aug1/_aug2 augmented variants are always grouped together.
    """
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

                # Strip _aug1 / _aug2 / etc. suffix to get the TRUE base photo id,
                # so original + augmented copies are always grouped together.
                base_id = re.sub(r'_aug\d+$', '', name_only)
                group_key = f"{category}/{class_name}/{base_id}"

                if os.path.exists(mask_path):
                    pairs.append((damaged_path, mask_path, group_key))
    return pairs


def group_split(all_pairs, val_split=0.15, seed=42):
    """Splits pairs by GROUP (base photo), not by individual file, so that
    an original image and its augmented variants never end up split across
    both train and validation sets (which would leak near-duplicate info)."""
    groups = {}
    for damaged_path, mask_path, group_key in all_pairs:
        groups.setdefault(group_key, []).append((damaged_path, mask_path))

    group_keys = list(groups.keys())
    random.Random(seed).shuffle(group_keys)

    val_group_count = int(len(group_keys) * val_split)
    val_keys = set(group_keys[:val_group_count])
    train_keys = set(group_keys[val_group_count:])

    train_pairs = [pair for k in train_keys for pair in groups[k]]
    val_pairs = [pair for k in val_keys for pair in groups[k]]

    return train_pairs, val_pairs, len(train_keys), len(val_keys)


def load_image_unicode_safe(path, color=True):
    arr = np.fromfile(path, dtype=np.uint8)
    flag = cv2.IMREAD_COLOR if color else cv2.IMREAD_GRAYSCALE
    img = cv2.imdecode(arr, flag)
    return img


# ---------------- Data generator ----------------
class SegmentationDataGenerator(Sequence):
    def __init__(self, pairs, batch_size=8, img_size=128, shuffle=True):
        self.pairs = pairs
        self.batch_size = batch_size
        self.img_size = img_size
        self.shuffle = shuffle
        self.indices = np.arange(len(pairs))
        self.on_epoch_end()

    def __len__(self):
        return int(np.ceil(len(self.pairs) / self.batch_size))

    def __getitem__(self, idx):
        batch_indices = self.indices[idx * self.batch_size:(idx + 1) * self.batch_size]
        X_batch = np.zeros((len(batch_indices), self.img_size, self.img_size, 3), dtype=np.float32)
        y_batch = np.zeros((len(batch_indices), self.img_size, self.img_size, 1), dtype=np.float32)

        for i, data_idx in enumerate(batch_indices):
            img_path, mask_path = self.pairs[data_idx]

            img = load_image_unicode_safe(img_path, color=True)
            mask = load_image_unicode_safe(mask_path, color=False)

            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = apply_clahe(img)
            img = cv2.resize(img, (self.img_size, self.img_size))
            mask = cv2.resize(mask, (self.img_size, self.img_size), interpolation=cv2.INTER_NEAREST)

            X_batch[i] = img.astype(np.float32) / 255.0
            y_batch[i, :, :, 0] = (mask > 127).astype(np.float32)

        return X_batch, y_batch

    def on_epoch_end(self):
        if self.shuffle:
            np.random.shuffle(self.indices)


# ---------------- U-Net architecture ----------------
def conv_block(x, filters):
    x = layers.Conv2D(filters, 3, padding='same', activation='relu')(x)
    x = layers.Conv2D(filters, 3, padding='same', activation='relu')(x)
    return x


def build_unet(input_size=128):
    inputs = layers.Input((input_size, input_size, 3))

    # Encoder
    c1 = conv_block(inputs, 16)
    p1 = layers.MaxPooling2D()(c1)

    c2 = conv_block(p1, 32)
    p2 = layers.MaxPooling2D()(c2)

    c3 = conv_block(p2, 64)
    p3 = layers.MaxPooling2D()(c3)

    c4 = conv_block(p3, 128)
    p4 = layers.MaxPooling2D()(c4)

    # Bottleneck
    bn = conv_block(p4, 256)

    # Decoder (with skip connections)
    u4 = layers.Conv2DTranspose(128, 2, strides=2, padding='same')(bn)
    u4 = layers.Concatenate()([u4, c4])
    d4 = conv_block(u4, 128)

    u3 = layers.Conv2DTranspose(64, 2, strides=2, padding='same')(d4)
    u3 = layers.Concatenate()([u3, c3])
    d3 = conv_block(u3, 64)

    u2 = layers.Conv2DTranspose(32, 2, strides=2, padding='same')(d3)
    u2 = layers.Concatenate()([u2, c2])
    d2 = conv_block(u2, 32)

    u1 = layers.Conv2DTranspose(16, 2, strides=2, padding='same')(d2)
    u1 = layers.Concatenate()([u1, c1])
    d1 = conv_block(u1, 16)

    outputs = layers.Conv2D(1, 1, activation='sigmoid')(d1)

    model = Model(inputs, outputs, name='unet_damage_segmentation')
    return model


# ---------------- Loss & metrics ----------------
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


# ---------------- Main ----------------
def main():
    random.seed(SEED)
    print("Collecting synthetic damage pairs...")
    all_pairs = gather_all_pairs()
    print(f"Found {len(all_pairs)} (damaged image, mask) pairs.\n")

    train_pairs, val_pairs, n_train_groups, n_val_groups = group_split(all_pairs, VAL_SPLIT, SEED)
    print(f"Base photo groups -> train: {n_train_groups}, val: {n_val_groups}")
    print(f"Train pairs: {len(train_pairs)}  |  Val pairs: {len(val_pairs)}")
    print("(Grouped split: original photos and their augmented variants always stay")
    print(" together on the same side, preventing near-duplicate leakage.)\n")

    train_gen = SegmentationDataGenerator(train_pairs, batch_size=BATCH_SIZE, img_size=IMG_SIZE, shuffle=True)
    val_gen = SegmentationDataGenerator(val_pairs, batch_size=BATCH_SIZE, img_size=IMG_SIZE, shuffle=False)

    print("Building U-Net model...")
    model = build_unet(IMG_SIZE)
    model.compile(optimizer=Adam(learning_rate=1e-3), loss=bce_dice_loss, metrics=[iou_metric, dice_coef])
    model.summary()

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    checkpoint = ModelCheckpoint(str(BEST_MODEL_PATH), monitor='val_iou_metric',
                                  mode='max', save_best_only=True, verbose=1)
    early_stop = EarlyStopping(monitor='val_iou_metric', mode='max', patience=6, restore_best_weights=True)

    print("\nTraining U-Net...\n")
    model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=EPOCHS,
        callbacks=[checkpoint, early_stop]
    )

    print("\nEvaluating on validation set...")
    results = model.evaluate(val_gen)
    print(f"\nFinal Validation Loss: {results[0]:.4f}")
    print(f"Final Validation IoU:  {results[1]:.4f}")
    print(f"Final Validation Dice: {results[2]:.4f}")

    model.save(FINAL_MODEL_PATH)
    print(f"\nModels saved to {BEST_MODEL_PATH} and {FINAL_MODEL_PATH}")
    print("(v4 = 224x224 resolution + CLAHE preprocessing, testing improvement on low-contrast damage cases)")


if __name__ == '__main__':
    main()