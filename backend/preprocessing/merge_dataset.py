import os
import shutil

def merge_split(source_roots, output_root, split_name):
    """
    Merges Artifacts/<split> and Monuments/<split> into one folder
    with all 12 class subfolders.
    """
    for source_root in source_roots:
        split_path = os.path.join(source_root, split_name)
        if not os.path.isdir(split_path):
            continue
        
        for class_name in os.listdir(split_path):
            class_path = os.path.join(split_path, class_name)
            if not os.path.isdir(class_path):
                continue
            
            dest_class_path = os.path.join(output_root, split_name, class_name)
            os.makedirs(dest_class_path, exist_ok=True)
            
            for filename in os.listdir(class_path):
                src = os.path.join(class_path, filename)
                dst = os.path.join(dest_class_path, filename)
                shutil.copy2(src, dst)
    
    print(f"{split_name}: merged successfully")


source_roots = ['dataset/final/Artifacts', 'dataset/final/Monuments']
output_root = 'dataset/final_combined'

for split_name in ['train', 'val', 'test']:
    merge_split(source_roots, output_root, split_name)

print("All splits merged into dataset/final_combined")