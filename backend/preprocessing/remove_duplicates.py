import os
import imagehash
from PIL import Image

dataset_path = "dataset"

removed = 0

print("\nChecking for duplicate images...\n")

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

        hashes = {}

        for file in os.listdir(folder_path):

            if not file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue

            file_path = os.path.join(folder_path, file)

            try:
                with Image.open(file_path) as img:

                    img_hash = imagehash.average_hash(img)

                if img_hash in hashes:

                    print(f"     Removed duplicate: {file}")

                    os.remove(file_path)

                    removed += 1

                else:

                    hashes[img_hash] = file

            except Exception:
                pass

print("\n=================================")
print(f"Done! Removed {removed} duplicate images.")
print("=================================")