import numpy as np
import os
from tensorflow.keras.models import load_model
from tensorflow.keras.utils import Sequence
import json

DATA_ROOT = 'dataset/final_combined'
BATCH_SIZE = 32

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
    def __init__(self, file_paths, labels, batch_size=32, shuffle=False):
        self.file_paths = file_paths
        self.labels = labels
        self.batch_size = batch_size
        self.shuffle = shuffle
        self.indices = np.arange(len(file_paths))

    def __len__(self):
        return int(np.ceil(len(self.file_paths) / self.batch_size))

    def __getitem__(self, idx):
        batch_indices = self.indices[idx * self.batch_size:(idx + 1) * self.batch_size]
        X_batch = np.array([np.load(self.file_paths[i]) for i in batch_indices], dtype=np.float32)
        y_batch = np.array([self.labels[i] for i in batch_indices], dtype=np.int32)
        return X_batch, y_batch


print("Loading trained model (best_model.h5)...")
model = load_model('best_model.h5')

print("Loading test set...")
test_files, test_labels, class_names = build_file_list('test')
test_gen = NpyDataGenerator(test_files, test_labels, batch_size=BATCH_SIZE, shuffle=False)

print(f"Evaluating on {len(test_files)} test images across {len(class_names)} classes...\n")

test_loss, test_acc = model.evaluate(test_gen)

print("\n" + "=" * 45)
print(f"TEST ACCURACY : {test_acc:.4f}  ({test_acc*100:.2f}%)")
print(f"TEST LOSS     : {test_loss:.4f}")
print("=" * 45)