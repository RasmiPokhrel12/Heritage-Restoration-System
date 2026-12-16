# AI integration guide

The web app uses the four interfaces in `backend/app/ai/interfaces.py`. Damage detection, LaMa
restoration, and ESRGAN enhancement currently use OpenCV demo providers; their real providers are
not implemented. Heritage recognition can be trained with the scripts in `backend/recognition/`
and is implemented in `backend/app/ai/providers/real.py`.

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
* LaMa may require dimensions divisible by 8; pad and crop within the restorer.
* Images are preprocessed and capped by `services/preprocessing.py`; model-specific normalization
  must match the model's training pipeline.

The pipeline validates model outputs and records clear failures on the restoration job.

## Train and enable recognition

1. Follow `backend/README.md` to prepare `backend/dataset/` and run the recognition training commands.
2. Training creates `backend/weights/heritage_resnet50.keras` and `backend/weights/class_names.json`.
3. The dataset class names and their output order must exactly match `backend/app/ai/labels.json`.
   The trainer validates this before training; the app validates it before loading the model.
4. In `backend/.env`, leave the other providers in mock mode and set:

   ```text
   AI_PROVIDER=mock
   AI_RECOGNIZER=real
   ```

5. Restart the backend. `GET http://localhost:8000/api/v1/ai/status` should report recognition as
   `real`; the other components remain `mock`, so the UI continues to indicate demo mode.

The recognizer uses the same 224x224 ResNet50 preprocessing as the training pipeline and loads
the model once. Each predicted label must also match an `Artifact.class_label` in the database
for historical information to be found. Add or edit those records in **Admin > Artifacts**.

## Remaining real providers

`RealDamageDetector`, `RealRestorer`, and `RealEnhancer` are still placeholders and raise
`NotImplementedError`. Implement each provider against the interface contract before setting its
`AI_DAMAGE_DETECTOR`, `AI_RESTORER`, or `AI_ENHANCER` variable to `real`. Keep heavyweight imports
inside provider initialization so mock mode remains lightweight.

The model files in `backend/weights/` and training data are git-ignored and are not included in
the repository. If models run in Colab or another server, the same provider interfaces can call
that service while preserving the web-app API.
