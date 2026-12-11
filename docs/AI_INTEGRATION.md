# AI integration guide (for the teammate who trains the models)

The web app never imports a model directly. It talks to **four small interfaces** defined in
`backend/app/ai/interfaces.py`. Right now each one is filled by an OpenCV stand-in (`providers/mock.py`) so the
whole site works today. To plug in the trained models you only edit **one file**: `backend/app/ai/providers/real.py`.

## 1. The contract

| Component | Method | Input | Output |
|---|---|---|---|
| `DamageDetector` | `detect(image)` | RGB image | `DamageResult(mask)` |
| `Restorer` (LaMa) | `restore(image, mask)` | RGB image + mask | RGB image, **same size** as input |
| `Enhancer` (ESRGAN) | `enhance(image)` | RGB image | RGB image (usually 2x / 4x larger) |
| `Recognizer` (CNN) | `recognize(image)` | RGB image | `RecognitionResult(label, confidence, top_k)` |

Data conventions:

* **Image** = `numpy.ndarray`, shape `(H, W, 3)`, dtype `uint8`, **RGB** order (OpenCV loads BGR, so convert).
* **Mask** = `numpy.ndarray`, shape `(H, W)`, dtype `uint8`, **255 = damaged**, 0 = intact.
  LaMa implementations often want 1 = hole; convert inside `RealRestorer`.
* LaMa usually needs height/width divisible by 8: pad inside `restore()` and crop back so the output matches the input size.
* Images reaching your code are already resized (longest side <= `MAX_IMAGE_SIDE`, default 1024), denoised and contrast-adjusted
  by `services/preprocessing.py`. Do model-specific normalisation (e.g. /255, mean/std) **inside** your class,
  exactly as in training.

The pipeline validates every return value and, if something is wrong, fails the job with a message that says what to fix
(for example "Restorer.restore() returned dtype float32; expected uint8").

## 2. Steps

1. Copy weight files into `backend/weights/` (git-ignored).
2. Open `backend/app/ai/providers/real.py`. In each class:
   * load the model once in `__init__` (never per request),
   * implement the method following the table above.
   Keep heavy imports (`torch`, `tensorflow`) inside the class so the mock mode still runs without them.
3. Add the packages to `backend/requirements.txt` (torch, torchvision, etc.).
4. Switch on in `backend/.env`:
   ```
   AI_PROVIDER=real
   ```
   or one component at a time while the others are not ready:
   ```
   AI_PROVIDER=mock
   AI_RECOGNIZER=real
   AI_RESTORER=real
   ```
5. Restart the backend and check `GET http://localhost:8000/api/v1/ai/status`: each component should say `real`.
   The "demo mode" note on the Restore page disappears when nothing is mock any more.
6. Run the contract tests: `cd backend && AI_PROVIDER=real pytest tests/test_ai_contract.py`.
7. Upload a real damaged photo in the UI and look at the result. The admin dashboard lists recent jobs.

## 3. Class labels (important)

The recognizer returns a text label. That label **must exactly match** an entry in `backend/app/ai/labels.json`, and the same
string is stored as `class_label` on an artifact record in the database; this is how a prediction turns into history text.

* `labels.json` order = the order of your model's output neurons (index `i` <-> `labels[i]`).
* New class? Add it to `labels.json`, retrain, then in **Admin > Artifacts** create (or edit) the record and choose that class.
  The admin form only offers classes from `labels.json`, and warns if one is already linked.
* The seven sample labels are placeholders. Replace them with the real classes of your dataset
  (and update `app/seed.py` or re-enter the records in the admin dashboard).

## 4. If the models run somewhere else (Colab, another server)

Keep the same four classes in `real.py`, but make each method call your own HTTP service (send the image as PNG,
receive PNG / JSON). Nothing else in the web app changes.

## 5. Performance notes

* Jobs run in a background thread so the upload request returns immediately and the UI polls for progress.
* One uvicorn worker keeps a single copy of the models in memory. With a GPU model, do not raise the worker count
  without thinking about memory. If many users upload at once, move `run_job` to a queue (Celery / RQ); the function
  already takes only a `job_id`, so that change is small.
* Inputs are capped (`MAX_IMAGE_SIDE`) and outputs are capped (`MAX_OUTPUT_SIDE`, default 2048) so ESRGAN x4 does not produce
  huge textures for the 3D tour.

## 6. Checklist

- [ ] weights in `backend/weights/`
- [ ] four classes implemented in `real.py`
- [ ] `labels.json` matches the training classes, in training order
- [ ] artifact records created for each class (Admin > Artifacts)
- [ ] `/api/v1/ai/status` shows `real`
- [ ] `pytest tests/test_ai_contract.py` passes with `AI_PROVIDER=real`
