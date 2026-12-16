"""Evaluate the app-ready heritage classifier on the held-out test split."""
from tensorflow.keras.models import load_model

from .train_model import MODEL_PATH, NpyDataGenerator, build_file_list, load_labels


def main():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Trained model not found at {MODEL_PATH}. Run `python run.py train-recognition` first."
        )

    labels = load_labels()
    test_files, test_labels = build_file_list("test", labels)
    test_gen = NpyDataGenerator(test_files, test_labels)

    model = load_model(MODEL_PATH, compile=False)
    model.compile(loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    test_loss, test_accuracy = model.evaluate(test_gen)
    print(f"\nTEST ACCURACY: {test_accuracy:.4f} ({test_accuracy * 100:.2f}%)")
    print(f"TEST LOSS: {test_loss:.4f}")


if __name__ == "__main__":
    main()
