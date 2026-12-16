"""Train the heritage ResNet50 classifier and export it for the web app."""
import json
from pathlib import Path

import numpy as np
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
from tensorflow.keras.layers import Dense, Dropout, GlobalAveragePooling2D
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.utils import Sequence

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_ROOT = BASE_DIR / "dataset" / "final_combined"
LABELS_FILE = BASE_DIR / "app" / "ai" / "labels.json"
WEIGHTS_DIR = BASE_DIR / "weights"
MODEL_PATH = WEIGHTS_DIR / "heritage_resnet50.keras"
CLASS_NAMES_PATH = WEIGHTS_DIR / "class_names.json"
IMAGE_SHAPE = (224, 224, 3)
BATCH_SIZE = 32
EPOCHS = 30


def load_labels():
    return json.loads(LABELS_FILE.read_text(encoding="utf-8"))


def build_file_list(split_name, class_names):
    split_path = DATA_ROOT / split_name
    if not split_path.is_dir():
        raise FileNotFoundError(f"Missing dataset split: {split_path}")

    actual_classes = sorted(path.name for path in split_path.iterdir() if path.is_dir())
    if actual_classes != sorted(class_names):
        raise ValueError(
            f"Class folders in {split_path} do not match {LABELS_FILE}. "
            f"Expected {sorted(class_names)}, found {actual_classes}. "
            "Update app/ai/labels.json or correct the dataset folders before training."
        )

    class_to_idx = {name: idx for idx, name in enumerate(class_names)}
    file_paths, labels = [], []
    for class_name in class_names:
        class_path = split_path / class_name
        files = sorted(path for path in class_path.glob("*.npy") if path.is_file())
        if not files:
            raise ValueError(f"No normalized .npy training samples found in {class_path}")
        file_paths.extend(files)
        labels.extend([class_to_idx[class_name]] * len(files))
    return file_paths, labels


class NpyDataGenerator(Sequence):
    """Load normalized samples in batches so the full dataset stays off memory."""

    def __init__(self, file_paths, labels, batch_size=BATCH_SIZE, shuffle=False):
        super().__init__()
        self.file_paths = file_paths
        self.labels = labels
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.indices = np.arange(len(file_paths))
        self.on_epoch_end()

    def __len__(self):
        return int(np.ceil(len(self.file_paths) / self.batch_size))

    def __getitem__(self, index):
        batch_indices = self.indices[index * self.batch_size:(index + 1) * self.batch_size]
        images = np.stack(
            [np.load(self.file_paths[i], allow_pickle=False) for i in batch_indices]
        ).astype(np.float32, copy=False)
        if images.shape[1:] != IMAGE_SHAPE:
            raise ValueError(
                f"Expected normalized images with shape {IMAGE_SHAPE}; got {images.shape[1:]}."
            )
        labels = np.asarray([self.labels[i] for i in batch_indices], dtype=np.int32)
        return images, labels

    def on_epoch_end(self):
        if self.shuffle:
            np.random.shuffle(self.indices)


def main():
    class_names = load_labels()
    if not class_names or len(class_names) != len(set(class_names)):
        raise ValueError(f"{LABELS_FILE} must contain a non-empty list of unique class labels.")

    print("Indexing training, validation, and test samples...")
    train_files, train_labels = build_file_list("train", class_names)
    val_files, val_labels = build_file_list("val", class_names)
    test_files, test_labels = build_file_list("test", class_names)
    print(
        f"Classes ({len(class_names)}): {class_names}\n"
        f"Train: {len(train_files)}, Val: {len(val_files)}, Test: {len(test_files)}"
    )

    train_gen = NpyDataGenerator(train_files, train_labels, shuffle=True)
    val_gen = NpyDataGenerator(val_files, val_labels)
    test_gen = NpyDataGenerator(test_files, test_labels)

    base_model = ResNet50(weights="imagenet", include_top=False, input_shape=IMAGE_SHAPE)
    base_model.trainable = False
    x = GlobalAveragePooling2D()(base_model.output)
    x = Dense(256, activation="relu")(x)
    x = Dropout(0.4)(x)
    output = Dense(len(class_names), activation="softmax")(x)
    model = Model(inputs=base_model.input, outputs=output)
    model.compile(
        optimizer=Adam(learning_rate=0.0001),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    checkpoint = ModelCheckpoint(
        MODEL_PATH, monitor="val_accuracy", save_best_only=True, verbose=1
    )
    early_stop = EarlyStopping(
        monitor="val_accuracy", patience=5, restore_best_weights=True
    )
    model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=EPOCHS,
        callbacks=[checkpoint, early_stop],
    )

    test_loss, test_accuracy = model.evaluate(test_gen)
    model.save(MODEL_PATH)
    CLASS_NAMES_PATH.write_text(json.dumps(class_names, indent=2) + "\n", encoding="utf-8")
    print(f"\nTest accuracy: {test_accuracy:.4f}; test loss: {test_loss:.4f}")
    print(f"Saved app-ready model: {MODEL_PATH}")
    print(f"Saved output label order: {CLASS_NAMES_PATH}")


if __name__ == "__main__":
    main()
