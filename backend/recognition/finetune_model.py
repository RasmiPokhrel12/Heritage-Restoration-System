"""
Fine-tunes the trained ResNet50 to improve accuracy.

Continues from models/best_model.h5, unlocks the last ResNet block(s) with a very small learning rate
(BatchNorm layers stay frozen), and keeps the result ONLY if validation accuracy improves.
Output: models/best_model_finetuned.h5  (copy over best_model.h5 yourself if you are happy with it)

  python run.py finetune
"""
import os
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.layers import BatchNormalization
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
from tensorflow.keras.utils import Sequence

DATA_ROOT = 'dataset/final_combined'
SRC_MODEL = 'models/best_model.h5'
OUT_MODEL = 'models/best_model_finetuned.h5'
BATCH_SIZE = 16
EPOCHS = 15
LEARNING_RATE = 1e-5
UNFREEZE_FROM_LAYER_NAME = 'conv5_block1_1_conv'   # unlock the last ResNet50 stage (conv5)


def build_file_list(split, class_names):
    paths, labels = [], []
    for idx, name in enumerate(class_names):
        d = os.path.join(DATA_ROOT, split, name)
        for f in os.listdir(d):
            if f.endswith('.npy'):
                paths.append(os.path.join(d, f))
                labels.append(idx)
    return paths, labels


class NpyGen(Sequence):
    def __init__(self, paths, labels, batch_size, shuffle):
        super().__init__()
        self.paths, self.labels, self.bs, self.shuffle = paths, labels, batch_size, shuffle
        self.idx = np.arange(len(paths))
        self.on_epoch_end()

    def __len__(self):
        return int(np.ceil(len(self.paths) / self.bs))

    def __getitem__(self, i):
        b = self.idx[i * self.bs:(i + 1) * self.bs]
        return (np.array([np.load(self.paths[j]) for j in b], dtype=np.float32),
                np.array([self.labels[j] for j in b], dtype=np.int32))

    def on_epoch_end(self):
        if self.shuffle:
            np.random.shuffle(self.idx)


def main():
    with open('models/class_names.json') as f:
        class_names = json.load(f)

    train_gen = NpyGen(*build_file_list('train', class_names), BATCH_SIZE, True)
    val_gen = NpyGen(*build_file_list('val', class_names), BATCH_SIZE, False)
    test_gen = NpyGen(*build_file_list('test', class_names), BATCH_SIZE, False)

    model = load_model(SRC_MODEL)
    model.compile(optimizer=Adam(LEARNING_RATE), loss='sparse_categorical_crossentropy', metrics=['accuracy'])
    base_val = model.evaluate(val_gen, verbose=0)[1]
    print(f"Current model: val accuracy {base_val * 100:.2f}%")

    unfreeze = False
    for layer in model.layers:
        if layer.name == UNFREEZE_FROM_LAYER_NAME:
            unfreeze = True
        layer.trainable = unfreeze and not isinstance(layer, BatchNormalization)
    print(f"Trainable layers: {sum(l.trainable for l in model.layers)}")

    model.compile(optimizer=Adam(LEARNING_RATE), loss='sparse_categorical_crossentropy', metrics=['accuracy'])
    model.fit(train_gen, validation_data=val_gen, epochs=EPOCHS, callbacks=[
        ModelCheckpoint(OUT_MODEL, monitor='val_accuracy', save_best_only=True, verbose=1,
                        initial_value_threshold=base_val),
        EarlyStopping(monitor='val_accuracy', patience=4, restore_best_weights=True),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=2, verbose=1),
    ])

    if os.path.exists(OUT_MODEL):
        best = load_model(OUT_MODEL)
        best.compile(loss='sparse_categorical_crossentropy', metrics=['accuracy'])
        print(f"\nFine-tuned TEST accuracy: {best.evaluate(test_gen, verbose=0)[1] * 100:.2f}%")
        print(f"Saved: {OUT_MODEL}  (copy it over models/best_model.h5 to use it)")
    else:
        print("\nNo improvement over the current model - nothing saved.")


if __name__ == '__main__':
    main()