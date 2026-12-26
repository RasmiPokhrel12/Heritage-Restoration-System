# Heritage Vision

Full-stack web application for the project **Deep Vision-Based Heritage Artifact Restoration and Virtual Tour System**
(Himalaya College of Engineering, Tribhuvan University).

A visitor uploads a photo of a damaged Nepalese monument. The system finds the damage, restores and enhances the picture,
identifies the monument, shows its history, and lets the visitor walk through restored images in a 3D gallery. Administrators
manage heritage records and tours from a dashboard.

```
heritage-vision/
├── backend/                FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── api/            public, restorations, auth, admin routes
│   │   ├── ai/             <- AI INTEGRATION POINT (interfaces, mock + real providers, labels.json)
│   │   ├── services/       preprocessing + the restoration pipeline
│   │   ├── models.py       tables (ER diagram of the proposal + extras)
│   │   ├── database.py     <- DATABASE INTEGRATION POINT (DATABASE_URL)
│   │   ├── storage.py      file storage (local disk, swappable)
│   │   └── seed.py         sample Nepali heritage data
│   ├── migrations/         Alembic (used with PostgreSQL)
│   ├── tests/              pytest: API, pipeline, AI contract
│   └── weights/            put trained model files here
├── frontend/               React + Vite + Three.js (react-three-fiber)
├── docs/
│   ├── AI_INTEGRATION.md   how your teammate plugs the models in
│   └── POSTGRESQL.md       how to switch the database
└── docker-compose.yml      PostgreSQL + backend + frontend
```

## Run locally (Windows PowerShell)

Backend (Python 3.11+), from the repository root:
```powershell
cd backend
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```
If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` in that terminal,
then activate the environment. API docs (Swagger): http://localhost:8000/docs.

Frontend (Node 18+), in a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The Vite dev server forwards `/api` and `/media` to port 8000.

For the dataset preparation and classifier training commands, see
[`backend/README.md`](backend/README.md). Training images and model weights are not included;
you need to provide the dataset before running those steps.

Admin: http://localhost:5173/admin/login. Username `admin`, password from `ADMIN_PASSWORD` in `.env`
(default `admin12345`; **change it before any real deployment**, and set a long random `SECRET_KEY`).

## Two integration points

| | Where | Today | Later |
|---|---|---|---|
| **AI models** | `backend/app/ai/providers/real.py`, configured by `AI_PROVIDER` in `.env` | Real providers are selected; required model files are not included. Missing models fail the job rather than returning demo output. | Train the U-Net and ResNet50 models and provide the LaMa/ESRGAN weights: see [docs/AI_INTEGRATION.md](docs/AI_INTEGRATION.md) |
| **Database** | `DATABASE_URL` in `.env` | SQLite file | PostgreSQL: see [docs/POSTGRESQL.md](docs/POSTGRESQL.md) |

## How the proposal maps to the code

| Proposal | Implementation |
|---|---|
| Use case: upload image, view restoration, view heritage info, explore tour, feedback | `Restore`, `SiteDetail`, `TourViewer`, `Feedback` pages |
| Use case (admin): manage heritage information and tour content | `/admin` dashboard, `api/admin.py` |
| ER diagram: HeritageSite, HeritageImage, RestoredImage, VirtualTour | `models.py` (plus Artifact, RestorationJob, Feedback, AdminUser) |
| 4.1.1 Preprocessing | `services/preprocessing.py` |
| 4.1.2 Damage detection, 4.1.3 LaMa, 4.1.4 ESRGAN, 4.1.5 CNN | `ai/interfaces.py`, filled by `providers/real.py` |
| 4.1.6 Information retrieval | `Artifact.class_label` lookup in `services/pipeline.py` |
| 4.1.7 Three.js virtual tour | `components/TourScene.jsx` |
| Non-functional: secure uploads | type, size and decode checks; images re-encoded (metadata stripped); random file names; admin routes need a JWT |

# Heritage Restoration System
## Live Demo
to visit the deployed application:
https://heritage-restoration-system.vercel.app


## Tests

```bash
cd backend
python -m pytest
cd ../frontend
npm run build
```

## Things to know

* **Pipeline order** follows Fig. 4.1 of the proposal: preprocess, detect damage, restore, enhance, recognise, retrieve.
  If your final architecture orders stages differently, change `_run()` in `services/pipeline.py`; it is one function.
* **Sample content must be verified.** The site and artifact descriptions in `seed.py` are placeholders written for development, and
  the pictures are generated drawings. Check facts against CHIMS / Department of Archaeology sources and replace the images via the admin dashboard.
* **Backend framework:** the proposal lists Flask/Django; this build uses FastAPI (same Python ecosystem, automatic API docs, request validation).
  Mention it in your report's tools table.
* **Privacy:** user uploads are only shown in a public tour if the visitor ticks "Add the restored image to the public virtual tour".
  Files are reachable by their random URL; for a public deployment, add signed URLs or authentication on `/media/uploads`.
* **Docker** (`docker compose up --build`) runs the full stack with PostgreSQL. These Docker files were written but not executed in my build environment.
* Uploads are limited to JPG/PNG/WebP up to `MAX_UPLOAD_MB` (default 10).
