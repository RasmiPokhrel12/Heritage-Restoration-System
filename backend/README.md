# Heritage Artifact Restoration & Virtual Tour System — Backend

Pipeline: **Preprocessing → Damage Detection (U-Net) → Restoration (LaMa) → Enhancement (Real-ESRGAN) → Recognition (ResNet50) → Information Retrieval (SQLite) → Virtual Tour**

## Setup (Windows PowerShell, Python 3.11)
```
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Run every command from THIS folder (paths are relative to it).

## Folder layout
| Folder | Contents |
|---|---|
| `preprocessing/` | count, clean, resize, split, augment, normalize, merge |
| `recognition/` | ResNet50 training, evaluation, single-image prediction |
| `damage_detection/` | synthetic damage generator, U-Net training / visualization / diagnostics |
| `restoration/` | U-Net + LaMa evaluation (PSNR/SSIM) |
| `enhancement/` | production U-Net -> LaMa -> ESRGAN batch demo |
| `retrieval/` | SQLite heritage database builder + lookup |
| `tour/` | browser-based virtual tour generator |
| `pipeline/` | `main_system.py`: the full system on one image |
| `experiments/` | evidence of rejected approaches (classical OpenCV detection, ESRGAN fidelity test) |
| `models/` | trained models go here (not included, too large) |
| `dataset/` | your images go here (not included) |
| `docs/` | progress report and defense Q&A guides |

## Run order
Dataset layout: `dataset/Artifacts/<class>/` and `dataset/Monuments/<class>/`.
```
python run.py count
python run.py clean-corrupt
python run.py clean-duplicates
python run.py resize
python run.py split
python run.py augment
python run.py normalize
python run.py merge
python run.py train-recognition       # -> models/best_model.h5, models/class_names.json
python run.py eval-recognition
python run.py gen-damage              # -> dataset/synthetic_damage/
python run.py train-unet              # -> models/best_unet_damage_model_v3.h5
python run.py viz-unet
python run.py restore-eval            # first run downloads LaMa weights
python run.py enhance-demo            # first run downloads Real-ESRGAN weights
python run.py build-db                # -> heritage.db
```

## Using the finished system
```
python run.py system "path\to\image.jpg"       # recognition + info + damage + restore + enhance + tour
python run.py lookup Nyatapola                 # or an image path
python run.py tour Nyatapola
```
Outputs: `system_outputs/<image>/` (mask, restored, enhanced) and `tours/<Class>/index.html`.

## Notes
- Trained models are NOT in this zip. Copy `best_model.h5`, `class_names.json` and `best_unet_damage_model_v3.h5` from your existing project into `models/`.
- Final damage model is v3 (224x224, no CLAHE). CLAHE (v4) was tested and rejected.
- ESRGAN blend ratio is `BLEND_ALPHA` in `pipeline/main_system.py` (default 0.5); the batch demo in `enhancement/final_enhance.py` has its own value.
- Heritage descriptions in `retrieval/build_heritage_db.py` are general-knowledge text: verify before citing.
- Virtual tour photos come from `dataset/split/Monuments/`. Real 360 panoramas: put `tours/<Class>.jpg`.
