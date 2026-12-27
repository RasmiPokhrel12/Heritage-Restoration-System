import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import storage
from ..ai.heritage_gate import THRESHOLD, heritage_score
from ..config import get_settings
from ..database import get_db
from ..models import HeritageImage, RestorationJob
from ..schemas import JobOut
from ..services.pipeline import run_job

router = APIRouter(prefix="/restorations", tags=["restoration"])


@router.post("", response_model=JobOut, status_code=202)
def create_restoration(background: BackgroundTasks,
                       file: UploadFile = File(...),
                       share_to_tour: bool = Form(False),
                       db: Session = Depends(get_db)):
    img = storage.read_upload_as_image(file)
    if get_settings().environment.lower() != "testing":
        score = heritage_score(img)
        print(f"Heritage score: {score:.2f}", flush=True)
        if score < THRESHOLD:
            raise HTTPException(422, "This is not a heritage image.")
    path = storage.save_pil(img, "uploads", "JPEG")
    image = HeritageImage(image_path=path, source="upload")
    db.add(image)
    db.flush()
    job = RestorationJob(job_id=str(uuid.uuid4()), image_id=image.image_id, share_to_tour=share_to_tour)
    db.add(job)
    db.commit()
    background.add_task(run_job, job.job_id)
    return JobOut.from_model(job)


@router.get("/{job_id}", response_model=JobOut)
def get_restoration(job_id: str, db: Session = Depends(get_db)):
    job = db.get(RestorationJob, job_id)
    if not job:
        raise HTTPException(404, "Restoration job not found.")
    return JobOut.from_model(job)
