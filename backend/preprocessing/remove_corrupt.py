import os
from PIL import Image

dataset_path = "dataset"

removed = 0

print("\nChecking for corrupt images...\n")

for category in os.listdir(dataset_path):

    category_path = os.path.join(dataset_path, category)

    if not os.path.isdir(category_path):
        continue

    print(f"\n{category}")

    for folder in os.listdir(category_path):

        folder_path = os.path.join(category_path, folder)

        if not os.path.isdir(folder_path):
            continue

        print(f"  Checking {folder}...")

        for file in os.listdir(folder_path):

            file_path = os.path.join(folder_path, file)

            if not file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue

            try:
                with Image.open(file_path) as img:
                    img.verify()

            except Exception:

                print(f"     Removed: {file}")

                os.remove(file_path)

                removed += 1

print("\n=================================")
print(f"Done! Removed {removed} corrupt images.")
print("=================================")