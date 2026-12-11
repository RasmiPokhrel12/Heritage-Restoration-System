import cv2
import numpy as np
import os
import random

def augment_image(img):
    """Applies one random augmentation technique to the image."""
    aug_type = random.choice(['rotate', 'flip', 'zoom', 'brightness', 'shift'])
    
    h, w = img.shape[:2]
    
    if aug_type == 'rotate':
        angle = random.uniform(-20, 20)
        matrix = cv2.getRotationMatrix2D((w/2, h/2), angle, 1.0)
        img = cv2.warpAffine(img, matrix, (w, h), borderMode=cv2.BORDER_REFLECT)
    
    elif aug_type == 'flip':
        img = cv2.flip(img, 1)  # horizontal flip
    
    elif aug_type == 'zoom':
        zoom_factor = random.uniform(1.1, 1.3)
        new_w, new_h = int(w * zoom_factor), int(h * zoom_factor)
        img_zoomed = cv2.resize(img, (new_w, new_h))
        start_x = (new_w - w) // 2
        start_y = (new_h - h) // 2
        img = img_zoomed[start_y:start_y+h, start_x:start_x+w]
    
    elif aug_type == 'brightness':
        factor = random.uniform(0.7, 1.3)
        img = np.clip(img.astype(np.float32) * factor, 0, 255).astype(np.uint8)
    
    elif aug_type == 'shift':
        tx = random.randint(-20, 20)
        ty = random.randint(-20, 20)
        matrix = np.float32([[1, 0, tx], [0, 1, ty]])
        img = cv2.warpAffine(img, matrix, (w, h), borderMode=cv2.BORDER_REFLECT)
    
    return img


def augment_folder(input_root, augment_per_image=2):
    """
    Walks through train/<class_name>/ folders and creates augmented copies
    alongside the originals.
    """
    total_created = 0
    
    for class_name in os.listdir(input_root):
        class_path = os.path.join(input_root, class_name)
        if not os.path.isdir(class_path):
            continue
        
        files = [f for f in os.listdir(class_path) if os.path.isfile(os.path.join(class_path, f))]
        
        for filename in files:
            img_path = os.path.join(class_path, filename)
            
            img_array = np.fromfile(img_path, dtype=np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            
            if img is None:
                print(f"Skipped (unreadable): {img_path}")
                continue
            
            name_only, ext = os.path.splitext(filename)
            
            for i in range(augment_per_image):
                aug_img = augment_image(img)
                save_name = f"{name_only}_aug{i+1}{ext}"
                save_path = os.path.join(class_path, save_name)
                
                success, encoded_img = cv2.imencode(ext, aug_img)
                if success:
                    encoded_img.tofile(save_path)
                    total_created += 1
        
        print(f"{class_name}: augmentation done")
    
    print(f"Total augmented images created: {total_created}")


# Apply augmentation ONLY to train folders
augment_folder('dataset/split/Artifacts/train')
augment_folder('dataset/split/Monuments/train')