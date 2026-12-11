import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import storage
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
    """Upload a heritage image. Processing runs in the background - poll GET /restorations/{job_id}."""
    img = storage.read_upload_as_image(file)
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
