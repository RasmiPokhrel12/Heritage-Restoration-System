import os
import shutil
import random

def split_dataset(input_root, output_root, split_ratio=(0.7, 0.15, 0.15), seed=42):
    random.seed(seed)
    
    for class_name in os.listdir(input_root):
        class_path = os.path.join(input_root, class_name)
        if not os.path.isdir(class_path):
            continue
        
        files = [f for f in os.listdir(class_path) if os.path.isfile(os.path.join(class_path, f))]
        random.shuffle(files)
        
        n_total = len(files)
        n_train = int(n_total * split_ratio[0])
        n_val = int(n_total * split_ratio[1])
        
        splits = {
            'train': files[:n_train],
            'val': files[n_train:n_train + n_val],
            'test': files[n_train + n_val:]
        }
        
        for split_name, split_files in splits.items():
            split_class_dir = os.path.join(output_root, split_name, class_name)
            os.makedirs(split_class_dir, exist_ok=True)
            
            for f in split_files:
                src = os.path.join(class_path, f)
                dst = os.path.join(split_class_dir, f)
                shutil.copy2(src, dst)
        
        print(f"{class_name}: {n_total} total → train={len(splits['train'])}, val={len(splits['val'])}, test={len(splits['test'])}")


# Run for both categories
split_dataset('dataset/Artifacts', 'dataset/split/Artifacts')
split_dataset('dataset/Monuments', 'dataset/split/Monuments')

print("Splitting complete.")