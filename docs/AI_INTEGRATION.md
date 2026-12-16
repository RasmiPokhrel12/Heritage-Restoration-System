# AI integration guide

The web app uses the four interfaces in `backend/app/ai/interfaces.py`. All four real providers
are wired in `backend/app/ai/providers/real.py`, and `services/pipeline.py` connects them in order.
The repository does not include trained model checkpoints or the recognition dataset; real uploads
fail clearly until the required files are supplied. Mock providers are available only in automated
tests and their results are not displayed by the website.

## Model contract

| Component | Method | Input | Output |
|---|---|---|---|
| `DamageDetector` | `detect(image)` | RGB image | `DamageResult(mask)` |
| `Restorer` (LaMa) | `restore(image, mask)` | RGB image + mask | RGB image, same size as input |
| `Enhancer` (ESRGAN) | `enhance(image)` | RGB image | RGB image (usually 2x / 4x larger) |
| `Recognizer` (CNN) | `recognize(image)` | RGB image | `RecognitionResult(label, confidence, top_k)` |

Data conventions:

* Image: `numpy.ndarray`, shape `(H, W, 3)`, dtype `uint8`, RGB order.
* Mask: `numpy.ndarray`, shape `(H, W)`, dtype `uint8`, 255 = damaged, 0 = intact.
* The U-Net provider resizes RGB input to 224x224, normalizes to [0,1], thresholds its predicted
  mask at 0.5, and resizes the mask to the preprocessed image dimensions. Its mask output is both
  damage detection and segmentation; these are not separate models in this repository.
* LaMa receives the preprocessed RGB image and binary mask as PIL images. Its provider checks that
  its result has the same dimensions as the input. When the mask is empty, the pipeline skips
  inpainting because LaMa cannot usefully process an empty mask.
* Real-ESRGAN uses the x4plus checkpoint. The provider blends its prediction with a Lanczos
  upscale, matching `enhancement/final_enhance.py`.
* The shared preprocessing and output-size caps are in `services/preprocessing.py`.

The pipeline validates model outputs and records clear failures on the restoration job.

## Required model files

Place these files under `AI_WEIGHTS_DIR` (default: `backend/weights/`):

| File | Provider/source |
|---|---|
| `best_unet_damage_model_v3.h5` | `damage_detection/train_unet_damage.py` |
| `RealESRGAN_x4plus.pth` | Real-ESRGAN x4plus checkpoint used by `enhancement/final_enhance.py` |
| `heritage_resnet50.keras` | `recognition/train_model.py` |
| `class_names.json` | Generated beside the recognition model; must match `app/ai/labels.json` |

LaMa is initialized using the existing `simple-lama-inpainting` package and its pretrained model.
It may require network access on first initialization, depending on the package cache. Do not
enable mock providers as a fallback if a model cannot be loaded; the job is marked failed instead.

The recognizer uses the same 224x224 ResNet50 preprocessing as the training pipeline and loads the
model once. A predicted label must match an `Artifact.class_label` record to return historical
information. Set the record category to `Monument` for tour access; records categorized as
`Artifact` do not expose tours.

The original, LaMa-restored, and ESRGAN-enhanced images are stored separately. The public API only
returns a completed result after all enabled stages and database writes succeed.
