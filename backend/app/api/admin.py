"""Admin-only endpoints (use-case diagram: update/manage heritage information, manage virtual tour content)."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import storage
from ..database import get_db
from ..models import Artifact, Feedback, HeritageSite, RestorationJob, VirtualTour
from ..schemas import (ArtifactIn, ArtifactOut, FeedbackOut, SiteIn, SiteOut, Stats, TourIn, TourOut, JobOut)
from .deps import current_admin
from .public import has_monument_record, tour_out

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(current_admin)])


@router.get("/stats", response_model=Stats)
def stats(db: Session = Depends(get_db)):
    c = lambda m: db.scalar(select(func.count()).select_from(m)) or 0  # noqa: E731
    avg = db.scalar(select(func.avg(Feedback.rating)))
    return Stats(sites=c(HeritageSite), artifacts=c(Artifact), tours=c(VirtualTour), restorations=c(RestorationJob),
                 feedback=c(Feedback), average_rating=round(float(avg), 2) if avg else None)


@router.post("/uploads")
def upload_image(file: UploadFile = File(...)):
    """Upload a cover/exhibit image. Returns the storage path to put into a site cover or tour exhibit."""
    path = storage.save_pil(storage.read_upload_as_image(file), "content", "JPEG")
    return {"path": path, "url": storage.media_url(path)}


def _get_or_404(db: Session, model, pk, label: str):
    obj = db.get(model, pk)
    if not obj:
        raise HTTPException(404, f"{label} not found.")
    return obj


# ---------- sites ----------
@router.post("/sites", response_model=SiteOut, status_code=201)
def create_site(body: SiteIn, db: Session = Depends(get_db)):
    s = HeritageSite(**body.model_dump())
    db.add(s); db.commit()
    return SiteOut.from_model(s)


@router.put("/sites/{site_id}", response_model=SiteOut)
def update_site(site_id: int, body: SiteIn, db: Session = Depends(get_db)):
    s = _get_or_404(db, HeritageSite, site_id, "Heritage site")
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    db.commit()
    return SiteOut.from_model(s)


@router.delete("/sites/{site_id}", status_code=204)
def delete_site(site_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, HeritageSite, site_id, "Heritage site")); db.commit()


# ---------- artifacts ----------
def _check_label(db: Session, label: str | None, own_id: int | None = None):
    if not label:
        return
    from ..ai.registry import load_labels
    if label not in load_labels():
        raise HTTPException(422, f"class_label '{label}' is not in app/ai/labels.json. Ask the AI team to add the class first.")
    other = db.scalar(select(Artifact).where(Artifact.class_label == label))
    if other and other.artifact_id != own_id:
        raise HTTPException(409, f"class_label '{label}' is already used by '{other.name}'.")


@router.post("/artifacts", response_model=ArtifactOut, status_code=201)
def create_artifact(body: ArtifactIn, db: Session = Depends(get_db)):
    body.class_label = body.class_label or None
    _check_label(db, body.class_label)
    a = Artifact(**body.model_dump())
    db.add(a); db.commit()
    return ArtifactOut.from_model(a)


@router.put("/artifacts/{artifact_id}", response_model=ArtifactOut)
def update_artifact(artifact_id: int, body: ArtifactIn, db: Session = Depends(get_db)):
    a = _get_or_404(db, Artifact, artifact_id, "Artifact")
    body.class_label = body.class_label or None
    _check_label(db, body.class_label, artifact_id)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    db.commit()
    return ArtifactOut.from_model(a)


@router.delete("/artifacts/{artifact_id}", status_code=204)
def delete_artifact(artifact_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, Artifact, artifact_id, "Artifact")); db.commit()


@router.get("/ai-labels")
def ai_labels(db: Session = Depends(get_db)):
    """Classes the recognizer can output, and which ones already have an artifact record."""
    from ..ai.registry import load_labels
    used = set(db.scalars(select(Artifact.class_label).where(Artifact.class_label.is_not(None))))
    return [{"label": l, "used": l in used} for l in load_labels()]


# ---------- tours ----------
def _apply_tour(t: VirtualTour, body: TourIn):
    t.site_id, t.title, t.description = body.site_id, body.title, body.description
    t.tour_path, t.published = body.tour_path, body.published
    t.config = {"exhibits": [e.model_dump() for e in body.exhibits]}


@router.get("/tours", response_model=list[TourOut])
def admin_list_tours(db: Session = Depends(get_db)):
    return [tour_out(db, t) for t in db.scalars(select(VirtualTour).order_by(VirtualTour.title))]


@router.post("/tours", response_model=TourOut, status_code=201)
def create_tour(body: TourIn, db: Session = Depends(get_db)):
    _get_or_404(db, HeritageSite, body.site_id, "Heritage site")
    if not has_monument_record(db, body.site_id):
        raise HTTPException(422, "Virtual tours can only be assigned to sites with monument records.")
    t = VirtualTour(); _apply_tour(t, body)
    db.add(t); db.commit()
    return tour_out(db, t)


@router.put("/tours/{tour_id}", response_model=TourOut)
def update_tour(tour_id: int, body: TourIn, db: Session = Depends(get_db)):
    t = _get_or_404(db, VirtualTour, tour_id, "Virtual tour")
    _get_or_404(db, HeritageSite, body.site_id, "Heritage site")
    if not has_monument_record(db, body.site_id):
        raise HTTPException(422, "Virtual tours can only be assigned to sites with monument records.")
    _apply_tour(t, body); db.commit()
    return tour_out(db, t)


@router.delete("/tours/{tour_id}", status_code=204)
def delete_tour(tour_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, VirtualTour, tour_id, "Virtual tour")); db.commit()


# ---------- feedback & jobs ----------
@router.get("/feedback", response_model=list[FeedbackOut])
def list_feedback(db: Session = Depends(get_db)):
    return db.scalars(select(Feedback).order_by(Feedback.created_at.desc())).all()


@router.delete("/feedback/{feedback_id}", status_code=204)
def delete_feedback(feedback_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, Feedback, feedback_id, "Feedback")); db.commit()


@router.get("/restorations", response_model=list[JobOut])
def list_restorations(limit: int = 50, db: Session = Depends(get_db)):
    jobs = db.scalars(select(RestorationJob).order_by(RestorationJob.created_at.desc()).limit(min(limit, 200)))
    return [JobOut.from_model(j) for j in jobs]
