import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications import ResNet50
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
from tensorflow.keras.utils import Sequence
import json

# ---- Config ----
DATA_ROOT = 'dataset/final_combined'
IMG_SIZE = (224, 224, 3)
BATCH_SIZE = 32
EPOCHS = 30

# ---- Build file list + labels without loading images yet ----
def build_file_list(split_name):
    split_path = os.path.join(DATA_ROOT, split_name)
    class_names = sorted(os.listdir(split_path))
    class_to_idx = {name: idx for idx, name in enumerate(class_names)}
    
    file_paths, labels = [], []
    for class_name in class_names:
        class_path = os.path.join(split_path, class_name)
        for filename in os.listdir(class_path):
            if filename.endswith('.npy'):
                file_paths.append(os.path.join(class_path, filename))
                labels.append(class_to_idx[class_name])
    
    return file_paths, labels, class_names


class NpyDataGenerator(Sequence):
    """Loads .npy files in batches instead of all at once."""
    def __init__(self, file_paths, labels, batch_size=32, shuffle=True):
        self.file_paths = file_paths
        self.labels = labels
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.indices = np.arange(len(file_paths))
        self.on_epoch_end()
    
    def __len__(self):
        return int(np.ceil(len(self.file_paths) / self.batch_size))
    
    def __getitem__(self, idx):
        batch_indices = self.indices[idx * self.batch_size:(idx + 1) * self.batch_size]
        
        X_batch = np.array([np.load(self.file_paths[i]) for i in batch_indices], dtype=np.float32)
        y_batch = np.array([self.labels[i] for i in batch_indices], dtype=np.int32)
        
        return X_batch, y_batch
    
    def on_epoch_end(self):
        if self.shuffle:
            np.random.shuffle(self.indices)


# ---- Build file lists ----
print("Indexing training files...")
train_files, train_labels, class_names = build_file_list('train')
print("Indexing validation files...")
val_files, val_labels, _ = build_file_list('val')
print("Indexing test files...")
test_files, test_labels, _ = build_file_list('test')

num_classes = len(class_names)
print(f"\nClasses ({num_classes}): {class_names}")
print(f"Train: {len(train_files)} images, Val: {len(val_files)} images, Test: {len(test_files)} images")

# ---- Create generators ----
train_gen = NpyDataGenerator(train_files, train_labels, batch_size=BATCH_SIZE, shuffle=True)
val_gen = NpyDataGenerator(val_files, val_labels, batch_size=BATCH_SIZE, shuffle=False)
test_gen = NpyDataGenerator(test_files, test_labels, batch_size=BATCH_SIZE, shuffle=False)

# ---- Build model (Transfer Learning with ResNet50) ----
base_model = ResNet50(weights='imagenet', include_top=False, input_shape=IMG_SIZE)
base_model.trainable = False

x = base_model.output
x = GlobalAveragePooling2D()(x)
x = Dense(256, activation='relu')(x)
x = Dropout(0.4)(x)
output = Dense(num_classes, activation='softmax')(x)

model = Model(inputs=base_model.input, outputs=output)

model.compile(
    optimizer=Adam(learning_rate=0.0001),
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

model.summary()

# ---- Callbacks ----
checkpoint = ModelCheckpoint('best_model.h5', monitor='val_accuracy', save_best_only=True, verbose=1)
early_stop = EarlyStopping(monitor='val_accuracy', patience=5, restore_best_weights=True)

# ---- Train ----
history = model.fit(
    train_gen,
    validation_data=val_gen,
    epochs=EPOCHS,
    callbacks=[checkpoint, early_stop]
)

# ---- Evaluate on test set ----
test_loss, test_acc = model.evaluate(test_gen)
print(f"\nTest Accuracy: {test_acc:.4f}")
print(f"Test Loss: {test_loss:.4f}")

# ---- Save final model and class mapping ----
model.save('heritage_resnet50_final.h5')

with open('class_names.json', 'w') as f:
    json.dump(class_names, f)

print("\nModel and class names saved.")