# Backend and model-training guide

The web application is a FastAPI service; `run.py` is for the offline dataset and training commands.
The repository and its zip do **not** include the source image dataset or trained weights.

## Run the web app (Windows PowerShell)

From the repository root, in the first terminal:

```powershell
cd backend
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API and interactive docs are at http://localhost:8000 and
http://localhost:8000/docs. The default configuration uses SQLite and real AI providers. Upload
processing fails explicitly until all required model files are present; it does not fall back to
demo predictions.
Change the development admin password and `SECRET_KEY` in `backend/.env` before deployment.

## Prepare and train the recognition model

Put image files into class folders under both source categories:

```text
backend/dataset/
  Artifacts/<label>/*.jpg
  Monuments/<label>/*.jpg
```

Use the exact class labels in `app/ai/labels.json`. The training code validates that all three
splits contain the same classes and that the class names match the web app. If your dataset has
different classes, update `labels.json` and the corresponding artifact records before training.

From `backend`, run:

```powershell
python run.py count
python run.py clean-corrupt
python run.py clean-duplicates
python run.py resize
python run.py split
python run.py augment
python run.py normalize
python run.py merge
python run.py train-recognition
python run.py eval-recognition
```

The two `clean-*` commands remove corrupt/duplicate files from the source dataset; keep a backup
of the originals before running them.

`merge` combines normalized `Artifacts` and `Monuments` data into
`dataset/final_combined/{train,val,test}`. If same-class files have the same filename but
different contents, the incoming filename is prefixed with its source category instead of
overwriting the first file. Re-running the merge is safe for unchanged inputs.

Training saves `weights/heritage_resnet50.keras` and `weights/class_names.json`. The web app's
recognizer loads these files from `AI_WEIGHTS_DIR`.

The synthetic-damage/U-Net commands are available as `python run.py gen-damage` and
`python run.py train-unet`. The U-Net provider expects
`weights/best_unet_damage_model_v4.h5`. The LaMa and ESRGAN providers are integrated; ESRGAN
expects `weights/RealESRGAN_x4plus.pth`. See
[`../docs/AI_INTEGRATION.md`](../docs/AI_INTEGRATION.md) for all required model files.

The mock providers are test-only (`ENVIRONMENT=testing`). They are rejected in development and
production, and the website withholds any response marked as demo.

## Checks

```powershell
python -m pytest
```

From `frontend`, run `npm run build`.
