import cv2
import numpy as np
import os
from tensorflow.keras.applications.resnet50 import preprocess_input

def preprocess_image(image_path, target_size=(224, 224)):
    img = cv2.imread(image_path)
    if img is None:
        return None
    
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img_resized = cv2.resize(img, target_size)
    img_normalized = preprocess_input(img_resized.astype(np.float32))
    
    return img_normalized


def preprocess_folder(input_root, output_root):
    count = 0
    skipped = 0
    
    for class_name in os.listdir(input_root):
        class_path = os.path.join(input_root, class_name)
        
        if not os.path.isdir(class_path):
            continue  # skip stray files at this level
        
        output_class_path = os.path.join(output_root, class_name)
        os.makedirs(output_class_path, exist_ok=True)
        
        for filename in os.listdir(class_path):
            img_path = os.path.join(class_path, filename)
            
            if not os.path.isfile(img_path):
                continue
            
            processed_img = preprocess_image(img_path)
            
            if processed_img is None:
                print(f"Skipped (unreadable): {img_path}")
                skipped += 1
                continue
            
            save_name = os.path.splitext(filename)[0] + '.npy'
            save_path = os.path.join(output_class_path, save_name)
            np.save(save_path, processed_img)
            count += 1
    
    print(f"Done. {count} images normalized, {skipped} skipped. Saved to {output_root}")


# Process both categories
# Artifacts
preprocess_folder('dataset/split/Artifacts/train', 'dataset/final/Artifacts/train')
preprocess_folder('dataset/split/Artifacts/val', 'dataset/final/Artifacts/val')
preprocess_folder('dataset/split/Artifacts/test', 'dataset/final/Artifacts/test')

# Monuments
preprocess_folder('dataset/split/Monuments/train', 'dataset/final/Monuments/train')
preprocess_folder('dataset/split/Monuments/val', 'dataset/final/Monuments/val')
preprocess_folder('dataset/split/Monuments/test', 'dataset/final/Monuments/test')