import os

dataset_path = "dataset"

extensions = (".jpg", ".jpeg", ".png", ".webp")

print("\n========== IMAGE COUNT ==========\n")

for category in os.listdir(dataset_path):

    category_path = os.path.join(dataset_path, category)

    if not os.path.isdir(category_path):
        continue

    print(f"\n{category}")

    total = 0

    for folder in os.listdir(category_path):

        folder_path = os.path.join(category_path, folder)

        if not os.path.isdir(folder_path):
            continue

        image_count = 0

        for file in os.listdir(folder_path):
            if file.lower().endswith(extensions):
                image_count += 1

        print(f"  {folder}: {image_count} images")
        total += image_count

    print(f"Total {category}: {total} images")