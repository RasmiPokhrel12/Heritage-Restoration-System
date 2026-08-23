import os

def count_files_recursive(root, extensions):
    """Counts files with given extensions at any depth under root."""
    total = 0
    breakdown = {}
    if not os.path.isdir(root):
        return 0, {}
    for dirpath, dirnames, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith(extensions):
                total += 1
                # group by immediate parent folder name (class name)
                class_name = os.path.basename(dirpath)
                breakdown[class_name] = breakdown.get(class_name, 0) + 1
    return total, breakdown


print("=" * 55)
print("1. NORMALIZED IMAGES (.npy files) - train + val + test")
print("=" * 55)
total_norm, breakdown_norm = count_files_recursive('dataset/final_combined', ('.npy',))
for split in ['train', 'val', 'test']:
    split_total, _ = count_files_recursive(f'dataset/final_combined/{split}', ('.npy',))
    print(f"  {split}: {split_total} images")
print(f"TOTAL NORMALIZED: {total_norm} images\n")


print("=" * 55)
print("2. TRAINING SET SIZE (originals + augmented combined)")
print("=" * 55)
train_total, _ = count_files_recursive('dataset/split/Artifacts/train', ('.jpg', '.jpeg', '.png', '.webp'))
train_total_m, _ = count_files_recursive('dataset/split/Monuments/train', ('.jpg', '.jpeg', '.png', '.webp'))
aug_only = 0
for root in ['dataset/split/Artifacts/train', 'dataset/split/Monuments/train']:
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            if '_aug' in f:
                aug_only += 1

print(f"  Artifacts train (originals + augmented): {train_total}")
print(f"  Monuments train (originals + augmented): {train_total_m}")
print(f"  TOTAL TRAIN (originals + augmented): {train_total + train_total_m}")
print(f"  Of which AUGMENTED ONLY (_aug files):   {aug_only}\n")


print("=" * 55)
print("3. SUMMARY")
print("=" * 55)
print(f"Total normalized (train+val+test): {total_norm}")
print(f"Total augmented images created:    {aug_only}")
print("=" * 55)