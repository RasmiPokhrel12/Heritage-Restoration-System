import os
from PIL import Image

dataset_path = "dataset"

# Image size for CNN models
SIZE = (224, 224)

print("\nResizing images...\n")

for category in os.listdir(dataset_path):

    category_path = os.path.join(dataset_path, category)

    if not os.path.isdir(category_path):
        continue

    print(f"\n{category}")

    for folder in os.listdir(category_path):

        folder_path = os.path.join(category_path, folder)

        if not os.path.isdir(folder_path):
            continue

        print(f"  Resizing {folder}...")

        for file in os.listdir(folder_path):

            if not file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue

            file_path = os.path.join(folder_path, file)

            try:
                with Image.open(file_path) as img:

                    img = img.convert("RGB")
                    img = img.resize(SIZE, Image.Resampling.LANCZOS)

                    img.save(file_path)

            except Exception:
                print(f"     Could not resize: {file}")

print("\n=================================")
print("All images resized successfully!")
print("Target size: 224 x 224")
print("=================================")