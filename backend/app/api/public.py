"""Read-only endpoints used by the public website."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import get_models
from ..config import get_settings
from ..database import get_db
from ..models import Artifact, Feedback, HeritageSite, RestorationJob, VirtualTour
from ..schemas import (ArtifactOut, ExhibitOut, FeedbackIn, SiteDetail, SiteOut, TourOut, TourSummary)
from ..storage import media_url

router = APIRouter()


@router.get("/health", tags=["system"])
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "environment": get_settings().environment}


@router.get("/ai/status", tags=["system"])
def ai_status():
    """Shows which AI components are mock vs real. Handy while integrating the models."""
    m = get_models()
    return {"is_demo": m.is_demo, "components": m.sources}


# ---------- sites ----------
@router.get("/sites", response_model=list[SiteOut], tags=["heritage"])
def list_sites(q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(HeritageSite).order_by(HeritageSite.name)
    if q:
        stmt = stmt.where(HeritageSite.name.ilike(f"%{q}%") | HeritageSite.location.ilike(f"%{q}%"))
    return [SiteOut.from_model(s) for s in db.scalars(stmt)]


@router.get("/sites/{site_id}", response_model=SiteDetail, tags=["heritage"])
def get_site(site_id: int, db: Session = Depends(get_db)):
    s = db.get(HeritageSite, site_id)
    if not s:
        raise HTTPException(404, "Heritage site not found.")
    base = SiteOut.from_model(s).model_dump()
    return SiteDetail(**base,
                      artifacts=[ArtifactOut.from_model(a) for a in s.artifacts],
                      tours=[tour_summary(t) for t in s.tours if t.published])


# ---------- artifacts ----------
@router.get("/artifacts", response_model=list[ArtifactOut], tags=["heritage"])
def list_artifacts(site_id: int | None = None, q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Artifact).order_by(Artifact.name)
    if site_id:
        stmt = stmt.where(Artifact.site_id == site_id)
    if q:
        stmt = stmt.where(Artifact.name.ilike(f"%{q}%"))
    return [ArtifactOut.from_model(a) for a in db.scalars(stmt)]


@router.get("/artifacts/{artifact_id}", response_model=ArtifactOut, tags=["heritage"])
def get_artifact(artifact_id: int, db: Session = Depends(get_db)):
    a = db.get(Artifact, artifact_id)
    if not a:
        raise HTTPException(404, "Artifact not found.")
    return ArtifactOut.from_model(a)


# ---------- tours ----------
def build_exhibits(db: Session, t: VirtualTour) -> list[ExhibitOut]:
    """Curated exhibits + restored images that visitors chose to share, for artifacts belonging to this site."""
    out = [ExhibitOut(title=e["title"], description=e.get("description", ""), image_path=e["image_path"],
                      image_url=media_url(e["image_path"]), source="curated")
           for e in (t.config or {}).get("exhibits", [])]
    stmt = (select(RestorationJob).join(Artifact, Artifact.artifact_id == RestorationJob.artifact_id)
            .where(Artifact.site_id == t.site_id, RestorationJob.status == "done", RestorationJob.share_to_tour.is_(True))
            .order_by(RestorationJob.created_at.desc()).limit(6))
    for j in db.scalars(stmt):
        if j.restored:
            out.append(ExhibitOut(title=f"Restored: {j.artifact.name}", description=j.artifact.cultural_significance[:220],
                                  image_url=media_url(j.restored.restored_path), source="restoration",
                                  artifact_id=j.artifact_id))
    return out


def tour_summary(t: VirtualTour) -> TourSummary:
    return TourSummary(tour_id=t.tour_id, site_id=t.site_id, title=t.title, description=t.description,
                       published=t.published, exhibit_count=len((t.config or {}).get("exhibits", [])))


def tour_out(db: Session, t: VirtualTour) -> TourOut:
    exhibits = build_exhibits(db, t)
    return TourOut(**tour_summary(t).model_dump() | {"exhibit_count": len(exhibits)},
                   site_name=t.site.name, tour_path=t.tour_path, exhibits=exhibits)


@router.get("/tours", response_model=list[TourSummary], tags=["tours"])
def list_tours(db: Session = Depends(get_db)):
    return [tour_summary(t) for t in db.scalars(select(VirtualTour).where(VirtualTour.published.is_(True)).order_by(VirtualTour.title))]


@router.get("/tours/{tour_id}", response_model=TourOut, tags=["tours"])
def get_tour(tour_id: int, db: Session = Depends(get_db)):
    t = db.get(VirtualTour, tour_id)
    if not t or not t.published:
        raise HTTPException(404, "Virtual tour not found.")
    return tour_out(db, t)


# ---------- feedback ----------
@router.post("/feedback", status_code=201, tags=["feedback"])
def submit_feedback(body: FeedbackIn, db: Session = Depends(get_db)):
    db.add(Feedback(**body.model_dump()))
    db.commit()
    return {"ok": True}
